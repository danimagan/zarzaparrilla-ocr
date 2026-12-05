"""Zarzaparrilla OCR: servidor local.

Sirve la página y procesa una cola de archivos, uno detrás de otro, con el motor de la
skill `ocr` (.claude/skills/ocr/scripts/ocr.py). Todo funciona en este equipo y es gratis.

    python app.py                  -> http://127.0.0.1:25467 (o el siguiente puerto libre)
    python app.py ARCHIVO...       -> además, añade esos archivos a la cola («Abrir con»)
"""
import hmac
import io
import logging
import os
import re
import secrets
import shutil
import sys
import threading
import time
import uuid
import zipfile
from collections import OrderedDict, deque
from pathlib import Path
from urllib.parse import urlsplit

from flask import (Flask, Response, abort, g, jsonify, redirect, request, send_file,
                   send_from_directory)

import instancia
import plataforma
from plataforma import APP_ID, IS_WSL, VERSION

# Carpeta con static/ y tessdata/: la del proyecto o, en la app instalada, la que prepara PyInstaller
ROOT = plataforma.resource_root()
sys.path.insert(0, str(ROOT / ".claude" / "skills" / "ocr" / "scripts"))
import ocr  # noqa: E402

# Dónde quedan las subidas y los resultados de los archivos soltados:
# - desde el código, en la carpeta del proyecto, como siempre;
# - instalada, la carpeta del programa no deja escribir: datos en la del usuario y resultados en Documentos.
# Los tests usan ZZ_DATA_DIR para trabajar en una carpeta temporal sin tocar la del usuario.
APP_MODE = plataforma.app_mode()
if os.environ.get("ZZ_DATA_DIR"):
    DATA_DIR = Path(os.environ["ZZ_DATA_DIR"])
    DROP_OUTPUT = DATA_DIR / "texto-extraido"
elif APP_MODE:
    DATA_DIR = plataforma.user_data_dir()
    DROP_OUTPUT = plataforma.documents_dir() / plataforma.APP_NAME
else:
    DATA_DIR = ROOT
    DROP_OUTPUT = ROOT / "texto-extraido"
UPLOADS = DATA_DIR / ".uploads"
LOG_FILE = DATA_DIR / "zarzaparrilla.log"
OUT_DIRNAME = ocr.OUT_DIRNAME
HOST = instancia.HOST
PORT = int(os.environ["PORT"]) if os.environ.get("PORT") else None  # None: el preferido o el siguiente libre
DEV = "--dev" in sys.argv
# Modo compartir: SHARE=<clave> abre la app a través de un túnel (p. ej. ngrok).
# Pide esa clave, y desactiva lo que tocaría el disco de este equipo.
# SHARE=auto genera una clave aleatoria y la muestra al arrancar.
SHARE_KEY = os.environ.get("SHARE") or ""
if SHARE_KEY.lower() == "auto":
    SHARE_KEY = secrets.token_urlsafe(18)
SHARE = bool(SHARE_KEY)
SHARE_MIN_KEY = 16
# Endpoints que acceden al disco del anfitrión (o lo apagan): se bloquean al compartir
SHARE_BLOCKED = {"folder", "pick_folder", "open_folder", "open_files", "quit_app"}
# Intentos de clave fallidos: como mucho LOGIN_MAX_FAILS por LOGIN_WINDOW segundos (en total,
# porque tras un túnel todas las peticiones llegan desde 127.0.0.1)
LOGIN_MAX_FAILS, LOGIN_WINDOW = 10, 60
login_fails = deque()
# Límites de subida: más estrictos al compartir, porque suben personas de fuera
MAX_UPLOAD_MB = int(os.environ.get("ZZ_MAX_UPLOAD_MB") or (300 if SHARE else 2048))
MAX_PENDING = 30 if SHARE else 1000

# Cierre automático (app instalada): sin ninguna pestaña abierta y sin trabajos pendientes, la app
# se apaga sola. La página pregunta cada pocos segundos; en segundo plano, el navegador lo frena
# hasta una vez por minuto, así que el margen es de 3 minutos. Al arrancar, 5 minutos para abrir
# la primera pestaña. ZZ_AUTO_EXIT_S=<segundos> lo activa con otro margen (tests).
if os.environ.get("ZZ_AUTO_EXIT_S"):
    AUTO_EXIT = (float(os.environ["ZZ_AUTO_EXIT_S"]),) * 2
elif APP_MODE and not DEV and not SHARE:
    AUTO_EXIT = (180.0, 300.0)
else:
    AUTO_EXIT = None
SERVER = None  # el servidor en marcha (para apagarlo con el botón «Cerrar»)
CLOSING = threading.Event()
activity = {"last": time.monotonic(), "seen": False}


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
        "origin": origin,  # "drop" (subido) | "folder" (carpeta) | "open" («Abrir con»)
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
    data["cancelling"] = job["_cancel"] and job["state"] == "working"  # pulsado «Cancelar», aún parando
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
            print(f"No se pudo leer «{job['name']}»: {e!r}", file=sys.stderr)
        finally:
            if job["origin"] == "drop":
                # el original subido ya no hace falta; los resultados quedan en texto-extraido
                Path(job["path"]).unlink(missing_ok=True)
                try:
                    Path(job["path"]).parent.rmdir()
                except OSError:
                    pass


def friendly_error(exc):
    if isinstance(exc, PermissionError) and exc.filename:
        # Típico al volver a leer un archivo cuyo .docx sigue abierto en Word, que lo bloquea. Solo el nombre: sin rutas
        name = Path(exc.filename).name
        return (f"No se ha podido guardar «{name}». Si lo tienes abierto, por ejemplo en Word, "
                "ciérralo y vuelve a leer el archivo.")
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


@app.before_request
def mark_activity():
    """Cualquier petición aceptada indica que hay una pestaña abierta (para el cierre automático)."""
    activity["last"] = time.monotonic()
    activity["seen"] = True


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
        "app": APP_ID,  # así otra copia de la app sabe que este puerto es suyo
        "version": VERSION,
        "installed": APP_MODE,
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
    created = enqueue_folder(path, recursive)
    if not created:
        return jsonify({"error": "En esa carpeta no hay PDFs ni imágenes compatibles.",
                        "folder": to_display(path)}), 404
    return jsonify({"jobs": created, "folder": to_display(path),
                    "output": to_display(path / OUT_DIRNAME)})


def enqueue_folder(path, recursive=False):
    """Pone en cola lo compatible de una carpeta; el texto va a su subcarpeta texto-extraido."""
    created = []
    for f in ocr.expand([path], recursive=recursive):
        out = path / OUT_DIRNAME
        if recursive and f.parent != path:
            out = out / f.parent.relative_to(path)
        label = str(f.relative_to(path)) if recursive else f.name
        created.append(public(new_job(f, "folder", out, display_name=label)))
    return created


def enqueue_paths(raw_paths):
    """«Abrir con» o archivos arrastrados al icono: los archivos se leen como si se soltaran en la
    página (resultados en la carpeta de siempre) y las carpetas, como «Leer carpeta»."""
    created, rejected = [], []
    for raw in raw_paths:
        if not isinstance(raw, str) or not raw.strip():
            continue
        path = to_local(raw.strip().strip('"'))
        if path.is_dir():
            created += enqueue_folder(path)
        elif path.is_file() and path.suffix.lower() in ocr.SUPPORTED_EXTS:
            created.append(public(new_job(path, "open", DROP_OUTPUT, display_name=path.name)))
        else:
            rejected.append(path.name or raw)
    return created, rejected


@app.post("/api/open-files")
def open_files():
    """La usa otra copia de la app al abrirse con archivos: los pasa a esta y termina."""
    data = request.get_json(silent=True) or {}
    paths = data.get("paths")
    if not isinstance(paths, list) or not paths:
        return jsonify({"error": "No ha llegado ningún archivo."}), 400
    with lock:
        pending = sum(j["state"] in ("queued", "working") for j in jobs.values())
    if pending + len(paths) > MAX_PENDING:
        return jsonify({"error": f"Hay demasiados archivos esperando (como máximo {MAX_PENDING})."}), 429
    created, rejected = enqueue_paths(paths)
    return jsonify({"jobs": created, "rejected": rejected})


@app.post("/api/pick-folder")
def pick_folder():
    """Abre el selector de carpetas del sistema en este equipo (el servidor es local)."""
    try:
        chosen = plataforma.pick_folder()
    except Exception:
        chosen = None
    if chosen is None:
        return jsonify({"error": "No se pudo abrir el selector. Escribe la ruta a mano."}), 500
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


# Tipos fijos: sin ellos dependen del sistema (en un Windows sin Office, el .docx salía como application/octet-stream)
DOWNLOAD_TYPES = {
    "epub": "application/epub+zip",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@app.get("/api/jobs/<jid>/download/<fmt>")
def download(jid, fmt):
    job = jobs.get(jid) or abort(404)
    path = job["outputs"].get(fmt)
    if not path or not Path(path).exists():
        abort(404)
    return send_file(path, as_attachment=True, download_name=Path(path).name, mimetype=DOWNLOAD_TYPES.get(fmt))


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
    try:
        plataforma.open_path(target)
    except OSError:
        return jsonify({"error": "No se pudo abrir la carpeta.", "path": to_display(target)}), 500
    return jsonify({"ok": True, "path": to_display(target)})


@app.post("/api/quit")
def quit_app():
    """Botón «Cerrar Zarzaparrilla»: responde y se apaga enseguida."""
    threading.Timer(0.3, shutdown, ("se ha pulsado Cerrar",)).start()
    return jsonify({"ok": True})


def shutdown(reason=""):
    """Apaga la app: cancela lo pendiente y para el servidor (main() limpia y termina)."""
    if CLOSING.is_set():
        return
    CLOSING.set()
    print(f"Cerrando Zarzaparrilla OCR: {reason}", flush=True)
    with lock:
        for job in jobs.values():
            if job["state"] == "queued":
                job["state"] = "cancelled"
            elif job["state"] == "working":
                job["_cancel"] = True
    if SERVER is not None:
        threading.Thread(target=SERVER.shutdown, daemon=True).start()
    else:  # --dev usa el servidor de Flask, que no se puede parar desde dentro
        os._exit(0)


def idle_watch(grace, startup_grace):
    """Cierre automático: sin peticiones de ninguna pestaña durante el margen y sin trabajos pendientes."""
    while not CLOSING.wait(1):
        with lock:
            busy = any(j["state"] in ("queued", "working") for j in jobs.values())
        if busy:
            activity["last"] = time.monotonic()  # el margen empieza a contar al terminar
            continue
        limit = grace if activity["seen"] else startup_grace
        if time.monotonic() - activity["last"] > limit:
            shutdown("ninguna pestaña abierta")
            return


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


def setup_log():
    """App instalada: no hay consola, así que los mensajes y errores van a un archivo."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > 1_000_000:
            os.replace(LOG_FILE, LOG_FILE.with_name(LOG_FILE.name + ".1"))
        log = open(LOG_FILE, "a", encoding="utf-8", buffering=1)  # noqa: SIM115 - dura toda la sesión
    except OSError:
        return
    sys.stdout = sys.stderr = log
    logging.getLogger("werkzeug").setLevel(logging.WARNING)  # sin una línea por cada petición
    print(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')} · Zarzaparrilla OCR {VERSION} ---")


def run_dev():
    """--dev: el servidor de Flask, que reinicia la app al cambiar el código Python."""
    # Con el recargador hay un proceso vigilante y otro que sirve: cada uno hace lo suyo
    serving = os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    port = PORT or instancia.PREFERRED_PORT
    DROP_OUTPUT.mkdir(parents=True, exist_ok=True)
    if serving:
        threading.Thread(target=worker, daemon=True).start()
    else:
        print(f"\n  Zarzaparrilla OCR (desarrollo) está en marcha: http://{HOST}:{port}\n")
        if "--no-browser" not in sys.argv:
            threading.Timer(1.2, plataforma.open_url, (f"http://{HOST}:{port}",)).start()
    app.run(host=HOST, port=port, threaded=True, debug=True, use_reloader=True)


def close_running(timeout=20):
    """--cerrar: cierra la copia abierta, si la hay, y espera a que termine.

    Lo usan el instalador y el desinstalador antes de tocar los archivos del programa.
    """
    instance = instancia.Instance(DATA_DIR)
    if instance.acquire():
        instance.release()
        return 0
    port = instance.running_port(timeout=5)
    if port is None:
        return 1
    instancia.request_quit(port)
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if instance.acquire():
            instance.release()
            time.sleep(0.5)  # lo que tarda el proceso en terminar después de soltar el candado
            return 0
        time.sleep(0.2)
    return 1


def option_value(argv, name):
    """El valor que sigue a una opción (--autoprueba INFORME), o None."""
    i = argv.index(name)
    return argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else None


def main(argv):
    global SERVER
    ocr.full_speed()  # Windows: sin el «modo de eficiencia», que triplica lo que tarda el OCR
    if "--autoprueba" in argv:
        import autoprueba
        return autoprueba.run(app, option_value(argv, "--autoprueba"))
    if "--cerrar" in argv:
        return close_running()
    check_share_config()
    if DEV:
        run_dev()
        return 0
    paths = [a for a in argv if not a.startswith("--")]
    browser = "--no-browser" not in argv

    # ¿Ya hay una copia abierta? Entonces se le pasan los archivos, se abre una pestaña y se termina
    instance = instancia.Instance(DATA_DIR)
    if not instance.acquire():
        port = instance.running_port()
        if port is None:
            plataforma.aviso("Zarzaparrilla OCR ya está abierta, pero no responde.\n\n"
                             "Reinicia el ordenador y vuelve a abrirla.")
            return 1
        if paths:
            instancia.forward_files(port, paths)
        if browser:
            plataforma.open_url(f"http://{HOST}:{port}")
        print(f"Zarzaparrilla OCR ya estaba abierta: http://{HOST}:{port}")
        return 0

    if APP_MODE:
        setup_log()
    shutil.rmtree(UPLOADS, ignore_errors=True)  # restos de una sesión que se cerró de golpe
    DROP_OUTPUT.mkdir(parents=True, exist_ok=True)
    try:
        SERVER = instancia.create_server(app, PORT)
    except OSError as e:
        plataforma.aviso(f"No se pudo arrancar Zarzaparrilla OCR.\n\n{e}")
        instance.release()
        return 1
    instance.publish(SERVER.port)
    url = f"http://{HOST}:{SERVER.port}"

    threading.Thread(target=worker, daemon=True).start()
    if paths:
        enqueue_paths(paths)
    if AUTO_EXIT:
        threading.Thread(target=idle_watch, args=AUTO_EXIT, daemon=True).start()
    if SHARE and os.environ.get("SHARE", "").lower() == "auto":
        print(f"\n  Modo compartir. Clave de acceso generada: {SHARE_KEY}")
    print(f"\n  Zarzaparrilla OCR está en marcha: {url}\n"
          "  (para apagarla, pulsa «Cerrar» en la página o cierra esta ventana)\n", flush=True)
    if browser:
        threading.Timer(0.3, plataforma.open_url, (url,)).start()
    try:
        SERVER.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        SERVER.server_close()
        SERVER.own_socket.close()
        instance.release()
        shutil.rmtree(UPLOADS, ignore_errors=True)
    return 0


if __name__ == "__main__":
    code = main(sys.argv[1:])
    for stream in (sys.stdout, sys.stderr):  # en la app de Windows no hay consola: son None
        if stream:
            stream.flush()
    # Sin esperar a hilos de OCR que estén terminando una página: lo pendiente ya está cancelado
    os._exit(code)
