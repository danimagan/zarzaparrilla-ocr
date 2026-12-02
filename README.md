# Zarzaparrilla OCR

[![Tests](https://github.com/danimagan/zarzaparrilla-ocr/actions/workflows/tests.yml/badge.svg)](https://github.com/danimagan/zarzaparrilla-ocr/actions/workflows/tests.yml)

Saca el texto de tus PDF, fotos y capturas de pantalla, y lo guarda con el mismo nombre en tres formatos:
**Markdown (.md)**, **texto plano (.txt)** y **libro electrónico (.epub)**.

Gratis y privado: todo ocurre en tu ordenador con [Tesseract](https://github.com/tesseract-ocr/tesseract),
sin subir nada a internet, sin cuentas y sin límites.

- Arrastra uno o varios archivos (PDF, PNG, JPG, JFIF, BMP, GIF, WEBP, TIFF) y se leen en orden.
- O indica una carpeta: lee todo lo compatible y guarda los resultados en su subcarpeta `texto-extraido`.
- Los PDF con texto se leen al instante; las páginas escaneadas pasan por OCR, varias a la vez.
- Los marcadores del PDF se convierten en capítulos del EPUB.
- Si el texto puede tener errores, la app lo avisa en lugar de ocultarlo.
- Letra grande, modo claro y oscuro, y compatible con el modo de alto contraste de Windows.
- Lee español e inglés.
- Funciona sin internet: todo lo que necesita viene incluido.

![Zarzaparrilla OCR con cuatro archivos leídos](docs/capturas/00-portada.png)

## Descargar

Para Windows y Linux, versión 2.0.0. Elige el archivo de tu sistema: ya lleva todo dentro, no hace falta
instalar nada más y, después de descargarla, funciona sin internet.

| Tu sistema | Descarga | Tamaño |
|---|---|---|
| **Windows 10 y 11** | **[Instalador](https://github.com/danimagan/zarzaparrilla-ocr/releases/download/v2.0.0/ZarzaparrillaOCR-2.0.0-windows-instalador.exe)** (lo más sencillo) | 57 MB |
| Windows 10 y 11, sin instalar | [Versión portable (.zip)](https://github.com/danimagan/zarzaparrilla-ocr/releases/download/v2.0.0/ZarzaparrillaOCR-2.0.0-windows-portable.zip), también para una memoria USB | 67 MB |
| **Ubuntu, Linux Mint, Debian** | **[Paquete .deb](https://github.com/danimagan/zarzaparrilla-ocr/releases/download/v2.0.0/ZarzaparrillaOCR-2.0.0-linux-amd64.deb)** | 62 MB |
| **Fedora, AlmaLinux, Rocky, RHEL, openSUSE** | **[Paquete .rpm](https://github.com/danimagan/zarzaparrilla-ocr/releases/download/v2.0.0/ZarzaparrillaOCR-2.0.0-linux-x86_64.rpm)** | 68 MB |
| Cualquier Linux, también Arch y Manjaro | [AppImage](https://github.com/danimagan/zarzaparrilla-ocr/releases/download/v2.0.0/ZarzaparrillaOCR-2.0.0-linux-x86_64.AppImage), sin instalar nada | 62 MB |

- **Windows:** 10 u 11, de 64 bits.
- **Linux:** de 64 bits (Intel o AMD) y no más antiguo que Ubuntu 22.04, Linux Mint 21, Debian 12, AlmaLinux,
  Rocky o RHEL 9, o un Fedora y un openSUSE Tumbleweed actuales.

Después, sigue los pasos de [Windows](#instalar-en-windows) o de [Linux](#instalar-en-linux). Todas las versiones,
con sus notas y las huellas para [comprobar las descargas](#comprobar-que-la-descarga-es-la-original), están en
[Releases](https://github.com/danimagan/zarzaparrilla-ocr/releases).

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
- [Para usuarios avanzados: usarla desde el código](#para-usuarios-avanzados-usarla-desde-el-código)
- [Documentación técnica](#documentación-técnica)
- [Licencia](#licencia)

## Vídeo tutorial

Minuto y medio para ver cómo se usa: leer archivos, revisar, copiar, descargar, leer una carpeta y el modo claro.

https://github.com/user-attachments/assets/8c6f5361-8030-4adc-970a-ba6b366654a9

## Instalar en Windows

### Con el instalador

1. Descarga el **[instalador](https://github.com/danimagan/zarzaparrilla-ocr/releases/download/v2.0.0/ZarzaparrillaOCR-2.0.0-windows-instalador.exe)**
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

1. Descarga la **[versión portable](https://github.com/danimagan/zarzaparrilla-ocr/releases/download/v2.0.0/ZarzaparrillaOCR-2.0.0-windows-portable.zip)**
   y descomprímela donde quieras, también en una memoria USB.
2. Abre **`Zarzaparrilla OCR.exe`**, dentro de la carpeta. Si sale «Windows protegió su PC», haz lo mismo que con el
   instalador.

No escribe en el registro de Windows ni crea accesos directos. Para actualizarla, descomprime la versión nueva en
su lugar. Para quitarla, borra su carpeta.

## Instalar en Linux

### Ubuntu, Linux Mint y Debian (.deb)

Descarga el **[paquete .deb](https://github.com/danimagan/zarzaparrilla-ocr/releases/download/v2.0.0/ZarzaparrillaOCR-2.0.0-linux-amd64.deb)**
y ábrelo con doble clic: se abre la tienda de aplicaciones del sistema para instalarlo. O, en una terminal, en la
carpeta donde lo has descargado:

```bash
sudo apt install ./ZarzaparrillaOCR-2.0.0-linux-amd64.deb
```

### Fedora, AlmaLinux, Rocky, RHEL y openSUSE (.rpm)

Descarga el **[paquete .rpm](https://github.com/danimagan/zarzaparrilla-ocr/releases/download/v2.0.0/ZarzaparrillaOCR-2.0.0-linux-x86_64.rpm)**
y, en una terminal, en la carpeta donde lo has descargado:

```bash
# Fedora, AlmaLinux, Rocky y RHEL
sudo dnf install ./ZarzaparrillaOCR-2.0.0-linux-x86_64.rpm
# openSUSE
sudo zypper install --allow-unsigned-rpm ./ZarzaparrillaOCR-2.0.0-linux-x86_64.rpm
```

### Después de instalar el .deb o el .rpm

Ábrela desde el **menú de aplicaciones** (está en *Gráficos*) o con la orden `zarzaparrilla-ocr`: se abre en tu
navegador. También sale en **Abrir con** al pulsar con el botón derecho en un PDF o una imagen.

- **Actualizar:** instala el paquete nuevo encima, del mismo modo. Si la app está abierta, sigue funcionando hasta
  que la cierres; la próxima vez se abre la nueva.
- **Desinstalar:** `sudo apt remove zarzaparrilla-ocr`, `sudo dnf remove zarzaparrilla-ocr` o
  `sudo zypper remove zarzaparrilla-ocr`. Tus resultados de `Documentos/Zarzaparrilla OCR` no se borran.

### Cualquier distribución (AppImage)

El **[AppImage](https://github.com/danimagan/zarzaparrilla-ocr/releases/download/v2.0.0/ZarzaparrillaOCR-2.0.0-linux-x86_64.AppImage)**
no se instala: es un solo archivo que se abre tal cual.

1. Dale permiso para abrirse: en sus propiedades, marca **Permitir ejecutar como programa** (o, en una terminal,
   `chmod +x ZarzaparrillaOCR-2.0.0-linux-x86_64.AppImage`).
2. Ábrelo con doble clic.

Para tenerlo en el menú de aplicaciones, usa [Gear Lever](https://flathub.org/apps/it.mijorus.gearlever). Para
actualizarlo, sustituye el archivo por el nuevo. Para quitarlo, bórralo.

### En Windows con WSL

El `.deb` también funciona en el Ubuntu de [WSL](https://github.com/microsoft/WSL). Instálalo con
`sudo apt install ./ZarzaparrillaOCR-2.0.0-linux-amd64.deb` y ábrelo con la orden `zarzaparrilla-ocr` en la terminal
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
- descargar el resultado en **.md**, **.txt** o **.epub**;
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

- Cada original da tres archivos con **su mismo nombre**: `Factura 12.pdf` → `Factura 12.md`, `Factura 12.txt`
  y `Factura 12.epub`.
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
  [issue](https://github.com/danimagan/zarzaparrilla-ocr/issues) para avisar al fabricante del antivirus.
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
- **Sale en ocre o con errores.** Prueba con una foto más nítida, recta y con buena luz, o con un escaneo de
  más resolución.
- **La app no se ve desde otro dispositivo de casa.** Es a propósito: solo responde en el propio equipo.
  Para compartirla, usa el [modo compartir](#compartir-la-app-con-otra-persona).
- **Algo falla y quieres avisar.** La app instalada anota sus errores en `zarzaparrilla.log`, en
  `%LOCALAPPDATA%\Zarzaparrilla OCR` (Windows) o en `~/.local/share/zarzaparrilla-ocr` (Linux). Adjúntalo al abrir
  un [issue](https://github.com/danimagan/zarzaparrilla-ocr/issues).

Si la usas desde el código, mira también sus [problemas frecuentes](#problemas-frecuentes-desde-el-código).

## Limitaciones

- La letra manuscrita y las fotos muy malas se leen mal; la app lo avisa.
- El EPUB contiene solo texto, sin las imágenes del original.
- Lee español e inglés. Para otros idiomas, usa la app [desde el código](#para-usuarios-avanzados-usarla-desde-el-código):
  añade sus modelos de [tessdata_best](https://github.com/tesseract-ocr/tessdata_best) a `tessdata/` y usa `--lang`
  en la terminal.
- La app instalable es para ordenadores de 64 bits con procesador Intel o AMD. En macOS, o en Linux con procesador
  ARM, úsala [desde el código](#en-linux-o-macos).

## Ideas para más adelante

Sin fecha:

- Un botón **Buscar actualizaciones**, que solo se conecte a internet al pulsarlo.
- **Sacar el texto** directamente desde el menú del botón derecho del Explorador y de los gestores de archivos de
  Linux.
- Firma digital en Windows, para que no salga el aviso «Windows protegió su PC».
- Linux con procesador ARM, Flatpak y macOS.

¿Tienes una idea o has encontrado un fallo? Abre un [issue](https://github.com/danimagan/zarzaparrilla-ocr/issues)
(los fallos de seguridad, de forma privada como explica [SECURITY.md](SECURITY.md)).

## Seguridad

La app solo atiende a tu propio equipo y rechaza las órdenes que lleguen desde otras webs. Las medidas de
protección, las recomendaciones para compartirla y cómo avisar de un fallo de forma privada están en
[SECURITY.md](SECURITY.md).

### Comprobar que la descarga es la original

Cada archivo de [Releases](https://github.com/danimagan/zarzaparrilla-ocr/releases) lo compila GitHub a partir del
código publicado. Su huella está en `SHA256SUMS.txt`, en la misma Release. Descarga ese archivo junto al tuyo y
compara:

```bash
# Linux, en la carpeta donde están los dos
sha256sum -c SHA256SUMS.txt --ignore-missing
```

```powershell
# Windows (PowerShell): compara el resultado con la línea de tu archivo en SHA256SUMS.txt
Get-FileHash .\ZarzaparrillaOCR-2.0.0-windows-instalador.exe
```

Cada archivo lleva también una [atestación de procedencia](https://github.com/danimagan/zarzaparrilla-ocr/attestations),
que demuestra que salió de la compilación de GitHub. Con [GitHub CLI](https://github.com/cli/cli):
`gh attestation verify ARCHIVO --repo danimagan/zarzaparrilla-ocr`.

## Para usuarios avanzados: usarla desde el código

También puedes usarla sin instalarla, desde su código, con tu propio [Python](https://github.com/python/cpython) y
[Tesseract](https://github.com/tesseract-ocr/tesseract). Así funciona además en macOS y en Linux con procesador ARM, y
puedes usar el motor de OCR desde la terminal o con [Claude Code](https://github.com/anthropics/claude-code),
compartir la app, añadir idiomas o modificarla.

Desde el código, lo que arrastras se guarda en la carpeta `texto-extraido` de la propia app, en lugar de en
Documentos.

- [Qué necesitas](#qué-necesitas)
- [En Windows (la más sencilla)](#en-windows-la-más-sencilla)
- [En Windows con WSL](#en-windows-con-wsl)
- [En Linux o macOS](#en-linux-o-macos)
- [Actualizar a una versión nueva](#actualizar-a-una-versión-nueva)
- [Compartir la app con otra persona](#compartir-la-app-con-otra-persona)
- [Usarla desde la terminal](#usarla-desde-la-terminal)
- [Usarla con Claude Code](#usarla-con-claude-code)
- [Tests](#tests)
- [Compilar la app instalable](#compilar-la-app-instalable)
- [Problemas frecuentes desde el código](#problemas-frecuentes-desde-el-código)
- [Estructura del proyecto](#estructura-del-proyecto)

### Qué necesitas

- **[Python](https://github.com/python/cpython) 3** con los paquetes `flask` y `pymupdf`.
- **[Tesseract](https://github.com/tesseract-ocr/tesseract) OCR**, el programa que lee el texto de las imágenes.
- Un navegador web.

Solo hace falta internet para instalarlo. Después, la app funciona sin conexión: la tipografía, los estilos
y los scripts de la página están en `static/vendor/`.

Los modelos de idioma de [Tesseract](https://github.com/tesseract-ocr/tesseract) (español, inglés y detección de orientación, versión *best*) ya vienen
en la carpeta `tessdata/`: no hace falta descargarlos.

Para descargar el proyecto, entra en [Releases](../../releases), descarga **Source code (zip)** de la última
versión y descomprímelo en una carpeta, por ejemplo `Documentos\zarzaparrilla-ocr`. Si usas [git](https://github.com/git/git):

```bash
git clone https://github.com/danimagan/zarzaparrilla-ocr.git
```

### En Windows (la más sencilla)

1. **Instala [Python](https://github.com/python/cpython)** desde [python.org](https://www.python.org/downloads/). En el instalador, marca
   *Add python.exe to PATH*.
2. **Instala [Tesseract](https://github.com/tesseract-ocr/tesseract).** Descarga el instalador de
   [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki) o, en PowerShell:

   ```powershell
   winget install UB-Mannheim.TesseractOCR
   ```

   La app lo encuentra sola en `C:\Program Files\Tesseract-OCR`. No hace falta añadir idiomas: el español y
   el inglés ya vienen con el proyecto.

3. **Ábrela** con doble clic en **`Abrir en Windows.bat`**, en la carpeta del proyecto. La primera vez tarda
   un poco más: crea un entorno de [Python](https://github.com/python/cpython) en la carpeta `.venv` e instala [Flask](https://github.com/pallets/flask) y [PyMuPDF](https://github.com/pymupdf/PyMuPDF) (necesita internet).
   Las siguientes veces se abre al momento, sin conexión.

   Se abre una ventana negra y, enseguida, la app en tu navegador en http://127.0.0.1:25467.
   Para apagarla, pulsa **Cerrar Zarzaparrilla** al final de la página o cierra la ventana negra.

   Si quieres, crea un acceso directo del `.bat` en el escritorio (clic derecho → *Enviar a* → *Escritorio*).

Sin el lanzador, desde PowerShell en la carpeta del proyecto:

```powershell
pip install -r requirements.txt
python app.py
```

### En Windows con [WSL](https://github.com/microsoft/WSL)

[WSL](https://github.com/microsoft/WSL) permite ejecutar Ubuntu dentro de Windows. Usa esta opción si ya trabajas con [WSL](https://github.com/microsoft/WSL).

1. **Instala [WSL](https://github.com/microsoft/WSL)**, si no lo tienes. Abre PowerShell como administrador, ejecuta lo siguiente y reinicia el equipo:

   ```powershell
   wsl --install
   ```

   Al terminar, abre **Ubuntu** desde el menú Inicio y crea tu usuario de Linux.

2. **Instala [Tesseract](https://github.com/tesseract-ocr/tesseract) y [Python](https://github.com/python/cpython)** en la terminal de Ubuntu:

   ```bash
   sudo apt-get update && sudo apt-get install -y tesseract-ocr python3-venv python3-pip
   ```

3. **Prepara la app.** Entra en la carpeta del proyecto. En [WSL](https://github.com/microsoft/WSL), el disco `C:` está en `/mnt/c`; por ejemplo,
   `C:\Users\tu-nombre\Documents\zarzaparrilla-ocr` es `/mnt/c/Users/tu-nombre/Documents/zarzaparrilla-ocr`.

   ```bash
   cd /mnt/c/Users/tu-nombre/Documents/zarzaparrilla-ocr
   python3 -m venv .venv-wsl
   .venv-wsl/bin/pip install -r requirements.txt
   ```

   El entorno tiene que llamarse `.venv-wsl` y estar dentro de la carpeta del proyecto: el lanzador lo busca ahí.

4. **Ábrela** con doble clic en **`Abrir en WSL.bat`**. Se abre una ventana negra y, enseguida, la app en tu
   navegador en http://127.0.0.1:25467. Para apagarla, pulsa **Cerrar Zarzaparrilla** al final de la página o
   cierra la ventana negra.

### En Linux o macOS

```bash
# Ubuntu / Debian
sudo apt-get install -y tesseract-ocr python3-venv python3-pip
# macOS (con Homebrew)
brew install tesseract

cd zarzaparrilla-ocr
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

El botón **Examinar…** usa el selector de carpetas del escritorio: `kdialog` en KDE y `zenity` en GNOME y casi
todos los demás (suelen venir instalados). Si no hay ninguno, escribe la ruta de la carpeta a mano.

### Actualizar a una versión nueva

1. Descarga la última versión desde [Releases](../../releases) y descomprímela **encima** de la carpeta
   que ya tienes, aceptando reemplazar los archivos. Tus resultados de `texto-extraido` no se tocan.
2. Ábrela como siempre:
   - **`Abrir en Windows.bat`** detecta si han cambiado los paquetes de [Python](https://github.com/python/cpython) y, solo entonces, prepara de
     nuevo su entorno (necesita internet esa vez).
   - **Con [WSL](https://github.com/microsoft/WSL), Linux o macOS**, vuelve a instalar los paquetes:
     `.venv-wsl/bin/pip install -r requirements.txt` (o `.venv/bin/pip ...`).

Si usas git, basta con `git pull` en la carpeta del proyecto.

### Compartir la app con otra persona

Puedes dejar que alguien use la app desde su navegador, a través de internet, sin instalar nada. La app
sigue funcionando en tu ordenador y se protege con una clave.

1. Instala un túnel como [ngrok](https://ngrok.com/download) (cuenta gratuita) o
   [cloudflared](https://github.com/cloudflare/cloudflared).
2. Arranca la app con `SHARE=auto`: la app genera una clave segura y la muestra en la ventana negra.

   ```powershell
   # Windows (PowerShell, en la carpeta del proyecto)
   $env:SHARE = 'auto'; & '.\Abrir en Windows.bat' --no-browser
   ```

   ```bash
   # WSL (terminal de Ubuntu). En Linux o macOS, usa .venv/bin/python
   SHARE=auto .venv-wsl/bin/python app.py --no-browser
   ```

   Si prefieres tu propia clave, ponla en lugar de `auto`: tiene que tener al menos 16 caracteres.

3. En otra terminal, abre el túnel hacia el puerto de la app: el 25467, o el que muestre al arrancar si ese
   estaba ocupado.

   ```bash
   ngrok http 25467
   # o bien
   cloudflared tunnel --url http://localhost:25467
   ```

4. Envía a la otra persona la dirección `https://…` que muestra el túnel y, por otro canal, la clave.
   Al entrar, la app le pide la clave en un formulario y la recuerda durante 24 horas. Tras 10 claves
   equivocadas en un minuto, deja de aceptar claves durante un minuto.

Mientras compartes:
- **Lectura de carpetas desactivada:** nadie puede leer carpetas de tu equipo ni abrir el Explorador.
  Solo se pueden subir archivos.
- **Panel compartido:** todas las personas conectadas ven el mismo panel y pueden descargar todos los
  resultados. Compártela solo con gente de confianza.
- **Para cerrar el acceso,** apaga el túnel o la app.
- **El modo desarrollo (`--dev`) no se puede usar al compartir.**

Todas las medidas de seguridad, y cómo avisar de un fallo, están en [SECURITY.md](SECURITY.md).

### Usarla desde la terminal

El motor de OCR también funciona sin la página web. En Windows, con el entorno que crea `Abrir en Windows.bat`:

```powershell
# Qué herramientas encuentra (Tesseract, idiomas, PyMuPDF…)
.venv\Scripts\python.exe .claude\skills\ocr\scripts\ocr.py --check

# Un archivo o una carpeta, en los tres formatos
.venv\Scripts\python.exe .claude\skills\ocr\scripts\ocr.py "Factura 12.pdf" --format all
.venv\Scripts\python.exe .claude\skills\ocr\scripts\ocr.py "$HOME\Documents\Escaneos" --format all
```

En [WSL](https://github.com/microsoft/WSL), desde la terminal de Ubuntu:

```bash
# Qué herramientas encuentra (Tesseract, idiomas, PyMuPDF…)
.venv-wsl/bin/python .claude/skills/ocr/scripts/ocr.py --check

# Un archivo o una carpeta, en los tres formatos
.venv-wsl/bin/python .claude/skills/ocr/scripts/ocr.py "Factura 12.pdf" --format all
.venv-wsl/bin/python .claude/skills/ocr/scripts/ocr.py /mnt/c/Users/tu-nombre/Documents/Escaneos --format all
```

En Linux o macOS, cambia `.venv-wsl/bin/python` por `.venv/bin/python`.

| Opción | Para qué sirve |
|---|---|
| `--format md\|txt\|epub\|all` | Formato de salida. Por defecto, `md`. |
| `--out-dir CARPETA` | Dónde guardar los resultados. Por defecto, `texto-extraido/` junto al original. |
| `--lang spa+eng` | Idiomas de [Tesseract](https://github.com/tesseract-ocr/tesseract). Por defecto, español e inglés. |
| `--min-conf 60` | Confianza mínima (0–100); por debajo, el archivo se marca para revisar. |
| `--searchable-pdf` | Guarda además un PDF con texto seleccionable. Necesita [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF). |
| `--check` | Solo muestra qué herramientas hay instaladas. |

Al terminar imprime un informe JSON con el resultado de cada archivo.

Opciones del servidor (`app.py`):

| Opción | Para qué sirve |
|---|---|
| `ARCHIVO…` | Añade esos archivos (o carpetas) a la cola. Si la app ya está abierta, se los pasa a ella. |
| `--no-browser` | No abre el navegador al arrancar. |
| `--dev` | Recarga la página sola al editar `static/` y el servidor al editar el código [Python](https://github.com/python/cpython). |
| `PORT=5001` (variable de entorno) | Usa exactamente ese puerto. Sin ella, la app usa el 25467 o, si está ocupado, el siguiente libre. |
| `SHARE=clave` (variable de entorno) | Modo compartir (ver arriba). |

### Usarla con [Claude Code](https://github.com/anthropics/claude-code)

El proyecto incluye la skill `ocr` para [Claude Code](https://github.com/anthropics/claude-code). Abre [Claude Code](https://github.com/anthropics/claude-code) en la
carpeta del proyecto y pídele, por ejemplo, *"saca el texto de esta captura"* o *"pasa a texto todos los PDF
de esta carpeta"*. Usa el mismo motor que la app y, si [Tesseract](https://github.com/tesseract-ocr/tesseract) no puede leer algo (letra a mano, fotos
malas), Claude lo transcribe con su visión.

### Tests

Para quien modifique el código: el proyecto tiene tests automáticos con [pytest](https://github.com/pytest-dev/pytest) y [Playwright](https://github.com/microsoft/playwright-python). Comprueban
el motor de OCR, la app (subir, leer carpetas, nombres repetidos, descargas, modo compartir), la seguridad y la
página en un navegador real (que funcione sin internet, el tema, los anchos de 320 a 1440 px). También revisan la
**accesibilidad** con [axe](https://github.com/dequelabs/axe-core) (normas WCAG 2.2 AA, en modo claro y oscuro) y que
todo se pueda usar con el teclado.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

En [WSL](https://github.com/microsoft/WSL), Linux o macOS: `.venv-wsl/bin/python -m pip install -r requirements-dev.txt` y `.venv-wsl/bin/python -m pytest`
(o `.venv/bin/...`).

- Los tests usan carpetas temporales: no tocan tus resultados de `texto-extraido`.
- Los de la página usan Chrome o Edge si están instalados. Si no hay ninguno, instala el navegador de
  [Playwright](https://github.com/microsoft/playwright-python) con `python -m playwright install chromium`.
- Sin [Tesseract](https://github.com/tesseract-ocr/tesseract), los tests que leen imágenes se saltan.
- En GitHub se ejecutan solos, en Windows y en Ubuntu, en cada cambio y en cada actualización que propone
  [Dependabot](https://github.com/dependabot) (`.github/workflows/tests.yml`). Allí no se salta ninguno.

### Compilar la app instalable

Las descargas de [Releases](../../releases) las compila y las prueba GitHub Actions (`.github/workflows/compilar.yml`)
en cada pull request que toque la app, y las publica juntas al crear una etiqueta `vX.Y.Z`. Para compilarlas en tu
equipo, con las dependencias de `requirements-build.txt`:

- **Windows** (instalador y portable; el instalador necesita [Inno Setup](https://github.com/jrsoftware/issrc) 6):

  ```powershell
  .venv\Scripts\python.exe -m pip install -r requirements-build.txt
  .venv\Scripts\python.exe packaging/windows/compilar.py
  pwsh packaging/windows/probar.ps1 -Dist dist -Python .venv\Scripts\python.exe   # instalar, usar y desinstalar
  ```

- **Linux** (.deb, .rpm y AppImage), en un contenedor de AlmaLinux 9 con [podman](https://github.com/containers/podman)
  o Docker, para que valga en todas las distribuciones admitidas:

  ```bash
  packaging/linux/contenedor.sh
  ```

Cómo se construye cada una, y qué se comprueba, está en las [notas técnicas](docs/NOTAS-TECNICAS.md).

### Problemas frecuentes desde el código

- **"Falta el lector de texto ([Tesseract](https://github.com/tesseract-ocr/tesseract))".** [Tesseract](https://github.com/tesseract-ocr/tesseract) no está instalado o la app no lo encuentra.
  Instálalo como se indica arriba y vuelve a abrir la app. Comprueba qué detecta con `ocr.py --check`.
- **`Abrir en Windows.bat` dice que no encuentra [Python](https://github.com/python/cpython).** Instálalo desde python.org marcando
  *Add python.exe to PATH* y vuelve a abrirlo.
- **`Abrir en Windows.bat` no puede instalar [Flask](https://github.com/pallets/flask) y [PyMuPDF](https://github.com/pymupdf/PyMuPDF).** La primera vez necesita internet. Si se cortó
  a medias, borra la carpeta `.venv` y vuelve a abrirlo.
- **La ventana negra de `Abrir en WSL.bat` se cierra o muestra un error.** Revisa que [WSL](https://github.com/microsoft/WSL) esté instalado y que
  la carpeta `.venv-wsl` exista dentro del proyecto (paso 3 de la instalación con [WSL](https://github.com/microsoft/WSL)).
- **El navegador no se abre solo.** Entra a mano en la dirección que muestra la ventana negra
  (normalmente http://127.0.0.1:25467).
- **Otro programa usa el puerto 25467.** La app usa sola el siguiente libre y lo muestra en la ventana negra. Si
  quieres uno concreto, en PowerShell: `$env:PORT = '5001'; & '.\Abrir en Windows.bat'`. En
  [WSL](https://github.com/microsoft/WSL): `PORT=5001 .venv-wsl/bin/python app.py`.

### Estructura del proyecto

| Ruta | Qué es |
|---|---|
| `app.py` | Servidor local ([Flask](https://github.com/pallets/flask)) y cola de trabajos |
| `plataforma.py` | Versión de la app y lo que cambia según el sistema: carpetas del usuario, selector de carpetas, abrir el navegador y el explorador |
| `instancia.py` | Una sola copia abierta y su puerto, en exclusiva |
| `autoprueba.py` | Comprueba que la app tiene todo lo que necesita y que saca el texto (`python app.py --autoprueba`) |
| `static/index.html` | Interfaz (HTML + [Tailwind](https://github.com/tailwindlabs/tailwindcss) + [Alpine.js](https://github.com/alpinejs/alpine), sin paso de compilación) |
| `static/vendor/` | Copias locales de [Tailwind](https://github.com/tailwindlabs/tailwindcss), [Alpine.js](https://github.com/alpinejs/alpine) y la tipografía [Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next) |
| `Abrir en Windows.bat` | Lanzador de doble clic para Windows |
| `Abrir en WSL.bat` | Lanzador de doble clic para Windows con [WSL](https://github.com/microsoft/WSL) |
| `tests/`, `pytest.ini`, `requirements-dev.txt` | Tests automáticos y lo que necesitan |
| `requirements.txt` | Paquetes de [Python](https://github.com/python/cpython) que necesita la app |
| `.claude/skills/ocr/` | Skill de [Claude Code](https://github.com/anthropics/claude-code) con el motor de OCR (`scripts/ocr.py`), que comparte con la app |
| `packaging/` | App instalable: receta de [PyInstaller](https://github.com/pyinstaller/pyinstaller), instalador de Windows ([Inno Setup](https://github.com/jrsoftware/issrc)), paquetes de Linux ([nfpm](https://github.com/goreleaser/nfpm) y AppImage), Tesseract incluido, licencias e icono. Ver [Compilar la app instalable](#compilar-la-app-instalable) |
| `tessdata/` | Modelos de idioma de [Tesseract](https://github.com/tesseract-ocr/tesseract) (español, inglés y orientación) |
| `PRODUCT.md`, `DESIGN.md` | Contexto de producto y sistema de diseño |
| `AGENTS.md` | Instrucciones para agentes de IA que trabajen en el proyecto |
| `docs/capturas/` | Capturas de pantalla de este README |
| `docs/NOTAS-TECNICAS.md` | Cómo está construido, decisiones, mediciones y pruebas realizadas |
| `CHANGELOG.md` | Cambios de cada versión |
| `SECURITY.md` | Medidas de seguridad y cómo avisar de un fallo |
| `.github/` | Tests automáticos y compilación de la app instalable en GitHub Actions, y configuración de Dependabot |

## Documentación técnica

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
