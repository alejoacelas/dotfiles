#!/usr/bin/env python3
"""Serve a review page and save Alejo's answers beside it.

  serve.py DIR [--port N] [--detach]   serve DIR (index.html or page.html, items.json)
  serve.py DIR --stop                  stop a detached server for DIR

  GET  /review-save.js  the skill's save queue (review-save.js beside this file); every page uses it
  GET  /api/state   {"items": <items.json>, "answers": <answers.json or {}>}
  POST /api/answer  {"id": "<item id>", ...fields}  merges the fields into answers.json[id]
                    and returns that item's saved answer; a field set to null is removed.
                    Writes are serialized (a thread lock plus a flock on DIR/.answers.lock, so
                    two servers on one folder can't lose each other's updates) and atomic
                    (temp file + rename). Resending the same fields is harmless.

--detach starts the server in its own session, so it outlives the agent's turn and
background-task time limits; it prints the address and writes DIR/.serve.pid.
"""
import argparse
import fcntl
import json
import mimetypes
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LOCK = threading.Lock()
SAVE_JS = Path(__file__).resolve().parent / "review-save.js"


def handler(root):
    items, answers = root / "items.json", root / "answers.json"

    def load(p, default):
        return json.loads(p.read_text()) if p.exists() else default

    class locked:
        """Thread lock plus an exclusive flock, for read-modify-write of answers.json."""
        def __enter__(self):
            LOCK.acquire()
            self.f = open(root / ".answers.lock", "a")
            fcntl.flock(self.f, fcntl.LOCK_EX)

        def __exit__(self, *exc):
            fcntl.flock(self.f, fcntl.LOCK_UN)
            self.f.close()
            LOCK.release()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, code, body, ctype="application/json"):
            b = body if isinstance(body, bytes) else body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/review-save.js":
                return self.reply(200, SAVE_JS.read_bytes(), "text/javascript; charset=utf-8")
            if path == "/api/state":
                with locked():
                    return self.reply(200, json.dumps({"items": load(items, []), "answers": load(answers, {})}))
            rel = path.lstrip("/")
            if not rel:
                rel = "index.html" if (root / "index.html").exists() else "page.html"
            f = (root / rel).resolve()
            if root not in f.parents or not f.is_file() or f.name.startswith("."):
                return self.reply(404, "not found", "text/plain")
            self.reply(200, f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")

        def do_POST(self):
            if self.path != "/api/answer":
                return self.reply(404, "not found", "text/plain")
            try:
                d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                key = str(d.pop("id"))
            except (KeyError, ValueError, TypeError, AttributeError):
                return self.reply(400, json.dumps({"error": 'send JSON with an "id"'}))
            with locked():
                all_ = load(answers, {})
                a = all_.setdefault(key, {})
                for k, v in d.items():
                    if v is None:
                        a.pop(k, None)
                    else:
                        a[k] = v
                a["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                tmp = answers.with_suffix(f".json.{os.getpid()}.tmp")
                tmp.write_text(json.dumps(all_, indent=1, ensure_ascii=False))
                os.replace(tmp, answers)
            self.reply(200, json.dumps(a))

    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--detach", action="store_true")
    ap.add_argument("--stop", action="store_true")
    a = ap.parse_args()
    root = Path(a.dir).resolve()
    pidfile = root / ".serve.pid"
    if a.stop:
        if pidfile.exists():
            try:
                os.kill(int(pidfile.read_text()), signal.SIGTERM)
            except (ProcessLookupError, ValueError):
                pass
            pidfile.unlink()
        return
    url = f"http://127.0.0.1:{a.port}"
    if a.detach:
        p = subprocess.Popen([sys.executable, __file__, str(root), "--port", str(a.port)], start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(root / ".serve.log", "w"))
        for _ in range(50):
            time.sleep(0.1)
            if p.poll() is not None:
                sys.exit(f"server did not start: {(root / '.serve.log').read_text().strip().splitlines()[-1:]}")
            try:
                urllib.request.urlopen(url + "/api/state", timeout=1)
                break
            except OSError:
                pass
        pidfile.write_text(str(p.pid))
        print(url)
        return
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), handler(root))
    print(url, flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
