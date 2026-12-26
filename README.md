# <img src="packaging/icono/zarzaparrilla.svg" alt="" width="48" height="48" align="center"> Zarzaparrilla OCR

[![Tests](https://github.com/dmgtools/zarzaparrilla-ocr/actions/workflows/tests.yml/badge.svg)](https://github.com/dmgtools/zarzaparrilla-ocr/actions/workflows/tests.yml)

> ⚠️ **Aviso: úsalo bajo tu propia responsabilidad**
>
> Este proyecto se ofrece «tal cual», sin garantías de ningún tipo. Si lo clonas, lo descargas o lo usas, la
> responsabilidad es solo tuya: en la medida en que lo permita la ley, el autor no responde de los daños, las pérdidas
> de datos ni otros problemas que pueda causar.

Saca el texto de tus PDF, fotos y capturas de pantalla, y lo guarda con el mismo nombre en cuatro formatos:
**Markdown (.md)**, **texto plano (.txt)**, **libro electrónico (.epub)** y **Word (.docx)**.

Gratis y privado: todo ocurre en tu ordenador con [Tesseract](https://github.com/tesseract-ocr/tesseract),
sin subir nada a internet, sin cuentas y sin límites.

- Arrastra uno o varios archivos (PDF, PNG, JPG, JFIF, BMP, GIF, WEBP, TIFF) y se leen en orden.
- O indica una carpeta: lee todo lo compatible y guarda los resultados en su subcarpeta `texto-extraido`.
- Los PDF con texto se leen al instante; las páginas escaneadas pasan por OCR, varias a la vez.
- El .docx se abre y se cambia en Word, LibreOffice, Google Docs o Pages.
- Los marcadores del PDF se convierten en capítulos del EPUB y en títulos del documento de Word.
- Si el texto puede tener errores, la app lo avisa en lugar de ocultarlo.
- Letra grande, modo claro y oscuro, y compatible con el modo de alto contraste de Windows.
- Lee español e inglés.
- Funciona sin internet: todo lo que necesita viene incluido.

![Zarzaparrilla OCR con cuatro archivos leídos](docs/capturas/00-portada.png)

## Descargar

Para Windows y Linux, versión 2.1.0. Elige el archivo de tu sistema: ya lleva todo dentro, no hace falta
instalar nada más y, después de descargarla, funciona sin internet.

| Tu sistema | Descarga | Tamaño |
|---|---|---|
| **Windows 10 y 11** | **[Instalador](https://github.com/dmgtools/zarzaparrilla-ocr/releases/download/v2.1.0/ZarzaparrillaOCR-2.1.0-windows-instalador.exe)** (lo más sencillo) | 57 MB |
| Windows 10 y 11, sin instalar | [Versión portable (.zip)](https://github.com/dmgtools/zarzaparrilla-ocr/releases/download/v2.1.0/ZarzaparrillaOCR-2.1.0-windows-portable.zip), también para una memoria USB | 67 MB |
| **Ubuntu, Linux Mint, Debian** | **[Paquete .deb](https://github.com/dmgtools/zarzaparrilla-ocr/releases/download/v2.1.0/ZarzaparrillaOCR-2.1.0-linux-amd64.deb)** | 62 MB |
| **Fedora, AlmaLinux, Rocky, RHEL, openSUSE** | **[Paquete .rpm](https://github.com/dmgtools/zarzaparrilla-ocr/releases/download/v2.1.0/ZarzaparrillaOCR-2.1.0-linux-x86_64.rpm)** | 68 MB |
| Cualquier Linux, también Arch y Manjaro | [AppImage](https://github.com/dmgtools/zarzaparrilla-ocr/releases/download/v2.1.0/ZarzaparrillaOCR-2.1.0-linux-x86_64.AppImage), sin instalar nada | 62 MB |

- **Windows:** 10 u 11, de 64 bits.
- **Linux:** de 64 bits (Intel o AMD) y no más antiguo que Ubuntu 22.04, Linux Mint 21, Debian 12, AlmaLinux,
  Rocky o RHEL 9, o un Fedora y un openSUSE Tumbleweed actuales.

Después, sigue los pasos de [Windows](#instalar-en-windows) o de [Linux](#instalar-en-linux). Todas las versiones,
con sus notas y las huellas para [comprobar las descargas](#comprobar-que-la-descarga-es-la-original), están en
[Releases](https://github.com/dmgtools/zarzaparrilla-ocr/releases).

## Índice

- [Descargar](#descargar)
- [Vídeo tutorial](#vídeo-tutorial)
- [Instalar en Windows](#instalar-en-windows)
- [Instalar en Linux](#instalar-en-linux)
- [Cómo se usa](#cómo-se-usa)
- [Problemas frecuentes](#problemas-frecuentes)
- [Limitaciones](#limitaciones)
- [Ideas para más adelante](#ideas-para-más-adelante)
- [Seguridad](#seguridad)
- [Para usuarios avanzados](#para-usuarios-avanzados)
- [Documentación técnica](#documentación-técnica)
- [Licencia](#licencia)

## Vídeo tutorial

Minuto y medio para ver cómo se usa: leer archivos, revisar, copiar, descargar (también para Word), leer una carpeta
y el modo claro.

https://github.com/user-attachments/assets/917f9c7e-5e0a-481b-a029-05d99ed34eb5

## Instalar en Windows

### Con el instalador

1. Descarga el **[instalador](https://github.com/dmgtools/zarzaparrilla-ocr/releases/download/v2.1.0/ZarzaparrillaOCR-2.1.0-windows-instalador.exe)**
   y ábrelo con doble clic.
2. **La primera vez, Windows puede avisar con «Windows protegió su PC».** Sale porque la app todavía no lleva firma
   digital, que cuesta dinero. Pulsa **Más información** y después **Ejecutar de todas formas**.
3. Marca si quieres un acceso en el escritorio y pulsa **Instalar**. No pide permisos de administrador. Al terminar,
   la app se abre.

Desde entonces, ábrela desde el **menú Inicio** o el escritorio: se abre en tu navegador. También puedes abrir un PDF
o una imagen con ella: clic derecho en el archivo › **Abrir con** › **Zarzaparrilla OCR**.

- **Actualizar:** descarga la versión nueva e instálala encima. Si la app está abierta, el instalador la cierra.
  Tus resultados no se tocan.
- **Desinstalar:** **Configuración › Aplicaciones › Aplicaciones instaladas › Zarzaparrilla OCR › Desinstalar**.
  Tus resultados de `Documentos\Zarzaparrilla OCR` no se borran.

### Sin instalar (versión portable)

1. Descarga la **[versión portable](https://github.com/dmgtools/zarzaparrilla-ocr/releases/download/v2.1.0/ZarzaparrillaOCR-2.1.0-windows-portable.zip)**
   y descomprímela donde quieras, también en una memoria USB.
2. Abre **`Zarzaparrilla OCR.exe`**, dentro de la carpeta. Si sale «Windows protegió su PC», haz lo mismo que con el
   instalador.

No escribe en el registro de Windows ni crea accesos directos. Para actualizarla, descomprime la versión nueva en
su lugar. Para quitarla, borra su carpeta.

## Instalar en Linux

### Ubuntu, Linux Mint y Debian (.deb)

Descarga el **[paquete .deb](https://github.com/dmgtools/zarzaparrilla-ocr/releases/download/v2.1.0/ZarzaparrillaOCR-2.1.0-linux-amd64.deb)**
y ábrelo con doble clic: se abre la tienda de aplicaciones del sistema para instalarlo. O, en una terminal, en la
carpeta donde lo has descargado:

```bash
sudo apt install ./ZarzaparrillaOCR-2.1.0-linux-amd64.deb
```

### Fedora, AlmaLinux, Rocky, RHEL y openSUSE (.rpm)

Descarga el **[paquete .rpm](https://github.com/dmgtools/zarzaparrilla-ocr/releases/download/v2.1.0/ZarzaparrillaOCR-2.1.0-linux-x86_64.rpm)**
y, en una terminal, en la carpeta donde lo has descargado:

```bash
# Fedora, AlmaLinux, Rocky y RHEL
sudo dnf install ./ZarzaparrillaOCR-2.1.0-linux-x86_64.rpm
# openSUSE
sudo zypper install --allow-unsigned-rpm ./ZarzaparrillaOCR-2.1.0-linux-x86_64.rpm
```

### Después de instalar el .deb o el .rpm

Ábrela desde el **menú de aplicaciones** (está en *Gráficos*) o con la orden `zarzaparrilla-ocr`: se abre en tu
navegador. También sale en **Abrir con** al pulsar con el botón derecho en un PDF o una imagen.

- **Actualizar:** instala el paquete nuevo encima, del mismo modo. Si la app está abierta, sigue funcionando hasta
  que la cierres; la próxima vez se abre la nueva.
- **Desinstalar:** `sudo apt remove zarzaparrilla-ocr`, `sudo dnf remove zarzaparrilla-ocr` o
  `sudo zypper remove zarzaparrilla-ocr`. Tus resultados de `Documentos/Zarzaparrilla OCR` no se borran.

### Cualquier distribución (AppImage)

El **[AppImage](https://github.com/dmgtools/zarzaparrilla-ocr/releases/download/v2.1.0/ZarzaparrillaOCR-2.1.0-linux-x86_64.AppImage)**
no se instala: es un solo archivo que se abre tal cual.

1. Dale permiso para abrirse: en sus propiedades, marca **Permitir ejecutar como programa** (o, en una terminal,
   `chmod +x ZarzaparrillaOCR-2.1.0-linux-x86_64.AppImage`).
2. Ábrelo con doble clic.

Para tenerlo en el menú de aplicaciones, usa [Gear Lever](https://flathub.org/apps/it.mijorus.gearlever). Para
actualizarlo, sustituye el archivo por el nuevo. Para quitarlo, bórralo.

### En Windows con WSL

El `.deb` también funciona en el Ubuntu de [WSL](https://github.com/microsoft/WSL). Instálalo con
`sudo apt install ./ZarzaparrillaOCR-2.1.0-linux-amd64.deb` y ábrelo con la orden `zarzaparrilla-ocr` en la terminal
de Ubuntu: se abre en el navegador de Windows. Deja la terminal abierta mientras la usas (o ábrela con
`zarzaparrilla-ocr &`).

Lo que sueltas en la página se guarda **dentro de Linux**, en `/home/tu-usuario/Zarzaparrilla OCR`, porque el
Ubuntu de WSL no tiene carpeta Documentos (si la creas, `~/Documentos`, la usará). En el Explorador de Windows está
en `\\wsl.localhost\Ubuntu\home\tu-usuario\Zarzaparrilla OCR`, y **Abrir carpeta** la abre ahí directamente. Al
leer una carpeta de Windows (`C:\...`), el resultado va, como siempre, a su subcarpeta `texto-extraido`.

## Cómo se usa

La página tiene tres partes.

![Pantalla inicial de Zarzaparrilla OCR](docs/capturas/01-inicio.png)

### 1 · Elige qué leer

- **Archivos sueltos:** arrástralos sobre el recuadro *Suelta aquí tus archivos* o pulsa **Elegir archivos**.
  Se leen en el orden en que llegan. El texto se guarda en `Documentos\Zarzaparrilla OCR` (en Linux,
  `Documentos/Zarzaparrilla OCR`); la ruta exacta aparece en la sección *Lo que conviene saber*, al final de la
  página.
- **Una carpeta entera:** marca antes **Incluir subcarpetas** si también quieres leer las carpetas que hay
  dentro. Después pulsa **Examinar…** y elige la carpeta: empieza a leerse en cuanto la eliges. También puedes
  escribir su ruta (por ejemplo `C:\Users\tu-nombre\Documents\Escaneos`) y pulsar **Leer carpeta**. El texto se guarda en una carpeta nueva `texto-extraido` dentro de la
  que has elegido, respetando las subcarpetas.

### 2 · En marcha y listos

Cada archivo es un azulejo y sus cuadraditos son las páginas, que se pintan de azul a medida que se leen.
En la franja azul de arriba ves qué archivo se está leyendo y por qué página va.

<img src="docs/capturas/02-en-marcha.png" alt="Panel con tres archivos listos, uno de ellos en ocre para revisar, y un libro escaneado leyéndose por la página 12 de 24" width="480">

| Color | Significado |
|---|---|
| Azul | Leído. |
| Gris azulado | Pendiente. |
| Ocre | Leído, pero **revísalo**: la imagen no se leía bien (letra a mano, foto borrosa o torcida). |
| Borde rojo | No se pudo leer: archivo dañado, PDF con contraseña, imagen sin texto o cancelado. |

En cada azulejo puedes:
- descargar el resultado en **.md**, **.txt**, **.epub** o **.docx**;
- pulsar **Ver** para leer el texto en la propia página y copiarlo con **Copiar todo**;
- pulsar **Cancelar** mientras está pendiente o leyéndose: para enseguida y pasa al siguiente.

Debajo del panel:
- **Descargar todo** baja un `.zip` con todos los resultados.
- **Abrir carpeta** abre en el Explorador (o en el gestor de archivos de Linux) la carpeta donde se han guardado.
- **Quitar terminados** limpia el panel; los archivos ya guardados no se borran.

### 3 · Texto

Muestra el texto del archivo que hayas abierto con **Ver**. **Copiar todo** lo copia para pegarlo donde quieras
y la **X** cierra el visor.

![Visor con el texto extraído de una receta](docs/capturas/03-texto.png)

### Dónde queda el texto y con qué nombre

- Cada original da cuatro archivos con **su mismo nombre**: `Factura 12.pdf` → `Factura 12.md`, `Factura 12.txt`,
  `Factura 12.epub` y `Factura 12.docx`.
- El `.docx` es para cambiar el texto: los renglones se unen en párrafos y, si el original tiene varias páginas,
  cada una empieza con su título «Página 1», «Página 2»…, que ves en el panel de navegación de Word.
- Si vuelves a leer el mismo original, su resultado se reemplaza.
- Solo si dos originales distintos comparten nombre (`factura.pdf` y `factura.jpg`) el segundo recibe un
  número: `factura (2).md`.
- El texto es **fiel al original**: no se resume, no se corrige y no se inventa.
- Los archivos que arrastras se copian a la app solo mientras se leen; tus originales no se tocan.

### Modo oscuro y modo claro

La app se abre en modo oscuro, como en las imágenes de este README, sea cual sea el modo de tu sistema. Si
prefieres el claro, pulsa **Modo claro** arriba a la derecha: la app recuerda tu elección.

![Zarzaparrilla OCR en modo claro, con cuatro archivos leídos](docs/capturas/04-modo-claro.png)

### Cerrar la app

Pulsa **Cerrar Zarzaparrilla**, al final de la página. Si cierras todas sus pestañas, la app también se cierra sola a
los pocos minutos, pero nunca a mitad de un trabajo. Abrirla otra vez mientras está abierta solo abre otra pestaña:
nunca hay dos a la vez.

## Problemas frecuentes

- **«Windows protegió su PC».** Sale porque la app todavía no lleva firma digital. Pulsa **Más información** y
  después **Ejecutar de todas formas**.
- **El antivirus la bloquea o la pone en cuarentena.** A veces confunden con un virus los programas hechos con
  [PyInstaller](https://github.com/pyinstaller/pyinstaller), como esta app. Descárgala solo desde aquí,
  [comprueba que es la original](#comprobar-que-la-descarga-es-la-original) y, si te sigue pasando, abre un
  [issue](https://github.com/dmgtools/zarzaparrilla-ocr/issues) para avisar al fabricante del antivirus.
- **El AppImage no se abre.** Comprueba que le has dado permiso para ejecutarse (paso 1). Si aun así no se abre, a
  tu sistema le falta FUSE: ábrelo desde una terminal añadiendo `--appimage-extract-and-run` al final de la orden.
- **«Zarzaparrilla OCR ya está abierta, pero no responde».** Se ha quedado colgada una copia anterior. Reinicia el
  ordenador y vuelve a abrirla.
- **El navegador no se abre solo.** Entra a mano en http://127.0.0.1:25467 o, si ese número estaba ocupado, en la
  dirección que aparece en la ventana negra o en la terminal (desde el código).
- **Al abrirla otra vez, no arranca otra.** Es a propósito: solo puede haber una abierta. Abrirla de nuevo abre otra
  pestaña de la que ya está en marcha.
- **Otro programa usa el puerto 25467.** La app usa sola el siguiente libre.
- **«No encuentro esa carpeta».** Escribe la ruta completa (`C:\...` en Windows, `/home/...` en Linux) o usa
  **Examinar…**.
- **«Examinar…» no abre nada en Linux.** Usa el selector de carpetas del escritorio: `kdialog` en KDE y `zenity` en
  GNOME y casi todos los demás (suelen venir instalados). Si no hay ninguno, escribe la ruta de la carpeta a mano.
- **«El PDF está protegido con contraseña».** Quita la contraseña del PDF y vuelve a intentarlo.
- **«No se ha podido guardar…» al volver a leer un archivo.** Tienes abierto su resultado, casi siempre el .docx
  en Word, que no deja cambiarlo mientras está abierto. Ciérralo y vuelve a leer el archivo.
- **Sale en ocre o con errores.** Prueba con una foto más nítida, recta y con buena luz, o con un escaneo de
  más resolución.
- **La app no se ve desde otro dispositivo de casa.** Es a propósito: solo responde en el propio equipo.
  Para compartirla, usa el [modo compartir](docs/USUARIOS-AVANZADOS.md#compartir-la-app-con-otra-persona).
- **Algo falla y quieres avisar.** La app instalada anota sus errores en `zarzaparrilla.log`, en
  `%LOCALAPPDATA%\Zarzaparrilla OCR` (Windows) o en `~/.local/share/zarzaparrilla-ocr` (Linux). Adjúntalo al abrir
  un [issue](https://github.com/dmgtools/zarzaparrilla-ocr/issues).

Si la usas desde el código, mira también sus [problemas frecuentes](docs/USUARIOS-AVANZADOS.md#problemas-frecuentes-desde-el-código).

## Limitaciones

- La letra manuscrita y las fotos muy malas se leen mal; la app lo avisa.
- El EPUB y el .docx contienen solo el texto: sin las imágenes, las tablas ni el formato del original (negritas,
  columnas, tipos de letra).
- Lee español e inglés. Para otros idiomas, usa la app [desde el código](docs/USUARIOS-AVANZADOS.md):
  añade sus modelos de [tessdata_best](https://github.com/tesseract-ocr/tessdata_best) a `tessdata/` y usa `--lang`
  en la terminal.
- La app instalable es para ordenadores de 64 bits con procesador Intel o AMD. En macOS, o en Linux con procesador
  ARM, úsala [desde el código](docs/USUARIOS-AVANZADOS.md#en-linux-o-macos).

## Ideas para más adelante

Sin fecha:

- Un botón **Buscar actualizaciones**, que solo se conecte a internet al pulsarlo.
- **Sacar el texto** directamente desde el menú del botón derecho del Explorador y de los gestores de archivos de
  Linux.
- Firma digital en Windows, para que no salga el aviso «Windows protegió su PC».
- Linux con procesador ARM, Flatpak y macOS.

¿Tienes una idea o has encontrado un fallo? Abre un [issue](https://github.com/dmgtools/zarzaparrilla-ocr/issues)
(los fallos de seguridad, de forma privada como explica [SECURITY.md](SECURITY.md)).

## Seguridad

La app solo atiende a tu propio equipo y rechaza las órdenes que lleguen desde otras webs. Las medidas de
protección, las recomendaciones para compartirla y cómo avisar de un fallo de forma privada están en
[SECURITY.md](SECURITY.md).

### Comprobar que la descarga es la original

Cada archivo de [Releases](https://github.com/dmgtools/zarzaparrilla-ocr/releases) lo compila GitHub a partir del
código publicado. Su huella está en `SHA256SUMS.txt`, en la misma Release. Descarga ese archivo junto al tuyo y
compara:

```bash
# Linux, en la carpeta donde están los dos
sha256sum -c SHA256SUMS.txt --ignore-missing
```

```powershell
# Windows (PowerShell): compara el resultado con la línea de tu archivo en SHA256SUMS.txt
Get-FileHash .\ZarzaparrillaOCR-2.1.0-windows-instalador.exe
```

Cada archivo lleva también una [atestación de procedencia](https://github.com/dmgtools/zarzaparrilla-ocr/attestations),
que demuestra que salió de la compilación de GitHub. Con [GitHub CLI](https://github.com/cli/cli):
`gh attestation verify ARCHIVO --repo dmgtools/zarzaparrilla-ocr`. Las versiones hasta la 2.1.0 se publicaron en otra
cuenta: para ellas, `gh attestation verify ARCHIVO --owner danimagan`.

## Para usuarios avanzados

¿Quieres usarla sin instalarla, desde su código, con tu propio [Python](https://github.com/python/cpython) y
[Tesseract](https://github.com/tesseract-ocr/tesseract)? Así funciona además en macOS y en Linux con procesador ARM,
y puedes usar el motor de OCR desde la terminal o con [Claude Code](https://github.com/anthropics/claude-code),
compartir la app con otra persona a través de internet, añadir idiomas, pasar los tests o compilar tú mismo la app
instalable.

Todo eso está en **[Zarzaparrilla OCR para usuarios avanzados](docs/USUARIOS-AVANZADOS.md)**.

## Documentación técnica

- **[Para usuarios avanzados](docs/USUARIOS-AVANZADOS.md):** usarla desde el código, la terminal, Claude Code, el
  modo compartir, los tests, cómo se compila y la estructura del proyecto.
- **[Notas técnicas](docs/NOTAS-TECNICAS.md):** arquitectura, parámetros del motor de OCR, decisiones (por ejemplo,
  por qué [PyMuPDF](https://github.com/pymupdf/PyMuPDF) 1.28 y no 2.x), cómo se compila la app instalable, mediciones,
  la lista completa de pruebas automáticas y manuales con sus resultados, y cómo se hizo el vídeo tutorial.
- **[Registro de cambios](CHANGELOG.md):** qué cambió en cada versión.
- **[Seguridad](SECURITY.md):** todas las medidas de protección.
- **[Sistema de diseño](DESIGN.md)** y **[contexto de producto](PRODUCT.md)**.

## Licencia

[MIT](LICENSE). Los modelos de idioma de `tessdata/` son de [Tesseract](https://github.com/tesseract-ocr/tesseract) y tienen su propia licencia (Apache 2.0).
[Tailwind CSS](https://github.com/tailwindlabs/tailwindcss) y [Alpine.js](https://github.com/alpinejs/alpine) (MIT) y la tipografía [Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next) (SIL OFL 1.1) incluyen sus licencias
en `static/vendor/`.

La app instalable lleva dentro [PyMuPDF](https://github.com/pymupdf/PyMuPDF), con licencia GNU AGPL 3.0, así que,
en conjunto, se distribuye en las condiciones de la AGPL 3.0: el código completo de cada versión está en este
repositorio. La lista de todo lo que lleva dentro, con sus licencias, va con la app en `AVISOS_TERCEROS.txt`.
