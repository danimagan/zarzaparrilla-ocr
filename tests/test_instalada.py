"""La app lista para instalarse: carpetas del usuario, Tesseract propio, una sola copia abierta,
«Abrir con», el botón «Cerrar», el cierre automático y el puerto en exclusiva."""
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from flask import Flask

from conftest import ROOT, Servidor, _puerto_libre, entorno, needs_tesseract, ocr

sys.path.insert(0, str(ROOT))
import instancia  # noqa: E402
import plataforma  # noqa: E402

HOME = Path("/home/ana") if sys.platform != "win32" else Path(r"C:\Users\ana")


# ---------- Carpetas del usuario ----------

def test_datos_en_la_carpeta_del_usuario():
    assert plataforma.user_data_dir("win32", {"LOCALAPPDATA": r"C:\Users\ana\AppData\Local"}) \
        == Path(r"C:\Users\ana\AppData\Local") / "Zarzaparrilla OCR"
    assert plataforma.user_data_dir("linux", {}, home=HOME) == HOME / ".local" / "share" / "zarzaparrilla-ocr"
    xdg = str(HOME / "datos")
    assert plataforma.user_data_dir("linux", {"XDG_DATA_HOME": xdg}, home=HOME) == Path(xdg) / "zarzaparrilla-ocr"
    # Una ruta relativa en XDG_DATA_HOME no vale (lo dice la especificación)
    assert plataforma.user_data_dir("linux", {"XDG_DATA_HOME": "datos"}, home=HOME) \
        == HOME / ".local" / "share" / "zarzaparrilla-ocr"


def test_documentos_de_linux_en_el_idioma_del_escritorio(tmp_path):
    config = tmp_path / ".config"
    config.mkdir()
    (config / "user-dirs.dirs").write_text('XDG_DESKTOP_DIR="$HOME/Escritorio"\n'
                                           'XDG_DOCUMENTS_DIR="$HOME/Documentos"\n', encoding="utf-8")
    assert plataforma.xdg_documents_dir(tmp_path, config) == tmp_path / "Documentos"


def test_documentos_de_linux_sin_configurar(tmp_path):
    config = tmp_path / ".config"
    assert plataforma.xdg_documents_dir(tmp_path, config) == tmp_path  # sin nada: la carpeta personal
    (tmp_path / "Documents").mkdir()
    assert plataforma.xdg_documents_dir(tmp_path, config) == tmp_path / "Documents"
    # Si el escritorio dice que los documentos son la carpeta personal, se respeta
    config.mkdir()
    (config / "user-dirs.dirs").write_text('XDG_DOCUMENTS_DIR="$HOME/"\n', encoding="utf-8")
    assert plataforma.xdg_documents_dir(tmp_path, config) == tmp_path / "Documents"


def test_documentos_se_pueden_sustituir_en_los_tests(tmp_path):
    assert plataforma.documents_dir(env={"ZZ_DOCUMENTS_DIR": str(tmp_path)}) == tmp_path


@pytest.mark.skipif(sys.platform != "win32", reason="solo Windows")
def test_documentos_de_windows_aunque_esten_en_onedrive():
    docs = plataforma.documents_dir(env={})
    assert docs.is_absolute() and docs.is_dir()


# ---------- Programas del sistema ----------

def test_selector_de_carpetas_de_cada_sistema():
    assert plataforma.folder_picker_cmd("win32", wsl=False)[-1] == plataforma.PICKER_PS
    assert plataforma.folder_picker_cmd("linux", wsl=True)[0] == "powershell.exe"
    todos = lambda name: f"/usr/bin/{name}"  # noqa: E731
    kde = plataforma.folder_picker_cmd("linux", wsl=False, env={"XDG_CURRENT_DESKTOP": "KDE"}, which=todos)
    assert kde[0] == "/usr/bin/kdialog" and "--getexistingdirectory" in kde
    gnome = plataforma.folder_picker_cmd("linux", wsl=False, env={"XDG_CURRENT_DESKTOP": "GNOME"}, which=todos)
    assert gnome[0] == "/usr/bin/zenity" and "--directory" in gnome
    # Sin ningún selector instalado: None, y la página pide escribir la ruta
    assert plataforma.folder_picker_cmd("linux", wsl=False, env={}, which=lambda name: None) is None


def test_avisos_en_una_ventana_del_escritorio_de_linux():
    """La app instalada no tiene consola: si no puede arrancar, lo dice en una ventana."""
    todos = lambda name: f"/usr/bin/{name}"  # noqa: E731
    kde = plataforma.aviso_cmd("No responde", env={"XDG_CURRENT_DESKTOP": "KDE"}, which=todos)
    assert kde == ["/usr/bin/kdialog", "--title", "Zarzaparrilla OCR", "--error", "No responde"]
    gnome = plataforma.aviso_cmd("Hola <b>", error=False, env={"XDG_CURRENT_DESKTOP": "GNOME"}, which=todos)
    assert gnome[:2] == ["/usr/bin/zenity", "--info"] and "--text=Hola <b>" in gnome and "--no-markup" in gnome
    solo_zenity = lambda name: "/usr/bin/zenity" if name == "zenity" else None  # noqa: E731
    assert plataforma.aviso_cmd("x", env={"XDG_CURRENT_DESKTOP": "KDE"}, which=solo_zenity)[0] == "/usr/bin/zenity"
    assert plataforma.aviso_cmd("x", env={}, which=lambda name: None) is None


def test_programas_del_sistema_sin_las_librerias_de_la_app(monkeypatch):
    """En Linux, la app instalada apunta LD_LIBRARY_PATH a sus librerías: el navegador no debe heredarlo."""
    monkeypatch.setattr(plataforma, "FROZEN", True)
    monkeypatch.setenv("LD_LIBRARY_PATH", "/tmp/_MEIxxxx")
    monkeypatch.setenv("LD_LIBRARY_PATH_ORIG", "/opt/otra")
    assert plataforma.system_env()["LD_LIBRARY_PATH"] == "/opt/otra"
    monkeypatch.delenv("LD_LIBRARY_PATH_ORIG")
    assert "LD_LIBRARY_PATH" not in plataforma.system_env()


# ---------- Tesseract e idiomas propios ----------

def test_la_app_instalada_usa_su_tesseract_y_sus_idiomas(tmp_path, monkeypatch):
    exe = tmp_path / "tesseract" / ("tesseract.exe" if sys.platform == "win32" else "tesseract")
    exe.parent.mkdir()
    exe.write_bytes(b"")
    (tmp_path / "tessdata").mkdir()
    (tmp_path / "tessdata" / "spa.traineddata").write_bytes(b"")
    otros = tmp_path / "otros-idiomas"
    otros.mkdir()
    (otros / "eng.traineddata").write_bytes(b"")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.setenv("TESSDATA_PREFIX", str(otros))  # de otra instalación: no debe mandar
    assert ocr.find_tool("tesseract") == str(exe)
    assert ocr.find_tessdata() == str(tmp_path / "tessdata")


def test_desde_el_codigo_usa_los_idiomas_del_proyecto(monkeypatch):
    monkeypatch.delenv("TESSDATA_PREFIX", raising=False)
    assert Path(ocr.find_tessdata()) == ROOT / "tessdata"


def test_version_coincide_con_el_registro_de_cambios():
    primera = re.search(r"^## (\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert primera and primera.group(1) == plataforma.VERSION


# ---------- Puerto y una sola copia ----------

def test_nadie_comparte_el_puerto_de_la_app():
    sock = instancia.bind_socket(_puerto_libre())
    port = sock.getsockname()[1]
    try:
        with pytest.raises(OSError):
            instancia.bind_socket(port)
        # Ni siquiera un programa que pide compartirlo (como hace el servidor de Werkzeug en Windows)
        otro = socket.socket()
        otro.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        with pytest.raises(OSError):
            otro.bind((instancia.HOST, port))
        otro.close()
    finally:
        sock.close()


def test_puerto_ocupado_usa_el_siguiente(monkeypatch):
    preferido = _puerto_libre()
    ocupado = instancia.bind_socket(preferido)
    monkeypatch.setattr(instancia, "PREFERRED_PORT", preferido)
    try:
        server = instancia.create_server(Flask("prueba"))
        assert preferido < server.port < preferido + instancia.PORT_TRIES
        server.server_close()
        server.own_socket.close()
    finally:
        ocupado.close()


def test_candado_de_una_sola_copia(tmp_path):
    primera, segunda = instancia.Instance(tmp_path), instancia.Instance(tmp_path)
    assert primera.acquire()
    assert not segunda.acquire()
    primera.release()
    assert segunda.acquire()
    segunda.release()


def _abrir_otra_copia(datos, *args):
    env = entorno(0, datos, quitar=("PORT",))
    return subprocess.run([sys.executable, "app.py", "--no-browser", *map(str, args)], cwd=ROOT, env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=90)


def test_abrir_otra_vez_pasa_los_archivos_a_la_copia_abierta(tmp_path, muestras):
    s = Servidor(tmp_path)
    try:
        carta = Path(shutil.copy(muestras["texto"], tmp_path / "carta.pdf"))
        res = _abrir_otra_copia(tmp_path, carta, muestras["no_compatible"])
        assert res.returncode == 0 and "ya estaba abierta" in res.stdout, res.stderr
        (job,) = s.esperar_trabajos()  # el .docx no se puede leer y no entra en la cola
        assert job["name"] == "carta.pdf" and job["origin"] == "open" and job["state"] == "done"
        # Como al soltar un archivo: el texto va a la carpeta de siempre. Y el original no se toca
        assert (tmp_path / "texto-extraido" / "carta.md").exists()
        assert carta.exists()
    finally:
        s.parar()


def test_abrir_con_una_carpeta_la_lee_entera(servidor, muestras, tmp_path):
    servidor.limpiar()
    carpeta = tmp_path / "escaneos"
    carpeta.mkdir()
    shutil.copy(muestras["texto"], carpeta / "aviso.pdf")
    status, data = servidor.json("POST", "/api/open-files", {"paths": [str(carpeta), str(tmp_path / "no-existe.pdf")]})
    assert status == 200 and data["rejected"] == ["no-existe.pdf"]
    (job,) = servidor.esperar_trabajos()
    assert job["origin"] == "folder" and (carpeta / "texto-extraido" / "aviso.md").exists()


def test_abrir_con_sin_archivos(servidor):
    assert servidor.json("POST", "/api/open-files", {"paths": []})[0] == 400
    assert servidor.json("POST", "/api/open-files", {"paths": "C:\\"})[0] == 400


# ---------- Cerrar ----------

def test_boton_cerrar_apaga_la_app_y_limpia(tmp_path, muestras):
    s = Servidor(tmp_path)
    try:
        assert (tmp_path / ".zz-instancia.json").exists()
        status, data = s.json("POST", "/api/quit")
        assert status == 200 and data == {"ok": True}
        assert s.proc.wait(timeout=20) == 0
        assert not (tmp_path / ".zz-instancia.json").exists()
        assert not (tmp_path / ".uploads").exists()
        # Se puede volver a abrir enseguida
        otra = Servidor(tmp_path)
        otra.parar()
    finally:
        s.parar()


def test_se_cierra_sola_cuando_no_queda_ninguna_pestana(tmp_path):
    s = Servidor(tmp_path, extra_env={"ZZ_AUTO_EXIT_S": "2"})
    try:
        for _ in range(8):  # mientras la página pregunta, sigue abierta
            s.get("/api/jobs")
            time.sleep(0.5)
        assert s.proc.poll() is None
        assert s.proc.wait(timeout=20) == 0  # sin preguntas, se apaga
    finally:
        s.parar()


@needs_tesseract
def test_no_se_cierra_sola_a_mitad_de_un_trabajo(tmp_path, muestras):
    s = Servidor(tmp_path, extra_env={"ZZ_AUTO_EXIT_S": "1"})
    try:
        status, _ = s.subir(muestras["escaneado"])  # unos segundos de OCR, más que el margen
        assert status == 200
        assert s.proc.wait(timeout=120) == 0
        assert (tmp_path / "texto-extraido" / "libro.md").exists()  # terminó antes de cerrarse
    finally:
        s.parar()


def test_desde_el_codigo_no_se_cierra_sola(servidor):
    _, data = servidor.json("GET", "/api/status")
    assert data["installed"] is False and data["app"] == "zarzaparrilla-ocr"


# ---------- Modo instalado ----------

def test_modo_instalado_guarda_en_documentos_y_registra_errores(tmp_path):
    local, docs = tmp_path / "local", tmp_path / "Documentos"
    s = Servidor(tmp_path, quitar_env=("ZZ_DATA_DIR",),
                 extra_env={"ZZ_APP_MODE": "1", "ZZ_DOCUMENTS_DIR": str(docs),
                            "LOCALAPPDATA": str(local), "XDG_DATA_HOME": str(local)})
    try:
        status, data = s.json("GET", "/api/status")
        assert status == 200 and data["installed"] is True and data["version"] == plataforma.VERSION
        assert Path(data["dropOutput"]) == docs / "Zarzaparrilla OCR"
        datos = plataforma.user_data_dir(env={"LOCALAPPDATA": str(local), "XDG_DATA_HOME": str(local)})
        assert "Zarzaparrilla OCR" in (datos / "zarzaparrilla.log").read_text(encoding="utf-8")
        assert (datos / ".zz-instancia.json").exists()
        s.json("POST", "/api/quit")
        assert s.proc.wait(timeout=20) == 0
    finally:
        s.parar()


@pytest.mark.skipif(sys.platform != "win32", reason="Selector de carpetas de Windows")
def test_selector_de_carpetas_encima_y_en_la_barra_de_tareas():
    # Antes salía detrás del navegador y sin botón en la barra de tareas: no se encontraba
    import ctypes
    from ctypes import wintypes
    u32 = ctypes.WinDLL("user32")
    u32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    u32.GetWindow.restype = wintypes.HWND
    env = plataforma.system_env()
    env["ZZ_ICONO"] = plataforma.app_icon()
    proc = subprocess.Popen(plataforma.folder_picker_cmd(), stdout=subprocess.PIPE, text=True, env=env,
                            creationflags=subprocess.CREATE_NO_WINDOW)

    def ventanas():
        vistas = []
        visitar = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def una(hwnd, _):
            pid = wintypes.DWORD()
            u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == proc.pid and u32.IsWindowVisible(hwnd):
                texto, clase = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256)
                u32.GetWindowTextW(hwnd, texto, 256)
                u32.GetClassNameW(hwnd, clase, 256)
                vistas.append((hwnd, texto.value, clase.value))
            return True
        u32.EnumWindows(visitar(una), 0)
        return vistas

    try:
        fin = time.monotonic() + 30
        while time.monotonic() < fin and not any(c == "#32770" for _, _, c in ventanas()):
            time.sleep(0.3)
        vistas = ventanas()
        dueña = next(h for h, t, _ in vistas if t == plataforma.PICKER_TITLE)
        dialogo = next(h for h, _, c in vistas if c == "#32770")
        estilo = u32.GetWindowLongPtrW(dueña, -20)  # GWL_EXSTYLE
        assert estilo & 0x8  # WS_EX_TOPMOST: encima del navegador
        assert not estilo & 0x80 and not u32.GetWindow(dueña, 4)  # sin TOOLWINDOW ni dueña: en la barra
        assert u32.GetWindow(dialogo, 4) == dueña  # GW_OWNER: el selector va con ella
        u32.PostMessageW(dialogo, 0x10, 0, 0)  # WM_CLOSE, como pulsar «Cancelar»
        assert proc.communicate(timeout=30)[0].strip() == ""
    finally:
        proc.kill()
        proc.wait()
