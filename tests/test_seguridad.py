"""Protecciones de seguridad (ver SECURITY.md): CSRF, clave del modo compartir, límites y cabeceras."""
import subprocess
import sys
import urllib.parse

import pytest

from conftest import CLAVE, ROOT, Servidor, _puerto_libre, entorno, pdf_con_texto

DESDE_OTRA_WEB = [
    {"Sec-Fetch-Site": "cross-site"},
    {"Sec-Fetch-Site": "same-site"},
    {"Origin": "https://web-maliciosa.example"},
]


# ---------- Peticiones enviadas desde otras webs (CSRF) ----------

@pytest.mark.parametrize("cabeceras", DESDE_OTRA_WEB)
def test_otra_web_no_puede_subir_archivos(servidor, muestras, cabeceras):
    servidor.limpiar()
    status, _ = servidor.subir(muestras["texto"], headers=cabeceras)
    assert status == 403
    assert servidor.esperar_trabajos() == []


@pytest.mark.parametrize("ruta", ["/api/jobs/clear", "/api/pick-folder", "/api/open-folder", "/api/folder",
                                  "/api/open-files", "/api/quit"])
def test_otra_web_no_puede_dar_ordenes(servidor, ruta):
    status, _, _ = servidor.pedir("POST", ruta, b"{}", {"Content-Type": "application/json",
                                                       "Sec-Fetch-Site": "cross-site"})
    assert status == 403


def test_la_propia_pagina_si_puede(servidor, muestras):
    servidor.limpiar()
    status, _ = servidor.subir(muestras["texto"], headers={"Sec-Fetch-Site": "same-origin",
                                                          "Origin": servidor.base})
    assert status == 200


def test_cabeceras_de_proteccion(servidor):
    _, _, headers = servidor.get("/")
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Referrer-Policy"] == "no-referrer"


# ---------- Límites de subida ----------

def test_limite_de_tamano(tmp_path, muestras):
    s = Servidor(tmp_path, extra_env={"ZZ_MAX_UPLOAD_MB": "1"})
    try:
        grande = tmp_path / "grande.pdf"
        grande.write_bytes(b"%PDF-1.4\n" + b"0" * (2 * 1024 * 1024))
        status, data = s.subir(grande)
        assert status == 413 and "demasiado grande" in data["error"]
    finally:
        s.parar()


def test_limite_de_cola_al_compartir(servidor_compartido, muestras):
    servidor_compartido.limpiar()
    status, data = servidor_compartido.subir(*[muestras["texto"]] * 31)
    assert status == 429 and "demasiados archivos" in data["error"]
    assert servidor_compartido.esperar_trabajos() == []


# ---------- Clave del modo compartir ----------

def _arrancar(tmp_path, share, *args):
    env = entorno(_puerto_libre(), tmp_path, share)
    return subprocess.run([sys.executable, "app.py", "--no-browser", *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=30)


def test_no_arranca_con_una_clave_corta(tmp_path):
    res = _arrancar(tmp_path, "1234")
    assert res.returncode != 0 and "demasiado corta" in res.stderr


def test_no_arranca_compartiendo_en_modo_desarrollo(tmp_path):
    res = _arrancar(tmp_path, CLAVE, "--dev")
    assert res.returncode != 0 and "--dev" in res.stderr


def test_share_auto_genera_una_clave(tmp_path):
    s = Servidor(tmp_path, share="auto")
    try:
        s.parar()
        salida = (tmp_path / "servidor.log").read_text(encoding="utf-8")
        assert "Clave de acceso generada:" in salida
        clave = salida.split("Clave de acceso generada:")[1].split()[0]
        assert len(clave) >= 16
    finally:
        s.parar()


def _formulario(servidor, clave):
    return servidor.pedir("POST", "/", urllib.parse.urlencode({"key": clave}).encode(),
                          {"Content-Type": "application/x-www-form-urlencoded"},
                          con_clave=False, redirigir=False)


def test_entrar_con_el_formulario(servidor_compartido):
    status, _, headers = _formulario(servidor_compartido, CLAVE)
    assert status == 303 and headers["Location"] == "/"
    assert "share_key=" in headers["Set-Cookie"] and "HttpOnly" in headers["Set-Cookie"]


def test_la_clave_no_se_queda_en_la_direccion(servidor_compartido):
    status, _, headers = servidor_compartido.get("/", redirigir=False)  # /?key=...
    assert status == 303 and headers["Location"] == "/"


def test_limite_de_intentos_fallidos(tmp_path):
    s = Servidor(tmp_path, share=CLAVE)
    try:
        for _ in range(10):
            status, html, _ = _formulario(s, "clave-equivocada-0000")
            assert status == 401 and "no es correcta" in html.decode("utf-8")
        # A partir de aquí se bloquea un rato, incluso con la clave buena
        status, html, _ = _formulario(s, CLAVE)
        assert status == 429 and "Demasiados intentos" in html.decode("utf-8")
        assert s.get("/api/jobs")[0] == 429
    finally:
        s.parar()
