"""Compila Zarzaparrilla OCR para Linux (64 bits, Intel/AMD): el .deb, el .rpm y el AppImage.

    python -I packaging/linux/compilar.py       (en el PC, mejor con packaging/linux/contenedor.sh)

1. Tesseract (packaging/linux/tesseract.py) y los textos de las licencias (packaging/recursos.py).
2. PyInstaller: dist/zarzaparrilla-ocr/, con la orden, su carpeta _internal (con Tesseract) y las licencias.
3. Comprueba que del sistema solo usa glibc y las librerías de C++, y que no pide una glibc posterior a la 2.34.
4. Autoprueba del programa compilado, y mide cuánto tarda en arrancar.
5. dist/ZarzaparrillaOCR-<versión>-linux-x86_64.AppImage, con el runtime nuevo de AppImage (no necesita
   libfuse2) y squashfs (mksquashfs, del paquete squashfs-tools).
6. dist/ZarzaparrillaOCR-<versión>-linux-amd64.deb y -linux-x86_64.rpm, con nfpm. Además, para las pruebas
   (dist/prueba, no se publica): los mismos paquetes como revisión 2, para probar a instalar encima, y una
   imagen y un PDF de muestra para probar «Abrir con».

El runtime de AppImage y nfpm se descargan (en packaging/build/herramientas) solo si coinciden con su SHA-256.
Para que valga en todos los Linux con glibc 2.34 o posterior, GitHub Actions compila en AlmaLinux 9; en un
sistema más nuevo sale igual, pero solo vale para ese y los posteriores (se avisa).
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "packaging"))
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / ".claude" / "skills" / "ocr" / "scripts"))  # ocr.py, para autoprueba.py
from compilacion import autoprueba, ejecutar, mb, medir_arranque, paso  # noqa: E402
from plataforma import APP_ID, VERSION  # noqa: E402
import tesseract  # noqa: E402

BUILD = RAIZ / "packaging" / "build"
HERRAMIENTAS = BUILD / "herramientas"
DIST = RAIZ / "dist"
PRUEBA = DIST / "prueba"
CARPETA = DIST / APP_ID
EXE = CARPETA / APP_ID
NOMBRE = f"ZarzaparrillaOCR-{VERSION}-linux"
DESTINO = f"/opt/{APP_ID}"  # dónde instalan el programa el .deb y el .rpm

GLIBC_MAXIMA = (2, 34)        # AlmaLinux/RHEL 9, Ubuntu 22.04: la más antigua admitida
GLIBCXX_MAXIMA = (3, 4, 29)   # la libstdc++ de AlmaLinux 9 (GCC 11)

RUNTIME = ("https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64",
           "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d")
NFPM = ("https://github.com/goreleaser/nfpm/releases/download/v2.48.0/nfpm_2.48.0_Linux_x86_64.tar.gz",
        "6d7f9a28b2f397934403950fcbba83f598b08d02edbe79a0815b3b4897341750")

DESCRIPCION = ("Saca el texto de tus PDF e imágenes y lo guarda en .md, .txt, .epub y .docx (Word).\n"
               "Gratis y privada: nada sale de tu ordenador y funciona sin internet. Se usa desde el navegador.")


def descargar(url, sha256):
    """La herramienta de `url`, descargada una vez y comprobada con su SHA-256."""
    destino = HERRAMIENTAS / url.rsplit("/", 1)[1]
    if not destino.is_file() or hashlib.sha256(destino.read_bytes()).hexdigest() != sha256:
        HERRAMIENTAS.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=120) as r:
            datos = r.read()
        if hashlib.sha256(datos).hexdigest() != sha256:
            sys.exit(f"{destino.name}: la descarga no coincide con su SHA-256")
        destino.write_bytes(datos)
    return destino


def nfpm():
    with tarfile.open(descargar(*NFPM)) as t:
        datos = t.extractfile("nfpm").read()
    binario = HERRAMIENTAS / "nfpm"
    binario.write_bytes(datos)
    binario.chmod(0o755)
    return binario


# ---------- Compilar ----------

def compilar():
    paso(f"Tesseract y textos (versión {VERSION})")
    ejecutar(sys.executable, "-I", "packaging/linux/tesseract.py")
    ejecutar(sys.executable, "-I", "packaging/recursos.py")

    paso("PyInstaller")
    shutil.rmtree(CARPETA, ignore_errors=True)
    ejecutar(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
             "--distpath", DIST, "--workpath", BUILD / "pyinstaller", "packaging/zarzaparrilla.spec")
    # Tesseract, tal cual: busca sus librerías junto a él
    shutil.copytree(BUILD / "tesseract", CARPETA / "_internal" / "tesseract")
    shutil.copy2(RAIZ / "LICENSE", CARPETA / "LICENSE.txt")
    shutil.copy2(BUILD / "AVISOS_TERCEROS.txt", CARPETA)
    shutil.copytree(BUILD / "licencias", CARPETA / "licencias")
    # Que se pueda leer y ejecutar como cualquier programa instalado, aunque se compile con otra umask
    for p in [CARPETA, *CARPETA.rglob("*")]:
        if not p.is_symlink():
            p.chmod(0o755 if p.is_dir() or os.access(p, os.X_OK) else 0o644)
    print(f"{CARPETA.name}: {mb(CARPETA)}")


# ---------- Comprobar ----------

def readelf(*args):
    return subprocess.run(["readelf", *args], capture_output=True, text=True, check=True).stdout


def es_elf(ruta):
    try:
        with open(ruta, "rb") as f:
            return f.read(4) == b"\x7fELF"
    except OSError:
        return False


def dependencias(carpeta):
    """(glibc más nueva que se pide, GLIBCXX más nueva). Error si alguna librería no está dentro ni es del sistema."""
    carpeta = Path(carpeta)
    dentro = {p.name for p in carpeta.rglob("*.so*")}
    faltan, glibc, glibcxx = {}, (0, 0), (0, 0, 0)
    for archivo in sorted(p for p in carpeta.rglob("*") if p.is_file() and not p.is_symlink() and es_elf(p)):
        for nombre in re.findall(r"\(NEEDED\)\s+Shared library: \[([^\]]+)\]", readelf("-d", "-W", str(archivo))):
            if nombre not in dentro and nombre not in tesseract.NUCLEO and nombre not in tesseract.CPP:
                faltan.setdefault(nombre, []).append(str(archivo.relative_to(carpeta)))
        versiones = readelf("-V", "-W", str(archivo))
        for v in re.findall(r"Name: GLIBC_(\d+)\.(\d+)\b", versiones):
            glibc = max(glibc, tuple(map(int, v)))
        for v in re.findall(r"Name: GLIBCXX_(\d+)\.(\d+)\.(\d+)", versiones):
            glibcxx = max(glibcxx, tuple(map(int, v)))
    if faltan:
        detalle = "\n".join(f"  {n}: la piden {', '.join(q[:3])}" for n, q in sorted(faltan.items()))
        sys.exit(f"Librerías que no van dentro y no son de glibc ni de C++:\n{detalle}")
    return glibc, glibcxx


def comprobar():
    paso("Comprobaciones")
    tesseract.comprobar(CARPETA / "_internal" / "tesseract")
    print("Tesseract: lleva todas sus librerías y usa las suyas")
    glibc, glibcxx = dependencias(CARPETA)
    texto = ".".join(map(str, glibc))
    if glibc > GLIBC_MAXIMA or glibcxx > GLIBCXX_MAXIMA:
        aviso = (f"pide glibc {texto} y GLIBCXX {'.'.join(map(str, glibcxx))} (como mucho, "
                 f"{'.'.join(map(str, GLIBC_MAXIMA))} y {'.'.join(map(str, GLIBCXX_MAXIMA))}): "
                 "compilado en un sistema más nuevo")
        if os.environ.get("CI"):
            sys.exit(f"Error: {aviso}.")
        print(f"AVISO: {aviso}; solo vale para este sistema y los posteriores.")
    else:
        print(f"Del sistema solo usa glibc (como mucho la {texto}) y las librerías de C++")


# ---------- AppImage y paquetes ----------

def iconos():
    """[(archivo, ruta en /usr/share/icons/hicolor)] del icono de la app, en PNG y SVG."""
    lista = []
    for png in sorted((RAIZ / "packaging" / "icono" / "png").glob("zarzaparrilla-*.png")):
        lado = png.stem.rsplit("-", 1)[1]
        lista.append((png, f"{lado}x{lado}/apps/{APP_ID}.png"))
    lista.append((RAIZ / "packaging" / "icono" / "zarzaparrilla.svg", f"scalable/apps/{APP_ID}.svg"))
    return lista


def appimage():
    paso("AppImage")
    appdir = BUILD / "AppDir"
    shutil.rmtree(appdir, ignore_errors=True)
    shutil.copytree(CARPETA, appdir / "usr" / "lib" / APP_ID, symlinks=True)
    shutil.copy2(AQUI / "AppRun", appdir / "AppRun")
    (appdir / "AppRun").chmod(0o755)
    shutil.copy2(AQUI / f"{APP_ID}.desktop", appdir / f"{APP_ID}.desktop")
    for origen, destino in iconos():
        (appdir / "usr" / "share" / "icons" / "hicolor" / destino).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origen, appdir / "usr" / "share" / "icons" / "hicolor" / destino)
    shutil.copy2(RAIZ / "packaging" / "icono" / "png" / "zarzaparrilla-256.png", appdir / f"{APP_ID}.png")
    (appdir / ".DirIcon").symlink_to(f"{APP_ID}.png")
    imagen = BUILD / "AppImage.squashfs"
    imagen.unlink(missing_ok=True)
    ejecutar("mksquashfs", appdir, imagen, "-root-owned", "-noappend", "-no-xattrs", "-no-progress",
             "-comp", "zstd", "-Xcompression-level", "19", "-b", "1M", stdout=subprocess.DEVNULL)
    salida = DIST / f"{NOMBRE}-x86_64.AppImage"
    with open(salida, "wb") as f:
        f.write(descargar(*RUNTIME).read_bytes())
        with open(imagen, "rb") as s:
            shutil.copyfileobj(s, f)
    salida.chmod(0o755)
    imagen.unlink()
    print(f"{salida.name}: {mb(salida)}")


def paquetes():
    paso(".deb y .rpm (nfpm)")
    contenido = [
        {"src": str(CARPETA), "dst": DESTINO, "type": "tree"},
        {"src": f"{DESTINO}/{APP_ID}", "dst": f"/usr/bin/{APP_ID}", "type": "symlink"},
        {"src": str(AQUI / f"{APP_ID}.desktop"), "dst": f"/usr/share/applications/{APP_ID}.desktop",
         "file_info": {"mode": 0o644}},
    ]
    for origen, destino in iconos():
        contenido.append({"src": str(origen), "dst": f"/usr/share/icons/hicolor/{destino}",
                          "file_info": {"mode": 0o644}})
    despues = str(AQUI / "despues.sh")
    glibc = ".".join(map(str, GLIBC_MAXIMA))
    config = {
        "name": APP_ID,
        "arch": "amd64",
        "platform": "linux",
        "version": VERSION,
        "release": "1",
        "section": "text",
        "priority": "optional",
        "maintainer": "danimagan <2649530+danimagan@users.noreply.github.com>",
        "vendor": "danimagan",
        "homepage": "https://github.com/danimagan/zarzaparrilla-ocr",
        "license": "MIT and AGPL-3.0",
        "description": DESCRIPCION,
        "contents": contenido,
        "scripts": {"postinstall": despues, "postremove": despues},
        # Del sistema: glibc y C++. xdg-open (xdg-utils) abre el navegador y la carpeta de resultados
        "overrides": {
            "deb": {"depends": [f"libc6 (>= {glibc})", "libstdc++6", "libgcc-s1"],
                    "recommends": ["xdg-utils"], "suggests": ["zenity | kdialog"]},
            "rpm": {"depends": [f"libc.so.6(GLIBC_{glibc})(64bit)", "libstdc++.so.6()(64bit)",
                                "libgcc_s.so.1()(64bit)"],
                    "recommends": ["xdg-utils"]},
        },
        "deb": {"compression": "xz"},
        "rpm": {"compression": "zstd", "summary": "Saca el texto de tus PDF e imágenes, sin internet",
                "group": "Applications/Text"},
    }
    binario = nfpm()
    for carpeta, revision in ((DIST, "1"), (PRUEBA, "2")):
        carpeta.mkdir(parents=True, exist_ok=True)
        archivo = BUILD / f"nfpm-{revision}.yaml"
        archivo.write_text(json.dumps(dict(config, release=revision), ensure_ascii=False, indent=1),
                           encoding="utf-8")  # JSON es YAML
        for formato, nombre in (("deb", f"{NOMBRE}-amd64.deb"), ("rpm", f"{NOMBRE}-x86_64.rpm")):
            salida = carpeta / nombre
            salida.unlink(missing_ok=True)
            ejecutar(binario, "package", "--config", archivo, "--packager", formato, "--target", salida,
                     stdout=subprocess.DEVNULL)
            print(f"{salida.relative_to(DIST)}: {mb(salida)}")


def muestras():
    """Una imagen y un PDF escaneado para probar «Abrir con» en cada distribución (packaging/linux/probar.sh)."""
    import autoprueba as ap  # el de la app: genera los mismos documentos que su autoprueba
    carpeta = PRUEBA / "muestras"
    shutil.rmtree(carpeta, ignore_errors=True)
    carpeta.mkdir(parents=True)
    ap.imagen(carpeta / "Receta de la abuela.png")
    ap.pdf_escaneado(carpeta / "Factura nº 12.pdf", paginas=1)


def main():
    compilar()
    comprobar()
    paso("Autoprueba del programa compilado")
    autoprueba(EXE)
    medir_arranque(EXE)
    appimage()
    paquetes()
    muestras()


if __name__ == "__main__":
    main()
