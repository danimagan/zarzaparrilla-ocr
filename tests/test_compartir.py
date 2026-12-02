"""Modo compartir (SHARE=<clave>): pide clave, bloquea el disco del anfitrión y no muestra sus rutas."""
import json

CARPETA = {"path": "C:\\", "recursive": False}


def test_sin_clave_pide_la_clave(servidor_compartido):
    status, html, _ = servidor_compartido.get("/", con_clave=False)
    assert status == 200 and "Clave de acceso" in html.decode("utf-8")
    status, _, _ = servidor_compartido.get("/api/jobs", con_clave=False)
    assert status == 403


def test_clave_incorrecta(servidor_compartido):
    status, _, _ = servidor_compartido.get("/api/jobs?key=otra", con_clave=False)
    assert status == 403


def test_con_clave_no_muestra_rutas(servidor_compartido):
    status, data = servidor_compartido.json("GET", "/api/status")
    assert status == 200 and data["share"] is True and data["dropOutput"] == ""


def test_bloquea_el_disco_del_anfitrion(servidor_compartido):
    assert servidor_compartido.json("POST", "/api/folder", CARPETA)[0] == 403
    assert servidor_compartido.json("POST", "/api/pick-folder")[0] == 403
    assert servidor_compartido.json("POST", "/api/open-folder", {})[0] == 403
    assert servidor_compartido.json("POST", "/api/open-files", {"paths": ["C:\\"]})[0] == 403


def test_quien_entra_no_puede_apagar_la_app(servidor_compartido):
    assert servidor_compartido.json("POST", "/api/quit")[0] == 403
    assert servidor_compartido.json("GET", "/api/status")[0] == 200  # sigue en marcha


def test_subir_y_descargar_con_clave(servidor_compartido, muestras):
    status, _ = servidor_compartido.subir(muestras["texto"])
    assert status == 200
    (job,) = servidor_compartido.esperar_trabajos()
    assert job["state"] == "done"
    _, raw, _ = servidor_compartido.get("/api/jobs")
    assert str(servidor_compartido.datos).encode() not in raw
    assert json.dumps(str(servidor_compartido.datos))[1:-1].encode() not in raw
    status, txt, _ = servidor_compartido.get(f"/api/jobs/{job['id']}/download/txt")
    assert status == 200 and "lugar de la Mancha" in txt.decode("utf-8")
