"""Autoprueba: comprueba que la app tiene todo lo que necesita y que saca el texto (--autoprueba [INFORME]).

La usan la compilación y GitHub Actions con la app empaquetada, sin abrir el navegador, en un Windows o un
Linux recién instalados. Comprueba que:
- la interfaz va dentro y la página responde;
- encuentra Tesseract y los idiomas, y que son los suyos, no los del sistema;
- lee una imagen y un PDF escaneado de muestra, y guarda el .md, el .txt, el .epub y el .docx.

Escribe un informe (en INFORME, si se indica) y termina con el código 0 si todo va bien y 1 si algo falla.
Desde el código también funciona, con el Tesseract del sistema: python app.py --autoprueba
"""
import platform as py_platform
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import pymupdf

import ocr
import plataforma

TEXTO = "En un lugar de la Mancha, de cuyo nombre no quiero acordarme, vivía un hidalgo."
PALABRAS = ("lugar", "Mancha", "acordarme", "hidalgo")
INTERFAZ = ("static/index.html", "static/vendor/alpine.min.js", "static/vendor/tailwindcss-browser.js",
            "static/vendor/fonts/fonts.css", "static/vendor/fonts/atkinson-hyperlegible-next-latin.woff2")


def pagina(doc, titulo):
    page = doc.new_page(width=595, height=320)
    page.insert_text((50, 70), titulo, fontsize=24, fontname="hebo")
    page.insert_textbox(pymupdf.Rect(50, 100, 545, 300), TEXTO, fontsize=18, fontname="helv")
    return page


def imagen(dest):
    with pymupdf.open() as doc:
        pagina(doc, "Receta de la abuela").get_pixmap(dpi=200).save(str(dest))
    return dest


def pdf_escaneado(dest, paginas=2):
    """PDF sin texto: cada página es solo una foto, como al escanear."""
    with pymupdf.open() as src, pymupdf.open() as out:
        for i in range(1, paginas + 1):
            pix = pagina(src, f"Capítulo {i}").get_pixmap(dpi=200, colorspace=pymupdf.csGRAY)
            out.new_page(width=595, height=320).insert_image(pymupdf.Rect(0, 0, 595, 320), pixmap=pix)
        out.save(str(dest))
    return dest


def dentro(ruta, carpeta):
    try:
        return Path(ruta).resolve().is_relative_to(Path(carpeta).resolve())
    except (OSError, TypeError):
        return False


def run(app, informe=None):
    inicio = time.monotonic()
    lineas, fallos = [], []

    def comprobar(correcto, texto):
        lineas.append(("OK     " if correcto else "FALLO  ") + texto)
        if not correcto:
            fallos.append(texto)
        return correcto

    modo = "empaquetada" if plataforma.FROZEN else "desde el código"
    lineas.append(f"{plataforma.APP_NAME} {plataforma.VERSION}, autoprueba ({modo})")
    lineas.append(f"Sistema: {py_platform.platform()} · Python {py_platform.python_version()}")
    try:
        # 1. La interfaz va dentro y la página responde
        raiz = plataforma.resource_root()
        for rel in INTERFAZ:
            comprobar((raiz / rel).is_file(), f"Interfaz: {rel}")
        cliente = app.test_client()
        r = cliente.get("/")
        comprobar(r.status_code == 200 and b"Zarzaparrilla" in r.data, "La página responde")
        r = cliente.get("/static/vendor/alpine.min.js")
        comprobar(r.status_code == 200 and len(r.data) > 10_000, "La página carga Alpine.js")
        estado = cliente.get("/api/status").get_json() or {}
        comprobar(estado.get("version") == plataforma.VERSION, f"Versión: {estado.get('version')}")

        # 2. Tesseract y los idiomas, los de la app
        tools, langs = ocr.detect_tools()
        tess = tools["tesseract"]
        if comprobar(bool(tess), f"Tesseract: {tess}"):
            version = ocr.run([tess, "--version"]).stdout.splitlines()
            lineas.append(f"       {version[0] if version else '(sin versión)'}")
        comprobar(bool(tools["tessdata"]), f"Idiomas en: {tools['tessdata']}")
        bundle = ocr.bundle_dir()
        if bundle:
            comprobar(dentro(tess, bundle), "Usa el Tesseract que va dentro de la app")
            comprobar(dentro(tools["tessdata"], bundle), "Usa los idiomas que van dentro de la app")
        for lang in ("spa", "eng", "osd"):
            comprobar(lang in langs, f"Idioma: {lang}")

        # 3. Saca el texto de una imagen y de un PDF escaneado, y guarda los cuatro formatos
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            t = time.monotonic()
            res = ocr.extract(imagen(tmp / "receta.png"), tools, langs)
            texto = "\n".join(res.get("pages", []))
            faltan = [p for p in PALABRAS if p not in texto]
            comprobar(res.get("status") == "ok" and not faltan,
                      f"Imagen: {res.get('status')}, confianza {res.get('confidence')}, "
                      f"{time.monotonic() - t:.1f} s" + (f" (no encuentra: {', '.join(faltan)})" if faltan else ""))

            t = time.monotonic()
            pdf = pdf_escaneado(tmp / "libro escaneado.pdf")
            res = ocr.extract(pdf, tools, langs)
            paginas = res.get("pages", [])
            correctas = sum(all(p in pag for p in PALABRAS) for pag in paginas)
            comprobar(res.get("status") == "ok" and len(paginas) == 2 and correctas == 2,
                      f"PDF escaneado: {res.get('status')}, {correctas} de 2 páginas leídas, "
                      f"{time.monotonic() - t:.1f} s")

            salidas = ocr.write_outputs(pdf, res, ocr.FORMATS, tmp / "texto-extraido")
            for fmt in ocr.FORMATS:
                ruta = Path(salidas.get(fmt, ""))
                if fmt == "epub":
                    try:
                        with zipfile.ZipFile(ruta) as z:
                            valido = z.testzip() is None and z.read("mimetype") == b"application/epub+zip"
                    except (OSError, KeyError, zipfile.BadZipFile):
                        valido = False
                elif fmt == "docx":
                    try:
                        with zipfile.ZipFile(ruta) as z:
                            valido = (z.testzip() is None and "[Content_Types].xml" in z.namelist()
                                      and "Mancha" in z.read("word/document.xml").decode("utf-8"))
                    except (OSError, KeyError, zipfile.BadZipFile):
                        valido = False
                else:
                    valido = ruta.is_file() and "Mancha" in ruta.read_text(encoding="utf-8")
                comprobar(valido, f"Guarda el .{fmt}: {ruta.name}")
    except Exception as e:  # la autoprueba siempre termina con su informe
        comprobar(False, f"Error inesperado: {e!r}")

    lineas.append(f"{'Todo correcto' if not fallos else f'{len(fallos)} fallos'} en "
                  f"{time.monotonic() - inicio:.1f} s")
    texto = "\n".join(lineas) + "\n"
    if informe:
        Path(informe).write_text(texto, encoding="utf-8")
    if sys.stdout:
        print(texto, end="")
    return 1 if fallos else 0
