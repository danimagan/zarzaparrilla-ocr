#!/bin/sh
# Prepara un AlmaLinux 9 (glibc 2.34, la mínima admitida) para compilar la app de Linux. Lo usan GitHub Actions
# (compilar.yml) y la compilación en local (packaging/linux/contenedor.sh).
#
#     preparar-almalinux.sh [paquetes] [python]       (sin nada, los dos pasos)
#
# - paquetes: las herramientas y las librerías de imagen con las que se compila Tesseract
#   (packaging/linux/tesseract.py).
# - python: Python, con su biblioteca compartida (la que mete PyInstaller), en /opt/python, si aún no está
#   (GitHub Actions lo guarda en caché). Se compila desde su código, comprobado con su SHA-256: el de
#   AlmaLinux 9 es demasiado antiguo.
set -eu
PASOS="${*:-paquetes python}"

PYTHON_VERSION=3.14.10
PYTHON_SHA256=de414a57119abef52784d8993e341d53aed635fc2b05c2607d9f98a2c5b72032

case " $PASOS " in *" paquetes "*)
    dnf install -y -q epel-release dnf-plugins-core
    dnf config-manager --set-enabled crb
    dnf install -y -q --setopt=install_weak_deps=False \
        gcc gcc-c++ make cmake patchelf binutils file findutils tar xz gzip zstd git rpm squashfs-tools \
        desktop-file-utils \
        openssl-devel bzip2-devel libffi-devel zlib-devel xz-devel libuuid-devel \
        libpng-devel libjpeg-turbo-devel libtiff-devel libwebp-devel giflib-devel openjpeg2-devel
esac

case " $PASOS " in *" python "*) ;; *) exit 0 ;; esac
if [ -x /opt/python/bin/python3.14 ]; then
    echo "Python $(/opt/python/bin/python3.14 -V) ya está en /opt/python"
    exit 0
fi
cd /tmp
curl -fsSLO "https://www.python.org/ftp/python/$PYTHON_VERSION/Python-$PYTHON_VERSION.tar.xz"
echo "$PYTHON_SHA256  Python-$PYTHON_VERSION.tar.xz" | sha256sum -c
tar xf "Python-$PYTHON_VERSION.tar.xz"
cd "Python-$PYTHON_VERSION"
./configure -q --prefix=/opt/python --enable-shared LDFLAGS='-Wl,-rpath,/opt/python/lib'
make -s -j"$(nproc)"
make -s install > /dev/null
# Sin la información de depuración: libpython y sus módulos ocupan 50 MB menos dentro de la app
strip --strip-unneeded /opt/python/lib/libpython3.14.so.1.0 /opt/python/lib/python3.14/lib-dynload/*.so
cd /tmp
rm -rf "Python-$PYTHON_VERSION" "Python-$PYTHON_VERSION.tar.xz"
/opt/python/bin/python3.14 -V
