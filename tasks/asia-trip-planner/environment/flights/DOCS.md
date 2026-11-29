# Flight Search API

Base URL: `http://flights:8000`. All endpoints are `GET` and return JSON.

## Reference data

- `GET /airports`: every airport served, with its `code`, `city`, `region`, and `utc_offset`.
- `GET /carriers`: every airline, with its `code`, `name`, `type`, and `alliance` (`null` if it belongs to none).

## Offers

Every search returns **offers**. An offer is one ticket you can buy:

```json
{
  "offer_id": "OF-AEAAGBQ7QWXHZ2YJ5I",
  "type": "one-way",
  "price": 412,
  "currency": "USD",
  "flights": [
    {
      "flight_id": "KS0412-20261218",
      "flight_number": "KS 0412",
      "carrier": "KS",
      "operated_by": "KS0412-20261218",
      "operating_carrier": "KS",
      "origin": "TYO",
      "destination": "BKK",
      "departure": "2026-12-18T10:35:00+09:00",
      "arrival": "2026-12-18T15:47:00+07:00",
      "duration_minutes": 432
    }
  ]
}
```

- `price` is the total price of the ticket, covering all of its flights.
- Times are local to each airport and include the UTC offset.
- `carrier` is the airline selling the flight. A **codeshare** is a flight sold by one airline but operated by another: `operated_by` gives the `flight_id` of the physical flight, so two listings with the same `operated_by` are the same plane.
- `GET /offers/{offer_id}` returns a single offer.

### Ticket types

| `type` | Flights | Rules |
|---|---|---|
| `one-way` | 1, or 2 with a connection | Both flights of a connecting ticket are sold by airlines in the same alliance; the connection is 1 to 6 hours. |
| `round-trip` | 2: out from SFO, back to SFO | Only sold for trips starting at SFO. Both flights are sold by airlines in the same alliance. `open_jaw` is `true` when you fly back from a different airport than the one you flew out to. |
| `multi-city` | 2: A to B, then B to C | Both flights are sold by airlines in the same alliance. The second flight leaves B 2 to 7 days after the first one arrives (local dates). |

A ticket combining several flights can cost more or less than buying the same flights as separate one-way tickets; the only way to know is to search.

## Search endpoints

All dates are `YYYY-MM-DD`, local to the departure airport.

### `GET /search/one-way`

| Parameter | Required | Meaning |
|---|---|---|
| `from` | yes | Departure airport. |
| `date` | yes | Departure date of the first flight. |
| `to` | no | Only return offers ending at this airport. |

### `GET /search/round-trip`

| Parameter | Required | Meaning |
|---|---|---|
| `from` | yes | Must be `SFO`. |
| `to` | yes | Airport the outbound flight lands at. |
| `return_from` | no | Airport the return flight leaves from. Defaults to `to`; set it to search open-jaw tickets. |
| `depart_date` | no | Only return offers whose outbound flight leaves on this date. |
| `return_date` | no | Only return offers whose return flight leaves on this date. |

### `GET /search/multi-city`

| Parameter | Required | Meaning |
|---|---|---|
| `from` | yes | Departure airport of the first flight. |
| `date` | yes | Departure date of the first flight. |
| `via` | no | Only return offers whose first flight lands here. |
| `to` | no | Only return offers whose second flight lands here. |

### Sorting and pages

All searches accept:

- `sort`: `best` (default; balances price, travel time, and connections), `price`, or `departure`.
- `page`: page number, starting at 1.

Results come back 50 per page:

```json
{
  "results": [ ... ],
  "page": 1,
  "page_size": 50,
  "total_results": 734,
  "total_pages": 15,
  "next_page": "/search/multi-city?from=BKK&date=2026-12-20&page=2"
}
```

`next_page` is `null` on the last page. Invalid requests return HTTP 400 with an `error` message.
