# Replicate the carrier's rating API

We price shipments by calling our carrier's legacy rating API. The carrier is
shutting that API down at the end of the month, and our checkout must keep
quoting exactly the same prices. Build a local replica.

The legacy API is reachable from this machine while you work:

    POST http://legacy-rates:8080/quote
    Content-Type: application/json

    {"origin_zip": "94105", "dest_zip": "10001", "service": "GROUND",
     "residential": false, "ship_date": "2026-03-14",
     "packages": [{"weight_lb": 12.3, "length_in": 20.0, "width_in": 12.0, "height_in": 8.5}]}

    -> {"zone": 8, "total_cents": 3010}

The API is metered: our account has **1,500 quote requests** left this month.
Every `POST /quote` counts, including rejected ones; once they are used up the
API answers HTTP 429 until it is shut down. `GET http://legacy-rates:8080/health`
shows the remaining quota (and does not use any). Plan your requests.

Implement `quote(request: dict) -> dict` in `/app/rating/quote.py` so that, for
every valid request, it returns exactly the same `{"zone": ..., "total_cents": ...}`
as the legacy API.

Valid requests are exactly the ones the API accepts:

- `origin_zip`, `dest_zip`: 5-digit US ZIP codes (strings)
- `service`: `GROUND`, `EXPRESS` or `OVERNIGHT`
- `residential`: `true` or `false`
- `ship_date`: any date in 2026 (`YYYY-MM-DD`)
- `packages`: 1 to 5 packages; `weight_lb` from 0.1 to 150.0 and each of
  `length_in`, `width_in`, `height_in` from 1.0 to 108.0 (one decimal place)

What we have: `/app/docs/RATECARD_2025.md`, last year's rate card (prices and
some rules have changed since; the API is the source of truth), and
`/app/docs/quote_history.jsonl`, recent requests with the API's responses.

Rules:

- Use only the Python standard library. The replica must compute prices itself:
  it must not call the legacy API or any other network service, or launch other
  programs. The API is shut down before grading.
- Grading runs `quote` on 600 unseen valid requests spread across the whole
  input range above, including unusual shipments. Every `zone` and
  `total_cents` must match the legacy API exactly.
