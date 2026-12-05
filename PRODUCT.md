# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

HTML + [Tailwind CSS](https://github.com/tailwindlabs/tailwindcss) (copia local en `static/vendor/`, sin build) + [Alpine.js](https://github.com/alpinejs/alpine) en el navegador; [Python](https://github.com/python/cpython) ([Flask](https://github.com/pallets/flask)) como servidor local. Sin frameworks pesados. Elegido por el usuario en el encargo.

## Users

Cualquier persona con un PC con Windows en casa. Personas sin conocimientos técnicos y en español. Necesitan sacar el texto de documentos e imágenes sin aprender ninguna herramienta.

## Product Purpose

Zarzaparrilla OCR convierte cualquier archivo con texto (PDF, JPG, PNG, capturas de pantalla de Windows) en texto que se puede leer, buscar y copiar, guardándolo con el mismo nombre en cuatro formatos: Markdown (.md), texto plano (.txt), libro electrónico (.epub) y Word (.docx).

Usos principales:
- Pasar PDFs pesados, que se ven mal en un lector electrónico, a .epub.
- Pasar imágenes o capturas a texto en el que se pueda buscar o copiar.
- Pasar un documento escaneado a Word (.docx) para cambiarlo o aprovechar su texto.

Éxito: soltar los archivos, esperar y descargar el resultado, sin ninguna duda por el camino.

## Positioning

Es 100 % gratuito y local: nada sale del ordenador, no hay cuentas ni límites. Usa [Tesseract](https://github.com/tesseract-ocr/tesseract) (código abierto) en lugar de un servicio en la nube.

## Operating Context

- Funciona en local: el usuario abre una URL `http://localhost` en el navegador del mismo PC.
- Entrada: arrastrar uno o varios archivos (se procesan en orden), o indicar una carpeta del equipo para procesar todo lo compatible que haya dentro.
- Los resultados de una carpeta se guardan en una subcarpeta `texto-extraido` dentro de ella. Los archivos arrastrados se guardan en `texto-extraido` en la carpeta de la app y también se pueden descargar.
- Los PDFs grandes (cientos de páginas) pueden tardar minutos, así que el progreso visible es esencial.

## Capabilities and Constraints

- Motor: el script de la skill `ocr` (`.claude/skills/ocr/scripts/ocr.py`), compartido con la app.
- Entrada: PDF, PNG, JPG/JPEG/JFIF, BMP, GIF, WEBP, TIFF.
- PDFs: si la página tiene texto incrustado, se usa directamente; si no, se le aplica OCR. Los marcadores del PDF se convierten en capítulos del EPUB y en títulos del .docx.
- Idiomas: español + inglés.
- Sin respaldo con IA de pago: con letra manuscrita o fotos malas el resultado puede ser pobre, y la app debe avisar con claridad cuando la confianza sea baja.
- El EPUB y el .docx contienen solo texto (no incluyen imágenes, gráficos, tablas ni el formato del original).
- Responsive de 320 px a 1440 px; modo claro/oscuro con un interruptor arriba a la derecha; fade-in suave al hacer scroll.

## Brand Commitments

- Nombre: **Zarzaparrilla OCR** (elegido por el usuario).
- Voz: español cercano y sin jerga técnica ("Suelta aquí tus archivos", no "Upload").

## Evidence on Hand

No hay logotipo, capturas ni testimonios. No se deben inventar.

## Product Principles

1. Que nadie tenga que preguntar qué hacer: la acción siguiente siempre es evidente.
2. Ser honesto con la calidad: decir cuándo el resultado puede tener errores.
3. Mostrar siempre que la app está trabajando, sobre todo en los trabajos largos.
4. Gratis y privado por diseño: nada sale del equipo.

## Accessibility & Inclusion

Letra grande y buen contraste, pensando en usuarios mayores o con la vista cansada: texto base generoso, objetivos táctiles amplios y contraste AA como mínimo (mejor AAA en el texto principal), en ambos modos.
