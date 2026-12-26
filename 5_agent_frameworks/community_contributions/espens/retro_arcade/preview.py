"""Serve only arcade assets, never the board database or the project root."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit

import catalog

URL = "http://127.0.0.1:8795/"
ASSETS = {"index.html", "arcade.js", "common.css"} | {
    f"{key}/game.{ext}" for key in catalog.GAMES for ext in ("html", "js", "css")
}


def start(site):
    class Handler(SimpleHTTPRequestHandler):
        def send_head(self):
            name = urlsplit(self.path).path.removeprefix("/") or "index.html"
            if name == "favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            path = site / name
            if (name not in ASSETS or path.resolve() != path or not path.is_file()
                    or self.headers.get("Host") != "127.0.0.1:8795"):
                self.send_error(404)
                return
            self.path = "/" + name
            return super().send_head()

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                             "connect-src 'none'; frame-ancestors 'none'; form-action 'none'")
            super().end_headers()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 8795),
                                 lambda *args: Handler(*args, directory=str(site)))
    Thread(target=server.serve_forever, daemon=True).start()
    return server
