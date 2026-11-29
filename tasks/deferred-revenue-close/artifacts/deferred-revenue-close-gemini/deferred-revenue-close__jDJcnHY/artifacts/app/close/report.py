"""Write the two close files for one month."""

from __future__ import annotations

from pathlib import Path

PRODUCT_LINES = ("core", "addon", "services")
REGIONS = ("NA", "EU", "JP", "ME")


def write_close(
    revenue: dict[tuple[str, str], int],
    deferred: dict[str, tuple[int, int, int, int, int, int]],
    month: str,
    out_dir: Path,
) -> None:
    """Write revenue_<month>.csv and deferred_<month>.csv into `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)

    revenue_rows = ["product_line,region,recognized_usd_cents"]
    for pl in PRODUCT_LINES:
        for reg in REGIONS:
            revenue_rows.append(f"{pl},{reg},{revenue.get((pl, reg), 0)}")
    (out_dir / f"revenue_{month}.csv").write_text("\n".join(revenue_rows) + "\n")

    deferred_rows = [
        "product_line,opening_usd_cents,billings_usd_cents,recognized_usd_cents,"
        "refunds_usd_cents,credits_usd_cents,closing_usd_cents"
    ]
    for pl in PRODUCT_LINES:
        op, b, r, ref, c, cl = deferred[pl]
        deferred_rows.append(f"{pl},{op},{b},{r},{ref},{c},{cl}")
    (out_dir / f"deferred_{month}.csv").write_text("\n".join(deferred_rows) + "\n")
