"""Write the two close files for one month."""

from __future__ import annotations

from pathlib import Path

from close.recognition import CloseData

PRODUCT_LINES = ("core", "addon", "services")
REGIONS = ("NA", "EU", "JP", "ME")


def write_close(close_data: CloseData, out_dir: Path) -> None:
    """Write revenue_<month>.csv and deferred_<month>.csv into `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    month = close_data.month

    rows = ["product_line,region,recognized_usd_cents"]
    for pl in PRODUCT_LINES:
        for reg in REGIONS:
            cents = close_data.revenue.get((pl, reg), 0)
            rows.append(f"{pl},{reg},{cents}")
    (out_dir / f"revenue_{month}.csv").write_text("\n".join(rows) + "\n")

    rows = [
        "product_line,opening_usd_cents,billings_usd_cents,recognized_usd_cents,refunds_usd_cents,credits_usd_cents,closing_usd_cents"
    ]
    for pl in PRODUCT_LINES:
        rf = close_data.rollforward[pl]
        rows.append(
            f"{pl},{rf['opening']},{rf['billings']},{rf['recognized']},{rf['refunds']},{rf['credits']},{rf['closing']}"
        )
    (out_dir / f"deferred_{month}.csv").write_text("\n".join(rows) + "\n")
