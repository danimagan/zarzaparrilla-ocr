"""Zarzaparrilla OCR: servidor local.

Sirve la página y procesa una cola de archivos, uno detrás de otro, con el motor de la
skill `ocr` (.claude/skills/ocr/scripts/ocr.py). Todo funciona en este equipo y es gratis.

    python app.py            -> http://127.0.0.1:5000
"""
import hmac
import io
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
import zipfile
from collections import OrderedDict, deque
from pathlib import Path
from urllib.parse import urlsplit

from flask import (Flask, Response, abort, g, jsonify, redirect, request, send_file,
                   send_from_directory)

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / ".claude" / "skills" / "ocr" / "scripts"))
import ocr  # noqa: E402

# Dónde quedan las subidas y los resultados de los archivos soltados. Los tests usan
# ZZ_DATA_DIR para trabajar en una carpeta temporal sin tocar la del usuario.
DATA_DIR = Path(os.environ.get("ZZ_DATA_DIR") or ROOT)
UPLOADS = DATA_DIR / ".uploads"
DROP_OUTPUT = DATA_DIR / "texto-extraido"
OUT_DIRNAME = ocr.OUT_DIRNAME
HOST, PORT = "127.0.0.1", int(os.environ.get("PORT", 5000))
DEV = "--dev" in sys.argv
# Modo compartir: SHARE=<clave> abre la app a través de un túnel (p. ej. ngrok).
# Pide esa clave, y desactiva lo que tocaría el disco de este equipo.
# SHARE=auto genera una clave aleatoria y la muestra al arrancar.
SHARE_KEY = os.environ.get("SHARE") or ""
if SHARE_KEY.lower() == "auto":
    SHARE_KEY = secrets.token_urlsafe(18)
SHARE = bool(SHARE_KEY)
SHARE_MIN_KEY = 16
# Endpoints que acceden al disco del anfitrión: se bloquean al compartir
SHARE_BLOCKED = {"folder", "pick_folder", "open_folder"}
# Intentos de clave fallidos: como mucho LOGIN_MAX_FAILS por LOGIN_WINDOW segundos (en total,
# porque tras un túnel todas las peticiones llegan desde 127.0.0.1)
LOGIN_MAX_FAILS, LOGIN_WINDOW = 10, 60
login_fails = deque()
# Límites de subida: más estrictos al compartir, porque suben personas de fuera
MAX_UPLOAD_MB = int(os.environ.get("ZZ_MAX_UPLOAD_MB") or (300 if SHARE else 2048))
MAX_PENDING = 30 if SHARE else 1000
# En WSL la app corre en Linux, pero el usuario ve y escribe rutas de Windows
IS_WSL = sys.platform == "linux" and "microsoft" in os.uname().release.lower()


def to_local(raw):
    """C:\\Users\\x -> /mnt/c/Users/x cuando la app corre en WSL."""
    m = re.match(r"^([A-Za-z]):[\\/]*(.*)$", raw)
    if IS_WSL and m:
        return Path("/mnt") / m.group(1).lower() / m.group(2).replace("\\", "/")
    return Path(os.path.expandvars(os.path.expanduser(raw)))


def to_display(path):
    """/mnt/c/Users/x -> C:\\Users\\x para que el usuario reconozca la ruta."""
    m = re.match(r"^/mnt/([a-z])(?:/(.*))?$", str(path))
    if IS_WSL and m:
        return f"{m.group(1).upper()}:\\" + (m.group(2) or "").replace("/", "\\")
    return str(path)

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 ** 2  # por petición de subida

TOOLS, LANGS = ocr.detect_tools()
LANG, MISSING_LANGS = ocr.pick_langs("spa+eng", LANGS) if TOOLS["tesseract"] else ("", [])

jobs = OrderedDict()
lock = threading.Lock()
wake = threading.Event()


def new_job(path, origin, out_dir, display_name=None):
    job = {
        "id": uuid.uuid4().hex[:12],
        "name": display_name or path.name,
        "path": str(path),
        "origin": origin,  # "drop" | "folder"
        "out_dir": str(out_dir),
        "kind": "pdf" if path.suffix.lower() in ocr.PDF_EXTS else "image",
        "size": path.stat().st_size,
        "state": "queued",  # queued | working | done | warning | error | cancelled
        "done": 0,
        "total": 0,
        "method": None,
        "confidence": None,
        "message": "",
        "outputs": {},
        "preview": "",
        "created": time.time(),
        "_cancel": False,
    }
    with lock:
        jobs[job["id"]] = job
    wake.set()
    return job


def public(job):
    """Lo que ve la página: sin rutas del disco (al compartir, las vería otra persona)."""
    data = {k: v for k, v in job.items()
            if not k.startswith("_") and k not in ("path", "out_dir")}
    data["outputs"] = {fmt: True for fmt in job["outputs"]}
    return data


STATE_MESSAGES = {
    "needs_vision": "No se ha encontrado texto legible. Puede ser una foto sin texto, letra "
                    "manuscrita o una imagen muy borrosa.",
    "skipped": "Este tipo de archivo no es compatible.",
}


def worker():
    while True:
        wake.wait()
        with lock:
            job = next((j for j in jobs.values() if j["state"] == "queued"), None)
            if job is None:
                wake.clear()
                continue
            job["state"] = "working"

        def progress(done, total, job=job):
            job["done"], job["total"] = done, total

        try:
            res = ocr.extract(job["path"], TOOLS, LANGS, "spa+eng", progress=progress,
                              cancel=lambda job=job: job["_cancel"])
            job["method"] = res.get("method")
            job["confidence"] = res.get("confidence")
            if not res["pages"] or not any(p.strip() for p in res["pages"]):
                job["state"] = "error"
                job["message"] = STATE_MESSAGES.get(res["status"]) or res.get("note") or ""
                continue
            job["outputs"] = ocr.write_outputs(job["path"], res, ocr.FORMATS, job["out_dir"])
            text = "\n\n".join(p.strip() for p in res["pages"] if p.strip())
            job["preview"] = text[:4000]
            job["chars"] = len(text)
            job["pages"] = len(res["pages"])
            if res["status"] == "low_confidence":
                job["state"] = "warning"
                job["message"] = res.get("note") or (
                    "El texto puede tener errores: la imagen no se lee del todo bien. "
                    "Revísalo antes de usarlo.")
            else:
                job["state"] = "done"
        except ocr.Cancelled:
            job["state"] = "cancelled"
            job["message"] = "Cancelado."
        except Exception as e:  # un archivo dañado no debe parar la cola
            job["state"] = "error"
            job["message"] = friendly_error(e)
        finally:
            if job["origin"] == "drop":
                # el original subido ya no hace falta; los resultados quedan en texto-extraido
                Path(job["path"]).unlink(missing_ok=True)
                try:
                    Path(job["path"]).parent.rmdir()
                except OSError:
                    pass


def friendly_error(exc):
    text = str(exc).lower()
    if "password" in text or "encrypted" in text:
        return "El PDF está protegido con contraseña."
    if "cannot open" in text or "format" in text or "broken" in text:
        return "No se ha podido abrir el archivo. Puede que esté dañado."
    return "Algo ha fallado al leer este archivo."


# ---------- Seguridad ----------

LOGIN_HTML = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zarzaparrilla OCR</title>
<style>
  :root{color-scheme:light dark}
  body{font-family:system-ui,Segoe UI,sans-serif;background:#0E1E52;color:#EEF1FA;
       display:grid;place-items:center;min-height:100vh;margin:0;padding:16px}
  form{background:#182B6E;padding:28px;border-radius:14px;max-width:340px;width:100%;
       box-shadow:0 10px 30px rgba(0,0,0,.3)}
  h1{font-size:1.25rem;margin:0 0 4px}
  p{color:#C3CCEA;font-size:.95rem;margin:.2rem 0 1.1rem}
  input{width:100%;box-sizing:border-box;padding:12px;font-size:1rem;border-radius:8px;
        border:1px solid #6F8AE6;background:#0E1E52;color:#EEF1FA;margin-bottom:12px}
  button{width:100%;padding:12px;font-size:1rem;font-weight:700;border:0;border-radius:8px;
         background:#3355C9;color:#fff;cursor:pointer}
  .error{color:#F6C26B;font-weight:700}
</style></head><body>
<form method="post" action="/">
  <h1>Zarzaparrilla OCR</h1>
  <p>Introduce la clave de acceso para probar la aplicación.</p>
  {error}
  <input type="password" name="key" placeholder="Clave de acceso" autocomplete="current-password" autofocus>
  <button type="submit">Entrar</button>
</form></body></html>"""


def login_page(error="", status=200):
    msg = f'<p class="error" role="alert">{error}</p>' if error else ""
    return Response(LOGIN_HTML.replace("{error}", msg), status=status, mimetype="text/html")


def same_origin():
    """¿La petición viene de la propia página? Bloquea las órdenes enviadas desde otras webs (CSRF).

    Los navegadores indican el origen con Sec-Fetch-Site u Origin. Los clientes que no son un
    navegador (curl, los tests) no envían ninguna de las dos y no corren el riesgo de CSRF.
    """
    site = request.headers.get("Sec-Fetch-Site")
    if site:
        return site in ("same-origin", "none")
    origin = request.headers.get("Origin")
    return not origin or urlsplit(origin).netloc == request.host


def too_many_fails():
    now = time.monotonic()
    while login_fails and now - login_fails[0] > LOGIN_WINDOW:
        login_fails.popleft()
    return len(login_fails) >= LOGIN_MAX_FAILS


@app.before_request
def guard():
    # Ninguna web ajena puede dar órdenes a la app (subir, cancelar, abrir carpetas...).
    if request.method not in ("GET", "HEAD", "OPTIONS") and not same_origin():
        abort(403)
    # Modo local (por defecto): solo este equipo.
    if not SHARE:
        host = (request.host or "").split(":")[0]
        if (request.remote_addr not in ("127.0.0.1", "::1")
                or host not in ("127.0.0.1", "localhost")):
            abort(403)
        return
    # Modo compartir: no dejar que nadie toque el disco de este equipo.
    if request.endpoint in SHARE_BLOCKED:
        abort(403)
    # Clave: del formulario de acceso, de la cookie o de ?key= (para scripts).
    if request.endpoint == "login":
        provided = request.form.get("key", "")
    else:
        provided = request.args.get("key") or request.cookies.get("share_key") or ""
    if provided:
        # Con demasiados intentos fallidos se bloquea todo un rato, también la clave buena:
        # así nadie puede seguir probando claves.
        if too_many_fails():
            if request.endpoint in ("index", "login"):
                return login_page("Demasiados intentos. Espera un minuto y vuelve a probar.", 429)
            abort(429)
        if hmac.compare_digest(provided.encode(), SHARE_KEY.encode()):
            g.share_ok = True
            if request.endpoint == "index" and "key" in request.args:
                return redirect("/", code=303)  # quitar la clave de la dirección
            return
        login_fails.append(time.monotonic())
        if request.endpoint == "login":
            return login_page("La clave no es correcta.", 401)
    # Sin clave válida: mostrar la pantalla de acceso; las APIs devuelven 403.
    if request.endpoint == "index":
        return login_page()
    abort(403)


@app.after_request
def security_headers(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")  # nadie puede meter la app dentro de otra web
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    # Con una clave válida, recordarla en una cookie para no repetirla.
    if SHARE and getattr(g, "share_ok", False):
        resp.set_cookie("share_key", SHARE_KEY, httponly=True, samesite="Lax",
                        secure=True, max_age=86400)
    return resp


@app.errorhandler(413)
def too_large(_):
    return jsonify({"error": f"Es demasiado grande: como máximo {MAX_UPLOAD_MB} MB de una vez."}), 413


# ---------- Rutas ----------

@app.get("/")
def index():
    return send_from_directory(ROOT / "static", "index.html")


@app.post("/")
def login():
    """Formulario de acceso del modo compartir: si la clave es buena (lo comprueba guard), entrar."""
    return redirect("/", code=303)


@app.get("/static/<path:name>")
def static_files(name):
    return send_from_directory(ROOT / "static", name)


@app.get("/api/status")
def status():
    return jsonify({
        "ready": bool(TOOLS["tesseract"]),
        "lang": LANG,
        "missingLangs": MISSING_LANGS,
        "pdf": bool(TOOLS["pymupdf"]),
        "dropOutput": "" if SHARE else to_display(DROP_OUTPUT),
        "extensions": sorted(ocr.SUPPORTED_EXTS),
        "dev": DEV,
        "share": SHARE,
    })


@app.get("/api/dev-version")
def dev_version():
    """Modo desarrollo: cambia cuando se guarda algún archivo de static/ (la página se recarga)."""
    if not DEV:
        abort(404)
    stamp = max((p.stat().st_mtime for p in (ROOT / "static").rglob("*") if p.is_file()), default=0)
    return jsonify({"version": stamp})


@app.post("/api/upload")
def upload():
    files = request.files.getlist("files")
    if not files:
        return jsonify({"error": "No ha llegado ningún archivo."}), 400
    with lock:
        pending = sum(j["state"] in ("queued", "working") for j in jobs.values())
    if pending + len(files) > MAX_PENDING:
        return jsonify({"error": f"Hay demasiados archivos esperando (como máximo {MAX_PENDING}). "
                                 "Espera a que terminen y vuelve a probar."}), 429
    created, rejected = [], []
    for f in files:
        name = Path(f.filename or "archivo").name
        if Path(name).suffix.lower() not in ocr.SUPPORTED_EXTS:
            rejected.append(name)
            continue
        folder = UPLOADS / uuid.uuid4().hex[:8]
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / safe_name(name)
        f.save(dest)
        created.append(public(new_job(dest, "drop", DROP_OUTPUT, display_name=name)))
    return jsonify({"jobs": created, "rejected": rejected})


@app.post("/api/folder")
def folder():
    data = request.get_json(silent=True) or {}
    raw = (data.get("path") or "").strip().strip('"')
    recursive = bool(data.get("recursive"))
    if not raw:
        return jsonify({"error": "Escribe o elige una carpeta."}), 400
    path = to_local(raw)
    if not path.is_dir():
        return jsonify({"error": "No encuentro esa carpeta. Revisa que la ruta esté bien escrita."}), 400
    files = list(ocr.expand([path], recursive=recursive))
    if not files:
        return jsonify({"error": "En esa carpeta no hay PDFs ni imágenes compatibles.",
                        "folder": to_display(path)}), 404
    created = []
    for f in files:
        out = path / OUT_DIRNAME
        if recursive and f.parent != path:
            out = out / f.parent.relative_to(path)
        label = str(f.relative_to(path)) if recursive else f.name
        created.append(public(new_job(f, "folder", out, display_name=label)))
    return jsonify({"jobs": created, "folder": to_display(path),
                    "output": to_display(path / OUT_DIRNAME)})


# Selector de carpetas nativo de Windows; desde WSL se lanza a través de powershell.exe
PICKER_PS = (
    "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
    "Add-Type -AssemblyName System.Windows.Forms;"
    "$o=New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
    "$f=New-Object System.Windows.Forms.FolderBrowserDialog;"
    "$f.Description='Elige la carpeta con tus documentos';"
    "if($f.ShowDialog($o) -eq 'OK'){$f.SelectedPath}"
)


@app.post("/api/pick-folder")
def pick_folder():
    """Abre el selector de carpetas de Windows en este equipo (el servidor es local)."""
    if IS_WSL:
        cmd = ["powershell.exe", "-NoProfile", "-STA", "-Command", PICKER_PS]
    else:
        code = ("import tkinter as t, tkinter.filedialog as f; r=t.Tk(); r.withdraw(); "
                "r.attributes('-topmost', True); "
                "print(f.askdirectory(title='Elige la carpeta con tus documentos') or '')")
        cmd = [sys.executable, "-c", code]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=600)
    except Exception:
        return jsonify({"error": "No se pudo abrir el selector. Escribe la ruta a mano."}), 500
    chosen = res.stdout.strip()
    if chosen and not IS_WSL:
        chosen = str(Path(chosen))
    return jsonify({"path": chosen})


@app.get("/api/jobs")
def list_jobs():
    with lock:
        return jsonify({"jobs": [public(j) for j in jobs.values()]})


@app.post("/api/jobs/<jid>/cancel")
def cancel(jid):
    job = jobs.get(jid) or abort(404)
    if job["state"] == "queued":
        job["state"] = "cancelled"
        job["message"] = "Cancelado."
    elif job["state"] == "working":
        job["_cancel"] = True
    return jsonify(public(job))


@app.post("/api/jobs/clear")
def clear():
    with lock:
        for jid in [k for k, j in jobs.items() if j["state"] not in ("queued", "working")]:
            del jobs[jid]
    return jsonify({"ok": True})


@app.get("/api/jobs/<jid>/text")
def full_text(jid):
    job = jobs.get(jid) or abort(404)
    txt = job["outputs"].get("txt")
    if not txt or not Path(txt).exists():
        abort(404)
    return Path(txt).read_text(encoding="utf-8").replace("\f", ""), 200, {
        "Content-Type": "text/plain; charset=utf-8"}


@app.get("/api/jobs/<jid>/download/<fmt>")
def download(jid, fmt):
    job = jobs.get(jid) or abort(404)
    path = job["outputs"].get(fmt)
    if not path or not Path(path).exists():
        abort(404)
    return send_file(path, as_attachment=True, download_name=Path(path).name)


@app.get("/api/download-all")
def download_all():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        seen = set()
        for job in list(jobs.values()):
            for path in job["outputs"].values():
                p = Path(path)
                if p.exists() and p.name not in seen:
                    seen.add(p.name)
                    z.write(p, p.name)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="texto-extraido.zip",
                     mimetype="application/zip")


@app.post("/api/open-folder")
def open_folder():
    """Abre en el Explorador la carpeta donde quedaron los resultados."""
    data = request.get_json(silent=True) or {}
    jid = data.get("job")
    target = Path(jobs[jid]["out_dir"]) if jid in jobs else DROP_OUTPUT
    target.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        os.startfile(target)  # noqa: S606 - ruta generada por la app
    elif IS_WSL:
        subprocess.Popen(["explorer.exe", to_display(target)])
    return jsonify({"ok": True, "path": to_display(target)})


def open_browser(url):
    if IS_WSL:
        subprocess.Popen(["explorer.exe", url])  # navegador predeterminado de Windows
    else:
        webbrowser.open(url)


def safe_name(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return name or "archivo"


def check_share_config():
    """Al compartir por internet: clave larga y nunca el modo desarrollo (su depurador quedaría expuesto)."""
    if not SHARE:
        return
    if DEV:
        sys.exit("\n  No se puede usar --dev en modo compartir: el depurador quedaría abierto a internet.\n")
    if len(SHARE_KEY) < SHARE_MIN_KEY:
        sys.exit(f"\n  La clave de SHARE es demasiado corta: usa al menos {SHARE_MIN_KEY} caracteres,\n"
                 f"  o SHARE=auto para que la app genere una. Por ejemplo: {secrets.token_urlsafe(18)}\n")


if __name__ == "__main__":
    check_share_config()
    if SHARE and os.environ.get("SHARE", "").lower() == "auto":
        print(f"\n  Modo compartir. Clave de acceso generada: {SHARE_KEY}")
    DROP_OUTPUT.mkdir(exist_ok=True)
    # Con el recargador de --dev hay un proceso vigilante y otro que sirve: cada uno hace lo suyo
    serving = not DEV or os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    if serving:
        threading.Thread(target=worker, daemon=True).start()
    url = f"http://{HOST}:{PORT}"
    if not serving or not DEV:
        print(f"\n  Zarzaparrilla OCR está en marcha: {url}\n  (cierra esta ventana para apagarla)\n")
    if "--no-browser" not in sys.argv and (not DEV or not serving):
        threading.Timer(1.2, lambda: open_browser(url)).start()
    # Con --dev, Flask reinicia el servidor solo al cambiar el código Python
    app.run(host=HOST, port=PORT, threaded=True, debug=DEV, use_reloader=DEV)
