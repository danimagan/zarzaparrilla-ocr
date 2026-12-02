"""Utilidades comunes de los tests: archivos de ejemplo y servidores de la app en carpetas temporales.

Los tests nunca tocan la carpeta texto-extraido del proyecto: cada servidor usa ZZ_DATA_DIR.
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import pymupdf
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".claude" / "skills" / "ocr" / "scripts"))
import ocr  # noqa: E402

TOOLS, LANGS = ocr.detect_tools()
HAS_TESSERACT = bool(TOOLS["tesseract"])
needs_tesseract = pytest.mark.skipif(not HAS_TESSERACT, reason="Tesseract no está instalado")


def pytest_sessionstart(session):
    # En GitHub Actions no se salta nada: si falta Tesseract, es un error del flujo de tests
    if os.environ.get("CI") and not HAS_TESSERACT:
        raise pytest.UsageError("Tesseract no está instalado en el entorno de CI")

TEXTO_PDF = ("En un lugar de la Mancha, de cuyo nombre no quiero acordarme, no ha mucho tiempo "
             "que vivía un hidalgo de los de lanza en astillero, adarga antigua, rocín flaco y galgo corredor.")


# ---------- Archivos de ejemplo ----------

def _pagina(doc, titulo, cuerpo, w=595, h=842):
    page = doc.new_page(width=w, height=h)
    page.insert_text((60, 90), titulo, fontsize=22, fontname="tibo")
    page.insert_textbox(pymupdf.Rect(60, 120, w - 60, h - 60), cuerpo, fontsize=14, fontname="tiro")
    return page


def pdf_con_texto(dest, paginas=2):
    doc = pymupdf.open()
    for i in range(1, paginas + 1):
        _pagina(doc, f"Capitulo {i}", TEXTO_PDF)
    doc.set_toc([[1, f"Capitulo {i}", i] for i in range(1, paginas + 1)])
    doc.save(dest)
    return Path(dest)


def imagen_con_texto(dest, texto="Lentejas de la abuela"):
    doc = pymupdf.open()
    _pagina(doc, texto, "Ingredientes: lentejas, cebolla, zanahoria y laurel.", h=300)
    doc[0].get_pixmap(dpi=150).save(dest)
    return Path(dest)


def pdf_escaneado(dest, paginas=2):
    src = pymupdf.open(pdf_con_texto(Path(dest).with_suffix(".tmp.pdf"), paginas))
    out = pymupdf.open()
    for page in src:
        pix = page.get_pixmap(dpi=150, colorspace=pymupdf.csGRAY)
        new = out.new_page(width=page.rect.width, height=page.rect.height)
        new.insert_image(new.rect, pixmap=pix)
    out.save(dest)
    src.close()
    Path(dest).with_suffix(".tmp.pdf").unlink()
    return Path(dest)


@pytest.fixture(scope="session")
def muestras(tmp_path_factory):
    d = tmp_path_factory.mktemp("muestras")
    return {
        "texto": pdf_con_texto(d / "aviso.pdf"),
        "imagen": imagen_con_texto(d / "receta.png"),
        "escaneado": pdf_escaneado(d / "libro.pdf"),
        "no_compatible": _escribir(d / "notas.docx", b"no es un documento compatible"),
    }


def _escribir(path, data):
    path.write_bytes(data)
    return path


# ---------- Servidor de la app ----------

CLAVE = "clave-de-prueba-bastante-larga"

def _puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class _SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_sin_redirecciones = urllib.request.build_opener(_SinRedirecciones)


def entorno(port, datos, share="", extra=None, quitar=()):
    env = {**os.environ, "PORT": str(port), "ZZ_DATA_DIR": str(datos), "PYTHONIOENCODING": "utf-8",
           "PYTHONUNBUFFERED": "1"}
    for var in ("SHARE", "ZZ_APP_MODE", "ZZ_AUTO_EXIT_S", "ZZ_DOCUMENTS_DIR", *quitar):
        env.pop(var, None)
    if share:
        env["SHARE"] = share
    env.update(extra or {})
    return env


class Servidor:
    def __init__(self, datos, share="", extra_env=None, quitar_env=()):
        self.datos = Path(datos)
        self.share = share
        self.port = _puerto_libre()
        self.base = f"http://127.0.0.1:{self.port}"
        env = entorno(self.port, self.datos, share, extra_env, quitar_env)
        self.log = open(self.datos / "servidor.log", "w", encoding="utf-8")
        self.proc = subprocess.Popen([sys.executable, "app.py", "--no-browser"], cwd=ROOT, env=env,
                                     stdout=self.log, stderr=subprocess.STDOUT)
        self._esperar()

    def _esperar(self):
        for _ in range(100):
            if self.proc.poll() is not None:
                raise RuntimeError("La app no arrancó: " + (self.datos / "servidor.log").read_text())
            try:
                self.get("/api/status")
                return
            except (urllib.error.URLError, ConnectionError):
                time.sleep(0.1)
        raise RuntimeError("La app no responde")

    def url(self, path):
        sep = "&" if "?" in path else "?"
        return self.base + path + (f"{sep}key={self.share}" if self.share else "")

    def pedir(self, method, path, data=None, headers=None, con_clave=True, redirigir=True):
        url = self.url(path) if con_clave else self.base + path
        req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
        abrir = urllib.request.urlopen if redirigir else _sin_redirecciones.open
        try:
            with abrir(req, timeout=30) as r:
                return r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read(), dict(e.headers)

    def get(self, path, **kw):
        return self.pedir("GET", path, **kw)

    def json(self, method, path, body=None, **kw):
        data = json.dumps(body).encode() if body is not None else None
        status, raw, _ = self.pedir(method, path, data, {"Content-Type": "application/json"}, **kw)
        return status, json.loads(raw) if raw.strip().startswith((b"{", b"[")) else raw

    def subir(self, *paths, headers=None):
        boundary = uuid.uuid4().hex
        body = b""
        for p in paths:
            p = Path(p)
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"files\"; "
                     f"filename=\"{p.name}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
            body += p.read_bytes() + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        status, raw, _ = self.pedir("POST", "/api/upload", body,
                                    {"Content-Type": f"multipart/form-data; boundary={boundary}",
                                     **(headers or {})})
        return status, json.loads(raw) if raw.strip().startswith(b"{") else raw

    def esperar_trabajos(self, timeout=120):
        fin = time.time() + timeout
        while time.time() < fin:
            _, data = self.json("GET", "/api/jobs")
            if not any(j["state"] in ("queued", "working") for j in data["jobs"]):
                return data["jobs"]
            time.sleep(0.3)
        raise TimeoutError("Los trabajos no terminaron a tiempo")

    def limpiar(self):
        self.esperar_trabajos()
        self.json("POST", "/api/jobs/clear")

    def parar(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.log.close()


@pytest.fixture(scope="session")
def servidor(tmp_path_factory):
    s = Servidor(tmp_path_factory.mktemp("datos"))
    yield s
    s.parar()


@pytest.fixture(scope="session")
def servidor_compartido(tmp_path_factory):
    s = Servidor(tmp_path_factory.mktemp("datos-compartido"), share=CLAVE)
    yield s
    s.parar()


# ---------- Navegador (Playwright) ----------

@pytest.fixture(scope="session")
def navegador():
    """Un solo navegador para toda la sesión: Chrome, Edge o el Chromium de Playwright."""
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        for opciones in ({"channel": "chrome"}, {"channel": "msedge"}, {}):
            try:
                browser = p.chromium.launch(**opciones)
                break
            except Exception:
                continue
        else:
            if os.environ.get("CI"):  # en GitHub Actions estos tests tienen que ejecutarse
                pytest.fail("No hay ningún navegador para Playwright")
            pytest.skip("No hay ningún navegador para Playwright")
        yield browser
        browser.close()
