"""Lo común a la compilación de Windows (packaging/windows/compilar.py) y de Linux (packaging/linux/compilar.py)."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def paso(titulo):
    print(f"\n=== {titulo}", flush=True)


def ejecutar(*orden, **kw):
    subprocess.run([str(x) for x in orden], cwd=RAIZ, check=True, **kw)


def mb(ruta):
    ruta = Path(ruta)
    n = ruta.stat().st_size if ruta.is_file() else sum(
        p.stat().st_size for p in ruta.rglob("*") if p.is_file() and not p.is_symlink())
    return f"{n / 1024 / 1024:.1f} MB"


def autoprueba(exe, entorno=None):
    """--autoprueba del programa compilado: termina la compilación si falla."""
    with tempfile.TemporaryDirectory() as d:
        informe = Path(d) / "informe.txt"
        r = subprocess.run([str(exe), "--autoprueba", str(informe)], timeout=300, env=entorno,
                           stdout=subprocess.DEVNULL)  # el informe se lee del archivo
        print(informe.read_text(encoding="utf-8") if informe.exists() else "(sin informe)")
        if r.returncode != 0:
            sys.exit(f"La autoprueba de {Path(exe).name} ha fallado (código {r.returncode}).")


def medir_arranque(exe):
    """Segundos hasta que la página responde, como al abrirla (sin navegador y con datos aparte)."""
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, ZZ_DATA_DIR=d)
        env.pop("PORT", None)
        inicio = time.monotonic()
        proc = subprocess.Popen([str(exe), "--no-browser"], env=env)
        info = Path(d) / ".zz-instancia.json"
        try:
            while time.monotonic() - inicio < 60:
                try:
                    puerto = json.loads(info.read_text(encoding="utf-8"))["port"]
                    with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/", timeout=2) as r:
                        r.read()
                    segundos = time.monotonic() - inicio
                    print(f"Arranque: la página responde en {segundos:.1f} s")
                    req = urllib.request.Request(f"http://127.0.0.1:{puerto}/api/quit", data=b"{}", method="POST",
                                                 headers={"Content-Type": "application/json"})
                    urllib.request.urlopen(req, timeout=5).read()
                    proc.wait(timeout=20)
                    return segundos
                except (OSError, ValueError, KeyError):
                    time.sleep(0.05)
            sys.exit("La app no ha arrancado en 60 s.")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
