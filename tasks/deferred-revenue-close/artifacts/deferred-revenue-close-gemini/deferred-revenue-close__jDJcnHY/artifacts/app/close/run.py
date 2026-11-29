"""Command line entry point: python -m close.run --month YYYY-MM --data DIR --out DIR."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from close.loaders import read_catalog, read_invoices, read_rates
from close.recognition import calculate_close
from close.report import write_close
from close.webhooks import read_transactions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the month-end revenue close.")
    parser.add_argument("--month", required=True, help="close month, YYYY-MM")
    parser.add_argument("--data", required=True, type=Path, help="directory with the four exports")
    parser.add_argument("--out", required=True, type=Path, help="directory for the two close files")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", args.month):
        parser.error("--month must look like 2026-10")

    catalog = read_catalog(args.data)
    invoices, lines_by_id = read_invoices(args.data)
    rates = read_rates(args.data)
    txns = read_transactions(args.data)

    revenue, deferred = calculate_close(txns, invoices, lines_by_id, catalog, rates, args.month)
    write_close(revenue, deferred, args.month, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
