"""App empaquetada: autoprueba, cierre desde el instalador, instalador de Windows, Tesseract incluido y licencias.

La compilación y el instalador de verdad se prueban en GitHub Actions (compilar.yml y
packaging/windows/probar.ps1): aquí, lo que se puede comprobar sin compilar.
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
    assert "Guarda el .epub" in texto and "Idioma: spa" in texto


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
    recursos.avisos(con_tesseract_windows=True)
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
