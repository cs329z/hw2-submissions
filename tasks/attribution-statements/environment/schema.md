# Partner settlement interface

Time uses whole hours and money uses integer cents. Events in input arrays can arrive out of order. All IDs are opaque and case-sensitive. Each archive file has an `input` object and the corresponding `report`. Your executable receives only the input object.

| Input | Meaning |
| --- | --- |
| `cutoff` | Snapshot hour for the entire report. |
| `campaigns` | Records give a unique `id`, a `channel` (search, social, partner, email or direct), a promotion `code` and a settlement `pool`. The empty code means no promotion. |
| `links` | Dated identity links from an `account` to a `device`, with `start` and `end` hours. |
| `touches` | An interaction has an `id`, `campaign`, `device`, event hour `at`, publication hour `posted`, integer revision `rev`, `kind` (click/view) and `state` (live/void). Editions of the same ID have distinct (rev, posted) pairs. |
| `orders` | A unique `id`, `account`, checkout `device`, event hour `at`, nonnegative `cents`, promotion `code` and attribution permission `privacy` (off/device/graph). |
| `refunds` | The original `order`, hour `at`, refund `cents` and `state` (paid/pending). Multiple entries can refer to one purchase. |
| `billing` | Contains `origin` (start of period zero), `period_hours` and `terms`. Each pool's terms give its name, base `limit` in cents per period and `carry_max` in cents. All reportable orders occur on or after the origin. |

The service first assigns purchase and refund credit to eligible marketing campaigns. Dated identity, privacy, publication revisions, channel, promotion, customer purchase history and touch sequence can affect that allocation. Whole-hour lookbacks lie between 0 and 48. The service uses integer position weights between 1 and 6. Unattributed money is excluded from partner statements.

Partners share billing capacity across campaigns in a pool. At settlement, attributed cents are posted as billable or overflow. Unused capacity may carry across periods. Finance reconciles eligible refunds for an order as one adjustment, posted at the hour of one of those refunds. The adjustment may affect capacity available for later purchases. Events at the same hour can compete for the last available cent. The archive records the final result of these operations.

Output one object with a single field `statements`. Each row is `[period_index, pool_name, net_billable_cents, net_overflow_cents]`, sorted by period then pool name. Include a row for every period and pool with nonzero posting activity, including a row whose postings cancel to zero. Net values can be negative. No per-order decisions, gross/refund subtotals or unused balances are published.

