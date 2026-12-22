# Seguridad

## Cómo avisar de un fallo de seguridad

Si encuentras un fallo de seguridad, **no abras un issue público**. Avísame de forma privada desde la
pestaña **Security** del repositorio → **Report a vulnerability**
([enlace directo](https://github.com/dmgtools/zarzaparrilla-ocr/security/advisories/new)).

Cuenta qué has encontrado, cómo reproducirlo con datos de prueba y qué efecto tiene. Contestaré lo antes
posible y publicaré la corrección en una nueva versión.

Solo se corrige la **última versión** publicada en [Releases](https://github.com/dmgtools/zarzaparrilla-ocr/releases).

## Cómo está pensada la seguridad

Zarzaparrilla OCR funciona en tu ordenador. Tiene dos modos:

- **Modo local (el normal).** La app solo escucha en `127.0.0.1` y solo atiende a este mismo equipo.
  No hay cuentas ni contraseñas porque nadie más puede llegar a ella.
- **Modo compartir (`SHARE`).** La app se abre a otras personas a través de un túnel
  ([ngrok](https://ngrok.com) o [cloudflared](https://github.com/cloudflare/cloudflared)) y pide una clave.
  Quien entra solo puede subir archivos, ver el panel y descargar los resultados.

## Medidas de protección

### En los dos modos

- **Ninguna web ajena puede dar órdenes a la app (protección CSRF).** Si visitas una página maliciosa
  mientras la app está abierta, esa página no puede subir archivos, cancelar trabajos, vaciar el panel,
  abrir carpetas ni apagar la app: la app rechaza cualquier orden que no venga de su propia página (cabeceras
  `Sec-Fetch-Site` y `Origin`).
- **No se puede meter la app dentro de otra web** (`X-Frame-Options: DENY`), el navegador no adivina tipos
  de archivo (`X-Content-Type-Options: nosniff`) y no se envía la dirección de la app a otras webs
  (`Referrer-Policy: no-referrer`).
- **Sin inyección de código.** La app nunca construye órdenes del sistema con texto del usuario: los
  programas ([Tesseract](https://github.com/tesseract-ocr/tesseract), el selector de carpetas, el
  Explorador) se lanzan con argumentos separados.
- **Nombres de archivo limpios.** Al subir un archivo se eliminan las carpetas y los caracteres peligrosos
  de su nombre, así que no puede escribirse fuera de su sitio.
- **Sin ejecución de código en la página, en el EPUB ni en el .docx.** Los nombres de archivo y el texto
  extraído se muestran siempre como texto, nunca como HTML, y se escapan al crear el EPUB y el .docx. El .docx no
  lleva macros (el formato no las admite) ni el nombre del autor ni rutas en sus propiedades.
- **La página no recibe rutas del disco** de los archivos ni de sus resultados.
- **Límites de subida:** como máximo 2 GB por subida en modo local y 300 MB al compartir.
- **Sin dependencias en internet.** La interfaz no carga nada de servidores externos (CDN): [Tailwind](https://github.com/tailwindlabs/tailwindcss),
  [Alpine.js](https://github.com/alpinejs/alpine) y la tipografía están copiados en `static/vendor/`.

### Modo local

- Solo responde a peticiones de este equipo (`127.0.0.1` o `::1`) dirigidas a `127.0.0.1` o `localhost`.
  Esto también bloquea los ataques de *DNS rebinding*.
- **Puerto en exclusiva:** ningún otro programa puede escuchar a la vez en el puerto de la app. En Windows, el
  servidor de [Werkzeug](https://github.com/pallets/werkzeug) lo permitía (`SO_REUSEADDR`); la app abre el puerto
  con `SO_EXCLUSIVEADDRUSE` y se lo pasa ya abierto.
- **Una sola copia abierta:** la segunda copia no arranca otro servidor. Le pasa sus archivos a la primera
  (`/api/open-files`) y termina. Antes comprueba que en ese puerto responde esta app y no otro programa.
- **Órdenes nuevas, con las mismas protecciones:** pasar archivos de una copia a otra (`/api/open-files`) y
  apagar la app (`/api/quit`) van por POST, así que heredan la protección CSRF.
- **App instalada:** guarda sus datos internos en la carpeta del usuario, nunca junto al programa, y borra las
  subidas temporales al cerrarse y al volver a abrirse.

### Modo compartir

- **Clave obligatoria y larga:** la app no arranca con una clave de menos de 16 caracteres. Con
  `SHARE=auto` genera una aleatoria y la muestra al arrancar.
- **Límite de intentos:** tras 10 claves equivocadas en un minuto, la app deja de aceptar claves (también
  la buena) durante un minuto. Así nadie puede probar claves sin parar.
- **La clave no queda en la dirección:** se escribe en un formulario, y si llega en la dirección
  (`?key=`) la app la quita enseguida. Después se recuerda 24 horas en una cookie protegida
  (`HttpOnly`, `Secure`, `SameSite=Lax`). La clave se compara en tiempo constante.
- **El disco del anfitrión queda bloqueado:** no se pueden leer carpetas, abrir archivos por su ruta, abrir el
  selector de carpetas ni el Explorador, y la página oculta esas opciones.
- **Quien entra no puede apagar la app:** el botón «Cerrar Zarzaparrilla» se oculta y su orden se rechaza.
- **Nunca con el modo desarrollo:** la app no arranca con `SHARE` y `--dev` a la vez, porque el depurador de
  [Werkzeug](https://github.com/pallets/werkzeug) quedaría abierto a internet.
- **Cola limitada:** como máximo 30 archivos esperando a la vez.

### Repositorio

- Avisos de dependencias vulnerables y actualizaciones automáticas de seguridad con
  [Dependabot](https://github.com/dependabot) (`.github/dependabot.yml`).
- Versiones de las dependencias fijadas en `requirements.txt` y `requirements-dev.txt`.
- Detección de secretos (contraseñas, tokens) y bloqueo de subidas que los contengan.
- La rama `main` está protegida: no se puede borrar ni reescribir su historial.
- **App instalable de Windows** (desde la 1.5.0):
  - La compila GitHub Actions a partir del código de la etiqueta, y cada archivo de la Release lleva su huella en
    `SHA256SUMS.txt` y una [atestación de procedencia](https://github.com/dmgtools/zarzaparrilla-ocr/attestations)
    que demuestra que salió de ese flujo.
  - El Tesseract que va dentro es el de UB Mannheim, con su versión y la huella SHA-256 de su instalador fijadas
    en `packaging/windows/tesseract.py`: si el archivo descargado cambia, la compilación se para. Solo se copian
    `tesseract.exe` y las DLL que carga, sin su información de depuración.
  - Se instala por usuario, sin permisos de administrador. Solo escribe en el registro del usuario lo necesario
    para «Aplicaciones instaladas» y «Abrir con», sin cambiar el programa que abre cada tipo de archivo, y lo
    quita al desinstalar. La versión portable no escribe en el registro.
  - Todavía no lleva firma digital de código: por eso Windows avisa la primera vez (SmartScreen).
- **App instalable de Linux** (desde la 2.0.0):
  - También la compila GitHub Actions a partir del código de la etiqueta, en un contenedor de AlmaLinux 9, con su
    huella en `SHA256SUMS.txt` y su atestación de procedencia. La Release solo se publica si Windows y Linux pasan
    todas sus pruebas.
  - Tesseract y Leptonica se compilan desde su código fuente, con su versión y su huella SHA-256 fijadas en
    `packaging/linux/tesseract.py`; Python, igual, en `packaging/linux/preparar-almalinux.sh`. Las librerías de
    imagen se copian de los repositorios oficiales de AlmaLinux 9. Las herramientas que arman los paquetes (nfpm y
    el runtime de AppImage) también llevan su huella fijada en `packaging/linux/compilar.py`.
  - El .deb y el .rpm instalan el programa en `/opt/zarzaparrilla-ocr` y solo ejecutan, al instalar y al
    desinstalar, la actualización de los menús y los iconos del sistema (`packaging/linux/despues.sh`). «Abrir
    con» se declara en su entrada del menú, sin cambiar el programa que abre cada tipo de archivo. El AppImage no
    instala nada.
  - Los paquetes no llevan firma GPG: se comprueban con `SHA256SUMS.txt` o con la atestación.
- **Cómo comprobar que una descarga es la original:** descarga `SHA256SUMS.txt` de la misma Release, junto a tu
  archivo, y compara su huella: en Linux, `sha256sum -c SHA256SUMS.txt --ignore-missing`; en Windows (PowerShell),
  `Get-FileHash ARCHIVO`, y compara el resultado con su línea de `SHA256SUMS.txt`. Para comprobar además que salió
  de la compilación de GitHub, con [GitHub CLI](https://github.com/cli/cli):
  `gh attestation verify ARCHIVO --repo dmgtools/zarzaparrilla-ocr` (hasta la 2.1.0, publicada en otra cuenta,
  `gh attestation verify ARCHIVO --owner danimagan`).
- Las protecciones de esta lista se comprueban con tests automáticos (`tests/test_seguridad.py`,
  `tests/test_compartir.py`), que GitHub Actions ejecuta en cada cambio y en cada actualización de
  dependencias. El flujo de tests solo tiene permisos de lectura y usa acciones fijadas a un commit concreto.

## Revisiones y pruebas realizadas

- **Revisión del código (diciembre de 2026):** se revisaron las rutas del servidor, la cola de trabajos, el motor de
  OCR, la generación del EPUB, la interfaz y los lanzadores buscando caminos reales de abuso. De ahí salieron las
  medidas de esta página: la más importante fue bloquear las órdenes enviadas desde otras webs (CSRF).
- **Tests de seguridad:** 19 en `tests/test_seguridad.py`, 6 en `tests/test_compartir.py`, los del puerto en
  exclusiva y la copia única en `tests/test_instalada.py`, y los del instalador y los paquetes en `tests/test_empaquetado.py`
  (por usuario, «Abrir con» sin cambiar el programa por defecto, desinstalar sin borrar los resultados, Tesseract
  de Linux con todas sus librerías y usando solo las suyas). Se ejecutan en Windows y
  Ubuntu en cada cambio. Resultado actual: todos pasan.
- **Comprobación de que los tests detectan los fallos:** al quitar a propósito la protección CSRF fallan 7 tests, y al
  hacer que la API vuelva a enviar rutas del disco fallan los tests de "sin rutas". En la 1.4.0, al quitar el puerto
  en exclusiva y al dejar que quien entra al compartir pueda apagar la app, fallan sus tests. Después se restauró
  el código.
- **Repositorio:** antes de hacerlo público se revisaron el código y todo el historial para que no contuvieran datos
  personales ni secretos.

Más detalles en las [notas técnicas](docs/NOTAS-TECNICAS.md).

## Recomendaciones para quien comparte la app

- Usa `SHARE=auto` o una clave larga e imposible de adivinar, y envíala por un canal distinto al de la
  dirección del túnel.
- Comparte solo mientras haga falta y **cierra el túnel al terminar**.
- Comparte solo con personas de confianza: todas ven el mismo panel y pueden descargar los resultados de
  las demás.
- Mantén al día la app, [Python](https://github.com/python/cpython), [Tesseract](https://github.com/tesseract-ocr/tesseract) y el programa del túnel.
  Si guardas el token del túnel (por ejemplo, el de ngrok), no lo compartas y cámbialo si se ha expuesto.

## Limitaciones conocidas

- **Panel compartido:** en modo compartir, todas las personas conectadas ven el mismo panel. Es una
  decisión de diseño: la app está pensada para compartirse con gente de confianza.
- **Servidor sencillo:** la app usa el servidor de [Flask](https://github.com/pallets/flask), pensado
  para uso local. El modo compartir es para ratos puntuales, no para dejar la app abierta a internet de
  forma permanente.
- **Archivos de otras personas:** los PDF y las imágenes los leen [PyMuPDF](https://github.com/pymupdf/PyMuPDF)
  y [Tesseract](https://github.com/tesseract-ocr/tesseract). Como cualquier programa que abre archivos, pueden tener fallos; por eso conviene
  mantenerlos actualizados y compartir solo con gente de confianza.
- **Sin política de contenido (CSP):** la interfaz usa [Tailwind](https://github.com/tailwindlabs/tailwindcss) y [Alpine.js](https://github.com/alpinejs/alpine) sin compilar, que necesitan
  evaluar código en el navegador. El riesgo es bajo porque la página nunca muestra contenido como HTML.
