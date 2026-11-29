# rating

Local replica of the carrier's rating API.

- `rating/quote.py`: `quote(request) -> {"zone", "total_cents"}` (to implement)
- `docs/RATECARD_2025.md`: the carrier's 2025 rate card (outdated in places)
- `docs/quote_history.jsonl`: recent API requests and responses

The legacy API: `POST http://legacy-rates:8080/quote` (JSON body), metered:
1,500 requests left this month; `GET /health` shows the remaining quota.
