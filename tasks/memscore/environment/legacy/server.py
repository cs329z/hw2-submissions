"""The legacy memscore scoring service.

POST /score with {"files": {relative path: file text}} scores that dataset with the legacy
scorer and returns {"results": ...}, the same object the legacy command line wrote to
results.json. GET /health answers when the service is up. Errors never include details.
"""

import json
import os
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import legacy

MAX_BYTES = 64 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    server_version = "memscore-legacy"
    sys_version = ""

    def log_message(self, *args):
        pass

    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"ok": True})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/score":
            self._send(404, {"error": "not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BYTES:
                raise ValueError("bad size")
            files = json.loads(self.rfile.read(size))["files"]
            with tempfile.TemporaryDirectory() as root:
                for rel, text in files.items():
                    parts = rel.split("/")
                    if rel.startswith("/") or any(part in ("", ".", "..") for part in parts):
                        raise ValueError("bad path")
                    path = os.path.join(root, *parts)
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "w", encoding="utf-8") as handle:
                        handle.write(text)
                results = legacy.score_dir(root)
        except Exception:
            self._send(400, {"error": "the legacy scorer could not score this dataset"})
            return
        self._send(200, {"results": results})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), Handler).serve_forever()
