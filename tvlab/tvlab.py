#!/usr/bin/env python3
"""TV Lab — try DB Music and DotKick on the computer before they go to the TV.

    python3 tvlab/tvlab.py            # http://127.0.0.1:8790  (tarayıcıda açılır)

* 1920×1080 TV ekranı + tıklanabilir kumanda (klavye de çalışır: oklar, Enter, Esc=Geri,
  Boşluk=Oynat/Duraklat, F1–F4 = Kırmızı/Yeşil/Sarı/Mavi, PgUp/PgDn = Kanal, [ ] = ⏪ ⏩).
* /dbs/<ip:port>/…  → gerçek DotBase'e aracı (TV'deki gibi doğrudan bağlanır, CORS sorunu olmaz).
* Sahte DotBase: 127.0.0.1:8799, profil "demo", şifre "demo" (örnek şarkı, kapak, söz ve fotoğraflar).
"""
import http.client, http.server, json, math, os, random, socketserver, struct, sys, threading, urllib.parse, wave, webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = Path.home() / "Documents"
APPS = {"dbmusic": DOCS / "DBMusicTV2", "dotkick": DOCS / "KickTV2"}
PORT, MOCK_PORT = 8790, 8799
MOCK = HERE / "mock-data"


# ------------------------------------------------------------------ sahte DotBase
def make_mock():
    MOCK.mkdir(exist_ok=True)
    from PIL import Image, ImageDraw
    songs = [("Gece Yolu", "Mavi Kuş", "Şehir Işıkları", 220), ("Sabah", "Mavi Kuş", "Şehir Işıkları", 330),
             ("Kıyı", "Deniz Feneri", "Dalga", 262), ("Rüzgâr", "Deniz Feneri", "Dalga", 294),
             ("Kuzey", "Aurora", "Kutup", 349), ("Yıldız Tozu", "Aurora", "Kutup", 392),
             ("Eski Plak", "Gramofon", "Arşiv", 247), ("Son Tren", "Gramofon", "Arşiv", 196)]
    cols = [((255, 91, 55), (120, 30, 80)), ((25, 192, 230), (20, 40, 110)), ((139, 74, 240), (40, 10, 70)), ((242, 176, 30), (110, 40, 10))]
    albums = {}
    for a in sorted({s[2] for s in songs}):
        c1, c2 = cols[len(albums) % len(cols)]
        img = Image.new("RGB", (600, 600))
        d = ImageDraw.Draw(img)
        for y in range(600):
            t = y / 599
            d.line([(0, y), (600, y)], fill=tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
        d.ellipse([150, 150, 450, 450], outline=(255, 255, 255), width=14)
        d.ellipse([280, 280, 320, 320], fill=(255, 255, 255))
        p = MOCK / f"cover-{len(albums)}.png"
        img.save(p)
        albums[a] = p.name
    for i, (title, artist, album, hz) in enumerate(songs):
        p = MOCK / f"song-{i}.wav"
        if not p.exists():
            with wave.open(str(p), "w") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
                frames = bytearray()
                for n in range(22050 * 40):
                    env = min(1, n / 2000) * (0.6 + 0.4 * math.sin(n / 22050 * 2 * math.pi * 0.5))
                    v = int(9000 * env * (math.sin(2 * math.pi * hz * n / 22050) + 0.4 * math.sin(2 * math.pi * hz * 1.5 * n / 22050)) / 1.4)
                    frames += struct.pack("<h", v)
                w.writeframes(bytes(frames))
    (MOCK / "song-0.lrc").write_text("[00:00.00]Gece yolu uzun, ışıklar sönük\n[00:05.00]Şehir uyurken biz uyanığız\n[00:10.00]Radyoda eski bir şarkı\n"
                                     "[00:15.00]Camda yağmurun izi\n[00:20.00]Bir sonraki köşede\n[00:25.00]Sabah bekliyor bizi\n[00:30.00]♪\n[00:35.00]Gece yolu, gece yolu", encoding="utf-8")
    for i in range(6):
        img = Image.new("RGB", (1600, 1000))
        d = ImageDraw.Draw(img)
        rnd = random.Random(i)
        c1 = tuple(rnd.randint(30, 255) for _ in range(3)); c2 = tuple(rnd.randint(0, 90) for _ in range(3))
        for y in range(1000):
            t = y / 999
            d.line([(0, y), (1600, y)], fill=tuple(int(c1[k] * (1 - t) + c2[k] * t) for k in range(3)))
        for _ in range(12):
            x, y, r = rnd.randint(0, 1600), rnd.randint(0, 1000), rnd.randint(30, 220)
            d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 255, 255), width=4)
        img.save(MOCK / f"photo-{i}.jpg", quality=85)
    music = []
    for i, (title, artist, album, hz) in enumerate(songs):
        music.append({"id": f"song-{i}.wav", "title": title, "artist": artist, "album": album, "duration": 40, "cover": albums[album],
                      "ok": True, "file": f"{title}.wav", "size": 1, "lrc": "song-0.lrc" if i == 0 else None, "fav": i in (1, 4)})
    photos = [{"id": f"photo-{i}.jpg", "name": f"Tatil {i + 1}", "type": "image", "ext": ".jpg", "size": 1, "file": f"Tatil {i + 1}.jpg"} for i in range(6)]
    return {"music": music, "videos": [], "photos": photos,
            "playlists": [{"id": "p1", "name": "Yol Şarkıları", "tracks": ["song-0.wav", "song-3.wav", "song-6.wav"]}]}


class MockDotBase(http.server.BaseHTTPRequestHandler):
    lib, token, now = None, "ab12cd34ef56", {"i": 2, "playing": True, "pos": 12.0}

    def log_message(self, *a): pass

    def j(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def authed(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        return self.headers.get("X-DBS") == self.token or q.get("s", [""])[0] == self.token

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/login":
            if body.get("account", "").lower() == "demo" and body.get("password") == "demo":
                return self.j(200, {"ok": True, "token": self.token})
            return self.j(403, {"error": "account"})
        if not self.authed(): return self.j(401, {"error": "login"})
        if path == "/api/cmd":
            c = body.get("cmd")
            if c == "toggle": self.now["playing"] = not self.now["playing"]
            elif c == "pause": self.now["playing"] = False
            elif c == "next": self.now["i"] = (self.now["i"] + 1) % 8; self.now["pos"] = 0
            elif c == "prev": self.now["i"] = (self.now["i"] - 1) % 8; self.now["pos"] = 0
            return self.j(200, {"ok": True})
        return self.j(200, {})

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if not self.authed(): return self.j(401, {"error": "login"})
        if path == "/api/hello":
            return self.j(200, {"app": "DotBase", "version": "3.5.0 (TV Lab)", "name": "Sahte DotBase", "account": "demo", "addrs": [f"127.0.0.1:{MOCK_PORT}"]})
        if path == "/api/lib": return self.j(200, self.lib)
        if path == "/api/now":
            s = self.lib["music"][self.now["i"]]
            if self.now["playing"]: self.now["pos"] = (self.now["pos"] + 1) % 40
            return self.j(200, {"now": {"title": s["title"], "artist": s["artist"], "album": s["album"], "kind": "music", "playing": self.now["playing"],
                                        "position": self.now["pos"], "duration": 40, "cover": s["cover"]}})
        if path.startswith("/m/"):
            f = MOCK / urllib.parse.unquote(path[3:])
            if not f.is_file() or f.parent != MOCK: return self.j(404, {})
            data = f.read_bytes(); ctype = {".wav": "audio/wav", ".png": "image/png", ".jpg": "image/jpeg", ".lrc": "text/plain; charset=utf-8"}.get(f.suffix, "application/octet-stream")
            rng = self.headers.get("Range")
            if rng and rng.startswith("bytes="):
                a, _, b = rng[6:].partition("-"); a = int(a or 0); b = int(b) if b else len(data) - 1
                self.send_response(206); self.send_header("Content-Range", f"bytes {a}-{b}/{len(data)}"); chunk = data[a:b + 1]
            else:
                self.send_response(200); chunk = data
            self.send_header("Content-Type", ctype); self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", str(len(chunk))); self.end_headers()
            try: self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError): pass
            return
        self.j(404, {})


# ------------------------------------------------------------------ TV Lab sunucusu
class Lab(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self): self.route("GET")
    def do_HEAD(self): self.route("HEAD")
    def do_POST(self): self.route("POST")

    def route(self, method):
        p = self.path
        if p in ("/", "/index.html"):
            return self.file(HERE / "sim.html", "text/html; charset=utf-8")
        if p.startswith("/lab/scan"):
            # A browser opens only 6 connections to one address at a time, so the scan runs here (the TV does not need this).
            q = urllib.parse.parse_qs(urllib.parse.urlparse(p).query)
            prefix = q.get("prefix", ["192.168.1"])[0]
            ports = [int(x) for x in q.get("ports", ["8767"])[0].split(",") if x.isdigit()]
            from concurrent.futures import ThreadPoolExecutor
            def probe(target):
                try:
                    c = http.client.HTTPConnection(target[0], target[1], timeout=0.8); c.request("GET", "/api/hello"); r = c.getresponse()
                    d = json.loads(r.read(4096) or b"{}"); c.close()
                    return f"{target[0]}:{target[1]}" if r.status in (200, 401) and (d.get("error") or d.get("app") == "DotBase") else None
                except Exception:
                    return None
            targets = [(f"{prefix}.{i}", pt) for pt in ports for i in range(1, 255)] + [("127.0.0.1", MOCK_PORT)]
            with ThreadPoolExecutor(128) as ex:
                found = [x for x in ex.map(probe, targets) if x]
            body = json.dumps(found).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body))); self.end_headers()
            return self.wfile.write(body)
        if p.startswith("/dbs/"):
            rest = p[5:]; hostport, _, tail = rest.partition("/")
            return self.proxy(method, hostport, "/" + tail)
        if p.startswith("/kick/"): return self.proxy(method, "kick.com:443", p[5:], tls=True)
        if p.startswith("/webkick/"): return self.proxy(method, "web.kick.com:443", p[8:], tls=True)
        if p.startswith("/app/"):
            name, _, tail = p[5:].partition("/")
            root = APPS.get(name)
            if not root: return self.send_error(404)
            f = (root / urllib.parse.unquote(tail.split("?")[0] or "index.html")).resolve()
            if root.resolve() not in f.parents and f != root.resolve(): return self.send_error(403)
            if f.name.endswith(".env") or "secret" in f.name.lower(): return self.send_error(403)
            if f.is_dir(): f = f / "index.html"
            if not f.is_file(): return self.send_error(404)
            return self.file(f, self.guess_type(str(f)))
        self.send_error(404)

    def file(self, f, ctype):
        b = f.read_bytes()
        self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store"); self.end_headers()
        if self.command != "HEAD": self.wfile.write(b)

    def proxy(self, method, hostport, path, tls=False):
        host, _, port = hostport.partition(":")
        try:
            port = int(port or (443 if tls else 80))
            conn = (http.client.HTTPSConnection if tls else http.client.HTTPConnection)(host, port, timeout=2.5)
            conn.connect(); conn.sock.settimeout(60)
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if method == "POST" else None
            hdrs = {k: v for k, v in self.headers.items() if k.lower() in ("range", "x-dbs", "content-type", "accept")}
            if tls: hdrs["User-Agent"] = "Mozilla/5.0"
            conn.request(method, path, body=body, headers=hdrs)
            r = conn.getresponse()
        except Exception:
            return self.send_error(502, "unreachable")
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() in ("content-type", "content-length", "content-range", "accept-ranges"): self.send_header(k, v)
        self.end_headers()
        try:
            while True:
                chunk = r.read(64 * 1024)
                if not chunk: break
                self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, OSError): pass
        finally: conn.close()


class TS(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True


def main():
    MockDotBase.lib = make_mock()
    threading.Thread(target=TS(("127.0.0.1", MOCK_PORT), MockDotBase).serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{PORT}/"
    print(f"TV Lab: {url}   ·   sahte DotBase: 127.0.0.1:{MOCK_PORT} (demo / demo)", flush=True)
    if "--no-open" not in sys.argv: threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    TS(("127.0.0.1", PORT), Lab).serve_forever()


if __name__ == "__main__":
    main()
