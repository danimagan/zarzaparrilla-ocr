#!/bin/sh
# Compila la app de Linux en local como GitHub Actions: en un contenedor de AlmaLinux 9, con podman (o docker).
#
#     packaging/linux/contenedor.sh          deja en dist/ el .deb, el .rpm y el AppImage
#
# La primera vez prepara una imagen (zarzaparrilla-compilar) con las herramientas y Python 3.14, y compila
# Tesseract en packaging/build/tesseract-compilado: tarda unos minutos. Las siguientes, se reutilizan.
# Ejecútalo desde una carpeta de Linux (en WSL, mejor en ~ que en /mnt/c, que es mucho más lenta).
set -eu
cd "$(dirname "$0")/../.."
MOTOR="$(command -v podman || command -v docker || true)"
[ -n "$MOTOR" ] || { echo "Hace falta podman (sudo apt install podman) o docker." >&2; exit 1; }
IMAGEN=localhost/zarzaparrilla-compilar:almalinux9

if ! "$MOTOR" image exists "$IMAGEN" 2> /dev/null && ! "$MOTOR" image inspect "$IMAGEN" > /dev/null 2>&1; then
    "$MOTOR" rm -f zarzaparrilla-preparar > /dev/null 2>&1 || true
    "$MOTOR" run --name zarzaparrilla-preparar -v "$PWD/packaging/linux:/preparar:ro,z" almalinux:9 \
        sh /preparar/preparar-almalinux.sh
    "$MOTOR" commit zarzaparrilla-preparar "$IMAGEN"
    "$MOTOR" rm zarzaparrilla-preparar
fi

exec "$MOTOR" run --rm -v "$PWD:/app:z" -w /app -e CI "$IMAGEN" sh -c '
    set -e
    /opt/python/bin/python3.14 -m venv /tmp/venv
    /tmp/venv/bin/python -m pip install -q -r requirements-build.txt
    /tmp/venv/bin/python -I packaging/linux/compilar.py "$@"
' compilar "$@"
