"""Accesibilidad (WCAG 2.2 AA) con axe y uso con teclado, en modo claro y oscuro.

La app está pensada para personas mayores o con la vista cansada: estos tests impiden que un
cambio empeore el contraste, las etiquetas o el manejo con teclado sin que nadie se dé cuenta.
"""
import pytest

from conftest import Servidor

expect = pytest.importorskip("playwright.sync_api").expect
axe_playwright = pytest.importorskip("axe_playwright_python.sync_playwright")

NORMAS = {"runOnly": {"type": "tag", "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]},
          "resultTypes": ["violations"]}
axe = axe_playwright.Axe()


def revisar(page, que):
    resultado = axe.run(page, options=NORMAS)
    assert resultado.violations_count == 0, f"Fallos de accesibilidad ({que}):\n{resultado.generate_report()}"


# La app se abre en oscuro: el claro es el que se elige con su botón (y queda recordado)
ELEGIR_TEMA = "try {{ localStorage.setItem('zz-theme', '{tema}'); }} catch (e) {{}}"


@pytest.fixture(params=["light", "dark"], ids=["claro", "oscuro"])
def tema(request):
    return request.param


@pytest.fixture
def pagina(navegador, servidor, tema):
    servidor.limpiar()
    # Movimiento reducido: los bloques aparecen sin animación y axe los ve enteros
    context = navegador.new_context(viewport={"width": 1280, "height": 900}, color_scheme=tema,
                                    reduced_motion="reduce")
    context.add_init_script(ELEGIR_TEMA.format(tema=tema))
    page = context.new_page()
    yield page
    context.close()


def test_pagina_vacia(pagina, servidor, tema):
    pagina.goto(servidor.base)
    expect(pagina.get_by_text("Aquí irán apareciendo tus archivos")).to_be_visible()
    revisar(pagina, f"página vacía, modo {tema}")


def test_con_archivos_leidos_y_con_error(pagina, servidor, muestras, tema, tmp_path):
    roto = tmp_path / "roto.pdf"
    roto.write_bytes(b"esto no es un PDF")
    pagina.goto(servidor.base)
    pagina.set_input_files("#files", [str(muestras["texto"]), str(roto), str(muestras["no_compatible"])])
    expect(pagina.get_by_text("No se pudo leer").first).to_be_visible(timeout=30_000)
    expect(pagina.get_by_role("link", name="Descargar todo")).to_be_visible(timeout=30_000)
    revisar(pagina, f"panel con archivos leídos, con error y no compatibles, modo {tema}")

    pagina.get_by_role("button", name="Ver el texto de aviso.pdf").click()
    expect(pagina.locator("#viewer")).to_contain_text("lugar de la Mancha")
    revisar(pagina, f"visor de texto abierto, modo {tema}")


def test_aviso_de_app_cerrada(navegador, tema, tmp_path):
    s = Servidor(tmp_path)
    context = navegador.new_context(viewport={"width": 1280, "height": 900}, color_scheme=tema,
                                    reduced_motion="reduce")
    context.add_init_script(ELEGIR_TEMA.format(tema=tema))
    page = context.new_page()
    try:
        page.goto(s.base)
        page.get_by_role("button", name="Cerrar Zarzaparrilla").click()
        expect(page.get_by_role("heading", name="Zarzaparrilla OCR está cerrada")).to_be_visible()
        revisar(page, f"aviso de app cerrada, modo {tema}")
    finally:
        context.close()
        s.parar()


def test_pantalla_de_acceso_al_compartir(navegador, servidor_compartido, tema):
    context = navegador.new_context(color_scheme=tema)
    page = context.new_page()
    try:
        page.goto(servidor_compartido.base)
        expect(page.get_by_placeholder("Clave de acceso")).to_be_visible()
        revisar(page, f"pantalla de acceso del modo compartir, modo {tema}")
    finally:
        context.close()


def test_todo_se_puede_usar_con_el_teclado(pagina, servidor):
    """Con la tecla Tab se llega a cada control, en orden, y el foco siempre se ve."""
    pagina.goto(servidor.base)
    expect(pagina.get_by_text("Suelta aquí tus archivos")).to_be_visible()
    # Tailwind prepara los estilos en el navegador: esperar a que estén aplicados (la placa con su marco)
    pagina.wait_for_function("getComputedStyle(document.querySelector('a.plaque')).borderTopWidth === '3px'")
    vistos = []
    for _ in range(30):
        pagina.keyboard.press("Tab")
        # Recorrido completo: el foco ha salido de la página o ha vuelto al primer control
        if pagina.evaluate("document.activeElement === document.body") or (vistos and pagina.evaluate(
                "document.activeElement === document.querySelector('a.plaque')")):
            break
        # El foco se ve si el contorno cambia al recibirlo (con y sin foco) y tiene al menos 2 px
        foco = pagina.evaluate("""() => {
            const el = document.activeElement;
            // El selector de archivos está oculto: el foco se muestra en su recuadro
            const caja = el.matches('input[type=file]') ? el.closest('label') : el;
            const firma = () => {
                const s = getComputedStyle(caja);
                return [s.outlineStyle, s.outlineWidth, s.outlineColor, s.outlineOffset, s.boxShadow].join('|');
            };
            const conFoco = firma();
            el.blur();
            const sinFoco = firma();
            el.focus();
            const s = getComputedStyle(caja);
            const visible = conFoco !== sinFoco && s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2;
            const nombre = el.getAttribute('aria-label') || el.labels?.[0]?.innerText || el.innerText
                || el.placeholder || el.id;
            return { nombre: (nombre || '').trim().split('\\n')[0], visible, conFoco, sinFoco };
        }""")
        assert foco["visible"], f"El foco no se ve en: {foco['nombre']} ({foco.get('conFoco')} / {foco.get('sinFoco')})"
        vistos.append(foco["nombre"])
    esperados = ["ZARZAPARRILLA OCR", "Cambiar a modo", "Suelta aquí tus archivos", "O lee una carpeta entera",
                 "Examinar", "Incluir subcarpetas", "Cerrar Zarzaparrilla"]
    for nombre in esperados:
        assert any(nombre in v for v in vistos), f"Con Tab no se llega a «{nombre}». Recorrido: {vistos}"
