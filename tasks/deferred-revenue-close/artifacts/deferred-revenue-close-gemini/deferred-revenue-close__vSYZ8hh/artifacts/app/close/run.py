"""Command line entry point: python -m close.run --month YYYY-MM --data DIR --out DIR."""

from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path
import re

from close.loaders import read_catalog, read_invoices, read_rates
from close.recognition import compute_close
from close.report import write_close
from close.webhooks import transactions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the month-end revenue close.")
    parser.add_argument("--month", required=True, help="close month, YYYY-MM")
    parser.add_argument("--data", required=True, type=Path, help="directory with the four exports")
    parser.add_argument("--out", required=True, type=Path, help="directory for the two close files")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", args.month):
        parser.error("--month must look like 2026-10")

    y = int(args.month[:4])
    m = int(args.month[5:7])
    next_m = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
    m_end = next_m - timedelta(days=1)

    txns = transactions(args.data, max_day=m_end)
    invoices = read_invoices(args.data)
    catalog = read_catalog(args.data)
    rates = read_rates(args.data)

    close_data = compute_close(txns, invoices, catalog, rates, args.month)
    write_close(close_data, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
