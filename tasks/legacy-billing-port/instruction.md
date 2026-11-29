# Port `legacy-billing` to Python

We need to retire `legacy-billing`, the tool that computes our customers'
monthly usage invoices. Its source code is gone; all we have is the compiled
build at `/usr/local/bin/legacy-billing`. `/app/README.md` describes its
command line, its input files, its output, and the little the old team still
remembers about how it works. There's sample data in `/app/data`.

Write a pure-Python port at `/app/port/billing.py`, run as

```bash
python3 /app/port/billing.py invoice --data DIR --customer ID --period YYYY-MM
```

that produces the same invoice as
`legacy-billing invoice --data DIR --customer ID --period YYYY-MM` for **any**
valid input directory (as defined in the README), not just the sample data:
the same JSON fields and values, and a non-zero exit status for an unknown
customer. The legacy tool is the source of truth for every detail, including
the ones the README is vague about.

Requirements for the port:

- Python 3.12 standard library only. Other `.py` files in `/app/port/` are
  fine if `billing.py` imports them.
- It must not run, load, import, or copy any part of the legacy tool. The
  legacy tool is removed before your port is graded.
