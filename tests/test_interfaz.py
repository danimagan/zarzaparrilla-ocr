"""La página en un navegador real (Playwright): sin internet, subir y leer, carpeta, tema y modo compartir.

Usa Chrome o Edge si están instalados; si no, el Chromium de Playwright
(python -m playwright install chromium). Sin Playwright, estos tests se saltan.
"""
import re
import shutil
import sys

import pytest

from conftest import ROOT, Servidor

sys.path.insert(0, str(ROOT))
import plataforma  # noqa: E402

playwright = pytest.importorskip("playwright.sync_api")
expect = playwright.expect
OSCURO = re.compile(r"(^|\s)dark(\s|$)")  # la clase "dark" en <html>, entre otras

# El navegador (fixture «navegador») está en conftest.py y lo comparten todos los tests


@pytest.fixture
def pagina(navegador, servidor):
    servidor.limpiar()
    context = navegador.new_context(viewport={"width": 1280, "height": 900}, color_scheme="light")
    page = context.new_page()
    yield page
    context.close()


def test_funciona_sin_internet(pagina, servidor):
    fuera = []

    def solo_local(route):
        if route.request.url.startswith(servidor.base):
            route.continue_()
        else:
            fuera.append(route.request.url)
            route.abort()

    pagina.route("**/*", solo_local)
    pagina.goto(servidor.base)
    expect(pagina.get_by_text("Suelta aquí tus archivos")).to_be_visible()  # Alpine funciona
    assert fuera == []
    assert pagina.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(14, 30, 82)"  # Tailwind
    pagina.evaluate("document.fonts.ready")
    assert pagina.evaluate("document.fonts.check('800 20px \"Atkinson Hyperlegible Next\"')")
    assert pagina.evaluate("[...document.fonts].some(f => f.status === 'loaded')")


def test_subir_ver_y_copiar(pagina, servidor, muestras):
    pagina.goto(servidor.base)
    pagina.set_input_files("#files", str(muestras["texto"]))
    azulejo = pagina.locator("li.tile", has_text="aviso.pdf")
    expect(azulejo.get_by_text("Listo", exact=True)).to_be_visible(timeout=30_000)
    expect(pagina.get_by_text("1 listo", exact=True)).to_be_visible()
    with pagina.expect_download() as descarga:
        azulejo.get_by_role("link", name=".md: descargar aviso.pdf en Markdown").click()
    assert descarga.value.suggested_filename == "aviso.md"
    with pagina.expect_download() as descarga:
        azulejo.get_by_role("link", name=".docx: descargar aviso.pdf para Word").click()
    assert descarga.value.suggested_filename == "aviso.docx"

    azulejo.get_by_role("button", name="Ver el texto de aviso.pdf").click()
    expect(pagina.locator("#viewer")).to_contain_text("lugar de la Mancha")
    expect(pagina.get_by_role("heading", name="3 · Texto de aviso.pdf")).to_be_visible()


def test_rechaza_lo_no_compatible(pagina, servidor, muestras):
    pagina.goto(servidor.base)
    pagina.set_input_files("#files", str(muestras["no_compatible"]))
    expect(pagina.get_by_role("alert")).to_contain_text("notas.docx")


def test_oscuro_por_defecto_aunque_windows_este_en_claro(pagina, servidor):
    html = pagina.locator("html")  # la página se abre con Windows en modo claro (fixture «pagina»)
    pagina.goto(servidor.base)
    expect(html).to_have_class(OSCURO)

    pagina.get_by_role("button", name="Cambiar a modo claro").click()  # elección propia
    expect(html).not_to_have_class(OSCURO)
    pagina.emulate_media(color_scheme="dark")  # cambiar el modo de Windows no la deshace
    expect(html).not_to_have_class(OSCURO)
    pagina.reload()  # y se recuerda
    expect(html).not_to_have_class(OSCURO)

    pagina.get_by_role("button", name="Cambiar a modo oscuro").click()
    pagina.reload()
    expect(html).to_have_class(OSCURO)


def test_elegir_una_carpeta_empieza_a_leerla(pagina, servidor, muestras, tmp_path):
    # Antes, la carpeta elegida solo se escribía en la casilla y parecía que no pasaba nada
    carpeta = tmp_path / "carpeta elegida"
    (carpeta / "sub").mkdir(parents=True)
    shutil.copy(muestras["texto"], carpeta / "aviso.pdf")
    shutil.copy(muestras["texto"], carpeta / "sub" / "otro.pdf")
    # El selector de carpetas de Windows no se puede pulsar desde aquí: se simula su respuesta
    pagina.route("**/api/pick-folder", lambda route: route.fulfill(json={"path": str(carpeta)}))
    pagina.goto(servidor.base)
    pagina.get_by_label("Incluir subcarpetas").check()
    pagina.get_by_role("button", name="Examinar").click()
    expect(pagina.locator("#folder")).to_have_value(str(carpeta))
    expect(pagina.get_by_role("status").filter(has_text="He encontrado 2 archivos")).to_be_visible()
    expect(pagina.get_by_text("2 listos", exact=True)).to_be_visible(timeout=30_000)


def test_sin_desbordes_de_320_a_1440(pagina, servidor):
    pagina.goto(servidor.base)
    for ancho in (320, 375, 768, 1024, 1440):
        pagina.set_viewport_size({"width": ancho, "height": 900})
        assert pagina.evaluate("document.documentElement.scrollWidth") <= ancho, ancho


def test_los_botones_caben_en_el_azulejo(pagina, servidor, muestras):
    """Con un archivo leído, nada de un azulejo (las cuatro teclas de descarga, «Ver») se sale de él."""
    pagina.goto(servidor.base)
    pagina.set_input_files("#files", str(muestras["texto"]))
    azulejo = pagina.locator("li.tile", has_text="aviso.pdf")
    expect(azulejo.get_by_text("Listo", exact=True)).to_be_visible(timeout=30_000)
    for ancho in (320, 375, 420, 768, 1024, 1280, 1440):
        pagina.set_viewport_size({"width": ancho, "height": 900})
        fuera = azulejo.evaluate("""t => {
            const caja = t.getBoundingClientRect();
            return [...t.querySelectorAll('a, button')].filter(e => e.offsetParent)
                .map(e => [e.textContent.trim(), e.getBoundingClientRect()])
                .filter(([, r]) => r.left < caja.left - 0.5 || r.right > caja.right + 0.5)
                .map(([texto]) => texto);
        }""")
        assert fuera == [], (ancho, fuera)
        assert pagina.evaluate("document.documentElement.scrollWidth") <= ancho, ancho


def test_compartir_oculta_lo_que_no_funciona(navegador, servidor_compartido, muestras):
    context = navegador.new_context(viewport={"width": 1280, "height": 900})
    pagina = context.new_page()
    try:
        pagina.goto(servidor_compartido.url("/"))
        expect(pagina.get_by_text("Suelta aquí tus archivos")).to_be_visible()
        expect(pagina.get_by_text("O lee una carpeta entera")).to_be_hidden()
        pagina.set_input_files("#files", str(muestras["texto"]))
        expect(pagina.get_by_role("link", name="Descargar todo")).to_be_visible(timeout=30_000)
        expect(pagina.get_by_role("button", name="Abrir carpeta")).to_be_hidden()
        expect(pagina.get_by_role("button", name="Cerrar Zarzaparrilla")).to_be_hidden()
        texto = pagina.locator("body").inner_text()
        assert str(servidor_compartido.datos) not in texto
        assert "quien te ha compartido la app" in texto
    finally:
        context.close()


# ---------- Cerrar la app ----------

@pytest.fixture
def propia(navegador, tmp_path):
    """Una app solo para este test (se va a cerrar) y una pestaña con ella."""
    s = Servidor(tmp_path)
    context = navegador.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    page.goto(s.base)
    expect(page.get_by_text("Suelta aquí tus archivos")).to_be_visible()
    yield s, page
    context.close()
    s.parar()


def test_cerrar_desde_la_pagina(propia):
    s, page = propia
    expect(page.locator("footer")).to_contain_text(f"Zarzaparrilla OCR {plataforma.VERSION}")
    page.get_by_role("button", name="Cerrar Zarzaparrilla").click()
    titulo = page.get_by_role("heading", name="Zarzaparrilla OCR está cerrada")
    expect(titulo).to_be_visible()
    expect(titulo).to_be_focused()
    assert s.proc.wait(timeout=20) == 0
    # Lo de debajo ya no se puede usar
    assert page.evaluate("document.querySelector('main').inert")


def test_avisa_si_la_app_se_cierra(propia):
    s, page = propia
    s.parar()  # se cierra sin pasar por el botón (cierre automático, se apaga el equipo...)
    expect(page.get_by_role("heading", name="Zarzaparrilla OCR se ha cerrado")).to_be_visible(timeout=15_000)
