"""Write the two close files for one month in the format specified by output_format.md."""

from __future__ import annotations

from pathlib import Path

from close.recognition import CloseResult

PRODUCT_LINES = ("core", "addon", "services")
REGIONS = ("NA", "EU", "JP", "ME")


def write_close(result: CloseResult, month: str, out_dir: Path) -> None:
    """Write revenue_<month>.csv and deferred_<month>.csv into `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = ["product_line,region,recognized_usd_cents"]
    for pl in PRODUCT_LINES:
        for region in REGIONS:
            rows.append(f"{pl},{region},{result.revenue.get((pl, region), 0)}")
    (out_dir / f"revenue_{month}.csv").write_text("\n".join(rows) + "\n")

    rows = [
        "product_line,opening_usd_cents,billings_usd_cents,recognized_usd_cents,refunds_usd_cents,credits_usd_cents,closing_usd_cents"
    ]
    for pl in PRODUCT_LINES:
        d = result.deferred[pl]
        rows.append(
            f"{pl},{d['opening']},{d['billings']},{d['recognized']},{d['refunds']},{d['credits']},{d['closing']}"
        )
    (out_dir / f"deferred_{month}.csv").write_text("\n".join(rows) + "\n")
