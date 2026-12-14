"""The Play Books -> Kobo window: a local web page served on 127.0.0.1, opened as an app window."""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import http.server
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import playbooks_kobo as pk  # noqa: E402

WEB = Path(__file__).resolve().parent / "web"
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.css": ("app.css", "text/css; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8")}
IDLE_SECONDS = 45
COVER_ID = re.compile(r"^[A-Za-z0-9_-]{6,40}$")


def clean_name(value) -> str:
    return " ".join(str(value or "").split())[:40]


class App:
    """Everything the page can see or do. No HTTP here, so it can be tested directly."""

    def __init__(self, base: Path):
        self.base = base
        self.token = secrets.token_urlsafe(24)
        self.lock = threading.Lock()
        self.running = False
        self.authorizing = False
        self.lines: collections.deque = collections.deque(maxlen=200)
        self.progress: dict | None = None
        self.result: dict | None = None
        self.renew_event: threading.Event | None = None
        self.renew_answer = False
        self.last_seen = time.time()
        self.covers = threading.Semaphore(4)
        pk.migrate_legacy_names(base)
        pk.LISTENERS.append(self.lines.append)
        pk.PROGRESS.append(self.on_progress)

    def close(self) -> None:
        for registry, callback in ((pk.LISTENERS, self.lines.append), (pk.PROGRESS, self.on_progress)):
            if callback in registry:
                registry.remove(callback)

    def on_progress(self, phase: str, number: int, total: int, title: str) -> None:
        self.progress = {"phase": phase, "i": number, "n": total, "title": title}

    def setup_step(self) -> str:
        if not (self.base / "client_secret.json").is_file():
            return "no_secret"
        if not (self.base / "token.json").is_file():
            return "no_token"
        return "first_run" if pk.load_state(self.base) is None else "ready"

    def version(self) -> str:
        stamps = []
        for name in (pk.STATE_FILE, pk.EXCLUDE_FILE, pk.CATEGORIES_FILE):
            path = self.base / name
            stamps.append(str(path.stat().st_mtime_ns) if path.is_file() else "0")
        return "-".join(stamps)

    def snapshot(self) -> dict:
        state = pk.load_state(self.base) or {}
        kobo = pk.find_kobo()
        free_mb = shutil.disk_usage(kobo).free // 2**20 if kobo else None
        return {
            "lang": pk.settings()["language"],
            "setup": self.setup_step(),
            "secret_path": str(self.base / "client_secret.json"),
            "kobo": {"root": str(kobo), "free_mb": free_mb} if kobo else None,
            "last_sync": state.get("last_sync"),
            "running": self.running,
            "authorizing": self.authorizing,
            "progress": self.progress,
            "lines": list(self.lines)[-4:],
            "renew": self.renew_event is not None,
            "result": self.result,
            "version": self.version(),
        }

    def library(self) -> dict:
        try:
            categories, problem = pk.load_categories(self.base), None
        except pk.UserActionNeeded as err:
            categories, problem = [], str(err)
        member: dict[str, list[str]] = {}
        blocked_by: dict[str, list[str]] = {}
        for category in categories:
            for vid in category.get("books", []):
                member.setdefault(vid, []).append(category["id"])
                if not category.get("send", True):
                    blocked_by.setdefault(vid, []).append(category["name"])
        books = self.books()
        for book in books:
            book["cats"] = member.get(book["id"], [])
            book["blocked_by"] = blocked_by.get(book["id"], [])
        known = {b["id"] for b in books}
        return {"books": books,
                "categories": [{"id": c["id"], "name": c["name"], "send": c.get("send", True),
                                "count": sum(1 for v in c.get("books", []) if v in known)} for c in categories],
                "problem": problem}

    def books(self) -> list[dict]:
        """Books that need the user first, then the most recently sent, then the rest in library order."""
        state = pk.load_state(self.base) or {"volumes": {}}
        excluded = pk.load_exclusions(self.base)
        group = {"pending": 0, "to_download": 0, "failed": 1, "known": 2, "delivered": 3, "on_kobo": 4,
                 "excluded": 5, "duplicate": 6, "drm": 7}
        records = list(state["volumes"].values())

        def sort_key(i: int) -> tuple:
            sent = records[i].get("delivered")
            recency = -dt.datetime.fromisoformat(sent).timestamp() if sent else 0.0
            return group.get(records[i]["status"], 8), recency, i

        order = sorted(range(len(records)), key=sort_key)
        return [{"id": r["id"], "title": r["title"], "authors": r["authors"], "status": r["status"],
                 "excluded": r["id"] in excluded, "delivered": r.get("delivered"),
                 "can_send": bool(r.get("link")) and r["status"] not in ("drm", "pending")}
                for r in (records[i] for i in order)]

    def book_action(self, vid: str, action: str) -> dict:
        result = self.books_action([vid], action)
        return {"id": vid, "status": result["statuses"][vid]}

    def books_action(self, ids: list[str], action: str) -> dict:
        """'exclude' or 'send' for one or many books; a book held back by a category stays held back."""
        with self.lock:
            if self.running:
                raise RuntimeError("busy")
            state = pk.load_state(self.base)
            if state is None or not ids or any(vid not in state["volumes"] for vid in ids):
                raise KeyError("ids")
            if action not in ("exclude", "send"):
                raise ValueError(action)
            pk.load_categories(self.base)  # an unreadable file refuses the change before anything is written
            for vid in ids:
                rec = state["volumes"][vid]
                if action == "send" and (rec["status"] == "drm" or not rec.get("link")):
                    continue
                pk.apply_book_action(self.base, state, vid, action)
            pk.refresh_blocked(self.base, state)
            pk.write_json(self.base / pk.STATE_FILE, state)
            return {"statuses": {vid: state["volumes"][vid]["status"] for vid in ids}}

    def category_op(self, body: dict) -> dict:
        """create, rename, switch (send on/off), delete, add or remove books."""
        with self.lock:
            if self.running:
                raise RuntimeError("busy")
            categories = pk.load_categories(self.base)
            state = pk.load_state(self.base) or {"volumes": {}}
            op = body.get("op")
            ids = [str(v) for v in body.get("ids", []) if str(v) in state["volumes"]]
            if op == "create":
                name = clean_name(body.get("name"))
                if not name:
                    raise ValueError("name")
                category = {"id": "c" + secrets.token_hex(4), "name": name, "send": True, "books": ids}
                categories.append(category)
            else:
                category = next((c for c in categories if c["id"] == body.get("id")), None)
                if category is None:
                    raise KeyError(body.get("id"))
                if op == "rename":
                    name = clean_name(body.get("name"))
                    if not name:
                        raise ValueError("name")
                    category["name"] = name
                elif op == "switch":
                    category["send"] = bool(body.get("send"))
                elif op == "delete":
                    categories.remove(category)
                elif op == "add":
                    category["books"] = list(dict.fromkeys(category.get("books", []) + ids))
                elif op == "remove":
                    category["books"] = [v for v in category.get("books", []) if v not in set(ids)]
                else:
                    raise ValueError(op)
            pk.save_categories(self.base, categories)
            if state["volumes"]:
                pk.refresh_blocked(self.base, state)
                pk.write_json(self.base / pk.STATE_FILE, state)
            return {"id": category["id"]}

    def start_sync(self, start: str | None = None) -> bool:
        with self.lock:
            if self.running or self.authorizing:
                return False
            self.running, self.result, self.progress = True, None, None
            self.lines.clear()

        def work() -> None:
            args = argparse.Namespace(cmd="sync", start=start, scheduled=False, renew=self.ask_renew)
            code = 1
            try:
                code = pk.run(args)
            except Exception as err:  # the window must survive anything, e.g. the Kobo unplugged mid-copy
                pk.log(f"unexpected error: {err!r}")
                self.lines.append(pk.t("app.unexpected", err=err))
            finally:
                self.result = {"code": code, "lines": list(self.lines)[-6:]}
                self.progress = None
                self.authorizing = False
                self.running = False

        threading.Thread(target=work, daemon=True).start()
        return True

    def start_authorize(self) -> bool:
        with self.lock:
            if self.running or self.authorizing:
                return False
            self.authorizing, self.result = True, None
            self.lines.clear()

        def work() -> None:
            code = 1
            try:
                code = pk.run(argparse.Namespace(cmd="authorize"))
            finally:
                self.result = {"code": code, "lines": list(self.lines)[-3:]}
                self.authorizing = False

        threading.Thread(target=work, daemon=True).start()
        return True

    def ask_renew(self) -> bool:
        """Called from the sync thread when Google wants consent again; waits for the page's answer."""
        event = threading.Event()
        self.renew_answer = False
        self.renew_event = event
        event.wait(timeout=900)
        self.renew_event = None
        if self.renew_answer:
            self.authorizing = True
        return self.renew_answer

    def answer_renew(self, ok: bool) -> None:
        event = self.renew_event
        if event is not None:
            self.renew_answer = ok
            event.set()

    def set_language(self, language: str) -> dict:
        """Saved in config.json, next to the country, so the command line follows it too."""
        if language not in ("en", "pt"):
            return {"language": pk.settings()["language"]}
        path = self.base / "config.json"
        try:
            config = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        except ValueError:
            config = {}
        config["language"] = language
        pk.write_json(path, config)
        return {"language": pk.settings()["language"]}

    def cover(self, vid: str) -> bytes | None:
        if not COVER_ID.match(vid):
            return None
        folder = self.base / "covers"
        path = folder / f"{vid}.jpg"
        if path.is_file():
            return path.read_bytes()
        with self.covers:
            try:
                session = pk.GoogleSession(self.base)
                data = session.get(f"https://books.google.com/books/content?id={vid}&printsec=frontcover"
                                   f"&img=1&zoom=1&source=gbs_api")
            except (pk.UserActionNeeded, pk.SyncError, OSError):
                return None
        if data[:3] != b"\xff\xd8\xff" and data[:4] != b"\x89PNG":
            return None
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return data

    def idle(self) -> bool:
        return not self.running and not self.authorizing and time.time() - self.last_seen > IDLE_SECONDS


def make_handler(app: App, port_holder: dict):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def allowed_host(self) -> bool:
            host = self.headers.get("Host", "")
            return host in (f"127.0.0.1:{port_holder['port']}", f"localhost:{port_holder['port']}")

        def has_token(self) -> bool:
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            given = self.headers.get("X-Token") or (query.get("t") or [""])[0]
            return secrets.compare_digest(given, app.token)

        def send(self, code: int, body: bytes, ctype: str, cache: bool = False) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "private, max-age=86400" if cache else "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def send_json(self, data, code: int = 200) -> None:
            self.send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def read_json(self) -> dict:
            """Always read the whole body (up to 1 MB), so a refusal never cuts the connection mid-request."""
            try:
                length = max(0, int(self.headers.get("Content-Length") or 0))
            except ValueError:
                length = 0
            raw = self.rfile.read(min(length, 1_000_000)) if length else b""
            if length > 1_000_000:
                self.close_connection = True
                return {}
            try:
                data = json.loads(raw or b"{}")
            except ValueError:
                return {}
            return data if isinstance(data, dict) else {}

        def do_GET(self):
            if not self.allowed_host():
                return self.send(403, b"", "text/plain")
            app.last_seen = time.time()
            path = urllib.parse.urlparse(self.path).path
            if path in STATIC:
                name, ctype = STATIC[path]
                return self.send(200, (WEB / name).read_bytes(), ctype)
            if path == "/favicon.ico":
                return self.send(200, (WEB.parent / "kobo.ico").read_bytes(), "image/x-icon", cache=True)
            if not self.has_token():
                return self.send(403, b"", "text/plain")
            if path == "/api/state":
                return self.send_json(app.snapshot())
            if path == "/api/books":
                return self.send_json(app.library())
            if path.startswith("/api/cover/"):
                data = app.cover(path.rsplit("/", 1)[1])
                return self.send(200, data, "image/jpeg", cache=True) if data else self.send(404, b"", "text/plain")
            return self.send(404, b"", "text/plain")

        def do_POST(self):
            body = self.read_json()
            if not self.allowed_host() or not self.has_token():
                return self.send(403, b"", "text/plain")
            app.last_seen = time.time()
            path = urllib.parse.urlparse(self.path).path
            if path == "/api/settings":
                return self.send_json(app.set_language(str(body.get("language", ""))))
            if path == "/api/sync":
                start = body.get("start") if body.get("start") in ("new", "all") else None
                return self.send_json({"started": app.start_sync(start)})
            if path == "/api/authorize":
                return self.send_json({"started": app.start_authorize()})
            if path == "/api/renew":
                app.answer_renew(bool(body.get("ok")))
                return self.send_json({"ok": True})
            if path in ("/api/book", "/api/category"):
                try:
                    if path == "/api/category":
                        return self.send_json(app.category_op(body))
                    if "ids" in body:
                        ids = [str(v) for v in body.get("ids") or []][:5000]
                        return self.send_json(app.books_action(ids, str(body.get("action", ""))))
                    return self.send_json(app.book_action(str(body.get("id", "")), str(body.get("action", ""))))
                except RuntimeError:
                    return self.send_json({"error": "busy"}, 409)
                except pk.UserActionNeeded as err:
                    return self.send_json({"error": "problem", "message": str(err)}, 409)
                except (KeyError, ValueError, TypeError):
                    return self.send_json({"error": "invalid"}, 400)
            return self.send(404, b"", "text/plain")

    return Handler


def start_server(app: App, port: int = 0) -> tuple[http.server.ThreadingHTTPServer, str]:
    holder = {"port": port}
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), make_handler(app, holder))
    server.daemon_threads = True
    holder["port"] = server.server_address[1]
    return server, f"http://127.0.0.1:{holder['port']}/?t={app.token}"


def app_browser() -> list[str] | None:
    """Edge or Chrome, to open the page as a window without browser bars."""
    candidates = []
    if os.name == "nt":
        for env in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData"):
            root = os.environ.get(env)
            if root:
                candidates += [Path(root) / "Microsoft/Edge/Application/msedge.exe",
                               Path(root) / "Google/Chrome/Application/chrome.exe"]
    elif sys.platform == "darwin":
        candidates += [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                       Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    for name in ("msedge", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))
    for path in candidates:
        if path.is_file():
            return [str(path)]
    return None


def open_window(url: str) -> None:
    browser = app_browser()
    if browser:
        subprocess.Popen(browser + [f"--app={url}", "--window-size=1180,820"])
    else:
        webbrowser.open(url)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-window", action="store_true", help="print the address instead of opening a window")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    app = App(pk.home())
    server, url = start_server(app, args.port)

    def watchdog() -> None:
        while True:
            time.sleep(5)
            if app.idle():
                server.shutdown()
                return

    threading.Thread(target=watchdog, daemon=True).start()
    if args.no_window:
        print(url, flush=True)
    else:
        open_window(url)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        app.close()


if __name__ == "__main__":
    main()
