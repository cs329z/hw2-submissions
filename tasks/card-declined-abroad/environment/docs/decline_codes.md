# Authorization result codes

When a card payment is attempted, the card network returns one of these codes. A payment can be
blocked for more than one reason at the same time, but only one code is returned per attempt.

| Code | Meaning |
|------|---------|
| 00 | Approved |
| 41 | Card cancelled (reported lost/stolen or replaced) |
| 57 | Online payments are turned off for this card (app setting) |
| 58 | Card not allowed in the merchant's country (app setting "Where you can use your card"). The merchant's country is what counts, also for online payments, not where the cardholder is. The home country (US) is always allowed. |
| 59 | Fraud hold on the card, or an in-person payment abroad on a date and in a country not covered by a travel notice |
| 61 | Daily limit exceeded: this payment plus everything already approved on the card that day is more than the daily limit. Limits are in USD; EUR amounts are converted at 1 EUR = 1.085 USD. |
| 62 | Card locked by the cardholder (app setting) |
