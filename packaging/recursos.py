"""Genera los textos que acompañan a la app empaquetada, en packaging/build/ (Windows y Linux):

- version.txt: datos de versión del .exe (Propiedades › Detalles, en Windows).
- AVISOS_TERCEROS.txt y licencias/: licencias de todo lo que va dentro (Python, librerías, Tesseract...).
- LEEME.txt: cómo usar la versión portable de Windows.

    python packaging/recursos.py
"""
import shutil
import sys
from importlib import metadata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from plataforma import APP_NAME, VERSION  # noqa: E402

SALIDA = RAIZ / "packaging" / "build"
REPO = "https://github.com/danimagan/zarzaparrilla-ocr"
# Las librerías de Python que van dentro: estas y todo lo que necesitan
RAICES = ("flask", "pymupdf", "colorama")

# Tesseract para Windows (UB Mannheim) y las librerías que carga
TESSERACT = [
    ("Tesseract", "Apache-2.0", "https://github.com/tesseract-ocr/tesseract"),
    ("Leptonica", "BSD-2-Clause", "https://github.com/DanBloomberg/leptonica"),
    ("libarchive", "BSD-2-Clause", "https://github.com/libarchive/libarchive"),
    ("libb2 (BLAKE2)", "CC0-1.0", "https://github.com/BLAKE2/libb2"),
    ("bzip2", "bzip2-1.0.6", "https://sourceware.org/bzip2/"),
    ("OpenSSL (libcrypto)", "Apache-2.0", "https://github.com/openssl/openssl"),
    ("libdeflate", "MIT", "https://github.com/ebiggers/libdeflate"),
    ("Expat", "MIT", "https://github.com/libexpat/libexpat"),
    ("GCC (libgcc, libstdc++)", "GPL-3.0 con la excepción de la biblioteca de ejecución de GCC",
     "https://gcc.gnu.org/"),
    ("mingw-w64 winpthreads", "MIT", "https://www.mingw-w64.org/"),
    ("giflib", "MIT", "https://sourceforge.net/projects/giflib/"),
    ("GNU libiconv", "LGPL-2.1-or-later", "https://www.gnu.org/software/libiconv/"),
    ("JBIG-KIT", "GPL-2.0-or-later", "https://www.cl.cam.ac.uk/~mgk25/jbigkit/"),
    ("libjpeg-turbo", "IJG, BSD-3-Clause y Zlib", "https://github.com/libjpeg-turbo/libjpeg-turbo"),
    ("LERC", "Apache-2.0", "https://github.com/Esri/lerc"),
    ("LZ4", "BSD-2-Clause", "https://github.com/lz4/lz4"),
    ("XZ Utils (liblzma)", "0BSD", "https://github.com/tukaani-project/xz"),
    ("OpenJPEG", "BSD-2-Clause", "https://github.com/uclouvain/openjpeg"),
    ("libpng", "libpng-2.0", "https://github.com/pnggroup/libpng"),
    ("libtiff", "libtiff", "https://gitlab.com/libtiff/libtiff"),
    ("libwebp (libwebp, libwebpmux, libsharpyuv)", "BSD-3-Clause", "https://chromium.googlesource.com/webm/libwebp"),
    ("Zstandard", "BSD-3-Clause", "https://github.com/facebook/zstd"),
    ("zlib", "Zlib", "https://github.com/madler/zlib"),
]


def version_exe():
    numeros = tuple(int(x) for x in VERSION.split(".")) + (0,)
    texto = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numeros}, prodvers={numeros}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('0C0A04B0', [
      StringStruct('CompanyName', '{APP_NAME}'),
      StringStruct('FileDescription', '{APP_NAME}'),
      StringStruct('FileVersion', '{VERSION}'),
      StringStruct('InternalName', '{APP_NAME}'),
      StringStruct('LegalCopyright', 'Licencia MIT. Ver AVISOS_TERCEROS.txt'),
      StringStruct('OriginalFilename', '{APP_NAME}.exe'),
      StringStruct('ProductName', '{APP_NAME}'),
      StringStruct('ProductVersion', '{VERSION}')])]),
    VarFileInfo([VarStruct('Translation', [0x0C0A, 1200])])
  ]
)
"""
    (SALIDA / "version.txt").write_text(texto, encoding="utf-8")


def paquetes():
    """Las distribuciones de Python que van dentro, siguiendo sus dependencias."""
    vistas, pendientes = {}, list(RAICES)
    while pendientes:
        nombre = pendientes.pop()
        try:
            d = metadata.distribution(nombre)
        except metadata.PackageNotFoundError:
            continue  # dependencia de otro sistema o de otra versión de Python
        clave = d.metadata["Name"].lower()
        if clave in vistas:
            continue
        vistas[clave] = d
        for req in d.requires or []:
            if "extra ==" in req:
                continue
            marcador = req.split(";", 1)[1] if ";" in req else ""
            if marcador and not _cumple(marcador):
                continue
            pendientes.append(req.split(";")[0].split("[")[0].split("<")[0].split(">")[0].split("=")[0]
                              .split("!")[0].split("~")[0].strip())
    return sorted(vistas.values(), key=lambda d: d.metadata["Name"].lower())


def _cumple(marcador):
    try:
        from packaging.markers import Marker
        return Marker(marcador).evaluate()
    except Exception:
        return True


def licencia(d):
    texto = (d.metadata.get("License-Expression") or d.metadata.get("License") or "").strip()
    if not texto or len(texto) > 80:
        clasif = [c.split("::")[-1].strip() for c in d.metadata.get_all("Classifier") or []
                  if c.startswith("License ::")]
        texto = ", ".join(clasif) or (texto.splitlines()[0][:80] if texto else "ver el paquete")
    return texto


def avisos(con_tesseract_windows):
    carpeta = SALIDA / "licencias"
    carpeta.mkdir(parents=True, exist_ok=True)
    filas = []
    for d in paquetes():
        nombre = d.metadata["Name"]
        filas.append(f"  - {nombre} {d.version}: {licencia(d)}")
        for f in d.files or []:
            n = f.name.lower()
            if ".dist-info" in str(f) and n.startswith(("license", "copying", "notice", "authors")):
                shutil.copy2(f.locate(), carpeta / f"{nombre}-{f.name}")
    python = Path(sys.base_prefix) / ("LICENSE.txt" if sys.platform == "win32" else "")
    if python.is_file():
        shutil.copy2(python, carpeta / "Python-LICENSE.txt")
    pymupdf = metadata.version("pymupdf")
    tess = "\n".join(f"  - {n}: {lic}. {url}" for n, lic, url in TESSERACT) if con_tesseract_windows else ""
    texto = f"""{APP_NAME} {VERSION}
{'=' * (len(APP_NAME) + len(VERSION) + 1)}

Licencia de la app: MIT (LICENSE.txt). Código fuente: {REPO}
Código fuente exacto de esta versión: {REPO}/tree/v{VERSION}

El programa empaquetado incluye las piezas de terceros de esta lista, cada una con su licencia. Los textos
completos que traen las librerías están en la carpeta «licencias».

PyMuPDF y MuPDF (AGPL)
----------------------
Para leer los PDF, la app usa PyMuPDF {pymupdf} y MuPDF, de Artifex, con licencia GNU AGPL 3.0
(licencias/pymupdf-COPYING). Por eso este programa, en conjunto, se distribuye en las condiciones de la AGPL 3.0:
tienes el código fuente completo de esta versión en el enlace de arriba, y el de PyMuPDF en
https://github.com/pymupdf/PyMuPDF (versión {pymupdf}). Puedes cambiarlo y compartirlo en esas mismas
condiciones.

Python y sus librerías
----------------------
  - Python {sys.version.split()[0]}: PSF-2.0 (licencias/Python-LICENSE.txt). https://www.python.org/
{chr(10).join(filas)}

Interfaz (carpeta static/vendor)
--------------------------------
  - Tailwind CSS: MIT. https://github.com/tailwindlabs/tailwindcss
  - Alpine.js: MIT. https://github.com/alpinejs/alpine
  - Tipografía Atkinson Hyperlegible Next: SIL OFL 1.1. https://github.com/googlefonts/atkinson-hyperlegible-next

Idiomas de Tesseract (carpeta tessdata)
---------------------------------------
  - Modelos tessdata_best (español, inglés y orientación): Apache-2.0. https://github.com/tesseract-ocr/tessdata_best
"""
    if tess:
        texto += f"""
Tesseract y sus librerías (carpeta tesseract)
---------------------------------------------
Binarios de Tesseract para Windows de la Universitätsbibliothek Mannheim
(https://github.com/UB-Mannheim/tesseract), sin la información de depuración. El código fuente de cada
librería está en su proyecto. Si necesitas el código exacto de alguna, pídelo en {REPO}/issues.
{tess}
"""
    (SALIDA / "AVISOS_TERCEROS.txt").write_text(texto, encoding="utf-8")


def leeme():
    texto = f"""{APP_NAME} {VERSION}, versión portable para Windows 10 y 11
{'=' * 60}

Saca el texto de tus PDF e imágenes y lo guarda en .md, .txt y .epub. Gratis y privada: nada sale
de tu ordenador y funciona sin internet.

Cómo se usa
-----------
1. Haz doble clic en «{APP_NAME}.exe», en esta misma carpeta.
2. Se abre en tu navegador. Suelta ahí tus PDF o imágenes, o elige una carpeta entera.
3. Para cerrarla, pulsa «Cerrar Zarzaparrilla» al final de la página. Si cierras todas sus
   pestañas, también se cierra sola a los pocos minutos.

La primera vez, Windows puede avisar con «Windows protegió su PC». Es porque la app todavía no lleva
firma digital. Pulsa «Más información» y después «Ejecutar de todas formas».

Dónde quedan los resultados
---------------------------
- Lo que sueltas en la página: en Documentos\\{APP_NAME}.
- Lo de una carpeta: en su subcarpeta «texto-extraido».

Sin instalar nada
-----------------
Puedes llevar esta carpeta a cualquier sitio, también a una memoria USB, y abrirla desde ahí. No
escribe en el registro de Windows ni crea accesos directos. Para quitarla, borra esta carpeta. Sus
archivos de trabajo, que puedes borrar cuando quieras, están en %LOCALAPPDATA%\\{APP_NAME}.

Más información, ayuda y código fuente: {REPO}
"""
    (SALIDA / "LEEME.txt").write_text(texto.replace("\n", "\r\n"), encoding="utf-8", newline="")


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    version_exe()
    avisos(con_tesseract_windows=sys.platform == "win32")
    leeme()
    print(f"Recursos de la versión {VERSION} en {SALIDA}")


if __name__ == "__main__":
    main()
