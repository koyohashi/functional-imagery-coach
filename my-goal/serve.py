#!/usr/bin/env python3
"""Open the goal page on this computer only. Python standard library only.

  python3 serve.py                  start, and open the page in the browser
  python3 serve.py --no-browser     start without opening it
  python3 serve.py --port 5000      try this port first (default 4747)
  python3 serve.py --make-starter   make a file to double-click next time, then exit

Stop it with Ctrl+C, or close its window. Ticks and notes go into practice.json beside this file.
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import signal
import socket
import sys
import threading
import urllib.request
import webbrowser
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import write_data

HERE = os.path.dirname(os.path.realpath(__file__))
PAGES = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"),
         "/style.css": ("style.css", "text/css"), "/logic.js": ("logic.js", "text/javascript"),
         "/store.js": ("store.js", "text/javascript"), "/app.js": ("app.js", "text/javascript")}
MAX_BODY = 8192
MAX_NOTE = 500
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src data:; media-src 'self'; "
       "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class Unreadable(Exception):
    """practice.json is damaged. It is left alone, so nothing in it is lost."""


class Practice:
    """practice.json: {"version": 1, "updatedAt": ..., "days": {"2026-01-31": {"done", "note", "changedAt"}}}"""

    def __init__(self, folder):
        self.path = os.path.join(folder, "practice.json")
        self.lock_path = os.path.join(folder, "practice.lock")
        self.threads = threading.Lock()

    def read(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                doc = json.load(f)
        except FileNotFoundError:
            return {"version": 1, "days": {}}
        except (ValueError, RecursionError):
            raise Unreadable()
        if not isinstance(doc, dict) or doc.get("version") != 1 or not isinstance(doc.get("days"), dict):
            raise Unreadable()
        return doc

    @contextmanager
    def locked(self):
        """One writer at a time, across tabs and across two copies of this program."""
        with self.threads, open(self.lock_path, "a+b") as f:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
                try:
                    yield
                finally:
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX)
                yield

    def save_day(self, day, patch):
        """Change only what was sent, for one day, on top of what is in the file right now."""
        with self.locked():
            doc = self.read()
            now = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
            entry = doc["days"].get(day)
            entry = dict(entry) if isinstance(entry, dict) else {}
            entry.update(patch)
            entry["changedAt"] = now
            doc["days"][day] = entry
            doc["days"] = dict(sorted(doc["days"].items()))
            doc["updatedAt"] = now
            write_data.write_atomic(self.path, json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
            return doc


def last_day(folder):
    """Tomorrow, in case of time zones. While a developer tests with a pretend date, the day after that one."""
    try:
        today = date.fromisoformat(write_data.read_js(os.path.join(folder, "data.js"))["today"])
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        today = date.today()
    return (today + timedelta(days=1)).isoformat()


def check_save(body, latest=None):
    """The day and the change, or None if the request is not exactly what the page sends."""
    try:
        got = json.loads(body.decode("utf-8"))
        if not isinstance(got, dict) or not set(got) <= {"date", "done", "note"} or len(got) < 2:
            return None
        day = write_data.day(got.pop("date", None), "date")
        if not "2000-01-01" <= day <= (latest or (date.today() + timedelta(days=1)).isoformat()):
            return None
        if "done" in got and not isinstance(got["done"], bool):
            return None
        if "note" in got and len(write_data.text(got["note"], "note")) > MAX_NOTE:
            return None
        return day, got
    except (ValueError, RecursionError):
        return None


def audio_file(folder):
    """The one audio file named in data.js, if it is really inside the download folder."""
    try:
        audio = write_data.read_js(os.path.join(folder, "data.js")).get("audio")
        name = write_data.audio_path(audio.get("file"), "audio.file")
    except (ValueError, OSError, AttributeError, RecursionError):
        return None
    path = os.path.realpath(os.path.join(folder, name))
    root = os.path.dirname(folder) if name.startswith("../") else folder
    ending = os.path.splitext(path)[1].lower()
    if not path.startswith(os.path.join(root, "")) or ending not in write_data.AUDIO_TYPES or not os.path.isfile(path):
        return None
    return path, write_data.AUDIO_TYPES[ending]


def folder_id(folder):
    return hashlib.sha256(folder.encode("utf-8", "surrogateescape")).hexdigest()[:16]


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "GoalPage"
    sys_version = ""
    timeout = 20

    def log_message(self, *args):
        pass  # what someone opens or writes stays out of the window

    # ---------- answers ----------
    def start(self, status, kind, length, extra=()):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(length))
        for name, value in (("Cache-Control", "no-store"), ("Content-Security-Policy", CSP),
                            ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"),
                            ("Referrer-Policy", "no-referrer"), ("Cross-Origin-Resource-Policy", "same-origin"),
                            ("Cross-Origin-Opener-Policy", "same-origin"), ("Connection", "close")) + tuple(extra):
            self.send_header(name, value)
        self.end_headers()
        self.close_connection = True

    def send(self, status, body, kind="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode("utf-8")
        self.start(status, kind + "; charset=utf-8", len(body))
        if self.command != "HEAD":
            self.wfile.write(body)

    def refuse(self, status, error):
        self.send(status, {"error": error})

    # ---------- checks ----------
    def host_ok(self):
        """Only this computer's own names, so another site can't point its name at this page."""
        port = self.server.server_address[1]
        return self.headers.get_all("Host") in (["127.0.0.1:%d" % port], ["localhost:%d" % port])

    def same_site(self):
        origin = self.headers.get("Origin")
        return (origin is None or origin == "http://" + self.headers["Host"]) and \
            self.headers.get("Sec-Fetch-Site", "same-origin") in ("same-origin", "none")

    def token_ok(self, given):
        return hmac.compare_digest((given or "").encode("utf-8", "replace"), self.server.token.encode())

    # ---------- routes ----------
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self.host_ok():
            return self.refuse(403, "host")
        url = urlsplit(self.path)
        if url.path in PAGES:
            return self.page(*PAGES[url.path])
        if url.path == "/api/ping":
            return self.send(200, {"folder": folder_id(self.server.folder)})
        if url.path not in ("/data.js", "/audio", "/api/practice"):
            return self.refuse(404, "not found")
        # Everything personal needs this run's token, which only our own page is given.
        given = self.headers.get("X-Goal-Token") if url.path == "/api/practice" else parse_qs(url.query).get("k", [""])[0]
        if not self.same_site() or not self.token_ok(given):
            return self.refuse(403, "token")
        if url.path == "/data.js":
            return self.page("data.js", "text/javascript")
        if url.path == "/audio":
            return self.audio()
        try:
            self.answer_practice(self.server.practice.read())
        except Unreadable:
            self.refuse(409, "unreadable")
        except OSError:
            self.refuse(500, "failed")

    def do_POST(self):
        if not self.host_ok():
            return self.refuse(403, "host")
        if self.path != "/api/practice":
            return self.refuse(404, "not found")
        if self.headers.get("Origin") is None or not self.same_site() or not self.token_ok(self.headers.get("X-Goal-Token")):
            return self.refuse(403, "token")
        if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            return self.refuse(415, "json only")
        length = self.headers.get("Content-Length", "")
        if self.headers.get("Transfer-Encoding") or not re.match(r"[0-9]{1,9}\Z", length):
            return self.refuse(411, "length")
        if int(length) > MAX_BODY:
            return self.refuse(413, "too big")
        change = check_save(self.rfile.read(int(length)), last_day(self.server.folder))
        if change is None:
            return self.refuse(400, "bad request")
        try:
            self.answer_practice(self.server.practice.save_day(*change))
        except Unreadable:
            self.refuse(409, "unreadable")
        except OSError:
            self.refuse(500, "failed")

    def answer_practice(self, doc):
        try:
            info = os.stat(os.path.join(self.server.folder, "data.js"))
            version = "%d-%d" % (info.st_mtime_ns, info.st_size)
        except OSError:
            version = "none"
        self.send(200, {"practice": doc, "dataVersion": version})

    def page(self, name, kind):
        try:
            with open(os.path.join(self.server.folder, name), "rb") as f:
                body = f.read()
        except OSError as e:
            if name != "data.js" or not isinstance(e, FileNotFoundError):
                return self.refuse(404, "not found")
            body = write_data.EMPTY.encode()
        if name == "index.html":
            token = self.server.token.encode()
            body = body.replace(b'name="goal-token" content=""', b'name="goal-token" content="' + token + b'"')
            body = body.replace(b'src="data.js"', b'src="data.js?k=' + token + b'"')
        self.send(200, body, kind)

    def audio(self):
        found = audio_file(self.server.folder)
        if not found:
            return self.refuse(404, "not found")
        path, kind = found
        with open(path, "rb") as f:
            size = os.fstat(f.fileno()).st_size
            first, last, status, extra = 0, size - 1, 200, [("Accept-Ranges", "bytes")]
            # Browsers ask for parts of the file to jump around in it.
            asked = re.match(r"bytes=([0-9]*)-([0-9]*)\Z", self.headers.get("Range", ""))
            if asked and any(asked.groups()):
                a, b = asked.groups()
                if a:
                    first, last = int(a), min(int(b), size - 1) if b else size - 1
                else:
                    first = max(0, size - int(b))
                if first > last or first >= size:
                    return self.start(416, kind, 0, [("Content-Range", "bytes */%d" % size)])
                status = 206
                extra.append(("Content-Range", "bytes %d-%d/%d" % (first, last, size)))
            left = last - first + 1
            self.start(status, kind, left, extra)
            if self.command == "HEAD":
                return
            f.seek(first)
            while left > 0:
                chunk = f.read(min(65536, left))
                if not chunk:
                    return
                self.wfile.write(chunk)
                left -= len(chunk)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"  # on Windows this would let two programs share the port

    def __init__(self, port, folder=HERE):
        self.folder = os.path.realpath(folder)
        self.token = secrets.token_urlsafe(32)
        self.practice = Practice(self.folder)
        super().__init__(("127.0.0.1", port), Handler)

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError, socket.timeout)):
            super().handle_error(request, client_address)

    @property
    def url(self):
        return "http://127.0.0.1:%d/" % self.server_address[1]


def already_open(port, folder):
    """True if this same folder's page is already running on that port."""
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open("http://127.0.0.1:%d/api/ping" % port, timeout=1) as r:
            return json.loads(r.read(1000)).get("folder") == folder_id(os.path.realpath(folder))
    except (OSError, ValueError, AttributeError):
        return False


def make_starter(folder=HERE):
    """Made on this computer, not downloaded, so the system has no reason to warn about it."""
    if os.name == "nt":
        path = os.path.join(folder, "Open my goal.bat")
        body = ('@echo off\r\ncd /d "%~dp0"\r\nwhere py >nul 2>nul\r\nif errorlevel 1 (python serve.py) else (py -3 serve.py)\r\n'
                "if errorlevel 1 pause\r\n")
    else:
        path = os.path.join(folder, "Open my goal.command")
        body = '#!/bin/sh\ncd "$(dirname "$0")" && exec python3 serve.py\n'
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(body)
    os.chmod(path, 0o755)
    return path


def main():
    parser = argparse.ArgumentParser(description="Open the goal page on this computer only.")
    parser.add_argument("--port", type=int, default=4747)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--make-starter", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("the port must be from 0 to 65535")
    if args.make_starter:
        print("Made: %s" % make_starter())
        return
    try:
        server = Server(args.port)
    except OSError:
        if already_open(args.port, HERE):
            url = "http://127.0.0.1:%d/" % args.port
            print("Your goal page is already open at %s" % url, flush=True)
            if not args.no_browser:
                webbrowser.open(url)
            return
        server = Server(0)  # taken by something else: any free port

    def stop(*_):
        raise KeyboardInterrupt
    for name in ("SIGTERM", "SIGHUP"):  # SIGHUP: the window was closed
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop)
    print("Your goal page: %s\nKeep this window open while you use it. To stop, press Ctrl+C or close it." % server.url, flush=True)
    try:
        if not args.no_browser:
            webbrowser.open(server.url)
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        with server.practice.locked():  # let a save that has started finish
            server.server_close()


if __name__ == "__main__":
    main()
