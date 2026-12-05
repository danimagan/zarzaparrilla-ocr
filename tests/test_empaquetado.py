"""App empaquetada: autoprueba, cierre desde el instalador, instalador de Windows, paquetes de Linux, Tesseract
incluido y licencias.

La compilación, el instalador y los paquetes de verdad se prueban en GitHub Actions (compilar.yml,
packaging/windows/probar.ps1 y packaging/linux/probar.sh): aquí, lo que se puede comprobar sin compilar.
"""
import re
import shutil
import subprocess
import sys

import pytest

from conftest import ROOT, Servidor, _puerto_libre, entorno, needs_tesseract, ocr

sys.path.insert(0, str(ROOT / "packaging"))
sys.path.insert(0, str(ROOT / "packaging" / "windows"))

ISS = (ROOT / "packaging" / "windows" / "instalador.iss").read_text(encoding="utf-8")
PROBAR = (ROOT / "packaging" / "windows" / "probar.ps1").read_text(encoding="utf-8")


def _app(tmp_path, *args, timeout=120):
    env = entorno(_puerto_libre(), tmp_path)
    return subprocess.run([sys.executable, "app.py", *args], cwd=ROOT, env=env, capture_output=True,
                          text=True, encoding="utf-8", timeout=timeout)


# ---------- Autoprueba (--autoprueba) ----------

@needs_tesseract
def test_autoprueba_desde_el_codigo(tmp_path):
    informe = tmp_path / "informe.txt"
    res = _app(tmp_path, "--autoprueba", str(informe))
    texto = informe.read_text(encoding="utf-8")
    assert res.returncode == 0, texto
    assert "FALLO" not in texto and "Todo correcto" in texto
    assert "Guarda el .epub" in texto and "Guarda el .docx" in texto and "Idioma: spa" in texto


# ---------- Cerrar la app desde el instalador (--cerrar) ----------

def test_cerrar_sin_ninguna_copia_abierta(tmp_path):
    assert _app(tmp_path, "--cerrar", timeout=30).returncode == 0


def test_cerrar_la_copia_abierta(tmp_path):
    s = Servidor(tmp_path)
    try:
        env = entorno(_puerto_libre(), tmp_path)
        res = subprocess.run([sys.executable, "app.py", "--cerrar"], cwd=ROOT, env=env, timeout=60)
        assert res.returncode == 0
        assert s.proc.wait(timeout=10) == 0  # la copia abierta ya ha terminado
        assert not (tmp_path / ".zz-instancia.json").exists()
    finally:
        s.parar()


# ---------- Instalador de Windows ----------

def _valores(patron):
    return set(re.findall(patron, ISS))


def test_abrir_con_los_mismos_formatos_que_lee_la_app():
    assert _valores(r'Classes\\(\.\w+)\\OpenWithProgids') == ocr.SUPPORTED_EXTS
    assert _valores(r'SupportedTypes"; ValueType: string; ValueName: "(\.\w+)"') == ocr.SUPPORTED_EXTS


def test_abrir_con_no_cambia_el_programa_por_defecto():
    # Solo se añade a la lista de «Abrir con», y se quita al desinstalar
    assert not re.search(r'Subkey: "Software\\Classes\\\.\w+"; ValueType', ISS)
    for linea in re.findall(r".*OpenWithProgids.*", ISS):
        assert "uninsdeletevalue" in linea


def test_instalacion_por_usuario_y_mismo_identificador_en_la_prueba():
    assert "PrivilegesRequired=lowest" in ISS
    appid = re.search(r"AppId=\{\{([0-9A-F-]{36})\}", ISS).group(1)
    clave = f"Uninstall\\{{{appid}}}_is1"  # Uninstall\{GUID}_is1, donde Windows apunta la versión instalada
    assert clave in ISS and clave in PROBAR


def test_desinstalar_no_borra_los_resultados():
    borra = re.findall(r"^Type: filesandordirs; Name: \"(.*)\"", ISS, re.M)
    assert borra and all(r.startswith(("{app}", "{localappdata}\\{#Nombre}")) for r in borra)
    assert not any("userdocs" in r.lower() or "documents" in r.lower() for r in borra)


# ---------- Tesseract incluido (Windows) ----------

@pytest.mark.skipif(sys.platform != "win32", reason="Tesseract de UB Mannheim: solo en Windows")
def test_tesseract_lleva_todas_sus_dll(tmp_path):
    pytest.importorskip("pefile")
    import tesseract
    # El instalado en el equipo o, en GitHub Actions, el ya preparado para la app
    origen = next((d for d in (tesseract.INSTALADO, tesseract.DESTINO) if (d / "tesseract.exe").is_file()), None)
    if origen is None:
        pytest.skip("No hay un Tesseract de UB Mannheim instalado")
    dll = [p.name.lower() for p in tesseract.necesarias(origen)]
    assert "libtesseract-5.dll" in dll and "libleptonica-6.dll" in dll
    assert not any(n.startswith("libicu") for n in dll)  # las herramientas de entrenamiento no hacen falta
    copia = tmp_path / "tesseract"
    copia.mkdir()
    shutil.copy2(origen / "tesseract.exe", copia)
    for p in tesseract.necesarias(origen):
        shutil.copy2(p, copia)
    tesseract.comprobar(copia)  # completa
    (copia / "libleptonica-6.dll").unlink()
    with pytest.raises(SystemExit, match="libleptonica-6.dll"):
        tesseract.comprobar(copia)


# ---------- Licencias y textos ----------

def test_avisos_de_licencias(tmp_path, monkeypatch):
    import recursos
    monkeypatch.setattr(recursos, "SALIDA", tmp_path)
    nombres = {d.metadata["Name"].lower() for d in recursos.paquetes()}
    assert {"flask", "werkzeug", "jinja2", "pymupdf"} <= nombres
    assert not nombres & {"pytest", "playwright", "pyinstaller"}  # solo lo que va dentro
    recursos.avisos("windows")
    avisos = (tmp_path / "AVISOS_TERCEROS.txt").read_text(encoding="utf-8")
    assert "AGPL" in avisos and "github.com/pymupdf/PyMuPDF" in avisos
    assert "/tree/v" in avisos  # el código fuente exacto de la versión
    assert "Leptonica" in avisos and "tessdata_best" in avisos
    assert (tmp_path / "licencias" / "pymupdf-COPYING").is_file()


def test_leeme_de_la_portable(tmp_path, monkeypatch):
    import recursos
    monkeypatch.setattr(recursos, "SALIDA", tmp_path)
    recursos.leeme()
    datos = (tmp_path / "LEEME.txt").read_bytes()
    assert b"\r\n" in datos and b"\n" not in datos.replace(b"\r\n", b"")  # el Bloc de notas antiguo
    texto = datos.decode("utf-8")
    assert "Ejecutar de todas formas" in texto and "Documentos" in texto


# ---------- Paquetes de Linux ----------

DESKTOP = (ROOT / "packaging" / "linux" / "zarzaparrilla-ocr.desktop").read_text(encoding="utf-8")
# Tipo de cada formato que lee la app, como lo conocen los escritorios de Linux (shared-mime-info)
MIME = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".jfif": "image/jpeg", ".webp": "image/webp", ".bmp": "image/bmp", ".tif": "image/tiff",
        ".tiff": "image/tiff", ".gif": "image/gif"}


def _cargar(ruta, nombre):
    """Un script de packaging/ por su ruta: el de Windows y el de Linux se llaman igual (tesseract.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(nombre, ROOT / ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_linux_abrir_con_los_mismos_formatos_que_lee_la_app():
    assert set(MIME) == ocr.SUPPORTED_EXTS  # un formato nuevo: añádelo aquí y a MimeType del .desktop
    tipos = re.search(r"^MimeType=(.*)$", DESKTOP, re.M).group(1).rstrip(";").split(";")
    assert set(tipos) == set(MIME.values())


def test_linux_entrada_del_menu():
    assert re.search(r"^Exec=zarzaparrilla-ocr %F$", DESKTOP, re.M)  # varios archivos a la vez
    assert re.search(r"^Icon=zarzaparrilla-ocr$", DESKTOP, re.M) and "Terminal=false" in DESKTOP
    apprun = (ROOT / "packaging" / "linux" / "AppRun").read_text(encoding="utf-8")
    assert 'usr/lib/zarzaparrilla-ocr/zarzaparrilla-ocr" "$@"' in apprun
    sys.path.insert(0, str(ROOT))
    import plataforma
    assert plataforma.APP_ID == "zarzaparrilla-ocr"


def test_linux_misma_version_de_tesseract_que_windows():
    windows = re.search(r'^VERSION = "([\d.]+)"', (ROOT / "packaging" / "windows" / "tesseract.py")
                        .read_text(encoding="utf-8"), re.M).group(1)
    linux = _cargar("packaging/linux/tesseract.py", "tesseract_linux")
    assert windows.startswith(linux.VERSION + ".")  # 5.4.0.20240606 es la 5.4.0 de UB Mannheim
    import recursos
    assert recursos.TESSERACT_LINUX[0][1] == f"Tesseract {linux.VERSION}"


def test_linux_avisos_de_las_librerias_de_tesseract(tmp_path, monkeypatch):
    import recursos
    monkeypatch.setattr(recursos, "SALIDA", tmp_path)
    (tmp_path / "tesseract").mkdir()
    for nombre in ("tesseract", "libpng16.so.16", "libtiff.so.5", "libjbig.so.2.1"):
        (tmp_path / "tesseract" / nombre).write_bytes(b"")
    recursos.avisos("linux")
    avisos = (tmp_path / "AVISOS_TERCEROS.txt").read_text(encoding="utf-8")
    assert "Tesseract 5.4.0" in avisos and "Leptonica" in avisos
    assert "libpng" in avisos and "libtiff" in avisos and "JBIG-KIT" in avisos
    assert "LERC" not in avisos and "UB-Mannheim" not in avisos  # solo lo que lleva
    # Una librería nueva sin su aviso: packaging/linux/tesseract.py no la deja pasar
    assert recursos.aviso_linux("libpng16.so.16") and recursos.aviso_linux("libnueva.so.1") is None


COMPILADO = ROOT / "packaging" / "build" / "tesseract" / "tesseract"


@pytest.mark.skipif(not sys.platform.startswith("linux") or not COMPILADO.is_file(),
                    reason="Tesseract de Linux sin compilar (packaging/linux/tesseract.py)")
def test_tesseract_de_linux_lleva_todas_sus_librerias(tmp_path):
    tesseract = _cargar("packaging/linux/tesseract.py", "tesseract_linux")
    copia = tmp_path / "tesseract"
    shutil.copytree(COMPILADO.parent, copia)
    tesseract.comprobar(copia)  # completa, y usa las suyas aunque LD_LIBRARY_PATH apunte a otra carpeta
    assert tesseract.version_de(copia / "tesseract") == tesseract.VERSION
    (copia / "libpng16.so.16").unlink()
    with pytest.raises(SystemExit, match="libpng16"):
        tesseract.comprobar(copia)


# ---------- Descargas de cada versión ----------

# Los archivos de cada Release (los que generan packaging/windows/compilar.py y packaging/linux/compilar.py)
ARCHIVOS = ("windows-instalador.exe", "windows-portable.zip", "linux-amd64.deb", "linux-x86_64.rpm",
            "linux-x86_64.AppImage")


def test_el_readme_enlaza_las_descargas_de_esta_version():
    """Al publicar una versión hay que cambiar los enlaces del README: si no, este test falla y no se publica."""
    sys.path.insert(0, str(ROOT))
    import plataforma
    v = plataforma.VERSION
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    enlaces = re.findall(r"https://github\.com/danimagan/zarzaparrilla-ocr/releases/download/([^/\s)]+)/([^\s)\"]+)",
                         readme)
    assert {etiqueta for etiqueta, _ in enlaces} == {f"v{v}"}, "enlaces del README de otra versión"
    assert {archivo for _, archivo in enlaces} == {f"ZarzaparrillaOCR-{v}-{a}" for a in ARCHIVOS}
    # Las órdenes de instalación del README también llevan el nombre de esta versión
    nombres = set(re.findall(r"ZarzaparrillaOCR-(\d+\.\d+\.\d+)-", readme))
    assert nombres == {v}, f"el README nombra archivos de las versiones {sorted(nombres)}"


def test_la_release_publica_y_explica_los_mismos_archivos():
    flujo = (ROOT / ".github" / "workflows" / "compilar.yml").read_text(encoding="utf-8")
    notas = (ROOT / "packaging" / "release.md").read_text(encoding="utf-8")
    for archivo in ARCHIVOS:
        assert f'"$a-{archivo}#' in flujo  # se sube a la Release
        assert f"ZarzaparrillaOCR-$v-{archivo}" in flujo  # y se comprueba que existe antes
        assert f"ZarzaparrillaOCR-{{version}}-{archivo}" in notas  # y las notas lo explican
