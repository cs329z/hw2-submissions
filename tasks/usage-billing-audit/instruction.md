# Retire the legacy billing engine

Lumen Cloud bills customers monthly for usage. Invoices have always come from
a legacy billing engine, `legacy-billing` (on the `PATH`; a compiled vendor
executable with no source code and no written rulebook). Its
invoices are correct and are the source of truth.

A contractor started a Python replacement in `/app/billing`, and October 2026
was billed with it for the first time. Customers have complained
(`/app/SUPPORT_TICKETS.md`). The replacement disagrees with the legacy engine
in more ways than the tickets mention.

Both programs take the same arguments and write the same JSON format (see
`/app/README.md`; the input files are described in `/app/DATA_FORMAT.md`):

    legacy-billing      --data-dir <DIR> --month <YYYY-MM> --out <FILE>
    python -m billing.run --data-dir <DIR> --month <YYYY-MM> --out <FILE>   # run from /app

Your job:

1. Fix `/app/billing` so that, for **any** data directory in this format and
   any month, `python -m billing.run` produces the same invoices as
   `legacy-billing`: the same customers, and for each one the same plan, the
   same lines (item, quantity, amount), subtotal, tax, and total, to the cent.
   Formatting does not matter (JSON whitespace, or `12.5` vs `12.50` for a
   quantity). Use only the Python standard library.
2. Regenerate October with your fixed code:

       cd /app && python -m billing.run --data-dir data --month 2026-10 --out invoices/2026-10.json

You may run `legacy-billing` as much as you like, on `/app/data` or on data
you create, to work out what it does. But the replacement must not depend on
it: for grading, the legacy engine is deleted and only the source files in
`/app/billing` are kept. Your code is then run on `/app/data` and on other
datasets with different customers, events, credits, and prices, for several
months, and compared with the legacy engine's output. Those datasets follow
the same format but include situations that do not occur in `/app/data`, so
matching the legacy engine on `/app/data` alone is not enough. Do not edit the
files in `/app/data`.
