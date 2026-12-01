# Zarzaparrilla OCR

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

## Índice

- [Qué necesitas](#qué-necesitas)
- [Instalación en Windows con WSL (recomendada)](#instalación-en-windows-con-wsl-recomendada)
- [Instalación en Windows sin WSL](#instalación-en-windows-sin-wsl)
- [Instalación en Linux o macOS](#instalación-en-linux-o-macos)
- [Cómo se usa](#cómo-se-usa)
- [Compartir la app con otra persona](#compartir-la-app-con-otra-persona)
- [Usarla desde la terminal](#usarla-desde-la-terminal)
- [Usarla con Claude Code](#usarla-con-claude-code)
- [Problemas frecuentes](#problemas-frecuentes)
- [Limitaciones](#limitaciones)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Licencia](#licencia)

## Qué necesitas

- **Python 3** con los paquetes `flask` y `pymupdf`.
- **[Tesseract](https://github.com/tesseract-ocr/tesseract) OCR**, el programa que lee el texto de las imágenes.
- Un navegador web.
- Internet solo para cargar el diseño de la página. El OCR funciona sin conexión.

Los modelos de idioma de [Tesseract](https://github.com/tesseract-ocr/tesseract) (español, inglés y detección de orientación, versión *best*) ya vienen
en la carpeta `tessdata/`: no hace falta descargarlos.

Para descargar el proyecto, entra en [Releases](../../releases), descarga **Source code (zip)** de la última
versión y descomprímelo en una carpeta, por ejemplo `Documentos\zarzaparrilla-ocr`. Si usas git:

```bash
git clone https://github.com/danimagan/zarzaparrilla-ocr.git
```

## Instalación en Windows con WSL (recomendada)

WSL permite ejecutar Ubuntu dentro de Windows. Con esta opción funciona el lanzador de doble clic.

1. **Instala WSL**, si no lo tienes. Abre PowerShell como administrador, ejecuta lo siguiente y reinicia el equipo:

   ```powershell
   wsl --install
   ```

   Al terminar, abre **Ubuntu** desde el menú Inicio y crea tu usuario de Linux.

2. **Instala [Tesseract](https://github.com/tesseract-ocr/tesseract) y Python** en la terminal de Ubuntu:

   ```bash
   sudo apt-get update && sudo apt-get install -y tesseract-ocr python3-venv python3-pip
   ```

3. **Prepara la app.** Entra en la carpeta del proyecto. En WSL, el disco `C:` está en `/mnt/c`; por ejemplo,
   `C:\Users\tu-nombre\Documents\zarzaparrilla-ocr` es `/mnt/c/Users/tu-nombre/Documents/zarzaparrilla-ocr`.

   ```bash
   cd /mnt/c/Users/tu-nombre/Documents/zarzaparrilla-ocr
   python3 -m venv .venv-wsl
   .venv-wsl/bin/pip install flask pymupdf
   ```

   El entorno tiene que llamarse `.venv-wsl` y estar dentro de la carpeta del proyecto: el lanzador lo busca ahí.

4. **Ábrela** con doble clic en **`Abrir Zarzaparrilla OCR.bat`**. Se abre una ventana negra y, al momento,
   la app en tu navegador en http://127.0.0.1:5000. Para apagarla, cierra la ventana negra.

   Si quieres, crea un acceso directo del `.bat` en el escritorio (clic derecho → *Enviar a* → *Escritorio*).

## Instalación en Windows sin WSL

1. Instala Python desde [python.org](https://www.python.org/downloads/) y marca *Add python.exe to PATH*.
2. Instala [Tesseract](https://github.com/tesseract-ocr/tesseract) y los paquetes de Python en PowerShell:

   ```powershell
   winget install UB-Mannheim.TesseractOCR
   pip install flask pymupdf
   ```

   La app encuentra [Tesseract](https://github.com/tesseract-ocr/tesseract) sola en `C:\Program Files\Tesseract-OCR`.

3. Ábrela desde la carpeta del proyecto:

   ```powershell
   cd $HOME\Documents\zarzaparrilla-ocr
   python app.py
   ```

   El lanzador `Abrir Zarzaparrilla OCR.bat` solo sirve con WSL. Sin WSL, usa este comando cada vez.
   Para apagar la app, cierra la ventana de PowerShell o pulsa `Ctrl+C`.

## Instalación en Linux o macOS

```bash
# Ubuntu / Debian
sudo apt-get install -y tesseract-ocr python3-venv python3-pip python3-tk
# macOS (con Homebrew)
brew install tesseract python-tk

cd zarzaparrilla-ocr
python3 -m venv .venv
.venv/bin/pip install flask pymupdf
.venv/bin/python app.py
```

En Linux y macOS el botón **Abrir carpeta** no hace nada: abre a mano la carpeta `texto-extraido`.

## Cómo se usa

La página tiene tres partes.

### 1 · Elige qué leer

- **Archivos sueltos:** arrástralos sobre el recuadro *Suelta aquí tus archivos* o pulsa **Elegir archivos**.
  Se leen en el orden en que llegan. El texto se guarda en la carpeta `texto-extraido` de la app; la ruta
  exacta aparece en la sección *Lo que conviene saber*, al final de la página.
- **Una carpeta entera:** escribe su ruta (por ejemplo `C:\Users\tu-nombre\Documents\Escaneos`) o pulsa
  **Examinar…** para elegirla, y luego **Leer carpeta**. Marca **Incluir subcarpetas** si también quieres
  leer las carpetas que hay dentro. El texto se guarda en una carpeta nueva `texto-extraido` dentro de la
  que has elegido, respetando las subcarpetas.

### 2 · En marcha y listos

Cada archivo es un azulejo y sus cuadraditos son las páginas, que se pintan de azul a medida que se leen.

| Color | Significado |
|---|---|
| Azul | Leído. |
| Gris azulado | Pendiente. |
| Ocre | Leído, pero **revísalo**: la imagen no se leía bien (letra a mano, foto borrosa o torcida). |
| Borde rojo | No se pudo leer: archivo dañado, PDF con contraseña, imagen sin texto o cancelado. |

En cada azulejo puedes:
- descargar el resultado en **.md**, **.txt** o **.epub**;
- pulsar **Ver** para leer el texto en la propia página y copiarlo con **Copiar todo**;
- pulsar **Cancelar** mientras está pendiente o leyéndose.

Debajo del panel:
- **Descargar todo** baja un `.zip` con todos los resultados.
- **Abrir carpeta** abre en el Explorador la carpeta donde se han guardado.
- **Quitar terminados** limpia el panel; los archivos ya guardados no se borran.

### 3 · Texto

Muestra el texto del archivo que hayas abierto con **Ver**.

### Dónde queda el texto y con qué nombre

- Cada original da tres archivos con **su mismo nombre**: `Factura 12.pdf` → `Factura 12.md`, `Factura 12.txt`
  y `Factura 12.epub`.
- Si vuelves a leer el mismo original, su resultado se reemplaza.
- Solo si dos originales distintos comparten nombre (`factura.pdf` y `factura.jpg`) el segundo recibe un
  número: `factura (2).md`.
- El texto es **fiel al original**: no se resume, no se corrige y no se inventa.
- Los archivos que arrastras se copian a la app solo mientras se leen; tus originales no se tocan.

### Modo oscuro

Pulsa **Modo oscuro** / **Modo claro** arriba a la derecha. La app recuerda tu elección.

## Compartir la app con otra persona

Puedes dejar que alguien use la app desde su navegador, a través de internet, sin instalar nada. La app
sigue funcionando en tu ordenador y se protege con una clave que eliges tú.

1. Instala un túnel como [ngrok](https://ngrok.com/download) (cuenta gratuita) o
   [cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/).
2. Arranca la app con la variable `SHARE` y una clave larga y difícil de adivinar:

   ```bash
   # WSL / Linux / macOS
   SHARE='una-clave-larga' .venv-wsl/bin/python app.py --no-browser
   ```

   ```powershell
   # Windows sin WSL
   $env:SHARE = 'una-clave-larga'; python app.py --no-browser
   ```

3. En otra terminal, abre el túnel hacia el puerto 5000:

   ```bash
   ngrok http 5000
   # o bien
   cloudflared tunnel --url http://localhost:5000
   ```

4. Envía a la otra persona la dirección `https://…` que muestra el túnel y, por otro canal, la clave.
   Al entrar, la app le pide la clave y la recuerda durante 24 horas.

Mientras compartes:
- **Lectura de carpetas desactivada:** nadie puede leer carpetas de tu equipo ni abrir el Explorador.
  Solo se pueden subir archivos.
- **Panel compartido:** todas las personas conectadas ven el mismo panel y pueden descargar todos los
  resultados. Compártela solo con gente de confianza.
- **Para cerrar el acceso,** apaga el túnel o la app.

## Usarla desde la terminal

El motor de OCR también funciona sin la página web:

```bash
# Qué herramientas encuentra (Tesseract, idiomas, PyMuPDF…)
.venv-wsl/bin/python .claude/skills/ocr/scripts/ocr.py --check

# Un archivo o una carpeta, en los tres formatos
.venv-wsl/bin/python .claude/skills/ocr/scripts/ocr.py "Factura 12.pdf" --format all
.venv-wsl/bin/python .claude/skills/ocr/scripts/ocr.py /mnt/c/Users/tu-nombre/Documents/Escaneos --format all
```

Sin WSL, cambia `.venv-wsl/bin/python` por `python`.

| Opción | Para qué sirve |
|---|---|
| `--format md\|txt\|epub\|all` | Formato de salida. Por defecto, `md`. |
| `--out-dir CARPETA` | Dónde guardar los resultados. Por defecto, `texto-extraido/` junto al original. |
| `--lang spa+eng` | Idiomas de [Tesseract](https://github.com/tesseract-ocr/tesseract). Por defecto, español e inglés. |
| `--min-conf 60` | Confianza mínima (0–100); por debajo, el archivo se marca para revisar. |
| `--searchable-pdf` | Guarda además un PDF con texto seleccionable. Necesita [OCRmyPDF](https://ocrmypdf.readthedocs.io/). |
| `--check` | Solo muestra qué herramientas hay instaladas. |

Al terminar imprime un informe JSON con el resultado de cada archivo.

Opciones del servidor (`app.py`):

| Opción | Para qué sirve |
|---|---|
| `--no-browser` | No abre el navegador al arrancar. |
| `--dev` | Recarga la página sola al editar `static/` y el servidor al editar el código Python. |
| `PORT=5001` (variable de entorno) | Usa otro puerto si el 5000 está ocupado. |
| `SHARE=clave` (variable de entorno) | Modo compartir (ver arriba). |

## Usarla con Claude Code

El proyecto incluye la skill `ocr` para [Claude Code](https://claude.com/claude-code). Abre Claude Code en la
carpeta del proyecto y pídele, por ejemplo, *"saca el texto de esta captura"* o *"pasa a texto todos los PDF
de esta carpeta"*. Usa el mismo motor que la app y, si [Tesseract](https://github.com/tesseract-ocr/tesseract) no puede leer algo (letra a mano, fotos
malas), Claude lo transcribe con su visión.

## Problemas frecuentes

- **"Falta el lector de texto ([Tesseract](https://github.com/tesseract-ocr/tesseract))".** [Tesseract](https://github.com/tesseract-ocr/tesseract) no está instalado o la app no lo encuentra.
  Instálalo como se indica arriba y vuelve a abrir la app. Comprueba qué detecta con `ocr.py --check`.
- **La ventana negra se cierra o muestra un error al abrir el `.bat`.** Revisa que WSL esté instalado y que
  la carpeta `.venv-wsl` exista dentro del proyecto (paso 3 de la instalación con WSL).
- **El navegador no se abre solo.** Entra a mano en http://127.0.0.1:5000.
- **El puerto 5000 está ocupado.** Arranca con otro puerto: `PORT=5001 .venv-wsl/bin/python app.py`.
- **"No encuentro esa carpeta".** Escribe la ruta completa de Windows (`C:\...`) o usa **Examinar…**.
- **"El PDF está protegido con contraseña".** Quita la contraseña del PDF y vuelve a intentarlo.
- **Sale en ocre o con errores.** Prueba con una foto más nítida, recta y con buena luz, o con un escaneo de
  más resolución.
- **La app no se ve desde otro dispositivo de casa.** Es a propósito: solo responde en el propio equipo.
  Para compartirla, usa el [modo compartir](#compartir-la-app-con-otra-persona).

## Limitaciones

- La interfaz carga Tailwind, Alpine y la tipografía desde internet (CDN). El OCR funciona sin conexión.
- La letra manuscrita y las fotos muy malas se leen mal; la app lo avisa.
- El EPUB contiene solo texto, sin las imágenes del original.
- Lee español e inglés. Para otros idiomas, añade sus modelos de
  [tessdata_best](https://github.com/tesseract-ocr/tessdata_best) a `tessdata/` y usa `--lang` en la terminal.

## Estructura del proyecto

| Ruta | Qué es |
|---|---|
| `app.py` | Servidor local (Flask) y cola de trabajos |
| `static/index.html` | Interfaz (HTML + Tailwind CDN + Alpine.js) |
| `Abrir Zarzaparrilla OCR.bat` | Lanzador de doble clic para Windows con WSL |
| `.claude/skills/ocr/` | Skill de Claude Code con el motor de OCR (`scripts/ocr.py`), que comparte con la app |
| `tessdata/` | Modelos de idioma de [Tesseract](https://github.com/tesseract-ocr/tesseract) (español, inglés y orientación) |
| `PRODUCT.md`, `DESIGN.md` | Contexto de producto y sistema de diseño |
| `AGENTS.md` | Instrucciones para agentes de IA que trabajen en el proyecto |

## Licencia

[MIT](LICENSE). Los modelos de idioma de `tessdata/` son de [Tesseract](https://github.com/tesseract-ocr/tesseract) y tienen su propia licencia (Apache 2.0).
