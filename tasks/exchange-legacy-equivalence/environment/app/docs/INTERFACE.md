# Harbor Exchange core — interface

This document describes the *interface* of the exchange core: how a venue is created, the
commands it accepts, the events it returns, snapshots, and the throughput requirement. It
deliberately does **not** describe the trading rules (validation, matching, auctions, stops,
risk limits, fees, market data ...).

The trading behaviour is defined by the certified legacy core in `/app/legacy_core`. For
every configuration of the shape in section 2 and every sequence of commands, `harborx` must
return exactly the events `legacy_core` returns — the same events, fields, values and order.
Where this document, code, comments, tests or examples disagree with what `legacy_core`
does, `legacy_core` is right.

Contents: 1 Conventions · 2 Configuration · 3 Commands · 4 Events · 5 Snapshots and
fail-over · 6 Throughput

---

## 1. Conventions

**1.1** The core is a deterministic state machine. `Exchange(config)` creates a venue.
`process(command)` applies one command and returns the list of events it caused. Venues are
independent of each other. The only other operations are `snapshot()` and
`Exchange.restore(config, snapshot)` (section 5).

**1.2** Prices and money amounts are integers (cents). Quantities are integers (shares).
Events never contain floating-point numbers.

**1.3** Commands are dictionaries and are always well-formed: the fields of section 3 are
present with the right JSON type, enumerated fields hold one of the listed values, ids and
owners are non-empty strings, and numeric fields hold integers. *Any* integer may appear in
a numeric field (zero, negative, off-tick, huge ...); `legacy_core` defines the outcome.

---

## 2. Configuration

```json
{
  "instruments": [
    {"symbol": "ALFA", "tick": 5, "lot": 10, "max_qty": 5000, "band": 300, "ref_price": 10000}
  ],
  "fees": {
    "tiers": [
      {"from": 0,       "maker_bps": 10, "taker_bps": 30},
      {"from": 5000000, "maker_bps": 0,  "taker_bps": 25}
    ],
    "auction_bps": 12
  },
  "limits": {
    "default": {"max_open_orders": 50, "max_position": 20000},
    "owners": {"mm1": {"max_open_orders": 500, "max_position": 200000}}
  }
}
```

**2.1** `instruments`: one or more instruments, each with `tick` ≥ 1 (price increment),
`lot` ≥ 1 (quantity increment), `max_qty` ≥ `lot` (largest order), `band` ≥ 0 (price band,
in cents) and `ref_price` > 0.

**2.2** `fees.tiers`: one or more tiers in ascending order of `from`; the first tier has
`from` = 0. Rates are in basis points of the traded notional; `maker_bps` may be negative
(a rebate). `auction_bps` ≥ 0.

**2.3** `limits.default` applies to every owner not listed under `limits.owners`.
`max_open_orders` ≥ 0 and `max_position` ≥ 0. `owners` may be absent.

**2.4** `Exchange(config)` takes such a dictionary. The file `/app/config/venue.json` holds
the production values and is used when no configuration is given. `legacy_core` defines
the behaviour for every configuration of this shape, not only for the production values.

---

## 3. Commands

An optional field that is absent or `null` takes its default.

**3.1 `new`** — enter an order.

| field | values | default |
|---|---|---|
| `id` | string | required |
| `owner` | string | required |
| `symbol` | string | required |
| `side` | `buy`, `sell` | required |
| `kind` | `limit`, `market`, `stop`, `stop_limit` | required |
| `qty` | integer | required |
| `price` | integer | required for `limit` and `stop_limit`; ignored for other kinds |
| `stop_price` | integer | required for `stop` and `stop_limit`; ignored for other kinds |
| `tif` | `GTC`, `DAY`, `IOC`, `FOK` | `GTC` |
| `post_only` | boolean | `false` |
| `display` | integer or `null` | `null` |
| `stp` | `CR`, `CI`, `CB` | `CR` |

**3.2 `cancel`** — `{"type": "cancel", "id": ...}`.

**3.3 `amend`** — `{"type": "amend", "id": ..., "qty": integer or null, "price": integer or null}`.

**3.4 `mass_cancel`** — `{"type": "mass_cancel", "owner": ..., "symbol": string or null}`.

**3.5 `phase`** — `{"type": "phase", "symbol": ..., "to": "call" | "continuous" | "halted" | "closed"}`.

**3.6 `query`** — `{"type": "query", "what": "book", "symbol": ...}`,
`{"type": "query", "what": "stats", "symbol": ...}` or
`{"type": "query", "what": "account", "owner": ...}`.

---

## 4. Events

Each event is a dictionary with exactly the keys shown.

| type | keys |
|---|---|
| `accepted` | `id` |
| `rejected` | `id`, `reason` — `id` is the order id for `new`, `cancel` and `amend`, and `null` for every other command |
| `trade` | `symbol`, `price`, `qty`, `maker`, `taker`, `maker_fee`, `taker_fee` — `maker` and `taker` are order ids |
| `auction_trade` | `symbol`, `price`, `qty`, `buy`, `sell`, `buy_fee`, `sell_fee` — `buy` and `sell` are order ids |
| `canceled` | `id`, `reason`, `remaining` — `remaining` is the remaining quantity that was canceled (for an iceberg, displayed plus reserve). Reasons: `user`, `mass`, `ioc`, `fok`, `stp`, `band`, `expired` |
| `triggered` | `id` |
| `amended` | `id`, `qty`, `price`, `priority` — the order's new remaining quantity and price; `priority` is `kept` or `lost` |
| `phase` | `symbol`, `phase` |
| `uncross` | `symbol`, `price`, `qty` |
| `quote` | `symbol`, `bid`, `bid_qty`, `ask`, `ask_qty` |
| `indicative` | `symbol`, `price`, `qty` |
| `book` | `symbol`, `phase`, `bids`, `asks`, `stops`, `last` |
| `stats` | `symbol`, `last`, `open`, `high`, `low`, `volume`, `trades`, `vwap` |
| `account` | `owner`, `positions`, `cash`, `fees`, `volume`, `open_orders`, `open_buy`, `open_sell` |

---

## 5. Snapshots and fail-over

**5.1** `venue.snapshot()` returns the state of the venue as a JSON-serialisable value: it
must survive `json.loads(json.dumps(value))`. Its layout is not prescribed. Taking a
snapshot does not change the venue. Snapshots are only taken between commands.

**5.2** `Exchange.restore(config, snapshot)` — `config` being the configuration the
original venue was created with, `snapshot` a value returned by its `snapshot()`, possibly
after a round trip through JSON — returns a new venue that carries on exactly where the
original was: for every sequence of further commands, the restored venue returns the same
events as the original venue would have returned. A fail-over is invisible to members.

**5.3** Consequently a snapshot has to capture everything that can influence a future
event — not only the orders that are open.

---

## 6. Throughput

**6.1** The core has to keep up with production load. Its speed is measured on *bench
sessions*: sessions of 150,000 commands on two instruments in which sixty members keep
about twenty thousand orders open at a time, with call auctions, a close and mass cancels
along the way. Two bench sessions and their configuration are in `/app/bench`; a
certification run uses other sessions of the same kind.

**6.2** On every bench session an implementation must return exactly the events `legacy_core`
returns, and the time it spends in `process` over the whole session must not
exceed twelve times the time the exchange's certified production reference needs for the
same session on the same machine, plus five seconds. (`legacy_core` is not that reference:
it was certified for behaviour, not speed, and is far too slow for bench sessions.)

**6.3** For orientation: the implementation in this repository runs at about the speed of
the production reference. Work per command that grows with the number of orders open in the
whole venue — scanning, sorting or copying all of them for every command, or for every
order of some common kind — does not meet 6.2. Work that grows with the orders of one
member, with the queue of one price level, or with the number of price levels does.
