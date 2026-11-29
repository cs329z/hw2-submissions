#!/usr/bin/env python3
"""Mutation test for the verifier: each mutant is the reference implementation
with one realistic porting mistake. The verifier must give every mutant reward
0, and the unmodified reference reward 1.

    uv run --no-project python tasks/tally-port/dev/mutants.py
"""

import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
REFERENCE = (TASK / "environment" / "tally.py").read_text()

# name -> list of (old, new) replacements applied to the reference source
MUTANTS = {
    "money-bankers-rounding": [("seg.amount = div_half_up(weighted * seg.rate, 240)",
                                "seg.amount = round(weighted * seg.rate / 240)")],
    "money-float-dollars": [("seg.amount = div_half_up(weighted * seg.rate, 240)",
                             "seg.amount = int(round(weighted * seg.rate / 100 / 240, 2) * 100)")],
    "money-floor-cents": [("seg.amount = div_half_up(weighted * seg.rate, 240)",
                           "seg.amount = (weighted * seg.rate) // 240")],
    "midnight-no-split": [("stop = min(end, (start // DAY_MINUTES + 1) * DAY_MINUTES)", "stop = end")],
    "rates-latest-row-wins": [(
        "    for who in (employee, \"*\"):\n        table = rates.get((project, who), {})\n"
        "        effective = [d for d in table if d <= date]\n        if effective:\n"
        "            return table[max(effective)]\n    return None",
        "    best = None\n    for who in (employee, \"*\"):\n        table = rates.get((project, who), {})\n"
        "        for d in table:\n            if d <= date and (best is None or d > best[0]):\n"
        "                best = (d, table[d])\n    return best[1] if best else None")],
    "rates-effective-after-date": [("effective = [d for d in table if d <= date]",
                                    "effective = [d for d in table if d < date]")],
    "nb-needs-rate": [("if billable and expense is None and rates is not None:",
                       "if expense is None and rates is not None:")],
    "nb-substring-match": [('billable = "[nb]" not in fields[4:]',
                            'billable = "[nb]" not in " ".join(fields[4:])')],
    "nb-not-counted-for-daily": [("        daily[key] = after\n",
                                  "        daily[key] = after if seg.billable else before\n")],
    "overtime-unrounded-minutes": [(
        "        seg.minutes = div_half_up(seg.minutes, step) * step\n        if seg.date in holidays:",
        "        raw = seg.minutes\n        seg.minutes = div_half_up(seg.minutes, step) * step\n        if seg.date in holidays:"),
        ("        daily[key] = after\n", "        daily[key] = before + raw\n")],
    "overtime-after-filter": [(
        "    apply_rounding_and_overtime(segments, options[\"round\"], holidays)\n    apply_budgets(segments, budgets)\n\n    selected = [",
        "    apply_budgets(segments, budgets)\n\n    selected = ["),
        ("        raise TallyError(\"no matching entries\", status=1)\n",
         "        raise TallyError(\"no matching entries\", status=1)\n"
         "    apply_rounding_and_overtime(selected, options[\"round\"], holidays)\n")],
    "double-time-missing": [("        seg.double = max(0, after - max(before, DAILY_OVERTIME_MINUTES))\n",
                             "        seg.double = 0\n")],
    "double-time-at-1.5x": [("8 * (seg.double + seg.holiday)", "6 * seg.double + 8 * seg.holiday")],
    "double-time-not-in-overtime-column": [('target["overtime"] += seg.overtime + seg.double',
                                            'target["overtime"] += seg.overtime')],
    "weekly-missing": [("        moved = max(0, seg.regular - max(0, WEEKLY_REGULAR_MINUTES - before))\n",
                        "        moved = 0\n")],
    "weekly-input-order": [("sorted(range(len(segments)), key=lambda i: (segments[i].date, i))",
                            "range(len(segments))")],
    "weekly-counts-all-time": [("        weekly[key] = before + seg.regular\n",
                                "        weekly[key] = before + seg.minutes\n")],
    "weekly-counts-holidays": [("        weekly[key] = before + seg.regular\n",
                                "        weekly[key] = before + seg.regular + seg.holiday\n")],
    "weekly-sunday-start": [("        iso = seg.date.isocalendar()\n        key = (seg.employee, iso[0], iso[1])\n",
                             "        key = (seg.employee, seg.date - datetime.timedelta(days=(seg.date.weekday() + 1) % 7))\n")],
    "holiday-at-1.5x": [("8 * (seg.double + seg.holiday)", "8 * seg.double + 6 * seg.holiday")],
    "holiday-ignored": [("        if seg.date in holidays:\n", "        if False:\n")],
    "overlap-ignored": [("    resolve_overlaps(entries)\n", "")],
    "overlap-input-order-wins": [("timeline.sort(key=lambda e: (e.interval[0], e.index))",
                                  "timeline.sort(key=lambda e: e.index)")],
    "overlap-same-date-only": [("timelines.setdefault(entry.employee, [])",
                                "timelines.setdefault((entry.employee, entry.pieces[0][0]), [])")],
    "overlap-across-employees": [("timelines.setdefault(entry.employee, [])", "timelines.setdefault(0, [])")],
    "overlap-subtract-sum-not-union": [(
        "        covered = None\n        for entry in timeline:\n            start, end = entry.interval\n"
        "            if covered is not None:\n                entry.interval = (min(max(start, covered), end), end)\n"
        "                covered = max(covered, end)\n            else:\n                covered = end\n",
        "        seen = []\n        for entry in timeline:\n            start, end = entry.interval\n"
        "            lost = sum(max(0, min(end, e) - start) for e in seen)\n            seen.append(end)\n"
        "            entry.interval = (min(start + lost, end), end)\n")],
    "overlap-covered-entry-zero-segment": [("    pieces = []\n    while start < end:",
        "    pieces = [] if start < end else [(datetime.date.fromordinal(start // DAY_MINUTES), 0)]\n"
        "    while start < end:")],
    "rounding-half-down": [("    if 2 * remainder >= denominator:", "    if 2 * remainder > denominator:")],
    "week-strftime-W": [('iso = seg.date.isocalendar()\n        return "%04d-W%02d" % (iso[0], iso[1])',
                         'return seg.date.strftime("%Y-W%W")')],
    "week-calendar-year": [('return "%04d-W%02d" % (iso[0], iso[1])',
                            'return "%04d-W%02d" % (seg.date.year, iso[1])')],
    "sort-ties-descending": [('key=lambda kv: (-kv[1]["amount"], kv[0])', 'key=lambda kv: -kv[1]["amount"], reverse=False')
                             , ("ordered = sorted(totals.items(), key=lambda kv: kv[0])",
                                "ordered = sorted(totals.items(), key=lambda kv: kv[0])")],
    "sort-default-amount-always": [('sort = options["sort"] or ("amount" if by in ("project", "employee") else "key")',
                                    'sort = options["sort"] or "amount"')],
    "csv-thousands-separators": [('                money(g["amount"], False),\n            )',
                                  '                money(g["amount"], True),\n            )')],
    "table-rule-too-short": [('out.append("-" * (sum(widths) + 2 * (count - 1)))', 'out.append("-" * sum(widths))')],
    "table-padded-hours": [('return "%d:%02d" % (minutes // 60, minutes % 60)',
                            'return "%02d:%02d" % (minutes // 60, minutes % 60)')],
    "json-no-segment-count": [('"segments": g["segments"],', '"segments": g["segments"] if False else g["segments"],')
                              , ("target[\"segments\"] += 1", "target[\"segments\"] += 1 if seg.minutes else 0")],
    "errors-span-before-project": [(
        "        if not PROJECT_RE.fullmatch(project):\n            problems.error(rank, number, where + \"invalid project '%s'\" % project)\n            continue\n"
        "        try:\n            pieces, interval, expense = parse_span(span, date)\n        except ValueError as exc:\n            problems.error(rank, number, where + str(exc))\n            continue\n",
        "        try:\n            pieces, interval, expense = parse_span(span, date)\n        except ValueError as exc:\n            problems.error(rank, number, where + str(exc))\n            continue\n"
        "        if not PROJECT_RE.fullmatch(project):\n            problems.error(rank, number, where + \"invalid project '%s'\" % project)\n            continue\n")],
    "errors-empty-before-range": [(
        "        if sh > 23 or eh > 23 or sm > 59 or em > 59:\n            raise ValueError(\"invalid span '%s'\" % span)\n"
        "        start, end = sh * 60 + sm, eh * 60 + em\n        if start == end:\n            raise ValueError(\"empty span '%s'\" % span)\n",
        "        start, end = sh * 60 + sm, eh * 60 + em\n        if start == end:\n            raise ValueError(\"empty span '%s'\" % span)\n"
        "        if sh > 23 or eh > 23 or sm > 59 or em > 59:\n            raise ValueError(\"invalid span '%s'\" % span)\n")],
    # argparse-style: collect everything first, check for files, then validate values in a fixed order
    "errors-validate-options-late": [(
        "        value = check_option(name, value)\n        if name in LIST_OPTIONS:",
        "        if name in LIST_OPTIONS:"), (
        "    if not files:\n        raise TallyError(\"no input files\")\n    return mode, options, files",
        "    if not files:\n        raise TallyError(\"no input files\")\n"
        "    for name in (\"round\", \"by\", \"sort\", \"format\", \"from\", \"to\"):\n"
        "        if isinstance(options[name], str):\n            options[name] = check_option(name, options[name])\n"
        "    return mode, options, files")],
    "errors-rates-header-lenient": [("if lines[0] != RATES_HEADER:", "if lines[0].replace(\" \", \"\") != RATES_HEADER:")],
    "duration-minutes-over-60-allowed": [(
        "    if m.group(1) is not None and m.group(2) is not None and minutes >= 60:\n        raise ValueError(\"invalid span '%s'\" % span)\n", "")],
    "no-match-exit-0": [('raise TallyError("no matching entries", status=1)', 'raise TallyError("no matching entries", status=0)')],
    "filter-to-exclusive": [('(options["to"] is None or seg.date <= options["to"])',
                             '(options["to"] is None or seg.date < options["to"])')],
    # ---- v5 features: input files, command line, expenses, check mode
    "bom-kept": [('    if text.startswith("\\ufeff"):\n        text = text[1:]\n', '')],
    "bom-stripped-everywhere": [('        text = text[1:]\n', '        text = text.replace("\\ufeff", "")\n')],
    "crlf-kept": [('    return [line[:-1] if line.endswith("\\r") else line for line in text.split("\\n")]',
                   '    return text.split("\\n")')],
    "options-repeated-not-validated": [("        value = check_option(name, value)\n",
        "        later = [a for a in argv[i + 1:] if a == \"--\" + name or a.startswith(\"--\" + name + \"=\")]\n"
        "        if not later or name in LIST_OPTIONS:\n            value = check_option(name, value)\n")],
    "filters-last-wins": [("        if name in LIST_OPTIONS:\n            options[name].append(value)",
                           "        if name in LIST_OPTIONS:\n            options[name] = [value]")],
    "dashdash-unknown-option": [('        if arg == "--":\n            only_files = True\n            i += 1\n            continue\n', '')],
    "dashdash-does-not-end-options": [("            only_files = True\n", "            only_files = False\n")],
    "check-mode-case-insensitive": [('if argv and argv[0] == "check":', 'if argv and argv[0].lower() == "check":')],
    "expense-one-decimal-allowed": [('EXPENSE_RE = re.compile(r"\\$(-?)([0-9]+)(?:\\.([0-9]{2}))?")',
                                     'EXPENSE_RE = re.compile(r"\\$(-?)([0-9]+)(?:\\.([0-9]{1,2}))?")')],
    "expense-zero-allowed": [("        cents = int(m.group(2)) * 100 + int(m.group(3) or \"0\")\n        if cents == 0:\n"
                              "            raise ValueError(\"empty span '%s'\" % span)\n",
                              "        cents = int(m.group(2)) * 100 + int(m.group(3) or \"0\")\n")],
    "expense-needs-rate": [("if billable and expense is None and rates is not None:", "if billable and rates is not None:")],
    "expense-nb-billed": [("cents = entry.expense if entry.billable else 0", "cents = entry.expense")],
    "expense-holiday-premium": [("            seg.amount = seg.expense\n",
                                 "            seg.amount = seg.expense * (2 if seg.date in holidays else 1)\n")],
    "expense-column-always": [("with_expenses = any(seg.expense is not None for seg in selected)", "with_expenses = True")],
    "expense-column-billable-only": [("with_expenses = any(seg.expense is not None for seg in selected)",
                                      "with_expenses = any(seg.expense for seg in selected)")],
    "expense-column-from-unfiltered": [("with_expenses = any(seg.expense is not None for seg in selected)",
                                        "with_expenses = any(seg.expense is not None for seg in segments)")],
    "money-negative-floor-division": [('    sign = "-" if cents < 0 else ""\n    cents = abs(cents)\n', '    sign = ""\n')],
    "check-bad-header-still-checks-rates": [('        problems.error(RATES_RANK, 1, "%s:1: bad header" % path)\n        return None\n',
                                             '        problems.error(RATES_RANK, 1, "%s:1: bad header" % path)\n        return {}\n')],
    "check-unreadable-rates-still-checks": [("        problems.error(RATES_RANK, 0, exc.message)\n        return None\n",
                                             "        problems.error(RATES_RANK, 0, exc.message)\n        return {}\n")],
    "check-errors-before-warnings": [("out = [item[4] for item in sorted(problems.listed)]",
                                      "out = [item[4] for item in sorted(problems.listed, key=lambda t: (t[2], t[0], t[1], t[3]))]")],
    "check-duplicate-compares-notes": [("source = (path, number, rank, (date_text, employee, project, span))",
                                        "source = (path, number, rank, tuple(fields))")],
    "check-duplicate-also-overlap": [("if entry.interval is None or entry.index in duplicates:", "if entry.interval is None:")],
    "check-duplicate-names-latest": [("        else:\n            first_seen[key] = (path, number)\n",
                                      "        first_seen[key] = (path, number)\n")],
    "check-long-day-at-16h": [("if before <= LONG_DAY_MINUTES < before + minutes:", "if before < LONG_DAY_MINUTES <= before + minutes:")],
    "check-long-day-last-entry": [("if before <= LONG_DAY_MINUTES < before + minutes:", "if before + minutes > LONG_DAY_MINUTES:")],
    "check-long-day-written-time": [("        for date, minutes in credited_pieces(entry):\n            key = (entry.employee, date)\n",
                                     "        for date, minutes in entry.pieces:\n            key = (entry.employee, date)\n")],
    "check-summary-always-plural": [('"" if problems.errors == 1 else "s"', '"s"'), ('"" if problems.warnings == 1 else "s"', '"s"')],
    "check-exit-2-on-warnings": [("2 if problems.errors else 0", "2 if problems.errors or problems.warnings else 0")],
    "check-no-rate-line-still-entry": [("missing.isoformat())\n            )\n            continue\n",
                                        "missing.isoformat())\n            )\n")],
    "check-stops-at-first-error": [("    problems = Problems(True)\n", "    problems = Problems(False)\n")],
    # ---- budgets and long weeks
    "budget-input-order": [("    for index in sorted(range(len(segments)), key=lambda i: (segments[i].date, i)):\n        seg = segments[index]\n        key = (seg.project, (seg.date.year, seg.date.month))\n",
                            "    for index in range(len(segments)):\n        seg = segments[index]\n        key = (seg.project, (seg.date.year, seg.date.month))\n")],
    "budget-credits-do-not-free-budget": [("        used[key] = so_far + billed\n", "        used[key] = so_far + max(0, billed)\n")],
    "budget-no-partial-segment": [("billed = seg.amount if seg.amount < 0 else min(seg.amount, max(0, budgets[key] - so_far))",
                                   "billed = seg.amount if seg.amount <= budgets[key] - so_far else 0")],
    "budget-applied-after-filters": [("    apply_budgets(segments, budgets)\n", ""),
                                     ('        raise TallyError("no matching entries", status=1)\n',
                                      '        raise TallyError("no matching entries", status=1)\n    apply_budgets(selected, budgets)\n')],
    "budget-column-only-if-written-off": [('render_table(by, ordered, grand, with_expenses, options["budgets"] is not None)',
                                           'render_table(by, ordered, grand, with_expenses, grand["written_off"] != 0)')],
    "budget-month-one-digit-ok": [('MONTH_RE = re.compile(r"([0-9]{4})-([0-9]{2})")', 'MONTH_RE = re.compile(r"([0-9]{4})-([0-9]{1,2})")')],
    "budget-checked-before-holidays": [('''    holidays = set()
    if options["holidays"] is not None:
        holidays = load_holidays(options["holidays"], problems)
    budgets = {}
    if options["budgets"] is not None:
        budgets = load_budgets(options["budgets"], problems)
''', '''    budgets = {}
    if options["budgets"] is not None:
        budgets = load_budgets(options["budgets"], problems)
    holidays = set()
    if options["holidays"] is not None:
        holidays = load_holidays(options["holidays"], problems)
''')],
    "check-long-week-input-order": [("    pieces.sort(key=lambda p: (p[0], p[1]))\n", "")],
    "check-long-week-at-60h": [("if before <= LONG_WEEK_MINUTES < before + minutes:", "if before < LONG_WEEK_MINUTES <= before + minutes:")],
    # ---- night and weekend premiums (undocumented staff agreement)
    "premium-night-per-minute": [("            self.night = 2 * dark >= end - start\n",
                                  "            self.night = dark\n"),
                                 ("                weighted += (2 * (seg.date.weekday() >= 5) + seg.night) * seg.minutes\n",
                                  "                weighted += 2 * (seg.date.weekday() >= 5) * seg.minutes + min(int(seg.night), seg.minutes)\n")],
    "premium-night-more-than-half": [("self.night = 2 * dark >= end - start", "self.night = 2 * dark > end - start")],
    # Same as the reference for shifts up to 16 hours, wrong for longer ones.
    "premium-night-midpoint": [("            self.night = 2 * dark >= end - start\n",
                                "            mid2 = (start + end) % (2 * DAY_MINUTES)\n"
                                "            self.night = mid2 >= 2 * NIGHT_START or mid2 <= 2 * NIGHT_END\n")],
    "premium-night-window-21-to-6": [("NIGHT_START, NIGHT_END = 22 * 60, 6 * 60", "NIGHT_START, NIGHT_END = 21 * 60, 6 * 60")],
    "premium-night-window-22-to-5": [("NIGHT_START, NIGHT_END = 22 * 60, 6 * 60", "NIGHT_START, NIGHT_END = 22 * 60, 5 * 60")],
    "premium-night-credited-time": [("        for date, minutes in credited_pieces(entry):\n            rate = ",
                                     "        if entry.interval is not None:\n            s0, e0 = entry.interval\n"
                                     "            dark = sum(1 for m in range(s0, e0) if m % DAY_MINUTES >= NIGHT_START or m % DAY_MINUTES < NIGHT_END)\n"
                                     "            entry.night = e0 > s0 and 2 * dark >= e0 - s0\n"
                                     "        for date, minutes in credited_pieces(entry):\n            rate = ")],
    "premium-weekend-saturday-only": [("2 * (seg.date.weekday() >= 5)", "2 * (seg.date.weekday() == 5)")],
    "premium-multiplicative": [("                weighted += (2 * (seg.date.weekday() >= 5) + seg.night) * seg.minutes\n",
                                "                weighted = weighted * (4 + 2 * (seg.date.weekday() >= 5)) * (4 + seg.night) // 16\n")],
    "premium-on-holidays-too": [("            if not seg.holiday:\n                weighted +=", "            if True:\n                weighted +=")],
    "premium-weekend-is-1.25x": [("2 * (seg.date.weekday() >= 5)", "1 * (seg.date.weekday() >= 5)")],
}


def run_verifier(source):
    with tempfile.TemporaryDirectory() as tmp:
        candidate = Path(tmp, "tally.py")
        candidate.write_text(source)
        env = dict(os.environ, TALLY_CANDIDATE=str(candidate), TALLY_PYTHON=sys.executable,
                   TALLY_LOG_DIR=str(Path(tmp, "logs")))
        subprocess.run([sys.executable, str(TASK / "tests" / "run_tests.py")], env=env,
                       capture_output=True, check=True)
        results = json.loads(Path(tmp, "logs", "results.json").read_text())
        reward = int(Path(tmp, "logs", "reward.txt").read_text())
    return reward, results


def main():
    reward, results = run_verifier(REFERENCE)
    print(f"{'reference':40s} reward={reward}  passed {results['passed']}/{results['total']}")
    ok = reward == 1
    sources = {}
    for name, edits in MUTANTS.items():
        source = REFERENCE
        for old, new in edits:
            if old not in source:
                print(f"{name}: replacement text not found: {old[:60]!r}")
                ok = False
                break
            source = source.replace(old, new)
        else:
            if source == REFERENCE:
                print(f"{name}: mutation made no change")
                ok = False
            else:
                sources[name] = source
    with ThreadPoolExecutor(max_workers=6) as pool:
        for name, (reward, results) in zip(sources, pool.map(run_verifier, sources.values())):
            failed = sorted(k for k, v in results["cases"].items() if not v)
            print(f"{name:40s} reward={reward}  failed {len(failed):3d}  e.g. {failed[:3]}")
            ok &= reward == 0
    print("ALL MUTANTS KILLED" if ok else "SOME CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
