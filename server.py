#!/usr/bin/env python3
"""Organ Attack! online server - pure Python 3 standard library.

Run:   python3 server.py            (default port 8000)
       python3 server.py 9000       (custom port)  or  PORT=9000 python3 server.py
Then open http://localhost:8000 and share the room link with your friends.
"""
import json
import os
import random
import socket
import string
import sys
import threading
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from game import Game, GameError, CATALOG_CACHE

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(ROOT, "static")
MIME = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8", ".png": "image/png", ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif",
        ".svg": "image/svg+xml", ".ico": "image/x-icon", ".json": "application/json"}
CACHEABLE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico"}


class Room:
    def __init__(self, code):
        self.code = code
        self.game = Game(code)
        self.cond = threading.Condition()
        self.touched = time.time()


ROOMS = {}
ROOMS_LOCK = threading.Lock()


def new_code():
    while True:
        code = "".join(random.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(4))
        if code not in ROOMS:
            return code


def get_room(code):
    room = ROOMS.get((code or "").upper())
    if not room:
        raise GameError("Nie znaleziono pokoju — sprawdź link lub utwórz nowy pokój")
    return room


def auth(room, pid, token):
    for p in room.game.players:
        if p["id"] == pid and p["token"] == token:
            p["last_seen"] = time.time()
            return p
    raise GameError("Nie należysz do tego pokoju (dołącz ponownie z linku)")


def ticker():
    while True:
        time.sleep(0.25)
        for code, room in list(ROOMS.items()):
            with room.cond:
                v = room.game.version
                try:
                    room.game.progress()
                except Exception as e:  # never let the ticker die
                    print("tick error", code, e)
                if room.game.version != v:
                    room.cond.notify_all()
            if time.time() - room.touched > 8 * 3600:
                with ROOMS_LOCK:
                    ROOMS.pop(code, None)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass  # keep the console quiet

    # ------------------------------------------------ helpers
    def send(self, code, body, ctype="application/json", cache="no-store"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 100000:
            raise GameError("Too large")
        raw = self.rfile.read(n) if n else b"{}"
        return json.loads(raw or b"{}")

    # ------------------------------------------------ GET
    def do_GET(self):
        u = urlparse(self.path)
        try:
            if u.path == "/api/state":
                return self.state(parse_qs(u.query))
            if u.path == "/health":
                return self.send(200, {"ok": True})
            if u.path == "/api/catalog":
                return self.send(200, CATALOG_CACHE)
            if u.path == "/api/info":
                return self.send(200, {"lan": lan_ips(), "port": self.server.server_address[1],
                                       "public_url": os.environ.get("PUBLIC_URL", "")})
            path = u.path
            if path == "/" or path.startswith("/r/"):
                path = "/index.html"
            fp = os.path.normpath(os.path.join(STATIC, path.lstrip("/")))
            static_prefix = os.path.normcase(STATIC + os.sep)
            if not os.path.normcase(fp).startswith(static_prefix) or not os.path.isfile(fp):
                return self.send(404, "Not found", "text/plain")
            ext = os.path.splitext(fp)[1].lower()
            cache = "public, max-age=86400" if ext in CACHEABLE_EXTS else "no-store"
            with open(fp, "rb") as f:
                data = f.read()
            self.send(200, data, MIME.get(ext, "application/octet-stream"), cache=cache)
        except GameError as e:
            self.send(400, {"error": str(e)})
        except (BrokenPipeError, ConnectionResetError):
            pass

    def state(self, q):
        g = lambda k: (q.get(k) or [""])[0]
        room = get_room(g("room"))
        since = int(g("since") or -1)
        deadline = time.time() + 20
        with room.cond:
            auth(room, g("pid"), g("token"))
            room.touched = time.time()
            while room.game.version == since and time.time() < deadline:
                room.cond.wait(timeout=deadline - time.time())
            view = room.game.view(g("pid"))
        self.send(200, view)

    # ------------------------------------------------ POST
    def do_POST(self):
        u = urlparse(self.path)
        try:
            data = self.body()
            if u.path == "/api/create":
                with ROOMS_LOCK:
                    code = new_code()
                    room = Room(code)
                    ROOMS[code] = room
                with room.cond:
                    p = room.game.add_player(data.get("name"))
                    if data.get("mode") in ("normal", "advanced"):
                        room.game.set_options(p["id"], {"mode": data["mode"], "apply_preset": True})
                return self.send(200, {"room": code, "pid": p["id"], "token": p["token"]})
            if u.path == "/api/join":
                room = get_room(data.get("room"))
                with room.cond:
                    p = room.game.add_player(data.get("name"))
                    room.cond.notify_all()
                return self.send(200, {"room": room.code, "pid": p["id"], "token": p["token"]})
            if u.path == "/api/action":
                room = get_room(data.get("room"))
                with room.cond:
                    auth(room, data.get("pid"), data.get("token"))
                    room.touched = time.time()
                    room.game.dispatch(data.get("pid"), data.get("action"), data.get("data") or {})
                    room.cond.notify_all()
                return self.send(200, {"ok": True})
            self.send(404, {"error": "unknown endpoint"})
        except GameError as e:
            self.send(400, {"error": str(e)})
        except (ValueError, KeyError, TypeError) as e:
            self.send(400, {"error": f"Bad request: {e}"})
        except (BrokenPipeError, ConnectionResetError):
            pass


def lan_ips():
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            if not info[4][0].startswith("127."):
                ips.add(info[4][0])
    except OSError:
        pass
    return sorted(ips)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8000))
    threading.Thread(target=ticker, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    srv.daemon_threads = True
    print("=" * 60)
    print(" BARDZO OSTRY DYŻUR (Organ ATTACK!) — serwer uruchomiony")
    print(f"   Ten komputer  : http://localhost:{port}")
    for ip in lan_ips():
        print(f"   Sieć Wi-Fi/LAN: http://{ip}:{port}")
    share_cmd = "share_online.bat" if os.name == "nt" else "./share_online.sh"
    print(f"   Internet (WWW): uruchom {share_cmd} w drugim terminalu")
    print("   Zatrzymaj: Ctrl+C")
    print("=" * 60, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
