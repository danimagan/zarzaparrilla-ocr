"""Compila Zarzaparrilla OCR para Windows, en el PC o en GitHub Actions.

    python packaging/windows/compilar.py

1. Prepara los textos (packaging/recursos.py) y el Tesseract que va dentro (packaging/windows/tesseract.py).
2. PyInstaller: dist/Zarzaparrilla OCR/, con el .exe, su carpeta _internal, las licencias y el LEEME.
3. Autoprueba del .exe, y mide cuánto tarda en arrancar.
4. dist/ZarzaparrillaOCR-<versión>-windows-portable.zip
5. Si está Inno Setup (ISCC.exe): dist/ZarzaparrillaOCR-<versión>-windows-instalador.exe
"""
import os
import shutil
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "packaging"))
from compilacion import autoprueba, ejecutar, mb, medir_arranque, paso  # noqa: E402
from plataforma import APP_NAME, VERSION  # noqa: E402

BUILD = RAIZ / "packaging" / "build"
DIST = RAIZ / "dist"
CARPETA = DIST / APP_NAME
EXE = CARPETA / f"{APP_NAME}.exe"
BASE = f"ZarzaparrillaOCR-{VERSION}-windows"


def iscc():
    candidatos = [os.environ.get("ISCC", "")]
    for base in (os.environ.get("ProgramFiles(x86)", ""), os.environ.get("ProgramFiles", ""),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        candidatos.append(os.path.join(base, "Inno Setup 6", "ISCC.exe"))
    return next((c for c in candidatos if c and os.path.isfile(c)), shutil.which("iscc"))


def main():
    paso(f"Textos y Tesseract (versión {VERSION})")
    ejecutar(sys.executable, "packaging/recursos.py")
    ejecutar(sys.executable, "packaging/windows/tesseract.py", *sys.argv[1:])

    paso("PyInstaller")
    shutil.rmtree(CARPETA, ignore_errors=True)
    ejecutar(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
             "--distpath", str(DIST), "--workpath", str(BUILD / "pyinstaller"), "packaging/zarzaparrilla.spec")
    # Tesseract, tal cual: tesseract.exe busca sus DLL junto a él
    shutil.copytree(BUILD / "tesseract", CARPETA / "_internal" / "tesseract")
    # Junto al .exe, a la vista: la licencia, los avisos de terceros y el LEEME
    shutil.copy2(RAIZ / "LICENSE", CARPETA / "LICENSE.txt")
    shutil.copy2(BUILD / "AVISOS_TERCEROS.txt", CARPETA)
    shutil.copytree(BUILD / "licencias", CARPETA / "licencias")
    shutil.copy2(BUILD / "LEEME.txt", CARPETA)
    print(f"{CARPETA.name}: {mb(CARPETA)}")

    paso("Autoprueba del ejecutable")
    autoprueba(EXE)
    medir_arranque(EXE)

    paso("Versión portable (zip)")
    portable = DIST / f"{BASE}-portable.zip"
    portable.unlink(missing_ok=True)
    with zipfile.ZipFile(portable, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(CARPETA.rglob("*")):
            if p.is_file():
                z.write(p, Path(APP_NAME) / p.relative_to(CARPETA))
    print(f"{portable.name}: {mb(portable)}")

    paso("Instalador (Inno Setup)")
    compilador = iscc()
    if not compilador:
        print("Inno Setup no está instalado: se omite el instalador (lo genera GitHub Actions).")
        return
    ejecutar(compilador, "/Q", f"/DVersion={VERSION}", f"/DOrigen={CARPETA}", f"/DSalida={DIST}",
             "packaging/windows/instalador.iss")
    print(f"{BASE}-instalador.exe: {mb(DIST / f'{BASE}-instalador.exe')}")


if __name__ == "__main__":
    main()
