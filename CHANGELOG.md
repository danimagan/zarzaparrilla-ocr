# Registro de cambios

Cambios de cada versión de Zarzaparrilla OCR. Las descargas están en
[Releases](https://github.com/danimagan/zarzaparrilla-ocr/releases) y los detalles técnicos en
[docs/NOTAS-TECNICAS.md](docs/NOTAS-TECNICAS.md).

## 2.1.0

Llega el formato de Word: cada archivo da ahora cuatro resultados.

- Nuevo **.docx**, con el mismo nombre que el original, para cambiar el texto en Word, LibreOffice, Google Docs o
  Pages. Es el formato de Word más extendido (el de siempre, desde Word 2007) y Word 2013 a Microsoft 365 lo
  abren sin «Modo de compatibilidad».
- Los renglones se unen en párrafos, sin quitar nada. Si el original tiene varias páginas, cada una empieza con su
  título «Página N», que sale en el panel de navegación de Word, y los marcadores del PDF se convierten en
  capítulos. Va en A4, con letra de 12 puntos y el corrector en español.
- Botón **.docx** en cada azulejo; **Descargar todo** también lo incluye. En los azulejos estrechos, las cuatro
  teclas de descarga se colocan en un bloque de 2 × 2 para que no se salgan.
- Si vuelves a leer un archivo con su .docx abierto en Word, la app te dice que lo cierres, en lugar de un error
  genérico.
- Más robusto: un carácter de control suelto en el texto leído ya no puede estropear el EPUB.
- Desde el código: `--format docx` en el motor de OCR; `--format all` guarda los cuatro.

## 2.0.0

La app instalable, para Windows y Linux a la vez. Llega Linux (64 bits, Intel/AMD); la de Windows es la misma
app que la 1.5.0, sin cambios. Desde esta versión, cada versión sale para los dos sistemas.

- README nuevo, pensado para quien solo quiere instalarla: arriba, las descargas directas de cada sistema y
  cómo instalar, actualizar y desinstalar; al final, todo lo de usarla desde el código, para usuarios avanzados.

- `.deb` (`ZarzaparrillaOCR-2.0.0-linux-amd64.deb`) para Ubuntu 22.04 o posterior, Linux Mint 21 o posterior y
  Debian 12 y 13.
- `.rpm` (`ZarzaparrillaOCR-2.0.0-linux-x86_64.rpm`) para Fedora, AlmaLinux, Rocky y RHEL 9 y 10, y openSUSE.
- AppImage (`ZarzaparrillaOCR-2.0.0-linux-x86_64.AppImage`) para cualquier distribución, también Arch y Manjaro,
  sin instalar nada.
- Llevan dentro [Python](https://github.com/python/cpython), [Tesseract](https://github.com/tesseract-ocr/tesseract) 5.4.0 y los idiomas: no hace falta instalar nada más ni tener internet.
  Es la misma versión de Tesseract que la de Windows, así que el texto sale igual.
- El .deb y el .rpm la ponen en el menú de aplicaciones, con su icono, y en «Abrir con» de los PDF y las
  imágenes, sin cambiar el programa predeterminado. Se desinstalan con el gestor de paquetes, sin tocar los
  resultados.
- Lo que se suelta en la página se guarda en `Documentos/Zarzaparrilla OCR`, en la carpeta de documentos del
  escritorio, también si tiene otro nombre.
- Si la app instalada no puede arrancar, lo avisa con una ventana del escritorio.
- Instalar una versión nueva con la app abierta no la corta: sigue hasta que se cierra.
- La Release lleva a la vez Windows y Linux, y solo se publica si todo funciona en los dos.

## 1.5.0

Primera versión instalable para Windows 10 y 11.

- Instalador (`ZarzaparrillaOCR-1.5.0-windows-instalador.exe`): no pide permisos de administrador, está en español
  y crea un acceso en el menú Inicio y, si se quiere, en el escritorio. Aparece en «Aplicaciones instaladas» y se
  desinstala desde ahí sin tocar los resultados.
- Versión portable (`.zip`): sin instalar nada, también desde una memoria USB.
- Llevan dentro [Python](https://github.com/python/cpython), [Tesseract](https://github.com/tesseract-ocr/tesseract) 5.4 y los idiomas: no hace falta instalar nada más ni tener internet.
- «Abrir con» para PDF e imágenes: el archivo se añade a la app abierta, o la abre.
- Instalar una versión nueva encima cierra la app abierta y la sustituye.
- Si la app instalada no puede arrancar, lo avisa con una ventana.
- La app se abre en modo oscuro, sea cual sea el modo de Windows. El botón de arriba a la derecha cambia al claro,
  y la app recuerda la elección.
- «Examinar…»: el selector de carpetas sale delante del navegador y con su botón en la barra de tareas, y la
  carpeta elegida empieza a leerse sin pulsar «Leer carpeta». «Incluir subcarpetas» está ahora antes.
- Más rápida en Windows: la app pide a Windows que no la frene con el «modo de eficiencia», que hacía que el OCR
  tardara hasta el triple en la app instalada.
- «Cancelar» para el archivo al momento y, mientras tanto, el botón dice «Cancelando…».
- `python app.py --autoprueba` comprueba que la app tiene todo lo que necesita y que lee una imagen y un PDF escaneado.

## 1.4.0

Primer paso hacia la app instalable para Windows y Linux. Desde el código se usa igual que antes.

- Una sola copia abierta: si se abre otra vez, solo abre otra pestaña de la que ya está en marcha.
- `python app.py ARCHIVO…` añade esos archivos a la cola, también si la app ya estaba abierta. Será el «Abrir con»
  de la app instalada.
- Puerto propio y poco usado, el 25467, en lugar del 5000. Si está ocupado, usa el siguiente libre.
- Botón «Cerrar Zarzaparrilla» y número de versión al final de la página. Si la app se cierra, la página lo avisa.
- Linux: el botón «Examinar…» abre el selector de carpetas del escritorio (kdialog o zenity), y «Abrir carpeta»
  funciona.
- Corregido: en Windows, otro programa podía escuchar en el mismo puerto que la app a la vez.

## 1.3.2

- Tests de accesibilidad con axe (WCAG 2.2 AA) en modo claro y oscuro, y recorrido completo con el teclado.
- Corregido: la placa del título no mostraba el foco del teclado.
- Corregido: el nombre de cada archivo se anunciaba mal en algunos lectores de pantalla.
- Corregido: los botones `.md`, `.txt` y `.epub` no se podían activar por voz.
- Notas técnicas (`docs/NOTAS-TECNICAS.md`), este registro de cambios y la hoja de ruta en el README.

## 1.3.1

- Instalación mucho más ligera: [PyMuPDF](https://github.com/pymupdf/PyMuPDF) 1.28.2 en lugar de 2.2 (entorno de 73 MB en vez de unos 275 MB).
- `Abrir en Windows.bat` detecta cuándo cambian los paquetes al actualizar y prepara de nuevo el entorno.
- Tests automáticos en GitHub Actions, en Windows y Ubuntu.
- Dependabot no propone [PyMuPDF](https://github.com/pymupdf/PyMuPDF) 2.x.

## 1.3.0

- Seguridad: la app rechaza las órdenes enviadas desde otras webs (CSRF).
- Modo compartir: clave de al menos 16 caracteres o `SHARE=auto`, límite de intentos fallidos, clave por formulario y
  nunca junto con `--dev`.
- Límites de tamaño de subida y de archivos en cola; cabeceras de protección.
- Versiones de las dependencias fijadas, Dependabot, detección de secretos y `SECURITY.md`.
- Vídeo tutorial reproducible dentro del README, en 1920×1200 y con música original.

## 1.2.0

- El modo claro u oscuro sigue en directo al de Windows hasta que se elige uno.
- Primeros 33 tests automáticos (motor, app, modo compartir y página en un navegador real).
- Primer vídeo tutorial.

## 1.1.1

- Modo compartir: se ocultan las opciones que no se pueden usar y la página ya no recibe rutas del ordenador anfitrión.
- Corregido "1 listos" → "1 listo".
- Las librerías y herramientas de terceros enlazan con su repositorio de GitHub.

## 1.1.0

- Funciona sin internet: [Tailwind](https://github.com/tailwindlabs/tailwindcss), [Alpine.js](https://github.com/alpinejs/alpine) y la tipografía vienen incluidos.
- Nuevo `Abrir en Windows.bat` (sin [WSL](https://github.com/microsoft/WSL)); el lanzador de [WSL](https://github.com/microsoft/WSL) pasa a llamarse `Abrir en WSL.bat`.
- README con capturas de pantalla.

## 1.0.0

Primera versión pública:

- Saca el texto de PDF e imágenes (PNG, JPG, JFIF, BMP, GIF, WEBP, TIFF) con [Tesseract](https://github.com/tesseract-ocr/tesseract) y lo guarda en `.md`, `.txt`
  y `.epub` con el mismo nombre que el original.
- Archivos sueltos o carpetas enteras (con subcarpetas); los PDF con texto se leen al instante y las páginas escaneadas
  pasan por OCR en paralelo; los marcadores del PDF se convierten en capítulos del EPUB.
- Aviso de confianza baja, cancelar, ver y copiar el texto, descargar todo en `.zip`.
- Modo claro y oscuro, alto contraste, letra grande, de 320 a 1440 px.
- Modo compartir por un túnel con clave.
- Licencia MIT.
