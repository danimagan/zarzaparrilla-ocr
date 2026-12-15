# Zarzaparrilla OCR

App web local que saca el texto de PDFs e imágenes y lo guarda en .md, .txt, .epub y .docx (Word) con [Tesseract](https://github.com/tesseract-ocr/tesseract).
Es gratis y privada: nada sale del equipo. Está pensada para personas
sin conocimientos técnicos. Lee `README.md` para la visión general (lo que usa la mayoría: los instalables) y `docs/USUARIOS-AVANZADOS.md` para usarla
desde el código.

## Cómo se ejecuta

La app corre dentro de **[WSL](https://github.com/microsoft/WSL) (Ubuntu)**, aunque el usuario la abre desde Windows.

```bash
.venv-wsl/bin/python app.py          # http://127.0.0.1:25467 (o el siguiente puerto libre)
.venv-wsl/bin/python app.py --dev    # recarga la página al editar
.venv-wsl/bin/python .claude/skills/ocr/scripts/ocr.py --check   # qué herramientas hay
.venv-wsl/bin/python .claude/skills/ocr/scripts/ocr.py ARCHIVO --format all
```

Desde PowerShell, antepón `wsl --cd . -e`. En Windows sin [WSL](https://github.com/microsoft/WSL), la app corre con `.venv\Scripts\python.exe app.py`.
Lanzadores del usuario: `Abrir en Windows.bat` (crea `.venv` e instala `requirements.txt` la primera vez) y
`Abrir en WSL.bat`. Los `.bat` llevan saltos de línea CRLF (`.gitattributes`).

Desde el código no hay build. La app instalable de Windows se compila con
`.venv\Scripts\python.exe packaging/windows/compilar.py` (dependencias en `requirements-build.txt`; el instalador
necesita [Inno Setup](https://github.com/jrsoftware/issrc) 6) y se prueba con `pwsh packaging/windows/probar.ps1`. La de Linux (.deb, .rpm y AppImage) se
compila en un contenedor de AlmaLinux 9 con `packaging/linux/contenedor.sh` (podman en WSL; mejor desde una copia del
código en `~`, que `/mnt/c` es lenta) y se prueba con `packaging/linux/probar.sh` en contenedores de cada distribución.
GitHub Actions (`compilar.yml`) compila y prueba las dos en cada pull request que las toque, y las publica juntas
con una etiqueta `v*`.

**Al preparar una versión nueva** (petición del propietario: que no se olvide nunca):
1. `VERSION` en `plataforma.py` y su entrada al principio de `CHANGELOG.md`.
2. **Los enlaces de descarga del README** (sección «Descargar» y las órdenes de instalación): llevan la versión en
   la etiqueta y en el nombre del archivo (`releases/download/vX.Y.Z/ZarzaparrillaOCR-X.Y.Z-...`). Cámbialos todos,
   y los tamaños si cambian. Lo comprueba `test_el_readme_enlaza_las_descargas_de_esta_version`: si no coinciden
   con `VERSION`, los tests fallan y la Release no se publica.
3. Fusionar el pull request y crear la etiqueta `vX.Y.Z`: `compilar.yml` publica la Release.

Tests: `.venv\Scripts\python.exe -m pytest` (dependencias en `requirements-dev.txt`).
Cubren el motor, la API, el modo compartir, la seguridad, la accesibilidad (axe, WCAG 2.2 AA) y la página en
un navegador real con Playwright, y usan
carpetas temporales (`ZZ_DATA_DIR`) en lugar de `texto-extraido/`. Pásalos antes de cada commit y añade un
test cuando arregles un fallo o cambies un comportamiento.

## Arquitectura

- `.claude/skills/ocr/scripts/ocr.py`: el **motor de OCR**. Lo comparten la skill `ocr` y la app,
  que lo importa directamente. Un cambio aquí afecta a las dos: mantén compatible su API
  (`detect_tools`, `pick_langs`, `extract`, `write_outputs`, `output_paths`…).
- `app.py`: servidor [Flask](https://github.com/pallets/flask) con una cola de trabajos en un hilo. Solo acepta peticiones locales.
- `plataforma.py`: versión de la app (`VERSION`, igual que la primera de `CHANGELOG.md`) y todo lo que cambia
  según el sistema o según si la app está instalada: carpetas del usuario, Documentos, selector de carpetas,
  abrir el navegador y el explorador.
- `instancia.py`: una sola copia abierta (candado en la carpeta de datos), puerto preferido 25467 en exclusiva
  y paso de archivos de una copia a otra («Abrir con»).
- `static/index.html`: toda la interfaz, en un solo archivo ([Tailwind](https://github.com/tailwindlabs/tailwindcss) + [Alpine.js](https://github.com/alpinejs/alpine), sin build).
- `static/vendor/`: copias locales de [Tailwind](https://github.com/tailwindlabs/tailwindcss) (navegador), [Alpine.js](https://github.com/alpinejs/alpine) y la tipografía. La interfaz no carga nada
  de internet: no añadas CDN ni fuentes remotas; descarga el recurso aquí y anótalo en `static/vendor/README.md`.
- `autoprueba.py`: `--autoprueba`, la comprobación de que la app empaquetada tiene todo y saca el texto.
- `packaging/`: la app instalable. `zarzaparrilla.spec` (PyInstaller, modo carpeta), `recursos.py` (licencias,
  LEEME y versión del .exe), `windows/tesseract.py` (Tesseract de UB Mannheim, versión y SHA-256 fijados),
  `windows/instalador.iss` (Inno Setup, por usuario) y `windows/probar.ps1`; `linux/tesseract.py` (Tesseract y
  Leptonica compilados, mismas versiones que en Windows), `linux/compilar.py` (AppImage, y .deb y .rpm con nfpm),
  `linux/zarzaparrilla-ocr.desktop` y `linux/probar.sh`; `compilacion.py`, lo común a los dos sistemas. El instalador cierra la app con
  `--cerrar` antes de sustituirla o desinstalarla. Si cambias los formatos que lee la app (`SUPPORTED_EXTS`), cambia
  también «Abrir con» en `instalador.iss` y en `zarzaparrilla-ocr.desktop` (lo comprueban dos tests).
- `tessdata/`: modelos de idioma de [Tesseract](https://github.com/tesseract-ocr/tesseract) (spa, eng, osd) incluidos en el repo. No los borres.
- `PRODUCT.md` y `DESIGN.md`: contexto de producto y sistema de diseño. `.impeccable/` es de la
  skill de diseño Impeccable.

## Reglas que no se ven en el código

- **Rutas de Windows ↔ [WSL](https://github.com/microsoft/WSL)**: el usuario ve y escribe rutas `C:\...`. Usa `to_local()` y
  `to_display()` de `app.py`; nunca muestres una ruta `/mnt/c/...`.
- **App instalada** (empaquetada, o `ZZ_APP_MODE=1`): la carpeta del programa no deja escribir. Usa siempre
  `DATA_DIR` y `DROP_OUTPUT` de `app.py`, y lo que dependa del sistema va en `plataforma.py`. Al lanzar programas
  del sistema, pásales `plataforma.system_env()`.
- **Nombres de salida**: mismo nombre que el original, solo cambia la extensión, en la subcarpeta
  `texto-extraido/`. Solo se numera (`factura (2).md`) cuando dos originales distintos comparten
  nombre. Volver a convertir el mismo original reemplaza su resultado.
- **Fidelidad**: el texto extraído no se resume, no se corrige y no se inventa. Si la confianza es
  baja, la app lo avisa en lugar de ocultarlo.
- **Seguridad**: lee `SECURITY.md` antes de tocar `app.py`. Todas las rutas pasan por `guard()`: no añadas
  excepciones. Las órdenes nuevas van por POST (así heredan la protección CSRF) y, si tocan el disco del
  anfitrión, se añaden a `SHARE_BLOCKED`. Si cambias una medida de seguridad, actualiza `SECURITY.md` y
  `tests/test_seguridad.py`.
- **Sin servicios en la nube** ni IA de pago en la app. El OCR y la interfaz tienen que funcionar sin internet.
- **Interfaz**: español cercano y sin jerga ("Suelta aquí tus archivos", no "Upload"). Letra grande,
  contraste AA como mínimo, modo claro y oscuro, de 320 px a 1440 px. Antes de tocar la interfaz,
  sigue `DESIGN.md`.

## Git

- Mensajes de commit en español, en infinitivo y describiendo el resultado
  (p. ej. "Numerar solo cuando dos originales distintos comparten nombre").
- No se suben `.venv/`, `.venv-wsl/`, `.uploads/`, `texto-extraido/`, `.tmp/` ni `privado/` (notas personales).
- El repositorio es privado, pero podría hacerse público: antes de cada commit, revisa que no haya datos personales.
