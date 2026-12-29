"""The web server. Standard library only."""
import json
import mimetypes
import os
import queue
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

import box
import check
import render

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web" / "dist"
SAMPLES = {"cv": "sample-cv.docx", "arial": "sample-cv-arial.docx", "slides": "sample-slides.pptx"}
KEEP = int(os.environ.get("OTHER_SIDE_KEEP_MINUTES", "30")) * 60
PER_HOUR = int(os.environ.get("OTHER_SIDE_PER_HOUR", "40"))
ALL_PER_HOUR = int(os.environ.get("OTHER_SIDE_ALL_PER_HOUR", "300"))
STORE = Path(tempfile.mkdtemp(prefix="other-side-"))

jobs, recent, guard = {}, {}, threading.Lock()
waiting = queue.Queue(maxsize=12)


def worker():
    while True:
        job = waiting.get()
        entry = jobs.get(job)
        if not entry:
            continue
        try:
            entry["report"] = check.run(entry["source"], STORE / job, entry["name"], lambda s: entry.update(step=s))
            entry["state"] = "done"
        except (check.BadFile, render.RenderError) as e:
            entry.update(state="failed", error=str(e))
        except Exception:
            traceback.print_exc()
            entry.update(state="failed", error="Something in this file stopped the check.")
        finally:
            entry["source"].unlink(missing_ok=True)


def stay_awake():
    """A sleeping Sprite cannot delete anything, so stay up until this upload is gone."""
    if shutil.which("sprite-env"):
        subprocess.Popen(["sprite-env", "keep-awake", "--for", f"{KEEP // 60 + 2}m"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def sweeper():
    while True:
        sweep(time.time())
        time.sleep(30)


def sweep(now):
    with guard:
        old = [j for j, e in jobs.items() if now - e["at"] > KEEP]
        for j in old:
            jobs.pop(j)
        for ip in [i for i, t in recent.items() if now - t[-1] > 3600]:
            recent.pop(ip)
    for j in old:
        shutil.rmtree(STORE / j, ignore_errors=True)
    return len(old)


def clean_name(raw):
    name = re.sub(r"[\x00-\x1f/\\<>:\"|?*]", "", unquote(raw or "")).strip(". ")
    return name[-120:] or "file"


class Handler(BaseHTTPRequestHandler):
    server_version = "OtherSide"
    sys_version = ""
    timeout = 60

    def log_message(self, *a):
        pass

    def send(self, code, body=b"", kind="application/json", extra=()):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        self.send_response(code)
        for k, v in (("Content-Type", kind), ("Content-Length", str(len(body))), ("X-Content-Type-Options", "nosniff"),
                     ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY"),
                     ("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; form-action 'self'"),
                     *extra):
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def file(self, path, extra=()):
        kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send(200, path.read_bytes(), {".webp": "image/webp", ".woff2": "font/woff2"}.get(path.suffix, kind), extra)

    def allowed(self):
        # X-Visitor comes from the Cloudflare site. It can be faked, so there is also one limit for everybody.
        ip = (self.headers.get("X-Visitor") or self.headers.get("Fly-Client-IP") or self.client_address[0])[:64]
        now = time.time()
        with guard:
            if sum(now - t < 3600 for seen in recent.values() for t in seen) >= ALL_PER_HOUR:
                return False
            times = [t for t in recent.get(ip, []) if now - t < 3600]
            if len(times) >= PER_HOUR:
                return False
            recent[ip] = times + [now]
        return True

    def start(self, data, name):
        job = secrets.token_urlsafe(12)
        source = STORE / f"{job}{Path(name).suffix.lower()}"
        source.write_bytes(data)
        jobs[job] = {"state": "working", "step": "Waiting for a free computer", "at": time.time(), "name": name, "source": source}
        try:
            waiting.put_nowait(job)
        except queue.Full:
            jobs.pop(job)
            source.unlink()
            return self.send(503, {"error": "Too many files at once. Try again in a minute."})
        self.send(202, {"id": job})

    def do_POST(self):
        path = self.path.split("?")[0]
        sample = re.fullmatch(r"/api/sample/(\w+)", path)
        if path != "/api/check" and not (sample and sample.group(1) in SAMPLES):
            return self.send(404, {"error": "Not found."})
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        if path == "/api/check" and not 0 < size <= check.MAX_BYTES:
            self.close_connection = True
            return self.send(413, {"error": "Send one file, up to 10 MB."})
        if not self.allowed():
            self.close_connection = True
            return self.send(429, {"error": "Too many files in the last hour. Try again later."})
        if sample:
            name = SAMPLES[sample.group(1)]
            return self.start((ROOT / "samples" / name).read_bytes(), name)
        name = clean_name(self.headers.get("X-File-Name"))
        if Path(name).suffix.lower() not in check.KINDS:
            self.rfile.read(size)
            return self.send(415, {"error": "Send a Word file (.docx), slides (.pptx) or a PDF."})
        stay_awake()
        self.start(self.rfile.read(size), name)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/status":
            return self.send(200, {"ok": True, "box": box.status(), "offline": bool(render.offline_prefix()), "keep_minutes": KEEP // 60})
        m = re.fullmatch(r"/api/check/([\w-]{16})(?:/(.+))?", path)
        if m:
            return self.result(m.group(1), m.group(2))
        if path.startswith("/api/"):
            return self.send(404, {"error": "Not found."})
        if path.startswith("/samples/") and path[9:] in SAMPLES.values():
            return self.file(ROOT / "samples" / path[9:])
        target = (WEB / unquote(path).lstrip("/")).resolve()
        if not target.is_file() or WEB.resolve() not in target.parents:
            target = WEB / "index.html"
            if "." in path.rsplit("/", 1)[-1] or not target.is_file():
                return self.send(404, b"Not found", "text/plain")
        cache = "public, max-age=31536000, immutable" if "/assets/" in path else "no-cache"
        self.file(target, [("Cache-Control", cache)])

    do_HEAD = do_GET

    def result(self, job, part):
        entry = jobs.get(job)
        if not entry:
            return self.send(404, {"error": "This check has been deleted. Files are kept for a short time only."})
        if not part:
            return self.send(200, {k: entry.get(k) for k in ("state", "step", "error", "report", "name")}, extra=[("Cache-Control", "no-store")])
        if entry["state"] == "done" and re.fullmatch(r"(yours|theirs|fixed)/\d{1,2}(-print)?\.webp", part):
            target = STORE / job / part
            if target.exists():
                return self.file(target, [("Cache-Control", "private, max-age=1800")])
        copy = next((c for c in (entry.get("report") or {}).get("copies", []) if c["file"] == part), None)
        if copy:
            header = f"attachment; filename*=UTF-8''{quote(copy['name'])}"
            return self.file(STORE / job / part, [("Content-Disposition", header), ("Cache-Control", "no-store")])
        self.send(404, {"error": "Not found."})


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    for old in STORE.parent.glob("other-side-*"):  # left by a run that was killed
        if old != STORE:
            shutil.rmtree(old, ignore_errors=True)
    threading.Thread(target=worker, daemon=True).start()
    threading.Thread(target=sweeper, daemon=True).start()
    port = int(os.environ.get("PORT", "8080"))
    print(f"Other Side is on port {port}", flush=True)
    try:
        ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
    finally:
        shutil.rmtree(STORE, ignore_errors=True)


if __name__ == "__main__":
    main()
