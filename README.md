# Zarzaparrilla OCR

Saca el texto de tus PDF, fotos y capturas de pantalla, y lo guarda con el mismo nombre en tres formatos:
**Markdown (.md)**, **texto plano (.txt)** y **libro electrónico (.epub)**.

Gratis y privado: todo ocurre en tu ordenador con [Tesseract](https://github.com/tesseract-ocr/tesseract),
sin subir nada a internet.

- Arrastra uno o varios archivos (PDF, PNG, JPG, JFIF, BMP, GIF, WEBP, TIFF) y se leen en orden.
- O indica una carpeta: lee todo lo compatible y guarda los resultados en su subcarpeta `texto-extraido`.
- Los PDF con texto se leen al instante; las páginas escaneadas pasan por OCR (en paralelo).
- Los marcadores del PDF se convierten en capítulos del EPUB.
- Modo claro y oscuro, pensado para leer con letra grande.

## Instalación (Windows con WSL / Ubuntu)

En la terminal de Ubuntu:

```bash
sudo apt-get update && sudo apt-get install -y tesseract-ocr python3-venv python3-pip
cd /mnt/c/ruta/a/zarzaparrilla-ocr
python3 -m venv .venv-wsl
.venv-wsl/bin/pip install flask pymupdf
```

Los modelos de idioma (español e inglés, versión *best*) ya vienen en `tessdata/`.

## Uso

Doble clic en **`Abrir Zarzaparrilla OCR.bat`**. Se abre en el navegador en http://127.0.0.1:5000.
Cierra la ventana negra para apagarla.

Desde la terminal: `.venv-wsl/bin/python app.py` (añade `--dev` para que la página se recargue sola al editar).

### Sin WSL (Windows nativo)

```powershell
winget install UB-Mannheim.TesseractOCR
pip install flask pymupdf
python app.py
```

## Estructura

| Ruta | Qué es |
|---|---|
| `app.py` | Servidor local (Flask) y cola de trabajos |
| `static/index.html` | Interfaz (HTML + Tailwind CDN + Alpine.js) |
| `.claude/skills/ocr/` | Skill de Claude Code con el motor de OCR (`scripts/ocr.py`), usable también por línea de comandos |
| `tessdata/` | Modelos de idioma de Tesseract |
| `PRODUCT.md`, `DESIGN.md` | Contexto de producto y sistema de diseño |

## Limitaciones

- La interfaz carga Tailwind, Alpine y la tipografía desde CDN: necesita internet (el OCR no).
- La letra manuscrita y las fotos muy malas se leen mal; la app lo avisa.
- El EPUB contiene solo texto, sin las imágenes del original.

## Licencia

[MIT](LICENSE). Los modelos de idioma de `tessdata/` son de Tesseract y tienen su propia licencia (Apache 2.0).
