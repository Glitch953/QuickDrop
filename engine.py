"""A tiny file server for the home network, protected by a secret link."""
import html
import secrets
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

PAGE = """<!doctype html><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>QuickDrop</title><body style="font-family:sans-serif;padding:16px">
<h2>QuickDrop</h2><input type=file id=f multiple><p id=s></p><ul>%s</ul>
<script>f.onchange=async()=>{for(const x of f.files){s.textContent=x.name+'...';
const r=await fetch('up/'+encodeURIComponent(x.name),{method:'PUT',body:x});
if(!r.ok){s.textContent='failed: '+x.name;return}}location.reload()}</script>"""


def safe_name(name):
    name = name.replace("\\", "/").split("/")[-1]
    name = "".join(c for c in name if c.isprintable() and c not in '<>:"|?*')
    return name.strip(". ") or "file"


def free_path(folder, name):
    path, n = folder / name, 1
    while path.exists():
        path = folder / f"{Path(name).stem} ({n}){Path(name).suffix}"
        n += 1
    return path


class Handler(BaseHTTPRequestHandler):
    def route(self):
        prefix = f"/{self.server.token}/"
        if not self.path.startswith(prefix):
            self.send_error(404)
            return None
        return self.path[len(prefix):]

    def do_GET(self):
        route = self.route()
        if route is None:
            return
        folder = self.server.folder
        if route == "":
            items = "".join(
                f'<li><a href="get/{quote(p.name)}">{html.escape(p.name)}</a>'
                for p in sorted(folder.iterdir()) if p.is_file())
            body = (PAGE % items).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        path = folder / safe_name(unquote(route[4:]))
        if not route.startswith("get/") or not path.is_file():
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Disposition",
                         f"attachment; filename*=UTF-8''{quote(path.name)}")
        self.send_header("Content-Length", str(path.stat().st_size))
        self.end_headers()
        with open(path, "rb") as file:
            shutil.copyfileobj(file, self.wfile)

    def do_PUT(self):
        route = self.route()
        if route is None:
            return
        if not route.startswith("up/"):
            self.send_error(404)
            return
        left = int(self.headers.get("Content-Length", 0))
        target = free_path(self.server.folder, safe_name(unquote(route[3:])))
        with open(target, "xb") as file:
            while left > 0:
                chunk = self.rfile.read(min(left, 65536))
                if not chunk:
                    break
                file.write(chunk)
                left -= len(chunk)
        if left:                    # the phone disconnected halfway
            target.unlink()
            return
        self.send_response(201)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass                        # keeps the secret link out of the screen


def make_server(folder, host, port):
    server = ThreadingHTTPServer((host, port), Handler)
    server.folder = Path(folder)
    server.folder.mkdir(parents=True, exist_ok=True)
    server.token = secrets.token_urlsafe(8)
    return server
