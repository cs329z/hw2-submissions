#!/usr/bin/env python3
"""Build tasks/quarterly-revenue-reconciliation/report.pdf.

The section structure mirrors writeup/4_create_tasks/report.tex (Description /
Construction / Outcomes / Self-assessment). This machine has no LaTeX
toolchain, so the PDF is typeset with reportlab instead; the deliverable the
handout names is report.pdf.

Every number in the Outcomes table is read out of the run artifacts rather than
typed in by hand, so the report cannot drift from what was measured.

Run:  uv run --no-project --with reportlab==4.2.5 python tools/make_report.py
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TASK_DIR = Path(__file__).resolve().parent.parent
TASK_ID = TASK_DIR.name
ARTIFACTS = TASK_DIR / "artifacts"
OUT = TASK_DIR / "report.pdf"

INSTANCE_NOTE = {
    "A": "the export given to the agent",
    "B": "unseen, same quarter",
    "C": "unseen, spans end of DST",
    "D": "unseen, 9-day rate gap",
    "E": "unseen, spans start of DST",
}


def trial_dirs(job: str) -> list[Path]:
    job_dir = ARTIFACTS / job
    if not job_dir.is_dir():
        return []
    return sorted(
        (d for d in job_dir.iterdir() if d.is_dir() and (d / "result.json").is_file()),
        key=lambda d: json.loads((d / "result.json").read_text())["started_at"],
    )


def parse_trial(d: Path) -> dict:
    r = json.loads((d / "result.json").read_text())
    started = datetime.fromisoformat(r["started_at"].replace("Z", "+00:00"))
    finished = datetime.fromisoformat(r["finished_at"].replace("Z", "+00:00"))
    agent = r.get("agent_result") or {}
    per_instance: dict[str, float] = {}
    stdout_path = d / "verifier" / "test-stdout.txt"
    if stdout_path.is_file():
        for line in stdout_path.read_text().splitlines():
            m = re.match(r"^\s*instance ([A-E]) \([^)]*\): ([0-9.]+)\s*$", line)
            if m:
                per_instance[m.group(1)] = float(m.group(2))
    steps = None
    traj = d / "agent" / "trajectory.json"
    if traj.is_file():
        steps = len(json.loads(traj.read_text()).get("steps", []))
    return {
        "reward": (r.get("verifier_result") or {}).get("rewards", {}).get("reward"),
        "seconds": (finished - started).total_seconds(),
        "in_tokens": agent.get("n_input_tokens"),
        "out_tokens": agent.get("n_output_tokens"),
        "steps": steps,
        "per_instance": per_instance,
    }


oracle = [parse_trial(d) for d in trial_dirs(f"{TASK_ID}-oracle")]
attempts = [parse_trial(d) for d in trial_dirs(f"{TASK_ID}-gemini")]
manifest = json.loads((TASK_DIR / "tests" / "instances.json").read_text())

rewards = [a["reward"] for a in attempts if a["reward"] is not None]
n_solved = sum(1 for r in rewards if r >= 1.0)
mean_reward = sum(rewards) / len(rewards) if rewards else 0.0
oracle_reward = oracle[0]["reward"] if oracle else None


def fmt(v, nd=2) -> str:
    return "n/a" if v is None else f"{v:.{nd}f}"


def fmt_time(s: float) -> str:
    return f"{int(s) // 60}m{int(s) % 60:02d}s"


# ---------------------------------------------------------------------------
ss = getSampleStyleSheet()
body = ParagraphStyle("body", parent=ss["BodyText"], fontSize=7.25, leading=8.6,
                      alignment=TA_JUSTIFY, spaceAfter=2.2)
head = ParagraphStyle("head", parent=ss["Heading2"], fontSize=9.0, leading=10.2,
                      spaceBefore=3.4, spaceAfter=1.8, textColor=colors.black)
title = ParagraphStyle("title", parent=ss["Heading1"], fontSize=11.5, leading=13, spaceAfter=3)
small = ParagraphStyle("small", parent=body, fontSize=6.7, leading=8.0)

S: list = [Paragraph(f"Task ID: <b>{TASK_ID}</b>", title)]

S.append(Paragraph("Description", head))
S.append(Paragraph(
    "<b>Capability.</b> This task tests whether an agent can read an accounting policy written "
    "as a normal memo and turn it into a program that works on data it has not seen. The agent "
    "has to check the data instead of trusting it. Analysts do this work every time they close a "
    "quarter. A small mistake gives a number that looks right but is wrong.", body))
S.append(Paragraph(
    "<b>Environment and assets.</b> The image is <font face='Courier'>python:3.11-slim</font> "
    "with pandas and tzdata. The agent gets one example export for 2025 Q3 in "
    "<font face='Courier'>/app/data</font>: <font face='Courier'>orders.csv</font> (2,910 rows), "
    "<font face='Courier'>refunds.csv</font> (237 rows) and "
    "<font face='Courier'>fx_rates.csv</font> (business days only). All data is synthetic. I "
    "generate it with <font face='Courier'>tools/generate_data.py</font>, which is not copied "
    "into the image. I used synthetic data for two reasons: I know the correct answer exactly, "
    "and the model cannot have seen the data in training.", body))
S.append(Paragraph(
    "<b>Deliverable.</b> The agent writes <font face='Courier'>/app/reconcile.py</font>. It takes "
    "<font face='Courier'>--data</font>, <font face='Courier'>--quarter</font> and "
    "<font face='Courier'>--out</font> and writes four numbers: net revenue, gross revenue, "
    "refunds, and the number of orders counted. The instructions are a memo from the controller, "
    "not a numbered list. The memo says: quarters use Pacific time but timestamps are UTC. The "
    "newest <font face='Courier'>updated_at</font> row replaces older rows, for orders and for "
    "refunds. The same sale can appear under two order IDs and counts once. Only completed "
    "orders count. Amounts convert at the rate for the order's Pacific date, and if that date "
    "has no rate, the most recent earlier rate is used. A refund belongs to the quarter of its "
    "order. An order refunded in full is not counted, but its refund still reduces revenue.", body))

S.append(Paragraph("Construction", head))
S.append(Paragraph(
    "I put seven kinds of problems in the data, and the memo covers every one of them: 40 old "
    "order rows replaced by newer ones (25 change the amount, 15 change the status), 45 sales "
    "recorded twice under a second order ID, 25 orders near the quarter boundary where UTC and "
    "Pacific time disagree (at both ends of the quarter, so the errors do not cancel), 20 "
    "refunds issued in a different quarter from their order (in both directions), 15 old refund "
    "rows (8 of them claim a full refund that the newest row does not), 18 orders refunded in "
    "full, and FX rates that change every day and are missing on weekends and holidays. The rows "
    "are shuffled, so the newest row is not always lower in the file. The memo says a duplicate "
    "sale counts once, but it does not say how to detect one. The agent has to figure that out "
    "from the data. This is the only step in the task that needs real inference.", body))
S.append(Paragraph(
    "<b>Verification.</b> The verifier runs the agent's program on five exports stored in "
    "<font face='Courier'>/tests</font>, which the agent cannot see. A is the example export. B "
    "is the same quarter with different numbers. C is 2025 Q4 and crosses the end of daylight "
    "saving time. D has a nine-day gap in the FX rates. E is 2026 Q1 and crosses the start of "
    "daylight saving time. I grade A from the copy in <font face='Courier'>/tests</font> because "
    "the agent can edit <font face='Courier'>/app/data</font>. Each export is worth one fifth of "
    "the reward, and each of the four numbers is worth one quarter of that. Dollar amounts must "
    "be within $5.00 and the order count must be exact. The verifier only uses the Python "
    "standard library, so grading needs no network. I checked the answer key in two independent "
    "ways: the generator has the daylight saving dates written by hand, the oracle uses "
    "<font face='Courier'>zoneinfo</font>, and they agree to the cent on all five exports.", body))
S.append(Paragraph(
    "<b>Testing the verifier.</b> I wrote probe programs that each change one line of the "
    "oracle (<font face='Courier'>tools/probes</font>, scored by "
    "<font face='Courier'>tools/probe_verifier.py</font>). Hard-coding the answers for A scores "
    "0.20. Ignoring <font face='Courier'>--quarter</font> scores 0.40. A fixed UTC-7 offset "
    "scores 0.65. Looking back only three days for a missing rate scores 0.40. Skipping the "
    "newest-row rule scores 0.00. Counting fully refunded orders scores 0.75. Not merging "
    "duplicate sales scores 0.25. A missing program, a crash or bad output scores 0.00. Two "
    "programs that detect duplicate sales in a different but correct way both score 1.00, so "
    "the verifier accepts solutions that differ from my oracle. Amounts written as text, like "
    "\"$204,434.21\", are also read as numbers.", body))

S.append(Paragraph("Outcomes", head))
header = ["Metric"] + [f"Attempt {i + 1}" for i in range(len(attempts))]
rows = [
    header,
    ["Verifier reward"] + [fmt(a["reward"]) for a in attempts],
    ["Wall-clock time"] + [fmt_time(a["seconds"]) for a in attempts],
    ["Agent steps"] + [str(a["steps"] or "-") for a in attempts],
    ["Tokens in / out"]
    + [
        f"{(a['in_tokens'] or 0) // 1000}k / {(a['out_tokens'] or 0) // 1000}k"
        for a in attempts
    ],
]
for key in sorted(manifest):
    rows.append(
        [f"{key} ({manifest[key]['quarter']}): {INSTANCE_NOTE.get(key, '')}"]
        + [fmt(a["per_instance"].get(key)) for a in attempts]
    )

tbl = Table(rows, colWidths=[2.25 * inch] + [0.94 * inch] * max(len(attempts), 1), hAlign="LEFT")
tbl.setStyle(TableStyle([
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 6.7),
    ("LINEABOVE", (0, 0), (-1, 0), 0.9, colors.black),
    ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
    ("LINEBELOW", (0, 4), (-1, 4), 0.35, colors.grey),
    ("LINEBELOW", (0, -1), (-1, -1), 0.9, colors.black),
    ("ALIGN", (1, 0), (-1, -1), "CENTER"),
    ("TOPPADDING", (0, 0), (-1, -1), 1.0),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 1.0),
]))
S.append(tbl)
S.append(Spacer(1, 2.5))
S.append(Paragraph(
    f"The lower rows show the score on each export. The oracle scores "
    f"{fmt(oracle_reward)} through this same verifier.", small))
S.append(Paragraph("All five attempts scored 1.00, so my task does not meet the difficulty requirement of at most two successes in five. I tried to make it harder four times and ran five attempts each time. Version 1 gave six rules as a numbered list (17 to 33 steps). Version 2 used a prose memo with ten rules (22 to 35 steps). Version 3 graded a program on five unseen exports (33 to 40 steps). Version 4, the one submitted here, added the duplicate-sale rule without saying how to detect one (48 to 69 steps). The agent solved all 20 attempts. The most informative result is from version 4. In the shortest attempt, the agent checked for duplicate order IDs at step 6 and duplicate refund IDs at step 7. At step 8 it tried customer, time, amount and currency as its first guess, and that was correct. I could have made the rule harder by choosing a strange way to detect duplicates, but that would be a hidden assumption, which Section 4.1 does not allow. The work got longer each round, but the success rate did not change. The agent's only failure in this assignment was the Terminal-Bench task in Section 3.3. There it had to choose numeric thresholds that the task did not specify and it could not check, and it tuned them to the one network it could see. My conclusion is that this agent is reliable when the rules are written down, and my task stays inside that area. The full record is in <font face='Courier'>calibration-notes.md</font>.", body))

S.append(Paragraph("Self-assessment", head))
sa = [
    ["Axis", "Rating", "Brief justification"],
    ["Reproducibility", "5", 'Builds from a clean checkout. The verifier needs no network. The oracle gets 1.00 from the same verifier the model attempts use.'],
    ["Capability", "4", 'Closing a quarter from a written policy is real analyst work and takes many steps. The program is graded on data the agent never saw. It is a narrow skill, so I give 4.'],
    ["Task-verifier fidelity", "5", 'Every rule the verifier checks is written in the memo. I tested it with probe programs: the wrong ones lose points and the correct alternatives get 1.00.'],
    ["Difficulty", "1", 'All five attempts scored 1.00, so the task is not hard for this agent. I tried four versions and none produced a failure. I report this as measured.'],
]
# Table cells are plain strings: reportlab neither wraps them nor parses
# markup, so the justifications are wrapped in Paragraphs.
sa = [sa[0]] + [[r[0], r[1], Paragraph(r[2], small)] for r in sa[1:]]
sa_tbl = Table(sa, colWidths=[1.1 * inch, 0.48 * inch, 4.72 * inch], hAlign="LEFT")
sa_tbl.setStyle(TableStyle([
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 6.7),
    ("LEADING", (0, 0), (-1, -1), 8.0),
    ("LINEABOVE", (0, 0), (-1, 0), 0.9, colors.black),
    ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
    ("LINEBELOW", (0, -1), (-1, -1), 0.9, colors.black),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("ALIGN", (1, 1), (1, -1), "CENTER"),
    ("TOPPADDING", (0, 0), (-1, -1), 1.4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 1.4),
]))
S.append(sa_tbl)

SimpleDocTemplate(
    str(OUT), pagesize=LETTER,
    leftMargin=0.6 * inch, rightMargin=0.6 * inch,
    topMargin=0.45 * inch, bottomMargin=0.38 * inch,
    title=f"CS329Z A2 S4 report - {TASK_ID}",
).build(S)

print(f"wrote {OUT}")
print(f"attempts        : {len(attempts)}")
print(f"rewards         : {[fmt(a['reward']) for a in attempts]}")
print(f"mean reward     : {mean_reward:.3f}")
print(f"solved (1.00)   : {n_solved}/{len(attempts)}  (handout allows at most 2)")
print(f"oracle reward   : {fmt(oracle_reward)}")
for key in sorted(manifest):
    per = [a["per_instance"].get(key) for a in attempts]
    print(f"  instance {key} ({manifest[key]['quarter']}): {[fmt(p) for p in per]}")
