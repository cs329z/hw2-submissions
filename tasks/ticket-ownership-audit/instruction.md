# Reconstruct historical support-ticket ownership

Repair `python3 /app/audit.py DATABASE`. An auditor is checking which customer
organization a legacy account could be attributed to when a ticket was filed.
New archive releases can correct earlier evidence retrospectively, and a case
worker can flag one shared address as unreliable for an individual ticket.
Wrong assignments can attach one customer's support history to another.
The auditor also needs to know how many individual claim records the attribution
depends on. Produce one JSON array per line on stdout in increasing ticket ID
order: `[ticket_id, candidates]`. Empty input produces no lines. Keep the input database
unchanged. You may add helper files under /app. The input schema and a worked
database are available in /app/schema.sql and /app/sample.sqlite.

* Each account has a stable integer ID and either a case-sensitive organization
  label or NULL. Several accounts may carry the same label.
* Each claim has a history of complete replacement records. For a ticket use
  only the revision of each claim with greatest recorded value <= that ticket's
  cutoff. No such revision means no evidence. A revision with NULL account
  withdraws the claim completely. A later revision may restore it. A replacement
  may change any field. Select the revision before testing effective time.
* A selected non-withdrawn claim links its account to its normalized email at
  times begins <= happened < ends. A NULL end is unbounded. All timestamps are
  integer ticks; effective time and archive cutoff are independent. Normalize
  addresses (including disputes) with Python strip().casefold(). Distinct
  claims can independently support the same link.
* For this ticket alone, discard every link using its disputed address, if
  present. Starting from the ticket's account, follow the remaining links in
  either direction, transitively through shared addresses and accounts. Include
  the starting account. For each distinct non-NULL label on reachable accounts, emit
  [label, critical_count], sorted by label in Python string order. No reachable
  label means an empty candidate list.
* For one candidate label, count the active, undisputed claim IDs whose
  individual removal would leave **no** account with that label reachable
  from the ticket's account. Consider one removal at a time, always starting
  from the same ticket graph. Removing a claim deletes only its selected
  link; it never reactivates an earlier revision. Parallel claims are independent.
  If two different accounts carry the same label, reaching either is sufficient.
  The ticket's own label always has count zero.
* Inputs follow the schema, reference existing accounts and have valid nonempty
  normalized addresses and intervals. Row order is arbitrary. The CLI must
  process a bulk export within 50 seconds in the task environment. A bulk file
  can contain 60,000 accounts, 150,000 revision rows and 60,000 tickets across
  up to four archive cutoffs. Many tickets can have distinct times and disputed
  addresses in the same large connected region. At one cutoff up to 16 selected
  claims may use any one normalized address. At most 32 accounts carry labels
  in a bulk file. Archives can include branching directories with duplicate
  claims or long chains with temporary cross-links.

For the sample, the four lines are:
```json
[101,[["Acme",2],["Beta",2]]]
[102,[["Acme",2]]]
[103,[["Beta",2]]]
[104,[]]
```
For 102 the corrected claim already ended at time 5. Claims 10 and 20
are each individually needed to establish Acme. For 103 the earlier archive
still links to Beta and the dispute removes the link to Acme. For 104 the
claim has been withdrawn.
