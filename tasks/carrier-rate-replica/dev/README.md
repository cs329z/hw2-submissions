# Task development notes (not visible to the agent)

Only `environment/app/` is copied into the agent's container. The legacy API
runs in a separate container built from `environment/legacy/`, so the agent can
query it over HTTP but can never read its code. `tests/` is copied in only at
verification time.

| File | Purpose |
|---|---|
| `environment/legacy/rating.py` | The legacy pricing engine: ground truth. Also installed by the oracle. |
| `environment/legacy/server.py` | HTTP wrapper: `POST /quote`, `GET /health`, a 1,500-request quota, and a token-protected `/__shutdown` used by the verifier. |
| `environment/docker-compose.yaml` | Adds the `legacy-rates` sidecar next to Harbor's `main` container. |
| `environment/app/docs/RATECARD_2025.md` | Last year's rate card: right structure, outdated numbers, missing rules. |
| `environment/app/docs/quote_history.jsonl` | 120 typical past requests with responses (free evidence). |
| `dev/build.py` | Deterministically regenerates the quote history, the 600 hidden cases and `solution/solve.sh`. |
| `dev/validate.py` | Runs the verifier on the oracle, the stub, 23 pricing-rule variants, a docstring-preserving variant, and two variants that trigger static checks. |
| `tests/check_quotes.py` | Verifier: shuts the API down, statically rejects networking/process code, runs `quote` on 600 cases. |

```bash
uv run python tasks/carrier-rate-replica/dev/build.py
uv run python tasks/carrier-rate-replica/dev/validate.py
```

## Pricing rules (legacy engine)

| Rule | In the 2025 rate card? |
|---|---|
| Zone from 3-digit ZIP prefixes: same prefix = 1; otherwise 2 + \|region difference\| (region = prefix // 100), max 8; AK/HI/PR = 9, or 2 within the same remote group | Partly (no formula, no same-group rule) |
| Each dimension rounded **up** to a whole inch; dims sorted (orientation irrelevant) | No |
| Dimensional weight when volume > 1728 in³: divisor 166 (GROUND) / 139 (air) | Partly (says 139 for all) |
| Billable weight rounded up to 1 lb (GROUND) / 0.5 lb (air), min 1 lb; oversize ⇒ at least 90 lb | Partly (says whole lb for all) |
| Per package: base fee + per-lb × (billable − 1); lb above 70 at 1.5× | Yes (2025 prices) |
| Additional handling / oversize surcharges per package, service-dependent | Criteria yes, amounts outdated |
| 3+ packages: 6% off the base charges | No ("volume discounts may apply") |
| Peak 2026-11-23..12-31: +$1.20/package residential, +$5.00 per handling/oversize package | No |
| Sunday ship dates are processed as Monday (fuel month, peak) | No |
| OVERNIGHT shipped Saturday: +$16.00 | No |
| Fuel surcharge: **monthly** % (ground; air +1.5 points) on base + handling + oversize + peak + Saturday | Quarterly 2025 values |
| Residential fee per shipment, service-dependent, waived when discounted base ≥ $250 | Flat 2025 fee, no waiver |
| Delivery area surcharge for 40 destination ZIP prefixes | No |
| Minimum charge per service | "Minimum charges apply" (no amounts) |

`dev/validate.py` alters pricing rules in 23 variants. Each variant scores 0,
showing that the hidden cases detect these changes.

## Version history (Gemini 3.8 Flash, mini-SWE-agent)

| Version | Change | Attempts | Notes |
|---|---|---|---|
| v1 | Black-box API, base rule set | 1 fail (40 min timeout, no implementation written; verifier had a docstring false-positive, since fixed), 1 pass (27 min) | `history/v1-gemini-partial*`; the pass used thousands of API requests (repeated full ZIP-prefix scans) |
| v2 | + whole-inch dimension rounding, delivery area surcharge, Sunday→Monday, monthly fuel | 1 pass (32.6 min) | `history/v2-gemini-partial` |
| v3 (final) | + metered API: 1,500 requests | **0/5** (490, 568, 409, 0 [timeout], 562 of 600 correct) | `../artifacts/carrier-rate-replica-gemini/`; brute-force scanning no longer fits, so requests must be planned |

Earlier task ideas that Gemini solved reliably (kept outside the repo):
a spec-driven revenue-pipeline bug fix (3 versions) and a SQLite crash recovery
(WAL replay, bad sectors, record carving, multi-generation WAL; 5 versions).
