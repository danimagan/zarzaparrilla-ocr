"""Servidor de la app (app.py) en modo local: subir, leer carpetas, descargar y seguridad."""
import io
import json
import os
import shutil
import stat
import time
import zipfile

import pytest

from conftest import imagen_con_texto, needs_tesseract, pdf_con_texto, pdf_escaneado


@pytest.fixture(autouse=True)
def panel_vacio(servidor):
    servidor.limpiar()


def test_estado(servidor):
    status, data = servidor.json("GET", "/api/status")
    assert status == 200
    assert data["pdf"] is True and data["share"] is False
    assert data["dropOutput"].endswith("texto-extraido")


def test_subir_pdf_y_descargar(servidor, muestras):
    status, data = servidor.subir(muestras["texto"])
    assert status == 200 and data["rejected"] == []
    (job,) = servidor.esperar_trabajos()
    assert job["state"] == "done" and job["name"] == "aviso.pdf"
    assert job["outputs"] == {"md": True, "txt": True, "epub": True, "docx": True}

    status, txt, _ = servidor.get(f"/api/jobs/{job['id']}/download/txt")
    assert status == 200 and "lugar de la Mancha" in txt.decode("utf-8")
    status, docx, cabeceras = servidor.get(f"/api/jobs/{job['id']}/download/docx")
    assert status == 200 and zipfile.ZipFile(io.BytesIO(docx)).read("word/document.xml")
    assert cabeceras["Content-Type"] == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    assert 'filename=aviso.docx' in cabeceras["Content-Disposition"]
    # Se guarda con el mismo nombre en texto-extraido y el original subido se borra
    assert (servidor.datos / "texto-extraido" / "aviso.md").exists()
    assert not any((servidor.datos / ".uploads").rglob("*.pdf"))


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root puede escribir en todo")
def test_avisa_si_no_puede_guardar_un_resultado_abierto(servidor, muestras):
    """Word bloquea el .docx que tiene abierto: al volver a leer el original, la app dice qué hacer."""
    servidor.subir(muestras["texto"])
    servidor.esperar_trabajos()
    servidor.limpiar()
    docx = servidor.datos / "texto-extraido" / "aviso.docx"
    docx.chmod(stat.S_IREAD)  # así falla igual que con el archivo abierto en Word
    try:
        servidor.subir(muestras["texto"])
        (job,) = servidor.esperar_trabajos()
    finally:
        docx.chmod(stat.S_IREAD | stat.S_IWRITE)
    assert job["state"] == "error"
    assert job["message"] == ("No se ha podido guardar «aviso.docx». Si lo tienes abierto, por ejemplo en Word, "
                              "ciérralo y vuelve a leer el archivo.")


def test_la_pagina_no_recibe_rutas_del_disco(servidor, muestras):
    servidor.subir(muestras["texto"])
    servidor.esperar_trabajos()
    _, raw, _ = servidor.get("/api/jobs")
    data = json.loads(raw)
    assert all("path" not in j and "out_dir" not in j for j in data["jobs"])
    assert str(servidor.datos).encode() not in raw
    assert json.dumps(str(servidor.datos))[1:-1].encode() not in raw


def test_rechaza_lo_no_compatible(servidor, muestras):
    status, data = servidor.subir(muestras["no_compatible"])
    assert status == 200 and data["rejected"] == ["notas.docx"] and data["jobs"] == []


def test_descargar_todo_en_zip(servidor, muestras):
    servidor.subir(muestras["texto"])
    servidor.esperar_trabajos()
    status, raw, _ = servidor.get("/api/download-all")
    assert status == 200
    assert sorted(zipfile.ZipFile(io.BytesIO(raw)).namelist()) == ["aviso.docx", "aviso.epub", "aviso.md", "aviso.txt"]


def test_ver_texto(servidor, muestras):
    servidor.subir(muestras["texto"])
    (job,) = servidor.esperar_trabajos()
    status, raw, _ = servidor.get(f"/api/jobs/{job['id']}/text")
    assert status == 200 and "lugar de la Mancha" in raw.decode("utf-8")


def test_leer_carpeta_con_subcarpetas(servidor, tmp_path):
    carpeta = tmp_path / "Escaneos"
    (carpeta / "2025").mkdir(parents=True)
    pdf_con_texto(carpeta / "carta.pdf")
    pdf_con_texto(carpeta / "2025" / "recibo.pdf")

    status, data = servidor.json("POST", "/api/folder", {"path": str(carpeta), "recursive": True})
    assert status == 200 and len(data["jobs"]) == 2
    jobs = servidor.esperar_trabajos()
    assert {j["state"] for j in jobs} == {"done"}
    assert (carpeta / "texto-extraido" / "carta.md").exists()
    assert (carpeta / "texto-extraido" / "2025" / "recibo.md").exists()


def test_carpeta_sin_subcarpetas(servidor, tmp_path):
    carpeta = tmp_path / "Escaneos"
    carpeta.mkdir()
    pdf_con_texto(carpeta / "carta.pdf")
    (carpeta / "2025").mkdir()
    pdf_con_texto(carpeta / "2025" / "recibo.pdf")
    status, data = servidor.json("POST", "/api/folder", {"path": str(carpeta), "recursive": False})
    assert status == 200 and [j["name"] for j in data["jobs"]] == ["carta.pdf"]


@needs_tesseract
def test_numera_solo_si_dos_originales_comparten_nombre(servidor, tmp_path):
    carpeta = tmp_path / "Facturas"
    carpeta.mkdir()
    pdf_con_texto(carpeta / "factura.pdf")
    imagen_con_texto(carpeta / "factura.png")
    servidor.json("POST", "/api/folder", {"path": str(carpeta)})
    servidor.esperar_trabajos()
    salida = sorted(p.name for p in (carpeta / "texto-extraido").glob("*.md"))
    assert salida == ["factura (2).md", "factura.md"]

    # Volver a leer la carpeta reemplaza los resultados en lugar de numerar otra vez
    servidor.limpiar()
    servidor.json("POST", "/api/folder", {"path": str(carpeta)})
    servidor.esperar_trabajos()
    assert sorted(p.name for p in (carpeta / "texto-extraido").glob("*.md")) == salida


def test_carpeta_que_no_existe(servidor, tmp_path):
    status, data = servidor.json("POST", "/api/folder", {"path": str(tmp_path / "no-existe")})
    assert status == 400 and "No encuentro esa carpeta" in data["error"]


def test_carpeta_sin_archivos_compatibles(servidor, tmp_path):
    (tmp_path / "vacia").mkdir()
    status, data = servidor.json("POST", "/api/folder", {"path": str(tmp_path / "vacia")})
    assert status == 404 and "no hay PDFs ni imágenes" in data["error"]


def test_cancelar_un_trabajo_en_cola(servidor, muestras, tmp_path):
    # Varios PDF: mientras se lee el primero, el último sigue en cola
    copias = []
    for i in range(4):
        copias.append(tmp_path / f"libro{i}.pdf")
        shutil.copy(muestras["escaneado"], copias[-1])
    _, data = servidor.subir(*copias)
    ultimo = data["jobs"][-1]["id"]
    status, job = servidor.json("POST", f"/api/jobs/{ultimo}/cancel")
    assert status == 200 and job["state"] == "cancelled"
    jobs = {j["id"]: j for j in servidor.esperar_trabajos()}
    assert jobs[ultimo]["state"] == "cancelled"


@needs_tesseract
def test_cancelar_el_que_se_esta_leyendo(servidor, tmp_path):
    # Antes no se veía nada al pulsar «Cancelar» y tardaba: se pulsaba varias veces
    _, data = servidor.subir(pdf_escaneado(tmp_path / "largo.pdf", paginas=30))
    jid = data["jobs"][0]["id"]
    fin = time.time() + 60
    while servidor.json("GET", "/api/jobs")[1]["jobs"][0].get("done", 0) < 1 and time.time() < fin:
        time.sleep(0.1)  # ya está leyendo páginas
    inicio = time.time()
    status, job = servidor.json("POST", f"/api/jobs/{jid}/cancel")
    assert status == 200 and job["state"] == "working" and job["cancelling"] is True
    jobs = servidor.esperar_trabajos(timeout=30)
    assert jobs[0]["state"] == "cancelled" and not jobs[0]["cancelling"]
    assert time.time() - inicio < 5


def test_solo_responde_en_este_equipo(servidor):
    status, _, _ = servidor.get("/api/status", headers={"Host": "zarzaparrilla.example.com"})
    assert status == 403
