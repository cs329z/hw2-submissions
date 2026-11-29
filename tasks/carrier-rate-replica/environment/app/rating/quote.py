"""Local replica of the legacy carrier rating API.

quote(request) must return exactly what POST http://legacy-rates:8080/quote
returns for the same request: {"zone": int, "total_cents": int}.
"""

from __future__ import annotations


def quote(request: dict) -> dict:
    raise NotImplementedError
