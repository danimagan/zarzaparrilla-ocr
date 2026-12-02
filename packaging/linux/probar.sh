#!/usr/bin/env bash
# Prueba la app de Linux como la usaría una persona, pero sin navegador, en un contenedor de cada distribución
# (GitHub Actions, compilar.yml). Se lanza desde la raíz del código, con los paquetes en dist/ (y dist/prueba).
#
#   probar.sh programa ORDEN            autoprueba de la app instalada, que no le falte ninguna librería y que
#                                       estén la entrada del menú (con «Abrir con») y los iconos
#   probar.sh appimage ARCHIVO          autoprueba del AppImage y que no le falte ninguna librería (sin FUSE:
#                                       se extrae y se ejecuta)
#   probar.sh abrir-con ORDEN...        dos archivos a la vez con «Abrir con»: queda una sola app abierta, que
#                                       lee los dos y guarda los resultados en Documentos; después, la cierra
#   probar.sh instalar-encima deb|rpm   instala la revisión 2 (dist/prueba) con la app abierta, que sigue
#                                       hasta que se cierra, y prueba la nueva
#   probar.sh desinstalado              no queda nada del .deb o del .rpm, y los resultados siguen ahí
#
# Los resultados van a una carpeta temporal (ZZ_DOCUMENTS_DIR), no a Documentos.
set -euo pipefail

ID=zarzaparrilla-ocr
DOCUMENTOS="${ZZ_DOCUMENTS_DIR:-/tmp/zz-probar-documentos}"     # se comprueba también tras desinstalar
export ZZ_DOCUMENTS_DIR="$DOCUMENTOS"
RESULTADOS="$DOCUMENTOS/Zarzaparrilla OCR"
DATOS="${XDG_DATA_HOME:-$HOME/.local/share}/$ID"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

fallo() { echo "FALLO: $*" >&2; exit 1; }

esperar() {      # $1: segundos; $2: qué falla; luego, la condición
    local fin=$((SECONDS + $1)) que="$2"; shift 2
    until "$@"; do
        [ "$SECONDS" -lt "$fin" ] || fallo "$que"
        sleep 0.3
    done
}

autoprueba() {
    timeout 300 "$@" --autoprueba "$TMP/informe.txt" > /dev/null || {
        cat "$TMP/informe.txt" 2> /dev/null; fallo "autoprueba de $*"; }
    cat "$TMP/informe.txt"
}

# Cada archivo ELF de la carpeta, con sus librerías resueltas como al ejecutarse (la app arranca con
# LD_LIBRARY_PATH en su carpeta _internal): las del sistema las pone la distribución (dependencias del paquete).
librerias() {
    local carpeta="$1" faltan="" f r
    while IFS= read -r -d '' f; do
        [ "$(head -c 4 "$f" | od -An -c | tr -d ' ')" = '177ELF' ] || continue
        r="$(LD_LIBRARY_PATH="$carpeta/_internal" ldd "$f" 2> /dev/null | grep 'not found' || true)"
        [ -z "$r" ] || faltan+="${f#"$carpeta"/}:"$'\n'"$r"$'\n'
    done < <(find "$carpeta" -type f -print0)
    [ -z "$faltan" ] || { echo "$faltan"; fallo "faltan librerías del sistema"; }
    echo "Librerías: no falta ninguna"
}

abiertas() {     # cuántas copias de la app hay en marcha (también de una versión ya sustituida)
    local n=0 p e
    for p in /proc/[0-9]*; do
        e="$(readlink "$p/exe" 2> /dev/null)" || continue
        case "$e" in */$ID|*/$ID" (deleted)") n=$((n + 1)) ;; esac
    done
    echo "$n"
}

ninguna_abierta() { [ "$(abiertas)" = 0 ]; }
en_marcha() { [ -f "$DATOS/.zz-instancia.json" ]; }
resultados() { [ -f "$RESULTADOS/Receta de la abuela.md" ] && [ -f "$RESULTADOS/Factura nº 12.md" ]; }

orden="${1:-}"; shift || true
case "$orden" in
    programa)
        [ -x "/opt/$ID/$ID" ] || fallo "no está el programa en /opt/$ID"
        [ -L "/usr/bin/$ID" ] || fallo "no está la orden /usr/bin/$ID"
        # Lleva al programa instalado (en Fedora, /usr/sbin es /usr/bin: puede encontrarse por los dos)
        [ "$(readlink -f "$(command -v "$1")")" = "/opt/$ID/$ID" ] || fallo "la orden $1 no abre /opt/$ID/$ID"
        for f in LICENSE.txt AVISOS_TERCEROS.txt licencias/pymupdf-COPYING _internal/tesseract/tesseract; do
            [ -e "/opt/$ID/$f" ] || fallo "falta $f"
        done
        escritorio="/usr/share/applications/$ID.desktop"
        [ -f "$escritorio" ] || fallo "no está en el menú de aplicaciones"
        grep -q '^MimeType=application/pdf;image/png;' "$escritorio" || fallo "no sale en «Abrir con»"
        grep -q "^Exec=$ID %F" "$escritorio" || fallo "orden del menú inesperada"
        for icono in 48x48/apps/$ID.png 256x256/apps/$ID.png scalable/apps/$ID.svg; do
            [ -f "/usr/share/icons/hicolor/$icono" ] || fallo "falta el icono $icono"
        done
        echo "Instalación correcta: programa, orden, menú, «Abrir con» e iconos"
        autoprueba "$@"
        librerias "/opt/$ID" ;;
    appimage)
        archivo="$(readlink -f "$1")"
        chmod +x "$archivo"
        APPIMAGE_EXTRACT_AND_RUN=1 autoprueba "$archivo"
        (cd "$TMP" && "$archivo" --appimage-extract > /dev/null)
        [ -f "$TMP/squashfs-root/$ID.desktop" ] || fallo "el AppImage no lleva su entrada del menú"
        librerias "$TMP/squashfs-root/usr/lib/$ID" ;;
    abrir-con)
        ninguna_abierta || fallo "ya hay una app abierta"
        rm -rf "$RESULTADOS"
        # La misma orden que usa el gestor de archivos (con --no-browser para no abrir el navegador)
        for f in dist/prueba/muestras/*; do
            "$@" --no-browser "$(readlink -f "$f")" &
        done
        esperar 90 "desde «Abrir con» no se han guardado los dos resultados" resultados
        sleep 2
        [ "$(abiertas)" = 1 ] || fallo "debería quedar una sola app abierta y hay $(abiertas)"
        grep -q Mancha "$RESULTADOS/Receta de la abuela.md" || fallo "el texto de la imagen no es el esperado"
        echo "Correcto: dos aperturas, una sola app y los dos resultados en Documentos"
        "$@" --cerrar || fallo "--cerrar no ha cerrado la app"
        esperar 20 "la app sigue abierta" ninguna_abierta
        wait
        echo "Correcto: cerrada" ;;
    instalar-encima)
        tipo="$1"
        "$ID" --no-browser > /dev/null 2>&1 &
        esperar 30 "la app instalada no arranca" en_marcha
        case "$tipo" in
            deb) apt-get install -y -q --no-install-recommends "$(readlink -f dist/prueba/*.deb)" > /dev/null
                 revision="$(dpkg-query -W -f='${Version}' $ID)"; revision="${revision##*-}" ;;
            rpm) if command -v zypper > /dev/null; then
                     zypper -n -q install -y --allow-unsigned-rpm "$(readlink -f dist/prueba/*.rpm)"
                 else dnf install -y -q "$(readlink -f dist/prueba/*.rpm)"; fi
                 revision="$(rpm -q --qf '%{RELEASE}' $ID)" ;;
            *) fallo "tipo de paquete desconocido: $tipo" ;;
        esac
        [ "$revision" = 2 ] || fallo "sigue instalada la revisión $revision"
        [ "$(abiertas)" = 1 ] || fallo "la app abierta no ha seguido en marcha al instalar encima"
        "$ID" --cerrar || fallo "la nueva no ha podido cerrar la que estaba abierta"
        esperar 20 "la app sigue abierta" ninguna_abierta
        wait
        echo "Correcto: instalada la revisión 2 con la app abierta, que ha seguido hasta cerrarla"
        autoprueba "$ID" ;;
    desinstalado)
        quedan=""
        for r in "/opt/$ID" "/usr/bin/$ID" "/usr/share/applications/$ID.desktop"; do
            if [ -e "$r" ] || [ -L "$r" ]; then quedan+=" $r"; fi
        done
        quedan+="$(find /usr/share/icons/hicolor -name "$ID.*" -printf ' %p' 2> /dev/null || true)"
        [ -z "$quedan" ] || fallo "la desinstalación ha dejado:$quedan"
        resultados || fallo "la desinstalación ha borrado los resultados"
        echo "Desinstalación limpia: no queda nada del programa, y los resultados siguen ahí" ;;
    *)
        sed -n '2,17p' "$0"; exit 1 ;;
esac
