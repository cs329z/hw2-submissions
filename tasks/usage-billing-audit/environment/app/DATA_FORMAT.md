# Billing data format

A billing data directory has four files. All timestamps are ISO 8601 with a
UTC offset. Billing months (`--month YYYY-MM`) are calendar months.

## events.csv

Metered usage exported from the ingestion pipeline.

| column | meaning |
|---|---|
| `event_id` | unique id of a usage event. The pipeline retries deliveries, so an id can appear more than once |
| `customer_id` | the account that produced the usage |
| `timestamp` | when the usage happened |
| `metric` | `api_calls` (whole numbers) or `storage_gb_hours` (decimal) |
| `quantity` | amount of the metric |
| `corrects_event_id` | empty for normal usage. If set, this row is a correction (usually negative) to the event with that id |

## customers.json

| field | meaning |
|---|---|
| `id` | account id |
| `country` | billing country, used for tax |
| `tax_exempt` | true if the account is registered as exempt from tax |
| `created_at` | when the account was opened |
| `parent_id` | null, or the id of the parent account if this is a sub-account. Sub-accounts are billed through their parent |
| `plan_history` | plan changes, each `{"plan", "effective"}` (not necessarily sorted) |

## pricing.json

| field | meaning |
|---|---|
| `storage_cents_per_gb_hour` | list price of storage |
| `plans.<plan>.api_calls_tiers` | ordered tiers `{"up_to", "cents_per_unit"}`. `up_to` is a cumulative call count; `null` means no limit |
| `plans.<plan>.minimum_cents` | monthly minimum commitment |
| `plans.<plan>.storage_discount_pct` | storage discount for the plan |
| `tax_rates_pct` | tax rate by country |

Prices are in US cents and may be fractional.

## credits.json

Promotional and service credits: `credit_id`, `customer_id`, `amount_cents`,
`granted_at`, `expires_at`, and a free text `reason`.
