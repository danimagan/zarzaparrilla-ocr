# Notas técnicas

Constancia de cómo está construido Zarzaparrilla OCR, por qué se tomó cada decisión y qué pruebas se han hecho.
Para el uso diario, mira el [README](../README.md); para usarla desde el código, [usuarios avanzados](USUARIOS-AVANZADOS.md); para la seguridad, [SECURITY.md](../SECURITY.md); para los
cambios de cada versión, [CHANGELOG.md](../CHANGELOG.md).

## Índice

- [Arquitectura](#arquitectura)
- [Motor de OCR](#motor-de-ocr)
- [Nombres de los resultados](#nombres-de-los-resultados)
- [EPUB](#epub)
- [Word (.docx)](#word-docx)
- [Interfaz](#interfaz)
- [Accesibilidad](#accesibilidad)
- [Seguridad](#seguridad)
- [Dependencias y tamaño de la instalación](#dependencias-y-tamaño-de-la-instalación)
- [Lanzadores](#lanzadores)
- [Arranque, una sola copia y cierre](#arranque-una-sola-copia-y-cierre)
- [Pruebas automáticas](#pruebas-automáticas)
- [App instalable de Windows](#app-instalable-de-windows)
- [App instalable de Linux](#app-instalable-de-linux)
- [Comprobaciones de que los tests detectan fallos](#comprobaciones-de-que-los-tests-detectan-fallos)
- [Verificaciones manuales](#verificaciones-manuales)
- [Vídeo tutorial](#vídeo-tutorial)
- [Repositorio y forma de trabajar](#repositorio-y-forma-de-trabajar)

## Arquitectura

| Pieza | Qué hace |
|---|---|
| `app.py` | Servidor [Flask](https://github.com/pallets/flask). Sirve la página, recibe archivos o rutas de carpeta y los mete en una cola que procesa **un hilo** de uno en uno. Solo escucha en `127.0.0.1`. |
| `.claude/skills/ocr/scripts/ocr.py` | Motor de OCR. Lo usan la app (lo importa directamente) y la skill `ocr` de [Claude Code](https://github.com/anthropics/claude-code); también funciona por línea de comandos. |
| `static/index.html` | Toda la interfaz en un solo archivo: HTML + [Tailwind](https://github.com/tailwindlabs/tailwindcss) + [Alpine.js](https://github.com/alpinejs/alpine), sin paso de compilación. |
| `static/vendor/` | Copias locales de [Tailwind](https://github.com/tailwindlabs/tailwindcss), [Alpine.js](https://github.com/alpinejs/alpine) y la tipografía: la página no carga nada de internet. |
| `plataforma.py` | Versión de la app y lo que cambia según el sistema o según si está instalada: carpetas del usuario, Documentos, selector de carpetas, abrir el navegador y el explorador. |
| `instancia.py` | Una sola copia abierta, su puerto en exclusiva y el paso de archivos de una copia a otra. |
| `tessdata/` | Modelos de idioma de [Tesseract](https://github.com/tesseract-ocr/tesseract) incluidos en el repositorio. |
| `tests/` | 117 tests automáticos (pytest + Playwright + axe). |
| `autoprueba.py` | `--autoprueba`: comprueba la app empaquetada (interfaz, Tesseract e idiomas propios, lectura de una imagen y un PDF escaneado, los cuatro formatos). |
| `packaging/` | App instalable: PyInstaller, Inno Setup, nfpm y AppImage, Tesseract incluido, licencias e icono. Ver [App instalable de Windows](#app-instalable-de-windows) y [de Linux](#app-instalable-de-linux). |

Recorrido de un archivo: la página lo sube (`POST /api/upload`) → se guarda en `.uploads/` con un nombre limpio →
el hilo de trabajo llama a `ocr.extract()` (con progreso por página y posibilidad de cancelar) → `ocr.write_outputs()`
escribe `.md`, `.txt`, `.epub` y `.docx` en `texto-extraido/` → se borra la copia subida. La página pregunta el estado cada
0,7 s mientras hay trabajo y cada 3 s cuando no lo hay.

En [WSL](https://github.com/microsoft/WSL) la app corre en Linux, pero el usuario ve y escribe rutas de Windows: `to_local()` y `to_display()` convierten
`C:\...` ↔ `/mnt/c/...`. La página nunca recibe rutas del disco.

## Motor de OCR

Orden de lectura de un PDF, página a página (con [PyMuPDF](https://github.com/pymupdf/PyMuPDF)):

1. Si la página tiene texto incrustado con al menos **40 caracteres** visibles (`MIN_CHARS_PER_PAGE`), se usa tal cual:
   es instantáneo y exacto.
2. Si no, se renderiza a **300 ppp en escala de grises** (`PDF_DPI`) y pasa por [Tesseract](https://github.com/tesseract-ocr/tesseract).
3. Las páginas que necesitan OCR se leen **en paralelo**: tantos hilos como la mitad de los núcleos, con un máximo de 8
   (`default_workers()`), y [Tesseract](https://github.com/tesseract-ocr/tesseract) en modo de un solo hilo para no saturar el equipo.

Sin [PyMuPDF](https://github.com/pymupdf/PyMuPDF), el motor prueba `pdftotext`, [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF) o `pdftoppm` + [Tesseract](https://github.com/tesseract-ocr/tesseract). Para imágenes:

- Las capturas de pantalla estrechas (menos de **1600 px**, `UPSCALE_BELOW_PX`) se amplían al doble antes del OCR,
  porque [Tesseract](https://github.com/tesseract-ocr/tesseract) falla con la letra pequeña de pantalla.
- La **confianza** es la media de la que da [Tesseract](https://github.com/tesseract-ocr/tesseract) por palabra. Por debajo de **60** (`min_conf`) el resultado se
  marca como "revisar" (ocre en la app). Nunca se oculta ni se corrige el texto.

Idiomas: español + inglés con los modelos *best* de [tessdata_best](https://github.com/tesseract-ocr/tessdata_best):
`spa` (13,6 MB), `eng` (15,4 MB) y `osd` (10,6 MB, orientación). Se buscan, por orden, en `TESSDATA_PREFIX`, en
`tessdata/` del proyecto y en `~/.tessdata`.

**Fidelidad:** el texto no se resume, no se corrige la ortografía y no se inventa lo que no se lee. Un test comprueba
que el texto extraído de un PDF es exactamente el original.

Ejemplos medidos con los archivos de prueba: una captura limpia da una confianza del 96–97 %; una foto de un ticket
borrosa a propósito, del 43 % (sale como "revisar"); un libro escaneado de 10 páginas, del 96 %.

## Nombres de los resultados

- Mismo nombre que el original, cambiando solo la extensión: `Factura 12.pdf` → `Factura 12.md`, `.txt`, `.epub` y `.docx`.
- Se guardan en la subcarpeta `texto-extraido/` (junto al original al leer una carpeta, respetando las subcarpetas;
  en la carpeta de la app para los archivos sueltos).
- Solo se numera cuando dos originales **distintos** comparten nombre (`factura.pdf` y `factura.jpg` →
  `factura.md` y `factura (2).md`). Para saber de qué original es cada resultado, la cabecera del `.md` guarda el
  nombre del original (sin rutas). Volver a convertir el mismo original reemplaza su resultado.

## EPUB

- EPUB 3 con `toc.ncx` para lectores antiguos, escrito solo con la biblioteca estándar de [Python](https://github.com/python/cpython).
- Capítulos: los marcadores de primer nivel del PDF; si no tiene, bloques de 10 páginas.
- Todo el texto y los títulos se escapan (`xml_text()`): un nombre o un marcador "trampa" no puede inyectar HTML.
  También se quitan los caracteres de control que a veces devuelve el OCR, que XML no admite (desde la 2.1.0).
- Contiene solo texto, sin las imágenes del original.

## Word (.docx)

Desde la 2.1.0 (`write_docx()` en el motor).

- **Formato:** Office Open XML «de transición» (ECMA-376, ISO/IEC 29500), el que guarda Word desde 2007, con el
  modo de compatibilidad 15, el de Word 2013 a Microsoft 365: Word lo abre sin «Modo de compatibilidad» y sin
  ofrecer convertirlo. Es el `.docx` más extendido: lo abren también Word 2007 y 2010, LibreOffice, Google Docs,
  Pages, WPS y OnlyOffice. No se usa el OOXML «estricto», que muchos programas no leen.
- **Sin dependencias:** escrito solo con la biblioteca estándar de [Python](https://github.com/python/cpython)
  (`zipfile` y XML), como el EPUB. La app instalable no pesa más.
- **Pensado para editar:** las líneas se unen en párrafos con `reflow()`, como en el EPUB, pero sin quitar nada: los
  números de página sueltos se quedan (`drop_page_numbers=False`), porque pueden ser parte del texto. Los
  tabuladores se conservan.
- **Estructura:** con varias páginas, cada una empieza con un título «Página N» (estilo *Título 1*), como en el
  `.md`, y sale en el panel de navegación de Word. Si el PDF tiene marcadores, los de primer nivel son *Título 1* y
  las páginas, *Título 2*. Una página vacía dice «(página sin texto)». Un archivo de una sola página (una foto, una
  captura) no lleva títulos: solo su texto.
- **Página:** A4, con los márgenes de Word en español (2,5 cm arriba y abajo, 3 cm a los lados), Calibri de
  12 puntos (LibreOffice usa Carlito, de las mismas medidas) e idioma español (España) para el corrector.
- **Privacidad:** sus propiedades solo llevan el título (el nombre del original sin extensión), el idioma, la fecha
  y «Zarzaparrilla OCR» como programa. Ni autor ni rutas. No lleva macros: un `.docx` no puede llevarlas.
- **Seguridad:** todo el texto se escapa y se quitan los caracteres de control (`xml_text()`): un texto "trampa"
  no puede romper ni cambiar el documento.
- **Descarga:** la app la sirve siempre como `application/vnd.openxmlformats-officedocument.wordprocessingml.document`
  (`DOWNLOAD_TYPES`). Sin fijarlo, Python lo toma del registro de Windows, y en un Windows sin Office salía como
  `application/octet-stream` (lo detectó el test de descargas en GitHub Actions).
- **Archivo abierto en Word:** Word bloquea el `.docx` que tiene abierto. Si se vuelve a leer su original, la app
  lo dice («No se ha podido guardar «X.docx». Si lo tienes abierto, por ejemplo en Word, ciérralo…») en lugar de
  un error genérico (`friendly_error()`).
- **Comprobado** con Word de Microsoft 365: abre sin avisos de reparación los `.docx` de un PDF con marcadores, de
  un PDF escaneado y de una imagen, en modo de compatibilidad 15, en español y con los estilos «Título 1» y
  «Título 2». Los tests validan el paquete (tipos de contenido, relaciones, XML bien formado, estilos que existen).

## Interfaz

- [Tailwind CSS](https://github.com/tailwindlabs/tailwindcss) 4.1.11 (versión para navegador), [Alpine.js](https://github.com/alpinejs/alpine) 3.14.9 y la tipografía [Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next)
  (400–800), copiados en `static/vendor/` con sus licencias.
- **Sin internet:** comprobado bloqueando todas las conexiones externas en el navegador: la página no pide nada fuera
  de la app y la tipografía, los estilos y [Alpine.js](https://github.com/alpinejs/alpine) funcionan.
- Diseño "panel de azulejos" (ver `DESIGN.md`): cada archivo es un azulejo y sus cuadraditos son las páginas.
- Las cuatro teclas de descarga (`.md`, `.txt`, `.epub`, `.docx`) van en fila si caben y, en los azulejos
  estrechos del panel de tres columnas, en un bloque de 2 × 2 (una *container query* sobre `.keys`). Con la cuarta
  tecla, en fila se salían del azulejo; el test de desbordes solo miraba la página vacía y ahora mira también un
  azulejo leído.
- Letra base de 19 px, controles de al menos 44 px, de 320 a 1440 px sin desbordes (comprobado por un test).
- Modo oscuro y claro: se abre en oscuro, sea cual sea el modo de Windows; el botón cambia al claro y la app recuerda
  la elección.
- Alto contraste de Windows (`forced-colors`): los estados se distinguen por su forma (lleno, vacío, rayado, borde
  discontinuo), no solo por el color.

## Accesibilidad

- Revisión automática con [axe](https://github.com/dequelabs/axe-core) 4.14 contra **WCAG 2.0, 2.1 y 2.2 A y AA**, en
  modo claro y oscuro: página vacía, panel con archivos leídos y con error, visor de texto abierto y pantalla de acceso
  del modo compartir. **0 fallos.**
- Recorrido completo con la tecla Tab: se llega a todos los controles en orden y el foco se ve en todos (el test
  comprueba que el contorno cambia al recibir el foco y mide al menos 2 px).
- Fallos que encontraron estos tests y se corrigieron:
  - la placa del título no mostraba el foco, porque su marco doble tapaba el contorno;
  - el nombre del archivo usaba `aria-label` en un párrafo (no permitido) y algunos lectores de pantalla podían leer
    el nombre recortado;
  - los botones `.md`, `.txt` y `.epub` no incluían su texto visible en el nombre accesible, así que no se podían
    activar por voz (WCAG 2.5.3).

## Seguridad

Todas las medidas están en [SECURITY.md](../SECURITY.md). Resumen: solo atiende a este equipo (también frente a
*DNS rebinding*); rechaza las órdenes que vengan de otras webs (CSRF); en modo compartir exige una clave de al menos
16 caracteres (o la genera), limita los intentos fallidos, no muestra rutas y bloquea el disco del anfitrión; límites
de subida; cabeceras de protección; sin inyección de órdenes ni de HTML. En GitHub: Dependabot, detección de secretos,
avisos privados de fallos y rama `main` protegida.

## Dependencias y tamaño de la instalación

| Paquete | Versión | Para qué |
|---|---|---|
| [Flask](https://github.com/pallets/flask) | 3.1.3 | Servidor local |
| [PyMuPDF](https://github.com/pymupdf/PyMuPDF) | 1.28.2 | Leer PDF y renderizar páginas |
| [pytest](https://github.com/pytest-dev/pytest) | 9.2.0 | Tests (solo desarrollo) |
| [Playwright](https://github.com/microsoft/playwright-python) | 1.65.2 | Tests en navegador (solo desarrollo) |
| [axe-playwright-python](https://github.com/pamelafox/axe-playwright-python) | 0.1.10 | Tests de accesibilidad (solo desarrollo) |

Versiones fijadas en `requirements.txt` y `requirements-dev.txt`; Dependabot propone las actualizaciones.

**Por qué [PyMuPDF](https://github.com/pymupdf/PyMuPDF) 1.28.2 y no 2.x:** la rama 2.x arrastra `onnxruntime`, `numpy`, `networkx`, `pymupdf_layout` y
otros paquetes que la app no usa. Medido en Windows con [Python](https://github.com/python/cpython) 3.14:

| Entorno de la app (`site-packages`) | Tamaño |
|---|---|
| Con [PyMuPDF](https://github.com/pymupdf/PyMuPDF) 2.2 | unos 275 MB (`onnxruntime` 54 MB, `numpy` 35 MB, `networkx` 19 MB…) |
| Con [PyMuPDF](https://github.com/pymupdf/PyMuPDF) 1.28.2 | **73 MB** |

Dependabot está configurado para no proponer [PyMuPDF](https://github.com/pymupdf/PyMuPDF) 2.x (`.github/dependabot.yml`).

## Lanzadores

- **`Abrir en Windows.bat`**: busca [Python](https://github.com/python/cpython) (`py` o `python`), crea el entorno `.venv`, instala `requirements.txt` y
  guarda una copia de ese archivo. Las siguientes veces compara la copia: si no ha cambiado, abre la app directamente;
  si ha cambiado (una versión nueva), crea el entorno de cero para que no queden paquetes antiguos. Probado en tres
  casos: instalación desde cero, actualización (sin mensajes de error) y apertura normal (arranca en unos 2 s).
- **`Abrir en WSL.bat`**: ejecuta la app con el entorno `.venv-wsl` dentro de [WSL](https://github.com/microsoft/WSL).
- Los `.bat` se guardan con saltos de línea de Windows (`.gitattributes`), o sus etiquetas podrían fallar.

## Arranque, una sola copia y cierre

Preparado en la 1.4.0 para la app instalable, que no tiene ventana negra ni carpeta donde escribir.

- **Dos formas de ejecutarse.** Desde el código, todo queda en la carpeta del proyecto, como siempre. Instalada
  (`sys.frozen`, o `ZZ_APP_MODE=1` en los tests), los datos internos van a la carpeta del usuario:
  `%LOCALAPPDATA%\Zarzaparrilla OCR` en Windows y `~/.local/share/zarzaparrilla-ocr` en Linux. Lo que se arrastra
  se guarda en `Documentos\Zarzaparrilla OCR`. La carpeta Documentos se busca de verdad: con
  `SHGetKnownFolderPath`, por si está en OneDrive, y en Linux con `user-dirs.dirs`, que da su nombre en el idioma
  del escritorio. Los errores van a `zarzaparrilla.log`, porque no hay consola.
- **Puerto 25467, en exclusiva.** Es fijo porque el navegador guarda el tema claro/oscuro por puerto. Está por
  debajo de los puertos efímeros de Windows y de Linux (desde 49152 y 32768), y si está ocupado se prueban los
  9 siguientes. Se descubrió que en Windows el servidor de Werkzeug activa `SO_REUSEADDR`, que **deja escuchar a
  dos programas en el mismo puerto a la vez**. Además, si el puerto está ocupado, Werkzeug termina el programa
  con `sys.exit`. Por eso `instancia.py` abre el puerto con `SO_EXCLUSIVEADDRUSE` y se lo pasa ya abierto (`fd=`).
- **Una sola copia.** La primera bloquea `.zz-instancia.lock` en su carpeta de datos (`msvcrt.locking` en Windows,
  `fcntl.flock` en Linux; el sistema lo suelta aunque la app se cierre de golpe) y anota su puerto en
  `.zz-instancia.json`. Una segunda copia espera a que esa responda, comprueba en `/api/status` que es esta app
  (`"app": "zarzaparrilla-ocr"`), le pasa sus archivos (`POST /api/open-files`), abre una pestaña y termina.
  Así, «Abrir con» con varios archivos a la vez acaba en una sola app.
- **«Abrir con».** Los archivos se leen como si se soltaran en la página, pero el original no se borra. Las
  carpetas se leen como con «Leer carpeta».
- **Cierre automático (solo instalada).** Cualquier petición de la página cuenta como pestaña abierta. Sin
  peticiones durante **3 minutos** y sin trabajos en cola, la app se apaga; al arrancar hay 5 minutos para que
  llegue la primera. Se descartó mantener una conexión abierta por pestaña (Server-Sent Events): el navegador
  permite solo 6 conexiones a la vez por dirección, y con varias pestañas abiertas la página se quedaría sin
  conexiones libres. El margen es de 3 minutos porque Chrome, con la pestaña en segundo plano, solo deja
  preguntar una vez por minuto.
- **Botón «Cerrar Zarzaparrilla».** Está al final de la página y no en la cabecera: a 320 px, que es también lo
  que ve alguien con la página ampliada al 400 %, el título no deja sitio para otro botón. Si la página deja
  de recibir respuesta dos veces seguidas, lo avisa con un mensaje que tapa todo lo demás (`inert`) y recibe el foco.
- **Selector de carpetas.** Ya no lanza `python -c` con tkinter, porque en la app empaquetada no existe. En
  Windows usa el diálogo de PowerShell (por su ruta completa); en Linux, `kdialog` en KDE y `zenity` en los
  demás escritorios. La app instalada no tiene ventana propia, y Windows no deja que una ventana nueva se ponga
  delante del navegador: el selector salía detrás y sin botón en la barra de tareas. Ahora va con una ventana
  dueña invisible, siempre encima y con su botón (título del selector e icono de la app). Al elegir la carpeta,
  la página empieza a leerla sin pulsar otro botón.
- **Modo de eficiencia de Windows.** Windows 11 frena los procesos sin ventana visible, como la app instalada y
  los Tesseract que lanza (desde el código, la ventana de la consola lo evitaba). Con el freno, el OCR tarda el
  triple: un PDF escaneado de 12 páginas pasa de 4,6 a 14 s. La app pide a Windows que no la frene, ni a ella
  ni a cada Tesseract (`ocr.full_speed()`, `SetProcessInformation` con `ProcessPowerThrottling`).
- **«Cancelar» al momento.** Tesseract se lanza con `Popen` y, mientras lee una página, se mira cada 0,2 s si se
  ha pulsado «Cancelar»; si es así, se corta. Antes había que esperar a que terminaran las páginas que se estaban
  leyendo (varias a la vez), y el botón no cambiaba: parecía que no hacía nada. Ahora pasa a «Cancelando…» y el
  archivo para en unas décimas de segundo.
- **Programas del sistema en Linux.** Al abrir el navegador, el explorador o el selector, se restaura el
  `LD_LIBRARY_PATH` original, que PyInstaller cambia para cargar sus propias librerías (`system_env()`).
- **Tesseract propio.** Instalada, el motor usa primero `tesseract/` y `tessdata/` de la app, aunque el sistema
  tenga otro Tesseract o un `TESSDATA_PREFIX` de otra instalación.

## Pruebas automáticas

117 tests, en unos 75 s en local (los de cerrar la app esperan a que se apague):

| Archivo | Tests | Qué comprueba |
|---|---|---|
| `tests/test_motor.py` | 17 | Nombres de salida, numeración solo cuando hace falta, reemplazo al repetir, cabecera sin rutas, EPUB válido, `.docx` válido (títulos por página, marcadores como capítulos, fiel al texto, sin autor), sin caracteres de control en el EPUB, PDF con texto sin OCR, fidelidad exacta del texto, OCR de imágenes con [Tesseract](https://github.com/tesseract-ocr/tesseract), «Cancelar» corta el Tesseract en marcha, sin el modo de eficiencia de Windows |
| `tests/test_api.py` | 15 | Subir y descargar (también el `.docx`, con su tipo), `.zip`, ver texto, leer carpetas con y sin subcarpetas, nombres repetidos, carpetas inexistentes o vacías, cancelar en cola y leyéndose, archivos no compatibles, aviso si un resultado está abierto en Word, la página no recibe rutas, solo responde en este equipo |
| `tests/test_compartir.py` | 6 | Pide la clave, clave incorrecta, sin rutas, disco del anfitrión bloqueado, quien entra no puede apagar la app, subir y descargar con clave |
| `tests/test_seguridad.py` | 19 | CSRF (otras webs no pueden subir ni dar órdenes), cabeceras, límites de tamaño y de cola, clave corta, `--dev` al compartir, `SHARE=auto`, formulario de acceso, la clave no se queda en la dirección, límite de intentos |
| `tests/test_interfaz.py` | 10 | En un navegador real: sin internet, subir/ver/descargar (`.md` y `.docx`), no compatibles, oscuro por defecto, elegir una carpeta la lee, sin desbordes de 320 a 1440 px, también dentro de un azulejo con sus cuatro teclas de descarga, modo compartir, botón «Cerrar» y aviso si la app se cierra |
| `tests/test_accesibilidad.py` | 10 | axe (WCAG 2.2 AA) en modo claro y oscuro, también el aviso de app cerrada, y recorrido con el teclado |
| `tests/test_empaquetado.py` | 17 | Autoprueba desde el código (los cuatro formatos), `--cerrar` con y sin copia abierta, «Abrir con» con los mismos formatos que lee la app y sin cambiar el programa por defecto, instalación por usuario, desinstalar sin borrar resultados, DLL de Tesseract completas, avisos de licencias y LEEME |
| `tests/test_instalada.py` | 23 | Carpetas del usuario y Documentos en cada sistema, selector de carpetas (en Windows, encima y en la barra de tareas), entorno de los programas del sistema, Tesseract e idiomas propios, versión, puerto en exclusiva y alternativo, una sola copia, «Abrir con» (archivos y carpetas), botón «Cerrar», cierre automático sin cortar un trabajo, modo instalado |

- Usan carpetas temporales (`ZZ_DATA_DIR`): nunca tocan `texto-extraido/` ni los archivos del usuario.
- Los archivos de prueba se generan al vuelo con [PyMuPDF](https://github.com/pymupdf/PyMuPDF) (texto de dominio público de *El Quijote*).
- **GitHub Actions** (`.github/workflows/tests.yml`) los ejecuta en **Windows y Ubuntu** con [Python](https://github.com/python/cpython) 3.13 en cada
  cambio de `main`, en cada pull request y en cada actualización de Dependabot. Allí no se salta ninguno: si falta
  [Tesseract](https://github.com/tesseract-ocr/tesseract) o el navegador, fallan. Solo se salta en Ubuntu el de la carpeta Documentos de Windows. El flujo tiene permisos de solo
  lectura y usa acciones fijadas a un commit.
- Resultado de la 2.1.0: **116 de 117 en Windows** (en local); se salta solo el del Tesseract de Linux, que se
  compila en el contenedor. GitHub Actions los pasa todos en Windows y Ubuntu antes de publicarla.
- Resultado de la 1.5.0: **103 de 103 en Windows** (en local), en unos 52 s.
- Resultado de la 1.4.0: **86 de 86 en Windows** (en local) y los 68 sin navegador también en Linux (Ubuntu en
  [WSL](https://github.com/microsoft/WSL), con un entorno aparte). Antes de publicarla, GitHub Actions los pasa todos en Windows y Ubuntu.

## App instalable de Windows

Desde la 1.5.0. Se compila con `python packaging/windows/compilar.py`:

1. `packaging/recursos.py`: avisos de licencias (`AVISOS_TERCEROS.txt` y `licencias/`), `LEEME.txt` y los datos
   de versión del `.exe`.
2. `packaging/windows/tesseract.py`: Tesseract 5.4.0.20240606 de UB Mannheim. Usa el instalado si es esa misma
   versión; si no (GitHub Actions), descarga su instalador, comprueba su SHA-256 y lo instala en silencio, antes
   que ningún otro Tesseract: con otro ya instalado, el instalador pregunta y se queda esperando. Los tests de ese
   flujo usan este mismo Tesseract. Copia solo
   `tesseract.exe` y las 26 DLL que carga, siguiendo sus importaciones con `pefile`, y comprueba que no falta
   ninguna. Les quita la información de depuración con `strip`: `libtesseract-5.dll` pasa de 101 a 4 MB y el
   conjunto de 116 a 22 MB, con el mismo texto y la misma confianza.
3. PyInstaller en modo carpeta (`packaging/zarzaparrilla.spec`), sin consola y sin UPX. Tesseract se copia
   después en `_internal/tesseract`: si pasara por PyInstaller, este analizaría sus DLL y las duplicaría (20 MB).
   Fuera `ssl` (la app solo habla con el propio equipo), `tkinter` y lo de los tests.
4. Autoprueba del `.exe` y medida del arranque. Después, el zip portable y el instalador de Inno Setup.

| Medida (1.5.0, Windows 11) | Resultado |
|---|---|
| Instalada | 122 MB: idiomas 38 MB, PyMuPDF 38 MB, Tesseract 22 MB, Python y el resto 24 MB |
| Instalador | 60 MB (57 MB el de GitHub Actions) |
| Zip portable | 67 MB |
| Arranque, hasta que la página responde | 0,3 s |
| Autoprueba completa | 1 s |

El instalador (`packaging/windows/instalador.iss`):
- Por usuario, sin permisos de administrador, en `%LOCALAPPDATA%\Programs\Zarzaparrilla OCR`. Con los pasos justos:
  acceso en el escritorio (opcional), instalar y abrir.
- «Abrir con» para PDF e imágenes, con `OpenWithProgids`, que no cambia el programa por defecto. Si se eligen
  varios archivos, Windows abre la app una vez por archivo y la copia única los junta todos en una.
- Antes de sustituir o borrar archivos, el instalador y el desinstalador ejecutan `Zarzaparrilla OCR.exe --cerrar`,
  que pide a la copia abierta que se cierre como el botón «Cerrar» y espera a que termine.
- Una versión más antigua encima de una más nueva pide confirmación.
- Al desinstalar se borran el programa, sus accesos, «Abrir con» y `%LOCALAPPDATA%\Zarzaparrilla OCR` (subidas
  temporales y registro de errores). Los resultados de Documentos se quedan.

`packaging/windows/probar.ps1` lo prueba todo como una persona, pero sin ventanas: instalar, autoprueba, «Abrir
con» con dos archivos a la vez (una sola app y los dos resultados), instalar encima con la app abierta, rechazar
una versión más antigua, desinstalar con la app abierta comprobando que no queda nada salvo los resultados, y la
portable sin tocar el registro. En Windows 11 (local), todo correcto y sin restos. GitHub Actions
(`.github/workflows/compilar.yml`) compila en Windows Server 2025 y pasa esta prueba en Windows Server 2022 (base
de Windows 10) y 2025 (base de Windows 11), sin Python ni Tesseract del sistema para la app.

## App instalable de Linux

Desde la 2.0.0. Se compila en un contenedor de AlmaLinux 9 (glibc 2.34) para que valga en todos los Linux con glibc
2.34 o posterior: `packaging/linux/contenedor.sh` en el PC (con podman) o el job `linux` de `compilar.yml`.
`packaging/linux/preparar-almalinux.sh` instala las herramientas y compila Python 3.14 con su biblioteca compartida
(el de AlmaLinux 9 es demasiado antiguo). Después, `packaging/linux/compilar.py`:

1. `packaging/linux/tesseract.py`: compila Tesseract 5.4.0 y Leptonica 1.84.1, las mismas versiones que el de Windows,
   desde su código fuente con la huella SHA-256 fijada. Como el de Windows: sin OpenMP, curl, libarchive ni
   herramientas de entrenamiento. Leptonica va dentro del ejecutable. Copia `tesseract` y las 10 librerías de imagen
   que carga (libpng, libjpeg, libtiff, libwebp, giflib, OpenJPEG, zlib, JBIG-KIT y Zstandard) y les pone
   `DT_RPATH=$ORIGIN`: las busca junto a él, aunque PyInstaller apunte `LD_LIBRARY_PATH` a `_internal`. Comprueba que
   no falta ninguna, que usa las suyas, que cada una tiene su aviso de licencia (`recursos.TESSERACT_LINUX`) y copia
   las licencias de sus paquetes. En AlmaLinux 9 con 32 núcleos, la compilación tarda unos 25 s, y GitHub Actions la
   guarda en caché.
2. `packaging/recursos.py` y PyInstaller con la misma receta que Windows. Las librerías de C++ (`libstdc++`,
   `libgcc_s`) no van dentro: son las del sistema, y las de AlmaLinux 9 piden algo de glibc 2.35.
3. Comprueba que del sistema solo usa glibc (como mucho la 2.34) y las librerías de C++ (como mucho GLIBCXX 3.4.29).
4. Autoprueba y medida del arranque. Después, el AppImage (runtime nuevo, sin `libfuse2`, y squashfs con zstd) y el
   .deb y el .rpm con [nfpm](https://github.com/goreleaser/nfpm). nfpm y el runtime se descargan con su huella fijada.

| Medida (2.0.0, AlmaLinux 9 en WSL) | Resultado |
|---|---|
| Instalada | 122 MB: idiomas 38 MB, PyMuPDF 53 MB, Tesseract 8 MB, Python y el resto 19 MB |
| AppImage y .deb | 62 MB |
| .rpm | 68 MB |
| Arranque, hasta que la página responde | 0,2 s |
| Autoprueba completa | 0,6 s |

Los paquetes:
- El programa va en `/opt/zarzaparrilla-ocr`, con la orden `/usr/bin/zarzaparrilla-ocr`, su entrada del menú y sus
  iconos (de 16 a 512 px y SVG). Al instalar y al desinstalar, `despues.sh` actualiza los menús y los iconos.
- Dependencias: solo glibc 2.34 y las librerías de C++, por su nombre en el .rpm, para que el mismo .rpm valga en
  AlmaLinux, Fedora y openSUSE. Recomiendan `xdg-utils` (abrir el navegador y la carpeta de resultados).
- «Abrir con» para PDF e imágenes, con `MimeType` en la entrada del menú (`Exec=zarzaparrilla-ocr %F`), sin cambiar
  el programa por defecto.
- Instalar encima con la app abierta no la corta: sigue con sus archivos hasta que se cierra.
- Al desinstalar no queda nada del programa. Los datos de trabajo del usuario (`~/.local/share/zarzaparrilla-ocr`)
  y los resultados se quedan.

`packaging/linux/probar.sh` lo prueba como una persona, pero sin navegador: instalar, autoprueba, que no falte ninguna
librería, la entrada del menú y los iconos, «Abrir con» con dos archivos a la vez (una sola app y los dos
resultados), instalar encima con la app abierta, desinstalar sin dejar nada salvo los resultados, y lo mismo con el
AppImage. GitHub Actions lo pasa con el .deb en Ubuntu 22.04, 24.04 y 26.04 y Debian 12 y 13; con el .rpm en
AlmaLinux 9 y 10, Fedora y openSUSE Tumbleweed; y con el AppImage en todas ellas y en Arch. En local (podman en WSL),
todo correcto en Ubuntu 22.04 y 26.04, Debian 12, AlmaLinux 10, Fedora, openSUSE Tumbleweed y Arch.

## Comprobaciones de que los tests detectan fallos

Para cada protección importante se rompió el código a propósito, se comprobó que los tests fallaban y se restauró:

| Se rompió… | Resultado |
|---|---|
| El modo oscuro por defecto | Falla el test del tema |
| Leer la carpeta al elegirla con «Examinar…» | Falla el test de elegir una carpeta |
| Mostrar la ventana dueña del selector de carpetas | Falla el test del selector en la barra de tareas |
| Cortar Tesseract al cancelar | Falla el test de cancelar |
| Pedir a Windows que no frene Tesseract | Falla el test de la velocidad normal |
| La tipografía local (volviendo a [Google Fonts](https://github.com/google/fonts)) | Falla el test sin internet |
| La API enviando la carpeta de resultados | Fallan los tests de "sin rutas" (normal y compartir) |
| La protección CSRF | Fallan 7 tests de seguridad |
| Los tres arreglos de accesibilidad | Fallan 4 tests de accesibilidad |
| El puerto en exclusiva (volviendo a `SO_REUSEADDR` en Windows) | Falla el test del puerto en exclusiva |
| El bloqueo de «Cerrar» al compartir | Falla el test de que quien entra no puede apagar la app |
| Un formato menos en «Abrir con» del instalador (`.gif`) | Falla el test de los mismos formatos que lee la app |
| `--cerrar` sin pedir a la copia abierta que se cierre | Falla el test de cerrar la copia abierta |
| Un formato menos en «Abrir con» de Linux (`image/gif` en el `.desktop`) | Falla el test de los mismos formatos que lee la app en Linux |
| Quitar los caracteres de control del `.docx` (`xml_text()` como `html.escape`) | Fallan los tests del `.docx` fiel al texto y del EPUB sin caracteres de control (XML mal formado) |
| Las teclas de descarga en 2 × 2 en los azulejos estrechos (sin la *container query* de `.keys`) | Falla el test de que los botones caben en el azulejo (`.docx` se sale) |
| El aviso de archivo abierto en Word (`friendly_error()`) | Falla el test del aviso al no poder guardar |
| Tesseract de Linux sin `$ORIGIN` (`patchelf --remove-rpath`) | La comprobación de la compilación se para: usa las 10 librerías del sistema |

## Verificaciones manuales

- Uso completo en el navegador con archivos de ejemplo: subida, progreso, ocre de "revisar", visor, copiar,
  descargas, leer una carpeta con subcarpetas, modo claro.
- Modo compartir con clave: se ocultan las opciones del disco y la página no muestra rutas del anfitrión.
- `Abrir en Windows.bat` desde cero, al actualizar y en uso normal; `Abrir en WSL.bat` y el botón **Examinar…**
  (selector de carpetas de Windows), comprobados por el propietario.
- El vídeo del README se reproduce dentro de la página en GitHub (comprobado por el propietario).
- `.docx` de la 2.1.0 abiertos con Word de Microsoft 365 (automatizado desde PowerShell): sin avisos de
  reparación, compatibilidad 15, idioma español y títulos con los estilos de Word; exportados a PDF para ver
  cómo quedan.
- App instalable 2.1.0, probada a mano por el propietario en Windows 11: instalada encima de la 2.0.0 por todas las
  vías, y `.docx` generados abiertos en Word de Microsoft, LibreOffice y Google Docs. Todo correcto.
- App instalable 1.5.0 (instalador y portable), probada a mano por el propietario en Windows 11: instalar,
  desinstalar, rutas con acentos, sin internet, «Examinar…», «Cancelar» y velocidad. Tras pedir a Windows que no
  frene la app, el OCR va mucho más rápido que en la primera prueba.

## Vídeo tutorial

- Grabado con Playwright (`page.screencast`) recorriendo la app real con archivos de ejemplo inventados o de dominio
  público; donde la app mostraría una ruta del equipo, sale `C:\Users\tu-nombre\...`. Desde la 1.5.0, en modo
  oscuro (con Windows en claro) y con los textos de la app instalada. El selector de carpetas de Windows no sale en
  la grabación: se simula que se elige una carpeta.
- Grabado de nuevo para la 2.1.0: los azulejos con las cuatro teclas de descarga y el cartel de descargas con el
  `.docx` (se pulsa la tecla `.docx` del libro).
- Resolución 1920×1200: la ventana mide 1920×1200 y la página se amplía al 150 %, porque la grabación captura píxeles
  CSS (un `deviceScaleFactor` de 2 no aumenta el detalle).
- Música **original**, compuesta para el proyecto con [Python](https://github.com/python/cpython) y [NumPy](https://github.com/numpy/numpy): ukelele
  sintetizado (Karplus-Strong) con los acordes Do–Sol–Lam–Fa a 112 pulsaciones, bajo, glockenspiel, maracas y palmas.
  Sin licencias de terceros.
- Montaje con [FFmpeg](https://github.com/FFmpeg/FFmpeg): H.264 en dos pasadas (~720 kbps), AAC 96 kbps, volumen
  normalizado a −18 LUFS, fundidos de entrada y salida. Resultado de la 2.1.0: 1:35, **9,2 MB** (GitHub admite
  hasta 10 MB en cuentas gratuitas).
- Subido como adjunto de GitHub: un vídeo guardado en el repositorio no se reproduce dentro del README.

## Repositorio y forma de trabajar

- Commits en español, en infinitivo y describiendo el resultado. Licencia MIT.
- Antes de hacerlo público se revisaron el código y todo el historial para que no contuvieran datos personales.
- Rama `main` protegida (no se puede borrar ni reescribir su historial); detección de secretos activada.
- Imagen de vista previa del repositorio (la que se ve al compartir el enlace), de 1280 × 640: el nombre, «Del papel
  al texto», los cuatro formatos y una captura de la app en modo claro. Rehecha para la 2.1.0 y subida a mano en
  *Settings › General › Social preview* (GitHub no deja cambiarla de otra forma).
- Las versiones se publican en [Releases](https://github.com/danimagan/zarzaparrilla-ocr/releases); los cambios de cada
  una están en [CHANGELOG.md](../CHANGELOG.md).
