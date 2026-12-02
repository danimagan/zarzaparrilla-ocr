"""Datos de la app y todo lo que cambia según el sistema o según cómo se ejecuta.

Dos formas de ejecutarla:
- **Desde el código** (python app.py): los datos quedan en la carpeta del proyecto, como siempre.
- **Instalada** (empaquetada con PyInstaller, sys.frozen): la carpeta del programa no deja escribir,
  así que los datos van a la carpeta del usuario y los resultados a Documentos.
  ZZ_APP_MODE=1 simula este modo desde el código (lo usan los tests).
"""
import os
import re
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

APP_NAME = "Zarzaparrilla OCR"
APP_ID = "zarzaparrilla-ocr"
VERSION = "2.0.0"

FROZEN = bool(getattr(sys, "frozen", False))
IS_WSL = sys.platform == "linux" and "microsoft" in os.uname().release.lower()
# Sin ventana negra al lanzar programas desde la app de Windows (no tiene consola)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def app_mode():
    """¿Se comporta como la app instalada? (empaquetada, o ZZ_APP_MODE=1 en los tests)."""
    return FROZEN or os.environ.get("ZZ_APP_MODE") == "1"


def resource_root():
    """Carpeta con static/ y tessdata/: la del código o la que prepara PyInstaller."""
    if FROZEN:
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parent


# ---------- Carpetas del usuario ----------

def user_data_dir(platform=sys.platform, env=None, home=None):
    """Datos internos (subidas temporales, registro): nunca dentro de la carpeta del programa."""
    env = os.environ if env is None else env
    home = Path(home or Path.home())
    if platform == "win32":
        base = Path(env.get("LOCALAPPDATA") or home / "AppData" / "Local")
        return base / APP_NAME
    if platform == "darwin":
        return home / "Library" / "Application Support" / APP_NAME
    xdg = env.get("XDG_DATA_HOME", "")
    base = Path(xdg) if xdg and Path(xdg).is_absolute() else home / ".local" / "share"
    return base / APP_ID


def documents_dir(platform=sys.platform, env=None, home=None):
    """La carpeta Documentos del usuario, también si está en OneDrive o se llama de otra forma.

    ZZ_DOCUMENTS_DIR la sustituye (tests: así no se toca la carpeta Documentos real).
    """
    env = os.environ if env is None else env
    if env.get("ZZ_DOCUMENTS_DIR"):
        return Path(env["ZZ_DOCUMENTS_DIR"])
    home = Path(home or Path.home())
    if platform == "win32":
        return _windows_documents() or home / "Documents"
    if platform == "darwin":
        return home / "Documents"
    xdg = env.get("XDG_CONFIG_HOME", "")
    config = Path(xdg) if xdg and Path(xdg).is_absolute() else home / ".config"
    return xdg_documents_dir(home, config)


def xdg_documents_dir(home, config):
    """Linux: la carpeta de documentos que indica el escritorio (user-dirs.dirs), en su idioma."""
    try:
        text = (config / "user-dirs.dirs").read_text(encoding="utf-8")
    except OSError:
        text = ""
    m = re.search(r'^\s*XDG_DOCUMENTS_DIR\s*=\s*"([^"]*)"', text, re.M)
    if m:
        path = Path(m.group(1).replace("$HOME", str(home)))
        # Si apunta a la carpeta personal, el escritorio no tiene carpeta de documentos propia
        if path.is_absolute() and path != home:
            return path
    for name in ("Documentos", "Documents"):
        if (home / name).is_dir():
            return home / name
    return home


def _windows_documents():
    """Ruta real de Documentos (puede estar movida a OneDrive o a otro disco)."""
    try:
        import ctypes
        from ctypes import wintypes
        import uuid

        class GUID(ctypes.Structure):
            _fields_ = [("data1", wintypes.DWORD), ("data2", wintypes.WORD),
                        ("data3", wintypes.WORD), ("data4", ctypes.c_ubyte * 8)]

        raw = uuid.UUID("{FDD39AD0-238F-46AF-ADB4-6C85480369C7}").bytes_le  # FOLDERID_Documents
        guid = GUID.from_buffer_copy(raw)
        out = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(out)):
            return None
        try:
            return Path(out.value)
        finally:
            ctypes.windll.ole32.CoTaskMemFree(out)
    except Exception:
        return None


def aviso(texto, error=True):
    """Mensaje para quien abre la app instalada, que no tiene consola: en una ventana del sistema."""
    print(texto, file=sys.stderr)
    if FROZEN and sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, texto, APP_NAME, 0x10 if error else 0x40)
        except Exception:
            pass
    elif FROZEN and sys.platform.startswith("linux") and not IS_WSL:
        cmd = aviso_cmd(texto, error)
        if cmd:
            try:
                _launch(cmd)
            except OSError:
                pass


def aviso_cmd(texto, error=True, env=None, which=shutil.which):
    """Linux: orden que muestra el aviso en una ventana del escritorio (KDE: kdialog; los demás: zenity).

    None si no hay ninguno.
    """
    env = os.environ if env is None else env
    kde = "kde" in env.get("XDG_CURRENT_DESKTOP", "").lower()
    for name in (["kdialog", "zenity"] if kde else ["zenity", "kdialog"]):
        exe = which(name)
        if exe and name == "kdialog":
            return [exe, "--title", APP_NAME, "--error" if error else "--msgbox", texto]
        if exe:
            return [exe, "--error" if error else "--info", f"--title={APP_NAME}", f"--text={texto}", "--no-markup"]
    return None


# ---------- Abrir cosas con los programas del sistema ----------

def system_env():
    """Entorno para lanzar programas del sistema (navegador, explorador de archivos, selector).

    En Linux, PyInstaller apunta LD_LIBRARY_PATH a sus propias librerías: un programa del sistema
    que las cargara podría fallar. Se devuelve el valor original, que PyInstaller guarda aparte.
    """
    env = dict(os.environ)
    if FROZEN:
        for var in ("LD_LIBRARY_PATH",):
            original = env.pop(var + "_ORIG", None)
            if original is None:
                env.pop(var, None)
            else:
                env[var] = original
    return env


def _launch(cmd):
    return subprocess.Popen(cmd, env=system_env(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=sys.platform != "win32",
                            creationflags=NO_WINDOW)


def _wsl_windows_path(path):
    try:
        res = subprocess.run(["wslpath", "-w", str(path)], capture_output=True, text=True, timeout=10)
        return res.stdout.strip() or str(path)
    except (OSError, subprocess.SubprocessError):
        return str(path)


def open_path(path):
    """Abre una carpeta en el explorador de archivos del sistema."""
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606 - ruta generada por la app
    elif IS_WSL:
        _launch(["explorer.exe", _wsl_windows_path(path)])
    elif sys.platform == "darwin":
        _launch(["open", str(path)])
    else:
        _launch(["xdg-open", str(path)])


def open_url(url):
    """Abre la página de la app en el navegador predeterminado."""
    if IS_WSL:
        _launch(["explorer.exe", url])  # el navegador de Windows
    elif sys.platform.startswith("linux") and shutil.which("xdg-open"):
        _launch(["xdg-open", url])
    else:
        webbrowser.open(url)


# ---------- Selector de carpetas ----------

PICKER_TITLE = "Elige la carpeta con tus documentos"
# Selector de carpetas de Windows; desde WSL se lanza a través de powershell.exe.
# La app no tiene ventana propia, así que Windows no deja que el selector se ponga delante del navegador.
# Por eso tiene una ventana dueña invisible, siempre encima y con su botón en la barra de tareas (con el
# título del selector y el icono de la app, ZZ_ICONO): el selector se ve encima del navegador y se encuentra.
PICKER_PS = (
    "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
    "Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
    "$o=New-Object System.Windows.Forms.Form -Property @{TopMost=$true;ShowInTaskbar=$true;"
    f"Text='{PICKER_TITLE}';StartPosition='CenterScreen';FormBorderStyle='None';Opacity=0;Width=1;Height=1}};"
    "if($env:ZZ_ICONO){try{$o.Icon=[System.Drawing.Icon]::ExtractAssociatedIcon($env:ZZ_ICONO)}catch{}};"
    "$o.Show();$o.Activate();"
    "$f=New-Object System.Windows.Forms.FolderBrowserDialog;"
    f"$f.Description='{PICKER_TITLE}';"
    "if($f.ShowDialog($o) -eq 'OK'){$f.SelectedPath};"
    "$o.Close()"
)


def app_icon():
    """Icono de la app para las ventanas del sistema: el del .exe o, desde el código, el del proyecto."""
    if FROZEN:
        return sys.executable
    ico = resource_root() / "packaging" / "icono" / "zarzaparrilla.ico"
    return str(ico) if ico.is_file() else ""


def _powershell():
    """powershell.exe por su ruta completa, para no ejecutar otro que se llame igual."""
    root = os.environ.get("SystemRoot", r"C:\Windows")
    full = Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    return str(full) if full.is_file() else "powershell.exe"


def folder_picker_cmd(platform=sys.platform, wsl=IS_WSL, env=None, which=shutil.which, home=None):
    """Orden que abre el selector de carpetas del sistema e imprime la carpeta elegida.

    None si no hay ninguno: la página pide entonces escribir la ruta.
    """
    env = os.environ if env is None else env
    if wsl:
        return ["powershell.exe", "-NoProfile", "-STA", "-Command", PICKER_PS]
    if platform == "win32":
        return [_powershell(), "-NoProfile", "-STA", "-Command", PICKER_PS]
    if platform == "darwin":
        return ["osascript", "-e", f'POSIX path of (choose folder with prompt "{PICKER_TITLE}")']
    # Linux: el selector propio de cada escritorio (KDE: kdialog; GNOME y casi todos los demás: zenity)
    start = str(home or Path.home())
    commands = {
        "kdialog": lambda exe: [exe, "--getexistingdirectory", start, "--title", PICKER_TITLE],
        "zenity": lambda exe: [exe, "--file-selection", "--directory", f"--title={PICKER_TITLE}"],
        "qarma": lambda exe: [exe, "--file-selection", "--directory", f"--title={PICKER_TITLE}"],
        "yad": lambda exe: [exe, "--file", "--directory", f"--title={PICKER_TITLE}"],
    }
    desktop = env.get("XDG_CURRENT_DESKTOP", "").lower()
    order = ["kdialog", "zenity", "qarma", "yad"] if "kde" in desktop else ["zenity", "qarma", "kdialog", "yad"]
    for name in order:
        exe = which(name)
        if exe:
            return commands[name](exe)
    return None


def pick_folder():
    """Abre el selector y devuelve la carpeta elegida ('' si se cancela). None si no hay selector."""
    cmd = folder_picker_cmd()
    if cmd is None:
        return None
    env = system_env()
    env["ZZ_ICONO"] = app_icon()
    if IS_WSL and env["ZZ_ICONO"]:
        env["ZZ_ICONO"] = _wsl_windows_path(env["ZZ_ICONO"])
        env["WSLENV"] = ":".join(filter(None, [env.get("WSLENV"), "ZZ_ICONO"]))  # que llegue a Windows
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         timeout=600, env=env, creationflags=NO_WINDOW)
    chosen = res.stdout.strip().splitlines()[-1].strip() if res.stdout.strip() else ""
    if chosen and not IS_WSL:
        chosen = str(Path(chosen))
    return chosen
