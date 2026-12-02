## Descargas para Windows 10 y 11

| Archivo | Para qué |
|---|---|
| **ZarzaparrillaOCR-{version}-windows-instalador.exe** | Lo más sencillo: se instala como cualquier programa, sin pedir permisos de administrador, y aparece en el menú Inicio |
| **ZarzaparrillaOCR-{version}-windows-portable.zip** | Sin instalar nada: descomprímelo donde quieras, también en una memoria USB, y abre `Zarzaparrilla OCR.exe` |

No hace falta instalar Python ni Tesseract, y después de descargarla funciona sin internet.

**La primera vez, Windows puede avisar con «Windows protegió su PC».** Sale porque la app todavía no lleva firma digital, que cuesta dinero. Pulsa **«Más información»** y después **«Ejecutar de todas formas»**. Si quieres comprobar que el archivo es el original, compara su huella con la de `SHA256SUMS.txt` (en PowerShell: `Get-FileHash ARCHIVO`), o con su [atestación de procedencia](https://github.com/danimagan/zarzaparrilla-ocr/attestations) de GitHub.

Para desinstalarla: **Configuración › Aplicaciones › Aplicaciones instaladas › Zarzaparrilla OCR › Desinstalar**. Tus resultados de `Documentos\Zarzaparrilla OCR` no se borran.

## Descargas para Linux (64 bits)

| Archivo | Para qué |
|---|---|
| **ZarzaparrillaOCR-{version}-linux-amd64.deb** | Ubuntu 22.04 o posterior, Linux Mint 21 o posterior y Debian 12 y 13 |
| **ZarzaparrillaOCR-{version}-linux-x86_64.rpm** | Fedora, AlmaLinux, Rocky y RHEL 9 y 10, y openSUSE |
| **ZarzaparrillaOCR-{version}-linux-x86_64.AppImage** | Cualquier distribución, también Arch y Manjaro, sin instalar nada |

**Para instalar el .deb o el .rpm**, ábrelo con doble clic (se abre la tienda de aplicaciones del sistema) o, en una terminal, desde la carpeta donde lo has descargado:

- Ubuntu, Linux Mint y Debian: `sudo apt install ./ZarzaparrillaOCR-{version}-linux-amd64.deb`
- Fedora, AlmaLinux, Rocky y RHEL: `sudo dnf install ./ZarzaparrillaOCR-{version}-linux-x86_64.rpm`
- openSUSE: `sudo zypper install --allow-unsigned-rpm ./ZarzaparrillaOCR-{version}-linux-x86_64.rpm`

Después, ábrela desde el menú de aplicaciones. También sale en «Abrir con» de los PDF y las imágenes. Para instalar una versión nueva, instálala encima del mismo modo. Para desinstalarla: `sudo apt remove zarzaparrilla-ocr`, `sudo dnf remove zarzaparrilla-ocr` o `sudo zypper remove zarzaparrilla-ocr`. Tus resultados de `Documentos/Zarzaparrilla OCR` no se borran.

**El AppImage** no se instala: en las propiedades del archivo, marca «Permitir ejecutar como programa» (o, en una terminal, `chmod +x ZarzaparrillaOCR-{version}-linux-x86_64.AppImage`) y ábrelo con doble clic. Para tenerlo en el menú de aplicaciones, usa [Gear Lever](https://flathub.org/apps/it.mijorus.gearlever). Si no se abre, a tu sistema le falta FUSE: ábrelo con `--appimage-extract-and-run` al final de la orden.

Para comprobar que el archivo es el original: `sha256sum -c SHA256SUMS.txt --ignore-missing`, en la carpeta donde están los dos.

Las instrucciones completas, con WSL y los problemas frecuentes, están en el [README](https://github.com/danimagan/zarzaparrilla-ocr#readme).

Desde el código (Windows con o sin WSL, Linux, macOS) se sigue usando igual: descarga **Source code (zip)** y sigue [Zarzaparrilla OCR para usuarios avanzados](https://github.com/danimagan/zarzaparrilla-ocr/blob/main/docs/USUARIOS-AVANZADOS.md).
