## Descargas para Windows 10 y 11

| Archivo | Para qué |
|---|---|
| **ZarzaparrillaOCR-{version}-windows-instalador.exe** | Lo más sencillo: se instala como cualquier programa, sin pedir permisos de administrador, y aparece en el menú Inicio |
| **ZarzaparrillaOCR-{version}-windows-portable.zip** | Sin instalar nada: descomprímelo donde quieras, también en una memoria USB, y abre `Zarzaparrilla OCR.exe` |

No hace falta instalar Python ni Tesseract, y después de descargarla funciona sin internet.

**La primera vez, Windows puede avisar con «Windows protegió su PC».** Sale porque la app todavía no lleva firma digital, que cuesta dinero. Pulsa **«Más información»** y después **«Ejecutar de todas formas»**. Si quieres comprobar que el archivo es el original, compara su huella con la de `SHA256SUMS.txt` (en PowerShell: `Get-FileHash ARCHIVO`), o con su [atestación de procedencia](https://github.com/danimagan/zarzaparrilla-ocr/attestations) de GitHub.

Para desinstalarla: **Configuración › Aplicaciones › Aplicaciones instaladas › Zarzaparrilla OCR › Desinstalar**. Tus resultados de `Documentos\Zarzaparrilla OCR` no se borran.

Desde el código (Windows con o sin WSL, Linux) se sigue usando igual: descarga **Source code (zip)** y sigue el [README](https://github.com/danimagan/zarzaparrilla-ocr#readme).
