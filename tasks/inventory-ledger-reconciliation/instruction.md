# Reconcile the warehouse inventory ledger for May 2024

Three warehouse systems exported the transactions they recorded in May 2024. The
opening stock and the three exports are in `/app/data/`.

Reconcile May exactly as the company's legacy reconciliation system would. How it
works is described in `/app/docs/manual.md` and changed by the policy memos in
`/app/docs/memos/`. The documentation may be out of date: `/app/history/` holds the
legacy system's actual output for February, March and April 2024, and where it
disagrees with the documentation, the historical behavior is authoritative.

Write three files to `/app/output/`:

- `final_stock.csv`: the final quantity of every item at every location, for
  quantities greater than 0
- `rejected.csv`: the transactions that were rejected
- `backorders.csv`: the shipments still waiting on a backorder at the end, with
  their unfilled quantities

The exact formats are specified in section 9 of the manual.
