"""Prepara el Tesseract que va dentro de la app de Linux: packaging/build/tesseract/.

Las mismas versiones que el de Windows (Tesseract 5.4.0 y Leptonica 1.84.1), para que el texto salga igual:

1. Compila las dos desde su código fuente, comprobado con su SHA-256, en packaging/build/tesseract-compilado
   (o en ZZ_TESSERACT_PREFIX). Si ya está compilado, no lo repite: GitHub Actions lo guarda en caché.
   Como el de Windows: sin OpenMP, sin curl, sin libarchive y sin las herramientas de entrenamiento. Leptonica
   va dentro del ejecutable.
2. Copia tesseract y las librerías de imagen que carga (libpng, libjpeg, libtiff, libwebp, giflib, OpenJPEG...),
   sin la información de depuración. Las busca junto a él ($ORIGIN, con DT_RPATH, que manda sobre el
   LD_LIBRARY_PATH que pone PyInstaller). Las de glibc y las de C++ (libstdc++, libgcc_s) no se copian: las
   tiene cualquier Linux, y el .deb y el .rpm las piden.
3. Comprueba que no falta ninguna, que usa las suyas, la versión y que cada librería tiene su aviso de licencia
   (recursos.TESSERACT_LINUX), y copia las licencias.

Para que valga en todos los Linux admitidos (glibc 2.34 o posterior), GitHub Actions compila en AlmaLinux 9.
Necesita gcc-c++, cmake, patchelf y los paquetes -devel de las librerías de imagen (ver compilar.yml).

    python packaging/linux/tesseract.py
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "packaging"))
import recursos  # noqa: E402

BUILD = RAIZ / "packaging" / "build"
DESTINO = BUILD / "tesseract"
LICENCIAS = BUILD / "licencias"
CACHE = BUILD / "descargas"
COMPILADO = Path(os.environ.get("ZZ_TESSERACT_PREFIX") or BUILD / "tesseract-compilado")

VERSION = "5.4.0"
FUENTES = {
    "leptonica": ("https://github.com/DanBloomberg/leptonica/releases/download/1.84.1/leptonica-1.84.1.tar.gz",
                  "2b3e1254b1cca381e77c819b59ca99774ff43530209b9aeb511e1d46588a64f6"),
    "tesseract": (f"https://github.com/tesseract-ocr/tesseract/archive/refs/tags/{VERSION}.tar.gz",
                  "30ceffd9b86780f01cbf4eaf9b7fc59abddfcbaf5bbd52f9a633c6528cb183fd"),
}

# glibc: la tiene cualquier Linux (la versión mínima la comprueba packaging/linux/compilar.py)
NUCLEO = {"libc.so.6", "libm.so.6", "libpthread.so.0", "libdl.so.2", "librt.so.1", "libutil.so.1",
          "libresolv.so.2", "ld-linux-x86-64.so.2", "linux-vdso.so.1"}
# C++: las tiene cualquier Linux con un escritorio; los paquetes las piden como dependencia
CPP = {"libstdc++.so.6", "libgcc_s.so.1"}


def ejecutar(*orden, **kw):
    print("+", " ".join(str(x) for x in orden), flush=True)
    subprocess.run([str(x) for x in orden], check=True, **kw)


def fuente(nombre):
    """Código fuente de `nombre`, descargado una vez, comprobado y descomprimido. Devuelve su carpeta."""
    url, sha256 = FUENTES[nombre]
    CACHE.mkdir(parents=True, exist_ok=True)
    archivo = CACHE / f"{nombre}-{url.rsplit('/', 1)[1]}"
    if not archivo.is_file() or hashlib.sha256(archivo.read_bytes()).hexdigest() != sha256:
        print(f"Descargando {url}", flush=True)
        with urllib.request.urlopen(url, timeout=120) as r:
            datos = r.read()
        if hashlib.sha256(datos).hexdigest() != sha256:
            sys.exit(f"El código de {nombre} no es el esperado (SHA-256 distinto de {sha256}).")
        archivo.write_bytes(datos)
    destino = BUILD / "fuentes" / nombre
    shutil.rmtree(destino, ignore_errors=True)
    destino.mkdir(parents=True)
    with tarfile.open(archivo) as t:
        t.extractall(destino, filter="data")
    (carpeta,) = destino.iterdir()  # el .tar.gz trae una sola carpeta
    return carpeta


def version_de(exe):
    try:
        r = subprocess.run([str(exe), "--version"], capture_output=True, text=True, timeout=30,
                           env=dict(os.environ, LD_LIBRARY_PATH=""))
    except OSError:
        return None
    primera = (r.stdout or r.stderr).splitlines()[:1]
    return primera[0].split()[-1].lstrip("v") if primera else None


def compilar():
    """Leptonica (estática) y Tesseract en COMPILADO, si aún no están."""
    if version_de(COMPILADO / "bin" / "tesseract") == VERSION:
        print(f"Tesseract {VERSION} ya compilado en {COMPILADO}")
        return
    shutil.rmtree(COMPILADO, ignore_errors=True)
    hilos = str(os.cpu_count() or 2)
    comun = ["-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_INSTALL_PREFIX={COMPILADO}", "-DCMAKE_INSTALL_LIBDIR=lib",
             f"-DCMAKE_PREFIX_PATH={COMPILADO}", "-DBUILD_SHARED_LIBS=OFF", "-DCMAKE_POSITION_INDEPENDENT_CODE=ON",
             "-DSW_BUILD=OFF"]

    lept = fuente("leptonica")
    ejecutar("cmake", "-S", lept, "-B", lept / "build", *comun, "-DBUILD_PROG=OFF")
    ejecutar("cmake", "--build", lept / "build", "-j", hilos)
    ejecutar("cmake", "--install", lept / "build")

    tess = fuente("tesseract")
    ejecutar("cmake", "-S", tess, "-B", tess / "build", *comun, "-DBUILD_TRAINING_TOOLS=OFF",
             "-DBUILD_TESTS=OFF", "-DOPENMP_BUILD=OFF", "-DDISABLE_CURL=ON", "-DDISABLE_ARCHIVE=ON",
             "-DGRAPHICS_DISABLED=ON", "-DENABLE_NATIVE=OFF", "-DENABLE_LTO=OFF")
    ejecutar("cmake", "--build", tess / "build", "-j", hilos)
    ejecutar("cmake", "--install", tess / "build")

    # Sus licencias, junto a lo compilado (la caché no guarda el código fuente)
    licencias = COMPILADO / "licencias"
    licencias.mkdir(parents=True, exist_ok=True)
    shutil.copy2(tess / "LICENSE", licencias / "tesseract-LICENSE.txt")
    shutil.copy2(lept / "leptonica-license.txt", licencias / "leptonica-LICENSE.txt")
    shutil.rmtree(BUILD / "fuentes", ignore_errors=True)
    if version_de(COMPILADO / "bin" / "tesseract") != VERSION:
        sys.exit("El Tesseract compilado no arranca o no es la versión esperada.")


def resueltas(archivo, entorno=None):
    """{nombre: ruta} de las librerías que carga `archivo`, directa o indirectamente (ldd)."""
    r = subprocess.run(["ldd", str(archivo)], capture_output=True, text=True, check=True,
                       env=entorno or dict(os.environ, LD_LIBRARY_PATH=""))
    libs = {}
    for linea in r.stdout.splitlines():
        m = re.match(r"\s*(\S+)\s+=>\s+(.+?)(?:\s+\(0x[0-9a-f]+\))?$", linea)
        if m:
            libs[m.group(1)] = m.group(2)
    return libs


def copiar():
    """tesseract y sus librerías (salvo glibc y C++) en DESTINO, buscándolas junto a él."""
    exe = COMPILADO / "bin" / "tesseract"
    shutil.rmtree(DESTINO, ignore_errors=True)
    DESTINO.mkdir(parents=True)
    shutil.copy2(exe, DESTINO / "tesseract")
    copiadas = {}
    for nombre, ruta in sorted(resueltas(exe).items()):
        if nombre in NUCLEO or nombre in CPP:
            continue
        if ruta == "not found":
            sys.exit(f"A tesseract le falta {nombre} en este sistema.")
        shutil.copy2(Path(ruta).resolve(), DESTINO / nombre)
        copiadas[nombre] = Path(ruta).resolve()
    archivos = sorted(DESTINO.iterdir())
    for archivo in archivos:
        archivo.chmod(0o755 if archivo.name == "tesseract" else 0o644)
    ejecutar("strip", "--strip-unneeded", *archivos)
    for archivo in archivos:
        ejecutar("patchelf", "--force-rpath", "--set-rpath", "$ORIGIN", archivo)
    return copiadas


def comprobar(carpeta=DESTINO):
    """Todo lo que cargan tesseract y sus librerías está en la carpeta o es de glibc o de C++.

    Se prueba con el LD_LIBRARY_PATH que pone PyInstaller apuntando a otra carpeta: DT_RPATH manda.
    """
    carpeta = Path(carpeta).resolve()
    otra = carpeta.parent / "_otra_carpeta"
    faltan, fuera = set(), set()
    for archivo in sorted(carpeta.iterdir()):
        for nombre, ruta in resueltas(archivo, dict(os.environ, LD_LIBRARY_PATH=str(otra))).items():
            if nombre in NUCLEO or nombre in CPP:
                continue
            if ruta == "not found":
                faltan.add(nombre)
            elif Path(ruta).resolve().parent != carpeta:
                fuera.add(f"{nombre} ({ruta})")
    if faltan:
        sys.exit(f"Al Tesseract copiado le faltan estas librerías: {', '.join(sorted(faltan))}")
    if fuera:
        sys.exit(f"El Tesseract copiado usa librerías de fuera de su carpeta: {', '.join(sorted(fuera))}")
    sin_aviso = [p.name for p in carpeta.glob("*.so*") if not recursos.aviso_linux(p.name)]
    if sin_aviso:
        sys.exit(f"Librerías sin su aviso de licencia en recursos.TESSERACT_LINUX: {', '.join(sin_aviso)}")


def licencias(copiadas):
    """Las licencias de Tesseract, Leptonica y cada librería copiada (las del paquete del sistema)."""
    LICENCIAS.mkdir(parents=True, exist_ok=True)
    for archivo in (COMPILADO / "licencias").iterdir():
        shutil.copy2(archivo, LICENCIAS / archivo.name)
    if not shutil.which("rpm"):
        if os.environ.get("CI"):
            sys.exit("Sin rpm no se encuentran las licencias de las librerías: compila en AlmaLinux.")
        print("Aviso: sin rpm, no se copian las licencias de las librerías de imagen.")
        return
    paquetes = set()
    for ruta in copiadas.values():
        r = subprocess.run(["rpm", "-qf", "--qf", "%{NAME}\n", str(ruta)], capture_output=True, text=True)
        paquetes.update(r.stdout.split())
    for paquete in sorted(paquetes):
        r = subprocess.run(["rpm", "-qL", paquete], capture_output=True, text=True)
        textos = [Path(p) for p in r.stdout.split() if Path(p).is_file()]
        if not textos:
            sys.exit(f"El paquete {paquete} no trae su licencia.")
        for texto in textos:
            shutil.copy2(texto, LICENCIAS / f"{paquete}-{texto.name}")


def main():
    compilar()
    copiadas = copiar()
    comprobar()
    licencias(copiadas)
    version = version_de(DESTINO / "tesseract")
    if version != VERSION:
        sys.exit(f"El Tesseract copiado es la versión {version} y se esperaba la {VERSION}.")
    tamano = sum(p.stat().st_size for p in DESTINO.iterdir())
    print(f"Tesseract {version}: {len(copiadas) + 1} archivos, {tamano / 1024 / 1024:.1f} MB en {DESTINO}")
    print("  " + " ".join(sorted(copiadas)))


if __name__ == "__main__":
    main()
