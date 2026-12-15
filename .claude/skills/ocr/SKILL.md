---
name: ocr
description: Extrae texto (OCR) de PDFs, imágenes JPG/PNG/WEBP/TIFF y capturas de pantalla, y lo guarda en .md, .txt, .epub o .docx (Word). Usa Tesseract/OCRmyPDF si están instalados y, si no, la visión de Claude. Úsala siempre que el usuario quiera sacar, copiar, transcribir, leer o digitalizar el texto de una imagen, foto, escaneo, captura, factura, ticket, documento escaneado o PDF, aunque no diga "OCR", y también para procesar carpetas enteras de imágenes o PDFs.
---

# OCR: extraer texto de PDFs e imágenes

Objetivo: convertir el texto visible en un archivo que sea **fiel al original**. El resultado conserva
el nombre del original y solo cambia la extensión (`Factura Nº 12.jpg` → `Factura Nº 12.md`), y se guarda
en la subcarpeta `texto-extraido` junto al original. Solo si dos originales distintos comparten nombre
(`factura.pdf` y `factura.jpg`) el segundo recibe un número: `factura (2).md`. Volver a convertir el
mismo original reemplaza su resultado.
Fiel significa: no resumir, no corregir la ortografía del documento, no inventar lo que no se lee
y mantener el orden de lectura. Así el usuario puede confiar en el resultado y copiarlo tal cual.

## Flujo

### 1. Ejecutar el script

```bash
python "<ruta-de-esta-skill>/scripts/ocr.py" ARCHIVO_O_CARPETA [...] [opciones]
```

Opciones útiles:
- `--format txt`, `--format epub`, `--format docx` o `--format all` (md + txt + epub + docx): por defecto
  Markdown. El EPUB fluye como un libro y usa los marcadores del PDF como capítulos. El .docx es un documento de
  Word editable, con un título por página (y los marcadores del PDF como capítulos).
- `--out-dir DIR`: dónde guardar los resultados (por defecto, `texto-extraido/` junto al original).
- `--lang spa+eng`: idiomas de [Tesseract](https://github.com/tesseract-ocr/tesseract) (por defecto español + inglés).
- `--searchable-pdf`: con [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF), guarda además un PDF con texto seleccionable.
- `--check`: solo muestra qué herramientas hay instaladas.

El script prueba, por orden: capa de texto del PDF → [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF) → [Tesseract](https://github.com/tesseract-ocr/tesseract) → visión.
Con [PyMuPDF](https://github.com/pymupdf/PyMuPDF) instalado decide página a página (texto incrustado o OCR) y hace el OCR en paralelo.
Los idiomas de [Tesseract](https://github.com/tesseract-ocr/tesseract) los busca en `TESSDATA_PREFIX`, luego en `tessdata/` en la raíz del
proyecto (junto a `.claude/`) y luego en `~/.tessdata`. Funciona igual en Windows y en [WSL](https://github.com/microsoft/WSL).
Al final imprime un informe JSON con el `status` de cada archivo:

| status | Qué hacer |
|---|---|
| `ok` | Listo. El archivo ya está escrito en `output`. |
| `low_confidence` | [Tesseract](https://github.com/tesseract-ocr/tesseract) lo escribió, pero con confianza media < 60. Revísalo con visión (paso 2) y corrige el archivo si hace falta. |
| `needs_vision` | No hay OCR local, o no encontró texto. Transcríbelo tú con visión (paso 2) y guarda el resultado en `output`. |
| `error` / `skipped` | Avisa al usuario con el motivo indicado en `note`. |

### 2. Respaldo con visión de Claude

Usa la herramienta Read sobre el archivo original. Lee imágenes directamente. Para PDFs, usa el
parámetro `pages` en bloques de un máximo de 20 páginas. Transcribe el texto y escríbelo en la ruta
`output` del informe, con el mismo formato que genera el script, para que todos los resultados sean iguales:

```markdown
# Texto extraído: factura.png

<!-- origen: C:\ruta\factura.png | método: visión de Claude | fecha: AAAA-MM-DD HH:MM -->

(texto)
```

Si el documento tiene varias páginas, pon cada una bajo `## Página N`.

Pautas de transcripción:
- Las tablas pasan a tablas Markdown (en `.txt`, a columnas alineadas con espacios).
- Los fragmentos ilegibles se marcan como `[ilegible]`, sin adivinar. Un dato inventado en una factura o un contrato es peor que un hueco.
- En capturas de pantalla, transcribe el contenido útil (mensajes, texto de la página, código) y omite los elementos de la interfaz (barra de tareas, iconos, botones genéricos), salvo que el usuario los pida.
- El código o los comandos que aparezcan en la imagen van en bloques de código.

### 3. Informar al usuario

Responde de forma breve: qué archivos se procesaron, con qué método, dónde quedó cada resultado
y si alguno tuvo confianza baja o errores. Si el usuario pidió "solo el texto" o se trata de una única
captura corta, muestra también el texto en el chat.

## Cuándo preferir la visión aunque [Tesseract](https://github.com/tesseract-ocr/tesseract) esté instalado

[Tesseract](https://github.com/tesseract-ocr/tesseract) va bien con texto impreso y limpio, y con lotes grandes (es rápido y no consume tokens).
La visión suele dar mejores resultados con: letra manuscrita, capturas con letra pequeña o fondos
de colores, fotos torcidas o con sombras, tablas complejas y documentos mezclados. Si el usuario solo
tiene unas pocas imágenes de este tipo, puedes saltarte el script e ir directo al paso 2. Aun así,
guarda el archivo con el formato de arriba.

## Instalar el OCR local (opcional)

Si no hay herramientas y el usuario va a procesar muchos archivos, sugiérele lo siguiente (no lo instales sin preguntar):

```powershell
winget install UB-Mannheim.TesseractOCR   # en el instalador, marca el idioma "Spanish"
pip install ocrmypdf                       # PDFs escaneados → PDF con texto (necesita Tesseract y Ghostscript)
```

Si `--check` muestra `spa` en `langs_missing`, falta el idioma español. Descarga `spa.traineddata` de
github.com/tesseract-ocr/tessdata_best (reconoce mejor las tildes que el modelo por defecto) en la carpeta
`tessdata/` del proyecto, junto con una subcarpeta `configs/` que contenga los archivos `txt`
(`tessedit_create_txt 1`) y `tsv` (`tessedit_create_tsv 1`).

En [WSL](https://github.com/microsoft/WSL)/Linux: `sudo apt-get install -y tesseract-ocr` y `pip install pymupdf` en un entorno virtual.
