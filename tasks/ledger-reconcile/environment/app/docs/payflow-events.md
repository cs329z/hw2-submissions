# Payflow API reference: events and webhooks

Payflow notifies your account about activity by sending **events**. You can
receive them as webhooks or download them as an export. An export is a JSON
Lines file with one event object per line.

- [The event object](#the-event-object)
- [Event types](#event-types)
- [The charge object](#the-charge-object)
- [The dispute object](#the-dispute-object)
- [The payout object](#the-payout-object)
- [Currencies and amounts](#currencies-and-amounts)
- [Delivery behavior](#delivery-behavior)
- [Test mode](#test-mode)

---

## The event object

```json
{
  "id": "evt_4f1c9e0a7b2d4c6e8f0a1b2c",
  "object": "event",
  "type": "charge.refunded",
  "created": 1773331200,
  "livemode": true,
  "api_version": "2026-01-15",
  "data": {
    "object": { "id": "ch_7d2e41b09c", "object": "charge", "...": "..." },
    "previous_attributes": { "amount_refunded": 500, "refunded": false }
  }
}
```

| Field | Type | Description |
|---|---|---|
| `id` | string | Unique identifier for the event. |
| `object` | string | Always `"event"`. |
| `type` | string | What happened. See [Event types](#event-types). |
| `created` | integer | When the event occurred, in Unix seconds (UTC). |
| `livemode` | boolean | `true` for live-mode events, `false` for test-mode events. See [Test mode](#test-mode). |
| `api_version` | string | API version used to render `data`. |
| `data.object` | object | A snapshot of the affected resource (a charge, dispute, payout, ...) **as it is after the event**. |
| `data.previous_attributes` | object | Only on `*.updated` and `charge.refunded` events. Holds the values that the event changed, as they were **before** the event. Attributes that didn't change are omitted. |

## Event types

| Type | `data.object` | Sent when |
|---|---|---|
| `customer.created` | customer | A customer is created. |
| `customer.updated` | customer | A customer's details change. |
| `charge.succeeded` | charge | A charge is successfully created and the funds are captured. |
| `charge.failed` | charge | A charge attempt fails. No money moves. |
| `charge.updated` | charge | A charge's description or metadata changes. No money moves. |
| `charge.refunded` | charge | A charge is refunded, fully or **partially**. A charge can be partially refunded several times, and each refund sends its own `charge.refunded` event. |
| `charge.dispute.created` | dispute | A customer disputes a charge with their bank. No money moves yet. |
| `charge.dispute.funds_withdrawn` | dispute | The disputed amount is withdrawn from your balance while the dispute is open. |
| `charge.dispute.funds_reinstated` | dispute | You won the dispute, and the withdrawn amount is returned to your balance. |
| `charge.dispute.closed` | dispute | The dispute is closed (`status` is `won` or `lost`). No money moves. If the dispute is lost, the withdrawn funds stay withdrawn. |
| `payout.paid` | payout | Funds are sent from your Payflow balance to your bank account. |

## The charge object

| Field | Type | Description |
|---|---|---|
| `id` | string | Unique identifier for the charge, such as `ch_7d2e41b09c`. |
| `object` | string | Always `"charge"`. |
| `amount` | integer | Amount charged, in the currency's minor unit. See [Currencies and amounts](#currencies-and-amounts). |
| `amount_refunded` | integer | **Total** amount refunded on this charge so far, in the currency's minor unit. It starts at `0` and grows with each partial refund. |
| `refunded` | boolean | `true` once the charge has been refunded in full. |
| `currency` | string | Three-letter ISO currency code, in **lowercase**. |
| `customer` | string | ID of the customer that was charged. |
| `created` | integer | When the charge was created, in Unix seconds (UTC). In a `charge.refunded` or `charge.updated` event, this is still the original charge time, not the event time. |
| `status` | string | `succeeded`, `pending`, or `failed`. |
| `description` | string | Free-text description. |
| `metadata` | object | Key-value pairs that you set. |
| `payment_method_details` | object | Card brand and last four digits, for display. |

Example `charge.refunded` event for a second partial refund. The charge was
for 20.00 EUR. It was partially refunded 5.00 EUR earlier, and this event is
a further 7.50 EUR refund:

```json
{
  "id": "evt_9a8b7c6d5e4f3a2b1c0d9e8f",
  "object": "event",
  "type": "charge.refunded",
  "created": 1773936000,
  "livemode": true,
  "api_version": "2026-01-15",
  "data": {
    "object": {
      "id": "ch_7d2e41b09c", "object": "charge", "amount": 2000,
      "amount_refunded": 1250, "refunded": false, "currency": "eur",
      "customer": "cus_51ab9f", "created": 1773331200, "status": "succeeded"
    },
    "previous_attributes": { "amount_refunded": 500 }
  }
}
```

## The dispute object

| Field | Type | Description |
|---|---|---|
| `id` | string | Unique identifier for the dispute, such as `dp_0c4e9a71f2`. |
| `object` | string | Always `"dispute"`. |
| `amount` | integer | Disputed amount, in the currency's minor unit. This is the amount withdrawn, and the amount reinstated if you win. |
| `currency` | string | Three-letter ISO currency code, in lowercase. |
| `charge` | string | ID of the disputed charge. |
| `reason` | string | Reason the customer gave, such as `fraudulent` or `product_not_received`. |
| `status` | string | `needs_response`, `under_review`, `won`, or `lost`. |
| `created` | integer | When the dispute was opened, in Unix seconds (UTC). |

A dispute's funds are withdrawn at most once and reinstated at most once.
The withdrawal and the reinstatement can happen weeks apart, so they may
fall in different months or different exports.

## The payout object

| Field | Type | Description |
|---|---|---|
| `id` | string | Unique identifier for the payout, such as `po_1e2d3c4b5a`. |
| `amount` | integer | Amount paid out, in the currency's minor unit. |
| `currency` | string | Three-letter ISO currency code, in lowercase. |
| `arrival_date` | integer | Expected arrival in your bank account, in Unix seconds (UTC). |

A payout moves money you already earned to your bank. It is not revenue.

## Currencies and amounts

All amounts are **integers in the currency's minor unit**. For example, `1999`
in `usd` is 19.99 US dollars. To get the amount in major units, divide by
10 to the power of the currency's exponent:

| Currency | Exponent | Example amount | Means |
|---|---|---|---|
| `usd`, `eur`, `gbp`, `cad`, `aud`, `chf` | 2 | `1999` | 19.99 |
| `jpy`, `krw` | 0 | `1500` | 1500 |
| `kwd`, `bhd`, `omr` | 3 | `12500` | 12.500 |

## Delivery behavior

- **At least once.** Payflow retries a webhook until your endpoint
  acknowledges it, so the same event can arrive, or appear in an export, more
  than once. Every copy has the same event `id`. Process each event `id` once.
- **No ordering guarantee.** Events aren't guaranteed to arrive in the order
  they occurred, and exports aren't sorted. Use `created` if you need the
  order of events.
- **Many events per object.** A single charge typically appears in several
  events, such as `charge.succeeded`, then `charge.updated`, then one or more
  `charge.refunded`. Each of these events has its own `id`.

## Test mode

Test-mode activity uses test cards and moves no real money. It is delivered
to the same endpoint and included in the same exports as live activity, with
`"livemode": false`.
