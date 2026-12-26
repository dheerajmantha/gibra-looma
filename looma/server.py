"""Local-only UI for the reference Python interpreter."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from .machine import evaluate, load


def serve(folder, port):
    load(folder)
    page = Path(__file__).with_name("index.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, content, kind="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self.reply(200, page, "text/html")
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/run":
                self.send_error(404)
                return
            if self.headers.get_content_type() != "application/json":
                self.send_error(415)
                return
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 65536:
                    raise ValueError("Expected a small JSON request.")
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict) or not isinstance(body.get("source"), str):
                    raise ValueError("Expected a Looma source string.")
                padding = body.get("padding", 0)
                if type(padding) is not int:
                    raise ValueError("Expected a whole number for padding.")
                response = evaluate(body["source"], folder, padding=padding)
                for item in response["trace"]:
                    item["choices"] = str(item["choices"])
            except (ValueError, RecursionError) as exc:
                self.reply(400, json.dumps({"error": str(exc)}).encode())
                return
            self.reply(200, json.dumps(response).encode())

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as httpd:
        print(f"Open http://127.0.0.1:{httpd.server_port}/  ·  Ctrl+C to stop", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
