# Receta de PyInstaller: el ejecutable sin consola y su carpeta _internal, con Python, Flask, PyMuPDF,
# la interfaz (static) y los idiomas (tessdata). La misma carpeta sirve para el instalador y el zip de
# Windows y para el .deb, el .rpm y el AppImage de Linux.
#
# Tesseract (_internal/tesseract) lo copia después el script de compilación: si fuera aquí, PyInstaller
# analizaría sus DLL y las copiaría otra vez sueltas en _internal (20 MB repetidos).
#
# Modo carpeta (onedir) y sin UPX: arranca rápido, sin nada que descomprimir, y da menos falsos positivos
# del antivirus. Antes hay que generar packaging/build/version.txt (packaging/recursos.py).
# Lo usan packaging/windows/compilar.py y packaging/linux/compilar.py:
#     pyinstaller --noconfirm --clean packaging/zarzaparrilla.spec
import sys
from pathlib import Path

RAIZ = Path(SPECPATH).parent
BUILD = RAIZ / "packaging" / "build"
WINDOWS = sys.platform == "win32"
NOMBRE = "Zarzaparrilla OCR" if WINDOWS else "zarzaparrilla-ocr"

datas = [
    (str(RAIZ / "static"), "static"),
    (str(RAIZ / "tessdata"), "tessdata"),
]

a = Analysis(
    [str(RAIZ / "app.py")],
    pathex=[str(RAIZ), str(RAIZ / ".claude" / "skills" / "ocr" / "scripts")],
    datas=datas,
    hiddenimports=["ocr", "autoprueba"],
    # Fuera lo que la app no usa. SSL tampoco (7 MB): solo habla con el propio equipo, por http.
    # fitz es el nombre antiguo de PyMuPDF, que ocr.py solo importa si falta pymupdf.
    excludes=["tkinter", "_tkinter", "pytest", "playwright", "axe_playwright_python", "PyInstaller",
              "pip", "setuptools", "IPython", "ssl", "_ssl", "fitz"],
    noarchive=False,
    optimize=0,
)
if not WINDOWS:
    # Linux: las librerías de C++ son las del sistema, que las tiene cualquiera y van a juego con su glibc
    # (las de AlmaLinux 9 piden algo de glibc 2.35). El .deb y el .rpm las piden como dependencias.
    a.binaries = [x for x in a.binaries if Path(x[0]).name not in ("libstdc++.so.6", "libgcc_s.so.1")]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=NOMBRE,
    console=False,
    icon=str(RAIZ / "packaging" / "icono" / "zarzaparrilla.ico") if WINDOWS else None,
    version=str(BUILD / "version.txt") if WINDOWS else None,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name=NOMBRE, upx=False)
