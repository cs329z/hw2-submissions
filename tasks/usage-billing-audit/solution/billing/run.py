"""Command line entry point: python -m billing.run --data-dir DIR --month YYYY-MM --out FILE"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .invoice import build_invoices
from .loader import load_all


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate monthly invoices.")
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--month", required=True, help="Billing month, YYYY-MM (UTC)")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)

    events, customers, pricing, credits = load_all(args.data_dir)
    result = build_invoices(events, customers, pricing, args.month, credits)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(f"wrote {len(result['invoices'])} invoices to {args.out}")


if __name__ == "__main__":
    main()
