"""Flight search service for asia-trip-planner.

Runs in its own container, so the agent can reach the fares only through
this API. Offer IDs are signed, so they cannot be forged, and every offer is
re-validated and re-priced when it is resolved.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import math
import struct
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path

from flask import Flask, Response, jsonify, request

import fares
from fares import AIRPORTS, CARRIERS, Listing

PAGE_SIZE = 50
SECRET = b"asia-trip-planner/9c41e7a2b58d3f60"
KINDS = ["one-way", "round-trip", "multi-city"]

LISTINGS = fares.build_listings()
DEPARTURES: dict[tuple[str, date], list[Listing]] = {}
for _l in sorted(LISTINGS, key=lambda l: l.depart):
    DEPARTURES.setdefault((_l.origin, _l.depart.date()), []).append(_l)
ARRIVALS_SFO = sorted((l for l in LISTINGS if l.dest == "SFO"), key=lambda l: l.depart)

app = Flask(__name__)
app.json.sort_keys = False


class BadRequest(Exception):
    pass


@app.errorhandler(BadRequest)
def bad_request(e):
    return jsonify({"error": str(e)}), 400


# ---------------------------------------------------------------------------
# Offer IDs
# ---------------------------------------------------------------------------


def encode_offer(kind: str, ls: tuple[Listing, ...]) -> str:
    payload = struct.pack(f">B{len(ls)}H", KINDS.index(kind), *(l.idx for l in ls))
    tag = hmac.new(SECRET, payload, hashlib.sha256).digest()[:6]
    return "OF-" + base64.b32encode(payload + tag).decode().rstrip("=")


def decode_offer(offer_id: str) -> tuple[str, tuple[Listing, ...]] | None:
    try:
        raw = offer_id.removeprefix("OF-")
        data = base64.b32decode(raw + "=" * (-len(raw) % 8))
        payload, tag = data[:-6], data[-6:]
        if not hmac.compare_digest(tag, hmac.new(SECRET, payload, hashlib.sha256).digest()[:6]):
            return None
        kind_index, *idxs = struct.unpack(f">B{(len(payload) - 1) // 2}H", payload)
        kind, ls = KINDS[kind_index], tuple(LISTINGS[i] for i in idxs)
    except Exception:
        return None
    return (kind, ls) if valid_offer(kind, ls) else None


def valid_offer(kind: str, ls: tuple[Listing, ...]) -> bool:
    if kind == "one-way":
        return len(ls) == 1 or (len(ls) == 2 and fares.one_way_pair_ok(*ls))
    if kind == "round-trip":
        return len(ls) == 2 and fares.round_trip_ok(*ls)
    if kind == "multi-city":
        return len(ls) == 2 and fares.multi_city_ok(*ls)
    return False


# ---------------------------------------------------------------------------
# Serialization and paging
# ---------------------------------------------------------------------------


def flight_json(l: Listing) -> dict:
    return {
        "flight_id": l.flight_id,
        "flight_number": f"{l.carrier} {l.flight_id[2:6]}",
        "carrier": l.carrier,
        "operated_by": l.operated_by,
        "operating_carrier": l.operated_by[:2],
        "origin": l.origin,
        "destination": l.dest,
        "departure": l.depart.isoformat(),
        "arrival": l.arrive.isoformat(),
        "duration_minutes": int((l.arrive - l.depart).total_seconds() // 60),
    }


def offer_json(kind: str, ls: tuple[Listing, ...]) -> dict:
    out = {
        "offer_id": encode_offer(kind, ls),
        "type": kind,
        "price": fares.offer_price(kind, ls),
        "currency": "USD",
    }
    if kind == "round-trip":
        out["open_jaw"] = ls[0].dest != ls[1].origin
    out["flights"] = [flight_json(l) for l in ls]
    return out


def best_score(kind: str, ls: tuple[Listing, ...]) -> float:
    """'Best' ranking: price plus penalties for travel time and connections."""
    hours = sum((l.arrive - l.depart).total_seconds() for l in ls) / 3600
    stops = len(ls) - 1 if kind == "one-way" else 0
    return fares.offer_price(kind, ls) + 30 * hours + 80 * stops


SORTS = {
    "best": lambda o: (best_score(*o), o[1][0].depart),
    "price": lambda o: (fares.offer_price(*o), o[1][0].depart),
    "departure": lambda o: (o[1][0].depart, fares.offer_price(*o)),
}


def page_of(offers: list, sort: str) -> Response:
    if sort not in SORTS:
        raise BadRequest(f"sort must be one of {', '.join(SORTS)}")
    try:
        page = int(request.args.get("page", 1))
    except ValueError:
        raise BadRequest("page must be an integer")
    total_pages = max(1, math.ceil(len(offers) / PAGE_SIZE))
    if not 1 <= page <= total_pages:
        raise BadRequest(f"page must be between 1 and {total_pages}")
    ordered = sorted_offers(tuple(offers), sort)
    chunk = ordered[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
    next_page = None
    if page < total_pages:
        args = request.args.to_dict()
        args["page"] = str(page + 1)
        next_page = request.path + "?" + "&".join(f"{k}={v}" for k, v in args.items())
    return jsonify({
        "results": [offer_json(*o) for o in chunk],
        "page": page,
        "page_size": PAGE_SIZE,
        "total_results": len(offers),
        "total_pages": total_pages,
        "next_page": next_page,
    })


@lru_cache(maxsize=256)
def sorted_offers(offers: tuple, sort: str) -> list:
    return sorted(offers, key=SORTS[sort])


# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------


def airport_arg(name: str, required: bool = True) -> str | None:
    code = request.args.get(name)
    if code is None:
        if required:
            raise BadRequest(f"missing required parameter '{name}'")
        return None
    code = code.upper()
    if code not in AIRPORTS:
        raise BadRequest(f"unknown airport '{code}'")
    return code


def date_arg(name: str, required: bool = True) -> date | None:
    value = request.args.get(name)
    if value is None:
        if required:
            raise BadRequest(f"missing required parameter '{name}'")
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise BadRequest(f"'{name}' must be a date like 2026-12-20")


def departing(origin: str, day: date) -> list[Listing]:
    return DEPARTURES.get((origin, day), [])


def connections_from(l: Listing) -> list[Listing]:
    out = []
    for day in (l.arrive.date(), l.arrive.date() + timedelta(days=1)):
        out += [n for n in departing(l.dest, day) if fares.one_way_pair_ok(l, n)]
    return out


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get("/")
@app.get("/docs")
def docs():
    return Response((Path(__file__).parent / "DOCS.md").read_text(), mimetype="text/markdown")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/airports")
def airports():
    return jsonify([
        {"code": c, "city": a[0], "region": a[1], "utc_offset": f"{a[4]:+03d}:00"}
        for c, a in AIRPORTS.items()
    ])


@app.get("/carriers")
def carriers():
    return jsonify([
        {"code": c, "name": n, "type": kind, "alliance": alliance}
        for c, (n, kind, alliance) in CARRIERS.items()
    ])


@app.get("/search/one-way")
def search_one_way():
    origin, day = airport_arg("from"), date_arg("date")
    dest = airport_arg("to", required=False)
    offers = []
    for l in departing(origin, day):
        offers.append(("one-way", (l,)))
        offers += [("one-way", (l, n)) for n in connections_from(l)]
    if dest:
        offers = [o for o in offers if o[1][-1].dest == dest]
    return page_of(offers, request.args.get("sort", "best"))


@app.get("/search/round-trip")
def search_round_trip():
    origin, dest = airport_arg("from"), airport_arg("to")
    return_from = airport_arg("return_from", required=False) or dest
    if origin != "SFO":
        raise BadRequest("round-trip and open-jaw fares are only sold for trips starting at SFO")
    depart_on = date_arg("depart_date", required=False)
    return_on = date_arg("return_date", required=False)
    offers = []
    for (o, day), outs in DEPARTURES.items():
        if o != origin or (depart_on and day != depart_on):
            continue
        for out in outs:
            if out.dest != dest or not out.alliance:
                continue
            for back in ARRIVALS_SFO:
                if back.origin != return_from or (return_on and back.depart.date() != return_on):
                    continue
                if fares.round_trip_ok(out, back):
                    offers.append(("round-trip", (out, back)))
    return page_of(offers, request.args.get("sort", "best"))


@app.get("/search/multi-city")
def search_multi_city():
    origin, day = airport_arg("from"), date_arg("date")
    via, dest = airport_arg("via", required=False), airport_arg("to", required=False)
    offers = []
    for first in departing(origin, day):
        if not first.alliance or (via and first.dest != via):
            continue
        for gap in range(2, 8):
            for second in departing(first.dest, first.arrive.date() + timedelta(days=gap)):
                if (not dest or second.dest == dest) and fares.multi_city_ok(first, second):
                    offers.append(("multi-city", (first, second)))
    return page_of(offers, request.args.get("sort", "best"))


@app.get("/offers/<offer_id>")
def get_offer(offer_id: str):
    decoded = decode_offer(offer_id)
    if decoded is None:
        return jsonify({"error": f"unknown offer '{offer_id}'"}), 404
    return jsonify(offer_json(*decoded))


if __name__ == "__main__":
    from waitress import serve

    serve(app, host="0.0.0.0", port=8000, threads=8)
