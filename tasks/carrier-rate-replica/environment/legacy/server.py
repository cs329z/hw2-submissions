"""Legacy carrier rating API (sidecar). POST /quote with a JSON request."""

from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from rating import quote, validate

TOKEN = os.environ.get("SHUTDOWN_TOKEN", "")
QUOTA = int(os.environ.get("QUOTE_QUOTA", "1500"))  # metered account: requests left this month
_used = 0
_lock = threading.Lock()


def take_quota() -> int | None:
    """Consume one request; return remaining quota, or None if exhausted."""
    global _used
    with _lock:
        if _used >= QUOTA:
            return None
        _used += 1
        return QUOTA - _used


class Handler(BaseHTTPRequestHandler):
    server_version = "LegacyRates/3.2"

    def _send(self, code: int, body: dict, remaining: int | None = None) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        if remaining is not None:
            self.send_header("X-Quota-Remaining", str(remaining))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args) -> None:  # keep the sidecar quiet
        pass

    def do_GET(self) -> None:
        if self.path == "/health":
            with _lock:
                left = QUOTA - _used
            self._send(200, {"status": "ok", "quota_remaining": left})
        else:
            self._send(404, {"error": "not found; POST /quote"})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(min(length, 1_000_000))
        if self.path == "/__shutdown" and TOKEN and self.headers.get("X-Token") == TOKEN:
            self._send(200, {"status": "shutting down"})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if self.path != "/quote":
            self._send(404, {"error": "not found; POST /quote"})
            return
        remaining = take_quota()
        if remaining is None:
            self._send(429, {"error": "monthly quote quota exhausted"}, 0)
            return
        try:
            req = json.loads(raw)
        except ValueError:
            self._send(400, {"error": "body must be JSON"}, remaining)
            return
        error = validate(req) if isinstance(req, dict) else "body must be a JSON object"
        if error:
            self._send(400, {"error": error}, remaining)
            return
        self._send(200, quote(req), remaining)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
