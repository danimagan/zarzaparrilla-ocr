"""Genera el icono de la app en todos los tamaños a partir de un solo dibujo.

Es el azulejo del favicon de la página: fondo cobalto y cuatro huecos en dos por dos. Tres son cuadros (blanco,
ocre y blanco) y el de abajo a la izquierda son tres líneas de texto: del papel al texto. Usa los colores de
DESIGN.md y esquinas rectas. Cada tamaño se dibuja píxel a píxel, con medidas enteras, para que se vea nítido
también a 16 px (escalar una sola imagen lo emborronaría).

    python packaging/icono/generar_iconos.py

Crea, junto a este archivo:
- zarzaparrilla.svg: el dibujo a escala (Linux, menú de aplicaciones)
- zarzaparrilla.ico: Windows, de 16 a 256 px
- png/zarzaparrilla-<N>.png: Linux (hicolor), de 16 a 512 px

Solo necesita PyMuPDF, que ya usa la app.
"""
import struct
from pathlib import Path

import pymupdf

HERE = Path(__file__).resolve().parent
COBALT = (0x1F, 0x3A, 0x93)
WHITE = (0xFF, 0xFF, 0xFF)
OCHRE = (0xE0, 0xA4, 0x2B)
TEXT = "texto"  # tres líneas blancas, la última más corta
# Los cuatro huecos, por filas: arriba (blanco, ocre), abajo (líneas de texto, blanco)
TILES = [[WHITE, OCHRE], [TEXT, WHITE]]
PNG_SIZES = [16, 22, 24, 32, 48, 64, 128, 256, 512]
ICO_SIZES = [16, 20, 24, 32, 40, 48, 64, 256]


def medidas(n):
    """Margen, lado de cada cuadro y junta en píxeles enteros, en la proporción del favicon (3 : 12 : 2 de 32)."""
    escala = n / 32
    margen, junta = max(1, round(3 * escala)), max(1, round(2 * escala))
    while (n - 2 * margen - junta) % 2:
        junta += 1
    return margen, (n - 2 * margen - junta) // 2, junta


def lineas(lado):
    """Las tres líneas de texto dentro de un hueco: (desplazamiento vertical, ancho, grosor) de cada una."""
    grosor = max(1, round(lado / 5))
    arriba = (lado - 5 * grosor) // 2
    return [(arriba + 2 * k * grosor, max(1, round(lado * frac)), grosor) for k, frac in enumerate((1, 1, 0.6))]


def formas(margen, lado, junta):
    """Rectángulos (x, y, ancho, alto, color) del dibujo, sobre el fondo cobalto."""
    out = []
    for fila in range(2):
        for col in range(2):
            x0, y0 = margen + col * (lado + junta), margen + fila * (lado + junta)
            if TILES[fila][col] == TEXT:
                out += [(x0, y0 + dy, ancho, grosor, WHITE) for dy, ancho, grosor in lineas(lado)]
            else:
                out.append((x0, y0, lado, lado, TILES[fila][col]))
    return out


def dibujar(n):
    pix = bytearray(bytes(COBALT) * (n * n))
    for x0, y0, ancho, alto, color in formas(*medidas(n)):
        for y in range(y0, y0 + alto):
            inicio = (y * n + x0) * 3
            pix[inicio:inicio + ancho * 3] = bytes(color) * ancho
    return pymupdf.Pixmap(pymupdf.csRGB, n, n, bytes(pix), 0).tobytes("png")


def svg():
    rects = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#{bytes(c).hex().upper()}"/>'
             for x, y, w, h, c in formas(*medidas(32))]
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="512" height="512" '
            'shape-rendering="crispEdges">\n'
            f'  <rect width="32" height="32" fill="#{bytes(COBALT).hex().upper()}"/>\n  '
            + "\n  ".join(rects) + "\n</svg>\n")


def ico(imagenes):
    """ICO con las imágenes en PNG dentro (lo admite Windows desde Vista)."""
    cabecera = struct.pack("<HHH", 0, 1, len(imagenes))
    entradas, datos = b"", b""
    offset = 6 + 16 * len(imagenes)
    for n, png in imagenes:
        lado = 0 if n >= 256 else n  # 0 significa 256
        entradas += struct.pack("<BBBBHHII", lado, lado, 0, 0, 1, 32, len(png), offset + len(datos))
        datos += png
    return cabecera + entradas + datos


def main():
    (HERE / "png").mkdir(exist_ok=True)
    for n in PNG_SIZES:
        (HERE / "png" / f"zarzaparrilla-{n}.png").write_bytes(dibujar(n))
    (HERE / "zarzaparrilla.ico").write_bytes(ico([(n, dibujar(n)) for n in ICO_SIZES]))
    (HERE / "zarzaparrilla.svg").write_text(svg(), encoding="utf-8", newline="\n")
    print("Iconos generados en", HERE)


if __name__ == "__main__":
    main()
