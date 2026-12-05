#!/usr/bin/env python3
"""Extrae texto de PDFs e imágenes usando las herramientas locales disponibles.

Orden de preferencia:
  PDF    -> por página: capa de texto (PyMuPDF / pdftotext / pypdf) y, si la página está
            escaneada, OCR con Tesseract -> OCRmyPDF -> visión de Claude
  Imagen -> Tesseract (ampliando capturas pequeñas) -> visión de Claude

Las herramientas externas se llaman por línea de comandos si están instaladas; PyMuPDF
es opcional. Imprime un informe JSON en stdout para que Claude decida qué hacer con los
archivos marcados como "needs_vision" o "low_confidence".

También se puede importar como módulo (lo usa la app web): ver extract() y write_outputs().

Uso:
  python ocr.py --check
  python ocr.py ARCHIVO_O_CARPETA [...] [--out-dir DIR] [--format md|txt|epub|docx|all]
                [--lang spa+eng] [--min-conf 60] [--searchable-pdf]
"""
import argparse
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

try:
    import pymupdf
except ImportError:
    try:
        import fitz as pymupdf
    except ImportError:
        pymupdf = None

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".jfif", ".webp", ".bmp", ".tif", ".tiff", ".gif"}
PDF_EXTS = {".pdf"}
SUPPORTED_EXTS = IMAGE_EXTS | PDF_EXTS
FORMATS = ("md", "txt", "epub", "docx")
OUT_DIRNAME = "texto-extraido"
# Por debajo de estos caracteres una página se considera escaneada y se le aplica OCR
MIN_CHARS_PER_PAGE = 40
# Las capturas más estrechas que esto se amplían 2x: Tesseract falla con letra de pantalla
UPSCALE_BELOW_PX = 1600
PDF_DPI = 300
IN_MEMORY_MAX = 300 * 1024 ** 2  # PDFs hasta 300 MB se leen una vez en memoria

WINDOWS_CANDIDATES = {
    "tesseract": [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
        os.path.expandvars(r"%USERPROFILE%\scoop\shims\tesseract.exe"),
    ],
    "pdftotext": [r"C:\Program Files\Git\ucrt64\bin\pdftotext.exe",
                  r"C:\Program Files\Git\mingw64\bin\pdftotext.exe"],
    "pdftoppm": [r"C:\Program Files\Git\ucrt64\bin\pdftoppm.exe",
                 r"C:\Program Files\Git\mingw64\bin\pdftoppm.exe"],
}


class Cancelled(Exception):
    pass


def bundle_dir():
    """Carpeta de la app empaquetada (PyInstaller), que lleva Tesseract e idiomas propios. None si no lo es."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return None


def find_tool(name):
    # La app instalada usa siempre su propio Tesseract, aunque el sistema tenga otro
    bundle = bundle_dir()
    if bundle:
        exe = bundle / "tesseract" / (name + (".exe" if os.name == "nt" else ""))
        if exe.is_file():
            return str(exe)
    found = shutil.which(name)
    if found:
        return found
    for candidate in WINDOWS_CANDIDATES.get(name, []):
        if os.path.isfile(candidate):
            return candidate
    return None


def find_tessdata():
    """Carpeta de idiomas propia: la de la app instalada, la del proyecto (tessdata/ junto a .claude) o la del usuario."""
    here = Path(__file__).resolve()
    bundle = bundle_dir()
    # La app instalada, primero sus idiomas: un TESSDATA_PREFIX de otra instalación no debe cambiar el resultado
    candidates = [str(bundle / "tessdata")] if bundle else []
    candidates.append(os.environ.get("TESSDATA_PREFIX"))
    if len(here.parents) > 4:
        candidates.append(str(here.parents[4] / "tessdata"))
    candidates.append(str(Path.home() / ".tessdata"))
    for candidate in candidates:
        if candidate and Path(candidate).is_dir() and list(Path(candidate).glob("*.traineddata")):
            return candidate
    return None


def full_speed(handle=None):
    """Windows: que el sistema no frene este proceso (o el del handle) con el «modo de eficiencia».

    Windows 11 puede frenar los procesos sin ventana visible, como la app instalada y sus Tesseract:
    con el freno, el OCR tarda el triple. Pero aquí la persona está esperando el resultado.
    """
    if os.name != "nt":
        return
    try:
        import ctypes
        from ctypes import wintypes

        class State(ctypes.Structure):
            _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG),
                        ("StateMask", wintypes.ULONG)]
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        # ProcessPowerThrottling (4), EXECUTION_SPEED controlado (1) y desactivado (0)
        state = State(1, 0x1, 0x0)
        k32.SetProcessInformation(handle or k32.GetCurrentProcess(), 4, ctypes.byref(state), ctypes.sizeof(state))
    except Exception:
        pass


def run(cmd, timeout=600, env=None, cancel=None):
    """Ejecuta un programa a velocidad normal. Con cancel(), lo corta en cuanto devuelve True (Cancelled)."""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                            errors="replace", env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    full_speed(getattr(proc, "_handle", None))
    end = time.monotonic() + timeout
    while True:
        try:
            out, err = proc.communicate(timeout=0.2 if cancel else max(0.0, end - time.monotonic()))
            return subprocess.CompletedProcess(cmd, proc.returncode, out, err)
        except subprocess.TimeoutExpired:
            stop = cancel is not None and cancel()
            if stop or time.monotonic() >= end:
                proc.kill()
                proc.communicate()
                if stop:
                    raise Cancelled()
                raise subprocess.TimeoutExpired(cmd, timeout)


def detect_tools():
    tools = {name: find_tool(name) for name in ("tesseract", "ocrmypdf", "pdftotext", "pdftoppm")}
    tools["pymupdf"] = "python-module" if pymupdf else None
    try:
        import pypdf  # noqa: F401
        tools["pypdf"] = "python-module"
    except ImportError:
        tools["pypdf"] = None
    tools["tessdata"] = find_tessdata()
    langs = []
    if tools["tesseract"]:
        out = run(tess_cmd(tools) + ["--list-langs"]).stdout
        langs = [l.strip() for l in out.splitlines()[1:] if l.strip()]
    return tools, langs


def tess_cmd(tools):
    cmd = [tools["tesseract"]]
    if tools.get("tessdata"):
        cmd += ["--tessdata-dir", tools["tessdata"]]
    return cmd


def pick_langs(requested, available):
    wanted = [l for l in requested.split("+") if l]
    usable = [l for l in wanted if l in available]
    missing = [l for l in wanted if l not in available]
    if not usable:
        usable = ["eng"] if "eng" in available else available[:1]
    return "+".join(usable), missing


def nonspace(text):
    return sum(1 for c in text if not c.isspace())


# ---------- Tesseract ----------

def tesseract_image(path, tools, lang, single_thread=False, cancel=None):
    """Devuelve (texto, confianza media 0-100 o None). Con cancel(), se corta al cancelar (Cancelled)."""
    env = None
    if single_thread:
        # Al paralelizar por páginas, que cada proceso use un solo hilo rinde más
        env = dict(os.environ, OMP_THREAD_LIMIT="1")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "out"
        res = run(tess_cmd(tools) + [str(path), str(base), "-l", lang, "txt", "tsv"], env=env, cancel=cancel)
        if res.returncode != 0:
            raise RuntimeError(res.stderr.strip()[-500:])
        text = base.with_suffix(".txt").read_text(encoding="utf-8", errors="replace")
        confs = []
        tsv = base.with_suffix(".tsv")
        if tsv.exists():
            for line in tsv.read_text(encoding="utf-8", errors="replace").splitlines()[1:]:
                cols = line.split("\t")
                if len(cols) >= 12 and cols[11].strip():
                    try:
                        c = float(cols[10])
                    except ValueError:
                        continue
                    if c >= 0:
                        confs.append(c)
        return text, (sum(confs) / len(confs) if confs else None)


def prepare_image(path, tmp):
    """Amplía capturas pequeñas; devuelve la ruta a pasar a Tesseract."""
    if not pymupdf:
        return path
    try:
        with pymupdf.open(str(path)) as doc:
            page = doc[0]
            if page.rect.width >= UPSCALE_BELOW_PX:
                return path
            out = Path(tmp) / "upscaled.png"
            page.get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(str(out))
            return out
    except Exception:
        return path


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


# ---------- Extracción ----------

def default_workers():
    return max(1, min(8, (os.cpu_count() or 2) // 2))


def extract(src, tools, langs, lang="spa+eng", progress=None, cancel=None, workers=None,
            min_conf=60.0, searchable_pdf=None):
    """Extrae el texto de un archivo sin escribir nada.

    progress(hechas, total) se llama al avanzar; cancel() devuelve True para abortar.
    Devuelve un dict con status, method, pages (lista de textos), confidence, toc y note.
    """
    src = Path(src)
    ext = src.suffix.lower()
    can_tess = bool(tools["tesseract"])
    lang = pick_langs(lang, langs)[0] if can_tess else None
    progress = progress or (lambda done, total: None)
    cancel = cancel or (lambda: False)
    workers = workers or default_workers()

    if ext in PDF_EXTS:
        if pymupdf:
            return _pdf_pymupdf(src, tools, lang, progress, cancel, workers, min_conf)
        return _pdf_cli(src, tools, lang, progress, min_conf, searchable_pdf)
    if ext in IMAGE_EXTS:
        if not can_tess:
            return {"status": "needs_vision", "pages": [], "note": "Tesseract no está instalado."}
        progress(0, 1)
        with tempfile.TemporaryDirectory() as tmp:
            text, conf = tesseract_image(prepare_image(src, tmp), tools, lang, cancel=cancel)
        progress(1, 1)
        if nonspace(text) == 0:
            return {"status": "needs_vision", "method": "tesseract", "pages": [],
                    "note": "No se encontró texto en la imagen."}
        return {"status": _status(conf, min_conf), "method": "tesseract", "pages": [text],
                "confidence": _round(conf)}
    return {"status": "skipped", "pages": [], "note": f"Formato no compatible: {ext}"}


def _status(conf, min_conf):
    return "low_confidence" if conf is not None and conf < min_conf else "ok"


def _round(conf):
    return round(conf, 1) if conf is not None else None


def _pdf_pymupdf(src, tools, lang, progress, cancel, workers, min_conf):
    # Leer el PDF una vez: reabrirlo en cada hilo es lento en discos de red o en /mnt/c de WSL.
    # Los muy grandes se reabren desde disco para no llenar la memoria.
    data = Path(src).read_bytes() if Path(src).stat().st_size <= IN_MEMORY_MAX else None

    def open_pdf():
        return pymupdf.open(stream=data, filetype="pdf") if data else pymupdf.open(str(src))

    with open_pdf() as doc:
        total = len(doc)
        toc = [(lvl, title, page) for lvl, title, page in doc.get_toc(simple=True)]
        pages, scanned = [], []
        for i, page in enumerate(doc):
            text = page.get_text("text")
            pages.append(text)
            if nonspace(text) < MIN_CHARS_PER_PAGE:
                scanned.append(i)
        done = total - len(scanned)
        progress(done, total)
        if scanned and not tools["tesseract"]:
            if done == 0:
                return {"status": "needs_vision", "pages": [], "toc": toc,
                        "note": "PDF escaneado y Tesseract no está instalado."}
            return {"status": "low_confidence", "method": "pdf-text-layer", "pages": pages,
                    "toc": toc, "note": f"{len(scanned)} páginas escaneadas quedaron sin OCR."}

        confs = []
        if scanned:
            with tempfile.TemporaryDirectory() as tmp:
                def ocr_page(i):
                    if cancel():
                        raise Cancelled()
                    img = Path(tmp) / f"p{i:05d}.png"
                    # Renderizar con PyMuPDF no es seguro entre hilos: cada hilo abre su copia
                    with open_pdf() as d:
                        d[i].get_pixmap(dpi=PDF_DPI, colorspace=pymupdf.csGRAY).save(str(img))
                    text, conf = tesseract_image(img, tools, lang, single_thread=workers > 1, cancel=cancel)
                    img.unlink(missing_ok=True)
                    return i, text, conf

                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futures = [pool.submit(ocr_page, i) for i in scanned]
                    try:
                        for fut in futures:
                            i, text, conf = fut.result()
                            pages[i] = text
                            confs.append(conf)
                            done += 1
                            progress(done, total)
                    except Cancelled:
                        for f in futures:
                            f.cancel()
                        raise
        conf = mean(confs)
        if not scanned:
            method = "pdf-text-layer"
        elif len(scanned) == total:
            method = "tesseract"
        else:
            method = "mixto"
        return {"status": _status(conf, min_conf), "method": method, "pages": pages,
                "confidence": _round(conf), "toc": toc, "ocr_pages": len(scanned)}


def _pdf_cli(src, tools, lang, progress, min_conf, searchable_pdf):
    """Ruta sin PyMuPDF: pdftotext / pypdf, OCRmyPDF o pdftoppm + Tesseract."""
    pages = None
    if tools["pdftotext"]:
        res = run([tools["pdftotext"], "-layout", "-enc", "UTF-8", str(src), "-"])
        if res.returncode == 0:
            pages = _split_ff(res.stdout)
    elif tools["pypdf"]:
        import pypdf
        pages = [(p.extract_text() or "") for p in pypdf.PdfReader(str(src)).pages]
    if pages and nonspace("".join(pages)) / len(pages) >= MIN_CHARS_PER_PAGE:
        return {"status": "ok", "method": "pdf-text-layer", "pages": pages}
    if tools["ocrmypdf"] and tools["tesseract"]:
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = Path(tmp) / "sidecar.txt"
            out_pdf = searchable_pdf or (Path(tmp) / "out.pdf")
            env = dict(os.environ, TESSDATA_PREFIX=tools["tessdata"]) if tools["tessdata"] else None
            res = run([tools["ocrmypdf"], "--force-ocr", "-l", lang, "--sidecar", str(sidecar),
                       str(src), str(out_pdf)], timeout=3600, env=env)
            if res.returncode != 0:
                raise RuntimeError(res.stderr.strip()[-500:])
            pages = _split_ff(sidecar.read_text(encoding="utf-8", errors="replace"))
        return {"status": "ok", "method": "ocrmypdf", "pages": pages}
    if tools["pdftoppm"] and tools["tesseract"]:
        pages, confs = [], []
        with tempfile.TemporaryDirectory() as tmp:
            res = run([tools["pdftoppm"], "-r", str(PDF_DPI), "-png", str(src),
                       str(Path(tmp) / "p")], timeout=3600)
            if res.returncode != 0:
                raise RuntimeError(res.stderr.strip()[-500:])
            imgs = sorted(Path(tmp).glob("p*.png"))
            for n, img in enumerate(imgs, 1):
                text, conf = tesseract_image(img, tools, lang)
                pages.append(text)
                confs.append(conf)
                progress(n, len(imgs))
        conf = mean(confs)
        return {"status": _status(conf, min_conf), "method": "tesseract", "pages": pages,
                "confidence": _round(conf)}
    return {"status": "needs_vision", "pages": [],
            "note": "PDF escaneado o sin capa de texto y sin OCR local disponible."}


def _split_ff(text):
    pages = text.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return pages


# ---------- Salida ----------

METHOD_LABELS = {
    "pdf-text-layer": "capa de texto del PDF",
    "tesseract": "OCR con Tesseract",
    "mixto": "capa de texto del PDF + OCR con Tesseract",
    "ocrmypdf": "OCRmyPDF",
}


# Qué original ocupa cada nombre de salida en esta ejecución: {(carpeta, nombre sin extensión): nombre del original}
_claims = {}


def _owner(folder, stem):
    """Nombre del original que ya produjo `stem` en `folder`; "?" si hay resultados de origen desconocido."""
    key = (str(folder), stem)
    if key in _claims:
        return _claims[key]
    md = folder / f"{stem}.md"
    if md.exists():
        m = re.search(r"<!-- origen: (.*?) \|", md.read_text(encoding="utf-8", errors="replace")[:4000])
        if m:
            return re.split(r"[\\/]", m.group(1))[-1]
    if any((folder / f"{stem}.{fmt}").exists() for fmt in FORMATS):
        return "?"
    return None


def output_paths(src, out_dir, formats):
    """Mismo nombre que el original con la extensión del formato, p. ej. 'Factura Nº 12.pdf' -> 'Factura Nº 12.epub'.

    Por defecto en la subcarpeta texto-extraido junto al original (como la app), para no pisar
    un .txt o .md del usuario que tenga el mismo nombre. Solo si otro original distinto ya ocupa
    ese nombre (factura.pdf y factura.jpg) se añade un número: 'factura (2).md'. Volver a convertir
    el mismo original reemplaza su resultado.
    """
    src = Path(src)
    folder = Path(out_dir) if out_dir else src.parent / OUT_DIRNAME
    stem, n = src.stem, 1
    while _owner(folder, stem) not in (None, "?", src.name):
        n += 1
        stem = f"{src.stem} ({n})"
    return {fmt: folder / f"{stem}.{fmt}" for fmt in formats}


def write_outputs(src, result, formats, out_dir=None):
    """Escribe los formatos pedidos y devuelve {formato: ruta}."""
    src = Path(src)
    paths = output_paths(src, out_dir, formats)
    pages = [p.rstrip() for p in result["pages"]]
    method = METHOD_LABELS.get(result.get("method"), result.get("method") or "")
    for fmt, dest in paths.items():
        dest.parent.mkdir(parents=True, exist_ok=True)
        if fmt == "md":
            dest.write_text(to_markdown(src, pages, method), encoding="utf-8")
        elif fmt == "txt":
            dest.write_text("\n\n\f".join(pages).rstrip() + "\n", encoding="utf-8")
        elif fmt == "epub":
            write_epub(dest, src.stem, pages, result.get("toc") or [])
        elif fmt == "docx":
            write_docx(dest, src.stem, pages, result.get("toc") or [])
    first = next(iter(paths.values()))
    _claims[(str(first.parent), first.stem)] = src.name
    return {fmt: str(p) for fmt, p in paths.items()}


def to_markdown(src, pages, method):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    parts = [f"# Texto extraído: {src.name}", "",
             # Solo el nombre: la ruta completa podría ser /mnt/c/... o una carpeta temporal de la app
             f"<!-- origen: {src.name} | método: {method} | fecha: {stamp} -->", ""]
    if len(pages) == 1:
        parts.append(pages[0])
    else:
        for i, p in enumerate(pages, 1):
            parts += [f"## Página {i}", "", p or "_(página sin texto)_", ""]
    return "\n".join(parts).rstrip() + "\n"


def xml_text(text):
    """Texto escapado para XML, sin los caracteres de control que XML no admite.

    El OCR puede devolver alguno suelto (p. ej. un salto de página dentro de una línea), y con uno solo
    Word se niega a abrir el .docx y algunos lectores, el EPUB.
    """
    return html.escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]", "", text))


def reflow(text, drop_page_numbers=True):
    """Une las líneas cortadas de un PDF/OCR en párrafos para que el EPUB y el .docx fluyan."""
    paragraphs, current = [], []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if current:
                paragraphs.append(current)
                current = []
            continue
        if drop_page_numbers and re.fullmatch(r"[-–—\s]*\d{1,4}[-–—\s]*", line):
            continue  # número de página suelto
        current.append(line)
    if current:
        paragraphs.append(current)
    out = []
    for lines in paragraphs:
        joined = lines[0]
        for nxt in lines[1:]:
            if re.search(r"\w-$", joined) and nxt[:1].islower():
                joined = joined[:-1] + nxt  # palabra partida con guion
            else:
                joined += " " + nxt
        out.append(joined)
    return out


def _chapters(pages, toc):
    """Agrupa las páginas en capítulos: marcadores del PDF si existen, si no bloques de 10."""
    total = len(pages)
    starts = sorted({(page, title) for lvl, title, page in toc if lvl == 1 and 1 <= page <= total})
    chapters = []
    if starts:
        if starts[0][0] > 1:
            starts.insert(0, (1, "Inicio"))
        for n, (page, title) in enumerate(starts):
            end = starts[n + 1][0] - 1 if n + 1 < len(starts) else total
            if end >= page:
                chapters.append((title, page, end))
    else:
        step = 1 if total <= 1 else 10
        for start in range(1, total + 1, step):
            end = min(start + step - 1, total)
            title = "Texto" if total == 1 else (f"Página {start}" if start == end
                                                 else f"Páginas {start}–{end}")
            chapters.append((title, start, end))
    return chapters


def write_epub(dest, title, pages, toc):
    """EPUB 3 mínimo (con toc.ncx para lectores antiguos), solo con la biblioteca estándar."""
    book_id = f"urn:uuid:{uuid.uuid4()}"
    chapters = _chapters(pages, toc)
    esc = xml_text
    modified = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    css = ("body{font-family:serif;line-height:1.5;margin:0 5%;}"
           "h1{font-size:1.3em;margin:1.5em 0 1em;}p{margin:0 0 .8em;text-indent:0;}"
           "hr.page{border:0;margin:1.2em 0;}")

    with zipfile.ZipFile(dest, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", zipfile.ZIP_STORED)
        def w(name, data):
            z.writestr(name, data, zipfile.ZIP_DEFLATED)
        w("META-INF/container.xml",
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
          '<rootfiles><rootfile full-path="OEBPS/content.opf" '
          'media-type="application/oebps-package+xml"/></rootfiles></container>')
        w("OEBPS/style.css", css)

        manifest, spine, nav_items, ncx_points = [], [], [], []
        for n, (ch_title, start, end) in enumerate(chapters, 1):
            body = [f"<h1>{esc(ch_title)}</h1>"]
            for p in range(start, end + 1):
                paras = reflow(pages[p - 1])
                body += [f"<p>{esc(t)}</p>" for t in paras]
                if p < end:
                    body.append('<hr class="page"/>')
            name = f"cap{n:04d}.xhtml"
            w(f"OEBPS/{name}",
              '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n'
              '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="es" lang="es"><head>'
              f'<meta charset="UTF-8"/><title>{esc(ch_title)}</title>'
              '<link rel="stylesheet" href="style.css" type="text/css"/></head><body>'
              + "\n".join(body) + "</body></html>")
            manifest.append(f'<item id="c{n}" href="{name}" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="c{n}"/>')
            nav_items.append(f'<li><a href="{name}">{esc(ch_title)}</a></li>')
            ncx_points.append(f'<navPoint id="n{n}" playOrder="{n}"><navLabel><text>{esc(ch_title)}'
                              f'</text></navLabel><content src="{name}"/></navPoint>')

        w("OEBPS/nav.xhtml",
          '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n'
          '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
          'xml:lang="es" lang="es"><head><meta charset="UTF-8"/><title>Índice</title></head><body>'
          '<nav epub:type="toc" id="toc"><h1>Índice</h1><ol>' + "".join(nav_items) +
          "</ol></nav></body></html>")
        w("OEBPS/toc.ncx",
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head>'
          f'<meta name="dtb:uid" content="{book_id}"/></head><docTitle><text>{esc(title)}</text>'
          '</docTitle><navMap>' + "".join(ncx_points) + "</navMap></ncx>")
        w("OEBPS/content.opf",
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid">'
          '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
          f'<dc:identifier id="bookid">{book_id}</dc:identifier><dc:title>{esc(title)}</dc:title>'
          f'<dc:language>es</dc:language><meta property="dcterms:modified">{modified}</meta>'
          '</metadata><manifest>'
          '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
          '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>'
          '<item id="css" href="style.css" media-type="text/css"/>' + "".join(manifest) +
          '</manifest><spine toc="ncx">' + "".join(spine) + "</spine></package>")


# Word: Office Open XML «de transición» (ECMA-376 / ISO/IEC 29500), el que guarda Word desde 2007, en modo de
# compatibilidad 15 (Word 2013 a Microsoft 365). Lo abren igual Word, LibreOffice, Google Docs, Pages y WPS.
_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG_R = "http://schemas.openxmlformats.org/package/2006/relationships"
_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
DOCX_FONT = "Calibri"  # la letra de Word 2007 a 2021; LibreOffice la sustituye por Carlito, de las mismas medidas


def _docx_paragraph(text, style=None, italic=False):
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    rpr = "<w:rPr><w:i/></w:rPr>" if italic else ""
    # Los tabuladores del original se conservan como tabuladores de Word
    runs = "<w:tab/>".join(f'<w:t xml:space="preserve">{xml_text(part)}</w:t>' if part else ""
                           for part in text.split("\t"))
    return f"<w:p>{ppr}<w:r>{rpr}{runs}</w:r></w:p>"


def write_docx(dest, title, pages, toc):
    """Documento de Word (.docx) editable, solo con la biblioteca estándar.

    Las líneas se unen en párrafos, como en el EPUB, pero sin quitar nada: también se quedan los números de
    página sueltos. Con varias páginas, cada una empieza con un título «Página N» (como en el .md), que sale
    en el panel de navegación de Word; los marcadores de primer nivel del PDF van como títulos de capítulo.
    """
    total = len(pages)
    chapters = {}
    for lvl, ch_title, page in toc:
        if lvl == 1 and 1 <= page <= total:
            chapters.setdefault(page, []).append(ch_title)
    page_style = "Heading2" if chapters else "Heading1"

    body = []
    for n, text in enumerate(pages, 1):
        body += [_docx_paragraph(t, "Heading1") for t in chapters.get(n, [])]
        if total > 1:
            body.append(_docx_paragraph(f"Página {n}", page_style))
        paras = reflow(text, drop_page_numbers=False)
        if paras:
            body += [_docx_paragraph(t) for t in paras]
        elif total > 1:
            body.append(_docx_paragraph("(página sin texto)", italic=True))
    if not body:
        body.append("<w:p/>")
    # A4 con los márgenes de Word en español: 2,5 cm arriba y abajo, 3 cm a los lados
    section = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:right="1701" '
               'w:bottom="1417" w:left="1701" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>')
    document = (_XML + f'<w:document xmlns:w="{_W}" xmlns:r="{_R}"><w:body>' + "".join(body) + section
                + "</w:body></w:document>")

    def heading(style_id, name, size, outline):
        return (f'<w:style w:type="paragraph" w:styleId="{style_id}"><w:name w:val="{name}"/>'
                '<w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="9"/><w:qFormat/>'
                '<w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="360" w:after="120"/>'
                f'<w:outlineLvl w:val="{outline}"/></w:pPr>'
                f'<w:rPr><w:b/><w:bCs/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr></w:style>')
    styles = (_XML + f'<w:styles xmlns:w="{_W}"><w:docDefaults><w:rPrDefault><w:rPr>'
              f'<w:rFonts w:ascii="{DOCX_FONT}" w:hAnsi="{DOCX_FONT}" w:eastAsia="{DOCX_FONT}" w:cs="{DOCX_FONT}"/>'
              '<w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="es-ES" w:eastAsia="en-US" w:bidi="ar-SA"/>'
              '</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="160" w:line="276" '
              'w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/>'
              '</w:style>'
              + heading("Heading1", "heading 1", 32, 0) + heading("Heading2", "heading 2", 28, 1) +
              "</w:styles>")
    settings = (_XML + f'<w:settings xmlns:w="{_W}"><w:defaultTabStop w:val="708"/>'
                '<w:characterSpacingControl w:val="doNotCompress"/><w:compat>'
                '<w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" '
                'w:val="15"/></w:compat></w:settings>')
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Sin autor: el documento no lleva el nombre de nadie
    core = (_XML + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/'
            'core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f'<dc:title>{xml_text(title)}</dc:title><dc:language>es-ES</dc:language>'
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>'
            f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified></cp:coreProperties>')
    app = (_XML + '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
           "<Application>Zarzaparrilla OCR</Application></Properties>")
    ct = "application/vnd.openxmlformats-"
    content_types = (_XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     f'<Default Extension="rels" ContentType="{ct}package.relationships+xml"/>'
                     '<Default Extension="xml" ContentType="application/xml"/>'
                     f'<Override PartName="/word/document.xml" ContentType="{ct}officedocument.'
                     'wordprocessingml.document.main+xml"/>'
                     f'<Override PartName="/word/styles.xml" ContentType="{ct}officedocument.'
                     'wordprocessingml.styles+xml"/>'
                     f'<Override PartName="/word/settings.xml" ContentType="{ct}officedocument.'
                     'wordprocessingml.settings+xml"/>'
                     f'<Override PartName="/docProps/core.xml" ContentType="{ct}package.core-properties+xml"/>'
                     f'<Override PartName="/docProps/app.xml" ContentType="{ct}officedocument.'
                     'extended-properties+xml"/></Types>')
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    package_rels = (_XML + f'<Relationships xmlns="{_PKG_R}">'
                    f'<Relationship Id="rId1" Type="{rel}officeDocument" Target="word/document.xml"/>'
                    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/'
                    'metadata/core-properties" Target="docProps/core.xml"/>'
                    f'<Relationship Id="rId3" Type="{rel}extended-properties" Target="docProps/app.xml"/>'
                    "</Relationships>")
    document_rels = (_XML + f'<Relationships xmlns="{_PKG_R}">'
                     f'<Relationship Id="rId1" Type="{rel}styles" Target="styles.xml"/>'
                     f'<Relationship Id="rId2" Type="{rel}settings" Target="settings.xml"/></Relationships>')

    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in (("[Content_Types].xml", content_types), ("_rels/.rels", package_rels),
                           ("docProps/core.xml", core), ("docProps/app.xml", app),
                           ("word/document.xml", document), ("word/styles.xml", styles),
                           ("word/settings.xml", settings), ("word/_rels/document.xml.rels", document_rels)):
            z.writestr(name, data)


# ---------- CLI ----------

def expand(paths, recursive=True):
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files = p.rglob("*") if recursive else p.glob("*")
            for f in sorted(files):
                if (f.is_file() and f.suffix.lower() in SUPPORTED_EXTS
                        and OUT_DIRNAME not in f.parts):
                    yield f
        else:
            yield p


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--check", action="store_true", help="Solo muestra qué herramientas hay")
    ap.add_argument("--out-dir")
    ap.add_argument("--format", choices=[*FORMATS, "all"], default="md")
    ap.add_argument("--lang", default="spa+eng", help="Idiomas de Tesseract, p. ej. spa+eng")
    ap.add_argument("--min-conf", type=float, default=60.0)
    ap.add_argument("--searchable-pdf", action="store_true",
                    help="Con OCRmyPDF (sin PyMuPDF), guarda además un PDF con texto seleccionable")
    args = ap.parse_args()

    tools, langs = detect_tools()
    report = {"tools": tools, "tesseract_langs": langs}
    if tools["tesseract"]:
        report["lang_used"], report["langs_missing"] = pick_langs(args.lang, langs)

    if args.check or not args.paths:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return

    formats = FORMATS if args.format == "all" else (args.format,)
    results = []
    for src in expand(args.paths):
        entry = {"file": str(src)}
        if not src.exists():
            results.append({**entry, "status": "error", "note": "No existe"})
            continue
        try:
            searchable = None
            if args.searchable_pdf:
                searchable = Path(args.out_dir or src.parent / OUT_DIRNAME) / f"{src.stem}.pdf"
            res = extract(src, tools, langs, args.lang, min_conf=args.min_conf,
                          searchable_pdf=searchable)
            entry.update({k: v for k, v in res.items() if k not in ("pages", "toc")})
            entry["pages"] = len(res["pages"])
            if res["pages"]:
                entry["outputs"] = write_outputs(src, res, formats, args.out_dir)
            else:
                entry["outputs_suggested"] = {k: str(v) for k, v in
                                              output_paths(src, args.out_dir, formats).items()}
        except Exception as e:  # un archivo roto no debe detener el lote
            entry.update(status="error", note=str(e))
        results.append(entry)
    report["results"] = results
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
