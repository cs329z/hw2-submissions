"""HTTP front end for the legacy backtester. Standard library only.

POST /backtest with a JSON body:
    {"prices_csv": "<contents of a price file>", "rule": {...},
     "start": "YYYY-MM-DD", "end": "YYYY-MM-DD", "delay": 0}
Response 200: the legacy tool's JSON output.
Response 400: {"error": "..."} if the tool rejects the request.
GET /health: {"status": "ok"}
"""

import json
import re
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BINARY = "/opt/legacy/bt"
MAX_BODY = 32 * 1024 * 1024
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send(200, {"status": "ok"}) if self.path == "/health" else self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/backtest":
            return self._send(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                return self._send(400, {"error": "request body missing or too large"})
            req = json.loads(self.rfile.read(length))
            prices, rule = req["prices_csv"], req["rule"]
            start, end, delay = req["start"], req["end"], int(req.get("delay", 0))
            if not (isinstance(prices, str) and isinstance(rule, dict)
                    and DATE.match(str(start)) and DATE.match(str(end)) and 0 <= delay <= 1000):
                raise ValueError
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            return self._send(400, {"error": "expected JSON with prices_csv, rule, start, end and optional delay"})
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "prices.csv").write_text(prices)
            Path(tmp, "rule.json").write_text(json.dumps(rule))
            try:
                proc = subprocess.run(
                    [BINARY, "--prices", f"{tmp}/prices.csv", "--rule", f"{tmp}/rule.json",
                     "--start", start, "--end", end, "--delay", str(delay)],
                    capture_output=True, text=True, timeout=60,
                )
            except subprocess.TimeoutExpired:
                return self._send(400, {"error": "legacy tool timed out"})
        if proc.returncode != 0:
            return self._send(400, {"error": proc.stderr.strip() or "legacy tool failed"})
        self._send(200, json.loads(proc.stdout))

    def log_message(self, *args):  # keep the container log quiet
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
