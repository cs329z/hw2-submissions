"""Beat-by-beat chord verifier for jazz horn-section harmonic transcription.

High-level scoring pipeline:
  1. Load predicted `(measure, beat) -> chord` entries and ground-truth slots.
  2. Normalize each chord symbol via `chord_parser.parse_chord` so equivalent
     jazz spellings map to the same canonical representation.
  3. Mark a slot correct if the prediction matches any entry in the slot's
     precomputed `accept` set, and award reward=1 iff accuracy >= threshold
     (default 87.5%, i.e. 21/24 half-measure slots).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from chord_parser import chords_match, parse_chord

DEFAULT_THRESHOLD = 0.875


def main() -> int:
    """CLI entrypoint: score a predictions file against ground truth."""
    parser = argparse.ArgumentParser(description="Verify /app/chords.json against ground truth.")
    parser.add_argument("--pred", type=Path, default=Path("/app/chords.json"))
    parser.add_argument("--gt", type=Path, required=True)
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--reward-file", type=Path, default=None)
    args = parser.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    try:
        preds = json.loads(args.pred.read_text(encoding="utf-8")) if args.pred.is_file() else {}
    except (OSError, ValueError):
        preds = {}

    summary = evaluate(preds, gt, threshold=args.threshold)
    print(_format_report(summary))
    if args.reward_file is not None:
        args.reward_file.parent.mkdir(parents=True, exist_ok=True)
        args.reward_file.write_text(f"{summary['reward']}\n", encoding="utf-8")
    return 0 if summary["reward"] == 1 else 1


def evaluate(
    predictions: dict[str, Any],
    ground_truth: dict[str, list[dict[str, Any]]],
    threshold: float = DEFAULT_THRESHOLD,
) -> dict[str, Any]:
    """Compare predicted (measure, beat) chords against ground-truth accept sets."""
    charts: dict[str, dict[str, Any]] = {}
    for chart_id, gt_slots in sorted(ground_truth.items()):
        pred_entries = predictions.get(chart_id) if isinstance(predictions, dict) else None
        pred_by_slot = {
            (int(entry["measure"]), int(entry["beat"])): str(entry["chord"])
            for entry in (pred_entries if isinstance(pred_entries, list) else [])
            if isinstance(entry, dict) and {"measure", "beat", "chord"} <= entry.keys()
        }

        matched = 0
        mismatches: list[dict[str, Any]] = []
        for slot in gt_slots:
            key = (int(slot["measure"]), int(slot["beat"]))
            accepted = [parse_chord(s) for s in (slot.get("accept") or [slot["chord"]])]
            pred_str = pred_by_slot.get(key, "")
            pred = parse_chord(pred_str)

            if pred is not None and any(chords_match(pred, target) for target in accepted if target is not None):
                matched += 1
            else:
                mismatches.append(
                    {"measure": key[0], "beat": key[1], "expected": slot["chord"], "got": pred_str or "<missing>"}
                )

        total = len(gt_slots)
        charts[chart_id] = {
            "matched": matched,
            "total": total,
            "accuracy": matched / total if total else 0.0,
            "mismatches": mismatches,
        }

    total_slots = sum(c["total"] for c in charts.values())
    matched_slots = sum(c["matched"] for c in charts.values())
    accuracy = matched_slots / total_slots if total_slots else 0.0
    return {
        "reward": int(total_slots > 0 and accuracy >= threshold),
        "matched": matched_slots,
        "total": total_slots,
        "accuracy": accuracy,
        "pass_threshold": threshold,
        "charts": charts,
    }


def _format_report(summary: dict[str, Any]) -> str:
    """Format a compact human-readable verification summary for stdout."""
    lines = [
        f"Verification Result: reward={summary['reward']} "
        f"({summary['matched']}/{summary['total']} = {summary['accuracy']:.1%}, "
        f"threshold={summary['pass_threshold']:.1%})"
    ]
    for chart_id, info in summary["charts"].items():
        lines.append(f"  - {chart_id}: {info['matched']}/{info['total']} ({info['accuracy']:.1%})")
        for mm in info["mismatches"][:6]:
            lines.append(f"      m{mm['measure']} b{mm['beat']}: expected {mm['expected']}, got {mm['got']}")
        if len(info["mismatches"]) > 6:
            lines.append(f"      ... +{len(info['mismatches']) - 6} more mismatches")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
