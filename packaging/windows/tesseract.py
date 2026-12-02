"""Prepara el Tesseract que va dentro de la app de Windows: packaging/build/tesseract/.

Se usan los binarios oficiales de UB Mannheim (Apache 2.0) de la versión fijada aquí abajo. De dónde salen:
- si ya están instalados en el equipo con esa misma versión (C:\\Program Files\\Tesseract-OCR), de ahí;
- si no (GitHub Actions), se descarga su instalador, se comprueba su SHA-256 y se instala en silencio. Necesita
  permisos de administrador, que en GitHub Actions hay, y un Windows sin otro Tesseract: si no, el instalador
  pregunta y se queda esperando. Se le pide una carpeta temporal, pero en la práctica instala en la de siempre.

Solo se copian tesseract.exe y las DLL que carga, siguiendo sus importaciones, y se comprueba que todo lo
que importan está en la copia o es del propio Windows. Los idiomas no: la app lleva los suyos (tessdata/).

A la copia se le quita la información de depuración con strip (de 116 a 22 MB): el código no cambia y el
texto sale igual. Vale el strip de MinGW (GitHub Actions) o el de WSL; sin ninguno, se copia tal cual,
salvo en GitHub Actions, donde es obligatorio.

    python packaging/windows/tesseract.py [--origen CARPETA]
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import pefile  # viene con PyInstaller

RAIZ = Path(__file__).resolve().parents[2]
DESTINO = RAIZ / "packaging" / "build" / "tesseract"
LICENCIAS = RAIZ / "packaging" / "build" / "licencias"
CACHE = RAIZ / "packaging" / "build" / "descargas"

VERSION = "5.4.0.20240606"
INSTALADOR = (f"https://github.com/UB-Mannheim/tesseract/releases/download/v{VERSION}/"
              f"tesseract-ocr-w64-setup-{VERSION}.exe")
SHA256 = "c885fff6998e0608ba4bb8ab51436e1c6775c2bafc2559a19b423e18678b60c9"
INSTALADO = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Tesseract-OCR"
SISTEMA = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"


def version_de(carpeta):
    try:
        r = subprocess.run([str(Path(carpeta) / "tesseract.exe"), "--version"], capture_output=True,
                           text=True, timeout=30)
    except OSError:
        return None
    primera = (r.stdout or r.stderr).splitlines()[:1]
    return primera[0].split()[-1].lstrip("v") if primera else None


def descargar():
    """El instalador fijado, comprobado con su SHA-256 (se guarda en caché para la siguiente vez)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    destino = CACHE / INSTALADOR.rsplit("/", 1)[1]
    if not destino.exists():
        print(f"Descargando {INSTALADOR}", flush=True)
        tmp = destino.with_suffix(".part")
        with urllib.request.urlopen(INSTALADOR, timeout=120) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(destino)
    huella = hashlib.sha256(destino.read_bytes()).hexdigest()
    if huella != SHA256:
        destino.unlink()
        sys.exit(f"El instalador de Tesseract no es el esperado (SHA-256 {huella}, se esperaba {SHA256}).")
    return destino


def instalar_temporal(instalador):
    """Instala en silencio (NSIS: /S y /D=carpeta al final, sin comillas) en una carpeta temporal.

    En un Windows sin otro Tesseract: si ya hay uno, el instalador pregunta y se queda esperando.
    """
    carpeta = Path(tempfile.mkdtemp(prefix="tesseract-"))
    r = subprocess.run(f'"{instalador}" /S /D={carpeta}', timeout=300)
    # Puede terminar antes de copiarlo todo (se relanza con permisos) o instalar en su carpeta de siempre
    fin = time.monotonic() + 180
    while time.monotonic() < fin:
        for sitio in (carpeta, INSTALADO):
            if version_de(sitio) == VERSION:
                time.sleep(5)  # por si aún está copiando las últimas DLL
                return sitio
        time.sleep(2)
    contenido = ", ".join(p.name for p in carpeta.iterdir()) or "vacía"
    sys.exit(f"El instalador de Tesseract (código {r.returncode}) no ha dejado tesseract.exe "
             f"ni en {carpeta} ({contenido}) ni en {INSTALADO}")


def importaciones(archivo):
    """Nombres (en minúsculas) de las DLL que importa un .exe o .dll, también las de carga diferida."""
    pe = pefile.PE(str(archivo), fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                           pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
    nombres = {e.dll.decode("ascii", "replace").lower()
               for e in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []) + getattr(pe, "DIRECTORY_ENTRY_DELAY_IMPORT", [])}
    pe.close()
    return nombres


def necesarias(carpeta, exe="tesseract.exe"):
    """Las DLL de la carpeta que carga el ejecutable, directa o indirectamente."""
    locales = {p.name.lower(): p for p in Path(carpeta).glob("*.dll")}
    vistas, pendientes = set(), [Path(carpeta) / exe]
    while pendientes:
        for nombre in importaciones(pendientes.pop()):
            if nombre in locales and nombre not in vistas:
                vistas.add(nombre)
                pendientes.append(locales[nombre])
    return sorted(locales[n] for n in vistas)


def del_sistema(nombre):
    return nombre.startswith(("api-ms-win-", "ext-ms-win-")) or (SISTEMA / nombre).is_file()


def strip():
    """Orden de strip para binarios de Windows (PE), o None si no hay ninguno."""
    for candidato in (os.environ.get("STRIP"), shutil.which("strip"), r"C:\mingw64\bin\strip.exe",
                      r"C:\msys64\mingw64\bin\strip.exe", r"C:\msys64\ucrt64\bin\strip.exe",
                      r"C:\msys64\usr\bin\strip.exe"):
        if candidato and Path(candidato).is_file():
            return [candidato]
    if shutil.which("wsl.exe"):
        r = subprocess.run(["wsl.exe", "-e", "strip", "--help"], capture_output=True, text=True, timeout=60)
        if "pe-x86-64" in r.stdout:
            return ["wsl.exe", "-e", "strip"]
    return None


def quitar_depuracion(archivos):
    orden = strip()
    if not orden:
        if os.environ.get("CI"):
            sys.exit("No hay strip para quitar la información de depuración de Tesseract.")
        print("Aviso: sin strip, Tesseract va con su información de depuración (unos 95 MB más).")
        return
    rutas = [str(a) for a in archivos]
    if orden[0] == "wsl.exe":
        rutas = [subprocess.run(["wsl.exe", "-e", "wslpath", "-a", r.replace("\\", "/")], capture_output=True,
                                text=True, check=True).stdout.strip() for r in rutas]
    subprocess.run(orden + ["--strip-debug", *rutas], check=True, timeout=300)


def comprobar(carpeta):
    """Todo lo que importan el .exe y sus DLL está en la carpeta o es del propio Windows."""
    copiadas = {p.name.lower() for p in Path(carpeta).iterdir()}
    faltan = set()
    for archivo in Path(carpeta).glob("*.[de][lx][le]"):
        faltan |= {n for n in importaciones(archivo) if n not in copiadas and not del_sistema(n)}
    if faltan:
        sys.exit(f"Al Tesseract copiado le faltan estas DLL: {', '.join(sorted(faltan))}")


def preparar(origen):
    origen = Path(origen)
    shutil.rmtree(DESTINO, ignore_errors=True)
    DESTINO.mkdir(parents=True)
    archivos = [origen / "tesseract.exe", *necesarias(origen)]
    for archivo in archivos:
        shutil.copy2(archivo, DESTINO)
    quitar_depuracion(sorted(DESTINO.iterdir()))
    comprobar(DESTINO)
    version = version_de(DESTINO)
    if version != VERSION:
        sys.exit(f"El Tesseract copiado es la versión {version} y se esperaba la {VERSION}.")
    LICENCIAS.mkdir(parents=True, exist_ok=True)
    shutil.copy2(origen / "doc" / "LICENSE", LICENCIAS / "tesseract-LICENSE.txt")
    tamano = sum(p.stat().st_size for p in DESTINO.iterdir())
    print(f"Tesseract {version}: {len(archivos)} archivos, {tamano / 1024 / 1024:.1f} MB en {DESTINO}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--origen", help="carpeta con un Tesseract de UB Mannheim ya instalado")
    args = parser.parse_args()
    if args.origen:
        origen = Path(args.origen)
    elif version_de(DESTINO) == VERSION and (LICENCIAS / "tesseract-LICENSE.txt").is_file():
        # Ya preparado (en GitHub Actions, antes de los tests, que lo usan): se comprueba y se reutiliza
        comprobar(DESTINO)
        print(f"Tesseract {VERSION} ya preparado en {DESTINO}")
        return
    elif version_de(INSTALADO) == VERSION:
        origen = INSTALADO
    else:
        origen = instalar_temporal(descargar())
    print(f"Tesseract desde {origen}", flush=True)
    preparar(origen)


if __name__ == "__main__":
    main()
