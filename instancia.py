"""Una sola copia de la app abierta y su servidor local, con un puerto propio.

- **Una sola copia:** la primera que arranca bloquea un archivo en su carpeta de datos y anota en qué
  puerto escucha. Si se abre otra vez (desde el menú o con «Abrir con»), la nueva no arranca otro servidor:
  le pasa los archivos a la que ya está abierta, abre una pestaña y termina.
- **Puerto:** uno fijo y poco usado (el navegador guarda el tema claro/oscuro por puerto), con alternativas
  si otro programa lo ocupa.
- **En exclusiva:** en Windows, el servidor de Werkzeug deja que otro programa escuche en el mismo puerto a
  la vez (SO_REUSEADDR). Aquí el puerto se abre en exclusiva y se le pasa ya abierto.
"""
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from werkzeug.serving import ThreadedWSGIServer

from plataforma import APP_ID

HOST = "127.0.0.1"
PREFERRED_PORT = 25467
PORT_TRIES = 10


def bind_socket(port):
    """Abre el puerto solo para esta app. OSError si está ocupado."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if sys.platform == "win32":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # en Linux no permite compartirlo
        sock.bind((HOST, port))
        sock.listen(128)
    except OSError:
        sock.close()
        raise
    return sock


def create_server(app, port=None):
    """Servidor en el puerto pedido o en el primero libre de los preferidos."""
    ports = [port] if port else range(PREFERRED_PORT, PREFERRED_PORT + PORT_TRIES)
    error = None
    for p in ports:
        try:
            sock = bind_socket(p)
        except OSError as e:
            error = e
            continue
        server = ThreadedWSGIServer(HOST, p, app, fd=sock.fileno())
        server.own_socket = sock  # se cierra con el servidor
        return server
    raise OSError(f"No hay ningún puerto libre para la app ({ports[0]}…{ports[-1]}).") from error


def is_ours(port, timeout=1.5):
    """¿En ese puerto responde esta app? (y no otro programa)."""
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/api/status", timeout=timeout) as r:
            return json.loads(r.read()).get("app") == APP_ID
    except (OSError, ValueError, AttributeError):
        return False


def forward_files(port, paths, timeout=10):
    """Pasa los archivos de «Abrir con» a la copia que ya está abierta."""
    return _post(port, "/api/open-files", {"paths": [str(p) for p in paths]}, timeout)


def request_quit(port, timeout=10):
    """Pide a la copia abierta que se cierre (como el botón «Cerrar»)."""
    return _post(port, "/api/quit", {}, timeout)


def _post(port, path, data, timeout):
    body = json.dumps(data).encode()
    req = urllib.request.Request(f"http://{HOST}:{port}{path}", data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read())
        except ValueError:
            return {"error": f"La app respondió con el código {e.code}."}
    except (OSError, ValueError) as e:
        return {"error": str(e)}


class Instance:
    """El candado que asegura una sola copia por carpeta de datos."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.lock_path = self.folder / ".zz-instancia.lock"
        self.info_path = self.folder / ".zz-instancia.json"
        self._fh = None

    def acquire(self):
        """True si esta es la primera copia. El sistema suelta el candado si la app se cierra de golpe."""
        self.folder.mkdir(parents=True, exist_ok=True)
        fh = open(self.lock_path, "a+b")  # noqa: SIM115 - queda abierto mientras dure la app
        try:
            if sys.platform == "win32":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        self._fh = fh
        return True

    def publish(self, port):
        tmp = self.info_path.with_name(self.info_path.name + ".tmp")
        tmp.write_text(json.dumps({"port": port, "pid": os.getpid()}), encoding="utf-8")
        os.replace(tmp, self.info_path)

    def running_port(self, timeout=20):
        """Puerto de la copia ya abierta; espera un poco por si aún está arrancando."""
        end = time.monotonic() + timeout
        while True:
            try:
                port = int(json.loads(self.info_path.read_text(encoding="utf-8"))["port"])
            except (OSError, ValueError, KeyError, TypeError):
                port = None
            if port and is_ours(port):
                return port
            if time.monotonic() >= end:
                return None
            time.sleep(0.2)

    def release(self):
        try:
            self.info_path.unlink(missing_ok=True)
        except OSError:
            pass
        if self._fh:
            self._fh.close()
            self._fh = None
