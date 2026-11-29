"""Write the two close files for one month according to output_format.md."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from close.recognition import CloseData

PRODUCT_LINES = ("core", "addon", "services")
REGIONS = ("NA", "EU", "JP", "ME")


def write_close(data: CloseData, month: str, out_dir: Path) -> None:
    """Write revenue_<month>.csv and deferred_<month>.csv into `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. revenue_YYYY-MM.csv
    # Header: product_line,region,recognized_usd_cents
    # 12 data rows: core, addon, services x NA, EU, JP, ME
    rev_rows = ["product_line,region,recognized_usd_cents"]
    for pl in PRODUCT_LINES:
        for region in REGIONS:
            rec = data.recognized_month.get((month, pl, region), 0)
            rev_rows.append(f"{pl},{region},{rec}")
    (out_dir / f"revenue_{month}.csv").write_text("\n".join(rev_rows) + "\n")

    # 2. deferred_YYYY-MM.csv
    # Header: product_line,opening_usd_cents,billings_usd_cents,recognized_usd_cents,refunds_usd_cents,credits_usd_cents,closing_usd_cents
    # 3 data rows: core, addon, services
    opening: dict[str, int] = defaultdict(int)
    billings: dict[str, int] = defaultdict(int)
    recognized: dict[str, int] = defaultdict(int)
    refunds: dict[str, int] = defaultdict(int)
    credits: dict[str, int] = defaultdict(int)

    for pl in PRODUCT_LINES:
        for m in data.all_months:
            b = data.billings_month.get((m, pl), 0)
            r = sum(data.recognized_month.get((m, pl, reg), 0) for reg in REGIONS)
            ref = data.refunds_month.get((m, pl), 0)
            c = data.credits_month.get((m, pl), 0)
            if m < month:
                opening[pl] += b - r - ref - c
            elif m == month:
                billings[pl] = b
                recognized[pl] = r
                refunds[pl] = ref
                credits[pl] = c

    def_rows = [
        "product_line,opening_usd_cents,billings_usd_cents,recognized_usd_cents,refunds_usd_cents,credits_usd_cents,closing_usd_cents"
    ]
    for pl in PRODUCT_LINES:
        op = opening[pl]
        b = billings[pl]
        r = recognized[pl]
        ref = refunds[pl]
        c = credits[pl]
        cl = op + b - r - ref - c
        def_rows.append(f"{pl},{op},{b},{r},{ref},{c},{cl}")
    (out_dir / f"deferred_{month}.csv").write_text("\n".join(def_rows) + "\n")
