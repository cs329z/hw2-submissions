# Fall 2026 registrar sandbox

This deterministic campus service models a batch registration for two current students sharing section and cross-list inventory. Start with `/app/docs/README.md`. It points to authoritative records and active schemas. The supplied directory, advisor shortlist, full section catalog, historical drafts, and legacy tool descriptions intentionally have similar contents and names.

The registrar commits the cohort atomically. Each course has one or more section records with their own meetings and `capacity`/`enrolled` values; `shared_seat_pools` adds inventory shared across cross-listed offerings. Reservations and transaction tokens are scoped to the exact two-student roster and course/section selections. The verifier checks tool history and the final two receipts.
