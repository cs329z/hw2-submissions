"""Command-line entry point.

    python -m ledger --events events.jsonl --rates rates.csv --output report.json
"""

import argparse

from .events import load_events, revenue_events
from .fx import RateTable, load_rates
from .report import build_report, write_report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the monthly revenue report.")
    parser.add_argument("--events", required=True, help="Payflow event export (JSON Lines)")
    parser.add_argument("--rates", required=True, help="daily FX rates (CSV)")
    parser.add_argument("--output", required=True, help="where to write the report (JSON)")
    args = parser.parse_args(argv)

    events = revenue_events(load_events(args.events))
    rate_table = RateTable(load_rates(args.rates))
    write_report(build_report(events, rate_table), args.output)


if __name__ == "__main__":
    main()
