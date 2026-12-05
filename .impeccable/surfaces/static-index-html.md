---
version: 1
slug: "static-index-html"
primary_target: "static/index.html"
related_targets: []
---

# Pantalla principal de Zarzaparrilla OCR

Modo: Operate. Una sola página: soltar archivos o indicar una carpeta, seguir la cola y descargar .md/.txt/.epub/.docx. Usuarios no técnicos, con letra grande y alto contraste.

Estados que importan: sin herramientas ([Tesseract](https://github.com/tesseract-ocr/tesseract) ausente), vacío, en cola, trabajando (página N de M), listo, revisar (confianza baja), error, cancelado; carpeta inexistente o sin archivos; archivo no compatible.

## Direction contract

THESIS: Cada archivo es un azulejo que se va pintando a medida que se lee. Rechaza el conversor típico de zona para soltar centrada + lista gris con barras de progreso.

OWN-WORLD: Blanco esmaltado (#F6F7FA) con cobalto (#1F3A93) que ocupa zonas enteras (pestañas, botones, rejilla del panel) y cobalto noche (#0E1E52) como tinta. Ocre (#E0A42B) solo para "revisar" y verde (#2F7D5B) solo para "listo". Color plano, sin degradados ni sombras difusas. Doble filete cobalto como marco de placa de calle. Tipografía [Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next) con texto base de 19–20 px. En modo oscuro, el fondo pasa a cobalto noche y los azulejos a esmalte oscuro.

STORY: El usuario entiende en un vistazo dónde soltar o qué carpeta indicar, ve cómo su archivo pasa de pendiente a pintado y descarga o copia el texto sin dudar.

FIRST VIEWPORT: Cabecera con el nombre en una placa de calle a la izquierda y el interruptor de modo claro/oscuro arriba a la derecha. Dos columnas en escritorio. A la izquierda, la pestaña "1 · Soltar archivos" con la zona de soltar (título de 44 px y el botón "Elegir archivos") y, debajo, la fila de carpeta (campo, "Examinar…" y "Leer carpeta"). A la derecha, la pestaña "2 · En marcha y listos" con el panel de azulejos (rejilla de 3 columnas) y la leyenda debajo. En móvil, una sola columna con el mismo orden.

FORM: Panel de azulejos, candidato 5 de mi lista ordenada (1 cuaderno de cuadrícula, 2 señalética de metro, 3 Correos, 4 libreta de ahorro, 5 azulejos, 6 teletexto, 7 etiqueta de zarzaparrilla). seed:0c8e9740df082d3c. Mejoras aceptadas: pestaña de título por zona (japanese-high-density-web); color plano en zonas enteras (aww2-zoo-gardens-guide-map); datos fijos en cada azulejo (pop-culture-shelf-character-goods-catalog); teselas proporcionales a las páginas (notation-diagram-systems-labanotation); un color por significado (operate-b-exposure-record-zone-sheets). Movimiento característico: las teselas del azulejo se esmaltan una a una al leerse cada página; el resto de animaciones es un fade-in suave al hacer scroll y queda desactivado con reduced-motion.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
