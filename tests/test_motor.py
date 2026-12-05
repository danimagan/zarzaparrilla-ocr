"""Motor de OCR (.claude/skills/ocr/scripts/ocr.py): nombres de salida, formatos y lectura."""
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zipfile

import pytest

from conftest import (LANGS, ROOT, TOOLS, TEXTO_PDF, imagen_con_texto, needs_tesseract, ocr, pdf_con_texto,
                      pdf_escaneado)

RESULTADO = {"status": "ok", "method": "pdf-text", "pages": ["Hola, mundo."]}


def test_mismo_nombre_que_el_original(tmp_path):
    rutas = ocr.output_paths(tmp_path / "Factura Nº 12.pdf", tmp_path / "salida", ocr.FORMATS)
    assert {f: p.name for f, p in rutas.items()} == {
        "md": "Factura Nº 12.md", "txt": "Factura Nº 12.txt", "epub": "Factura Nº 12.epub",
        "docx": "Factura Nº 12.docx"}


def test_por_defecto_en_subcarpeta_texto_extraido(tmp_path):
    rutas = ocr.output_paths(tmp_path / "carta.pdf", None, ["md"])
    assert rutas["md"] == tmp_path / "texto-extraido" / "carta.md"


def test_numera_solo_si_otro_original_comparte_nombre(tmp_path):
    salida = tmp_path / "salida"
    primero = ocr.write_outputs(tmp_path / "factura.pdf", RESULTADO, ["md"], salida)
    segundo = ocr.write_outputs(tmp_path / "factura.jpg", RESULTADO, ["md"], salida)
    assert primero["md"].endswith("factura.md")
    assert segundo["md"].endswith("factura (2).md")


def test_volver_a_convertir_reemplaza_el_resultado(tmp_path):
    salida = tmp_path / "salida"
    ocr.write_outputs(tmp_path / "factura.pdf", RESULTADO, ["md"], salida)
    otra_vez = ocr.write_outputs(tmp_path / "factura.pdf", RESULTADO, ["md"], salida)
    assert otra_vez["md"].endswith("factura.md")
    assert sorted(p.name for p in salida.iterdir()) == ["factura.md"]


def test_cabecera_del_md_sin_rutas(tmp_path):
    carpeta = tmp_path / "carpeta privada"
    rutas = ocr.write_outputs(carpeta / "carta.pdf", RESULTADO, ["md"], tmp_path / "salida")
    md = open(rutas["md"], encoding="utf-8").read()
    assert "<!-- origen: carta.pdf |" in md
    assert "carpeta privada" not in md


def test_cuatro_formatos_y_epub_valido(tmp_path):
    rutas = ocr.write_outputs(tmp_path / "libro.pdf", {**RESULTADO, "pages": ["Uno", "Dos"]},
                              ocr.FORMATS, tmp_path / "salida")
    assert set(rutas) == {"md", "txt", "epub", "docx"}
    assert open(rutas["txt"], encoding="utf-8").read().count("Uno") == 1
    with zipfile.ZipFile(rutas["epub"]) as z:
        assert z.namelist()[0] == "mimetype"
        assert z.read("mimetype") == b"application/epub+zip"
        for nombre in z.namelist():
            if nombre.endswith((".xml", ".xhtml", ".opf", ".ncx")):
                ET.fromstring(z.read(nombre))  # XML bien formado


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def leer_docx(ruta):
    """Párrafos del .docx como (estilo, texto), tras comprobar que el paquete es el que espera Word."""
    with zipfile.ZipFile(ruta) as z:
        assert z.testzip() is None
        partes = {n: ET.fromstring(z.read(n)) for n in z.namelist()}  # todo es XML bien formado
    tipos = {e.get("PartName"): e.get("ContentType") for e in partes["[Content_Types].xml"]}
    assert tipos["/word/document.xml"] == ("application/vnd.openxmlformats-officedocument."
                                           "wordprocessingml.document.main+xml")
    destinos = [e.get("Target") for e in partes["_rels/.rels"]]
    assert "word/document.xml" in destinos
    assert {e.get("Target") for e in partes["word/_rels/document.xml.rels"]} == {"styles.xml", "settings.xml"}
    estilos = {e.get(W + "styleId") for e in partes["word/styles.xml"].iter(W + "style")}
    parrafos = []
    for p in partes["word/document.xml"].iter(W + "p"):
        estilo = p.find(f"{W}pPr/{W}pStyle")
        estilo = estilo.get(W + "val") if estilo is not None else None
        assert estilo is None or estilo in estilos  # solo estilos que existen
        texto = "".join(t.text or "" if t.tag == W + "t" else "\t" for t in p.iter() if t.tag in (W + "t", W + "tab"))
        parrafos.append((estilo, texto))
    return parrafos, partes


def test_docx_valido_con_una_pagina_por_titulo(tmp_path):
    rutas = ocr.write_outputs(tmp_path / "libro.pdf", {**RESULTADO, "pages": ["Uno", "", "Tres"]},
                              ["docx"], tmp_path / "salida")
    parrafos, partes = leer_docx(rutas["docx"])
    assert parrafos == [("Heading1", "Página 1"), (None, "Uno"), ("Heading1", "Página 2"),
                        (None, "(página sin texto)"), ("Heading1", "Página 3"), (None, "Tres")]
    core = partes["docProps/core.xml"]
    assert core.find("{http://purl.org/dc/elements/1.1/}title").text == "libro"
    assert core.find("{http://purl.org/dc/elements/1.1/}creator") is None  # sin el nombre de nadie
    compat = partes["word/settings.xml"].find(f"{W}compat/{W}compatSetting")
    assert compat.get(W + "name") == "compatibilityMode" and compat.get(W + "val") == "15"


def test_docx_marcadores_del_pdf_como_capitulos(tmp_path):
    res = {**RESULTADO, "pages": ["Uno", "Dos", "Tres"], "toc": [(1, "Primera parte", 1), (2, "Sub", 2),
                                                               (1, "Segunda parte", 3)]}
    parrafos, _ = leer_docx(ocr.write_outputs(tmp_path / "libro.pdf", res, ["docx"], tmp_path / "s")["docx"])
    assert [p for p in parrafos if p[0]] == [
        ("Heading1", "Primera parte"), ("Heading2", "Página 1"), ("Heading2", "Página 2"),
        ("Heading1", "Segunda parte"), ("Heading2", "Página 3")]


def test_docx_fiel_al_texto(tmp_path):
    """Una página: sin títulos añadidos. Se unen las líneas en párrafos, pero no se quita ni se cambia nada."""
    texto = ("Cuenta: 5 < 7 & \"ok\" 'sí'\nsegunda línea, con pala-\nbra partida\n\n12\n\n"
             "Total:\t30 €\x0c y un control\x01 suelto")
    parrafos, _ = leer_docx(ocr.write_outputs(tmp_path / "nota.png", {**RESULTADO, "pages": [texto]},
                                              ["docx"], tmp_path / "salida")["docx"])
    assert parrafos == [(None, "Cuenta: 5 < 7 & \"ok\" 'sí' segunda línea, con palabra partida"),
                        (None, "12"),  # un número suelto se queda: puede ser parte del texto
                        (None, "Total:\t30 € y un control suelto")]


def test_epub_sin_caracteres_de_control(tmp_path):
    rutas = ocr.write_outputs(tmp_path / "nota.png", {**RESULTADO, "pages": ["Hola\x0c y\x01 adiós"]},
                              ["epub"], tmp_path / "salida")
    with zipfile.ZipFile(rutas["epub"]) as z:
        cap = ET.fromstring(z.read("OEBPS/cap0001.xhtml"))
    assert "Hola y adiós" in "".join(cap.itertext())


def test_pdf_con_texto_se_lee_sin_ocr(tmp_path):
    pdf = pdf_con_texto(tmp_path / "aviso.pdf")
    res = ocr.extract(pdf, TOOLS, LANGS)
    assert res["status"] == "ok"
    assert "lugar de la Mancha" in " ".join(res["pages"])
    assert [t[1] for t in res["toc"]] == ["Capitulo 1", "Capitulo 2"]


def test_no_se_inventa_texto(tmp_path):
    """Fidelidad: lo extraído de un PDF con texto es el texto, sin resumir ni corregir."""
    res = ocr.extract(pdf_con_texto(tmp_path / "aviso.pdf", paginas=1), TOOLS, LANGS)
    assert " ".join(res["pages"][0].split()).endswith(" ".join(TEXTO_PDF.split()))


@needs_tesseract
def test_imagen_se_lee_con_tesseract(tmp_path):
    res = ocr.extract(imagen_con_texto(tmp_path / "receta.png"), TOOLS, LANGS)
    assert res["method"] == "tesseract"
    assert "Lentejas" in res["pages"][0]
    assert res["confidence"] > 60


@pytest.mark.parametrize("tipo", ["pdf", "imagen"])
def test_cancelar_corta_tesseract_en_marcha(tmp_path, monkeypatch, tipo):
    # Antes, «Cancelar» esperaba a que terminaran las páginas que se estaban leyendo. Aquí cada página
    # tarda 30 s (un Tesseract de mentira): solo se para a tiempo si se corta el que está en marcha
    archivo = pdf_escaneado(tmp_path / "libro.pdf", paginas=4) if tipo == "pdf" else imagen_con_texto(
        tmp_path / "receta.png")
    monkeypatch.setattr(ocr, "tess_cmd", lambda tools: [sys.executable, "-c", "import time; time.sleep(30)"])
    tools = dict(TOOLS, tesseract="tesseract")
    pulsado = time.monotonic() + 1  # se pulsa «Cancelar» al segundo
    with pytest.raises(ocr.Cancelled):
        ocr.extract(archivo, tools, LANGS, cancel=lambda: time.monotonic() >= pulsado)
    assert time.monotonic() - pulsado < 3


def test_tesseract_a_velocidad_normal(monkeypatch):
    # Windows 11 frena los procesos sin ventana («modo de eficiencia»): el OCR tardaba el triple
    vistos = []
    monkeypatch.setattr(ocr, "full_speed", lambda handle=None: vistos.append(handle))
    res = ocr.run([sys.executable, "-c", "print('hola')"])
    assert res.returncode == 0 and res.stdout.strip() == "hola"
    assert len(vistos) == 1 and (vistos[0] is not None or os.name != "nt")


@pytest.mark.skipif(os.name != "nt", reason="El «modo de eficiencia» es de Windows")
def test_la_app_pide_velocidad_normal_a_windows():
    # En otro proceso, porque cambia el del propio test. Windows solo deja consultarlo desde dentro
    codigo = """
import ctypes, sys
from ctypes import wintypes
sys.path.insert(0, sys.argv[1])
import ocr
class Estado(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]
k32 = ctypes.WinDLL("kernel32")
k32.GetCurrentProcess.restype = wintypes.HANDLE
k32.GetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
def estado():
    e = Estado(1, 0, 0)
    k32.GetProcessInformation(k32.GetCurrentProcess(), 4, ctypes.byref(e), ctypes.sizeof(e))
    return e.ControlMask, e.StateMask
antes = estado()
ocr.full_speed()
print(antes, estado())
"""
    res = subprocess.run([sys.executable, "-c", codigo, str(ROOT / ".claude" / "skills" / "ocr" / "scripts")],
                         capture_output=True, text=True, timeout=30)
    assert res.returncode == 0, res.stderr
    assert res.stdout.split(") (")[1].strip() == "1, 0)"  # velocidad controlada (1) y sin freno (0)
