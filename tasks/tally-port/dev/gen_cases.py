#!/usr/bin/env python3
"""Generate the hidden test inputs for tally-port (deterministic).

Writes dev/cases_in.json: a list of {id, tags, files, args}. Expected outputs
are added by dev/compute_expected.py, which runs the compiled reference binary
inside the task image; the result is tests/cases.json.

Every input stays inside the behavior documented in MANUAL.md.
"""

import datetime
import json
import random
from pathlib import Path

OUT = Path(__file__).with_name("cases_in.json")

BASE_RATES = """project,employee,effective,rate
ACME-WEB,*,2026-01-01,120.00
ACME-WEB,dana.k,2026-01-01,150.00
GLOBEX,*,2025-07-01,87.50
INITECH-2,*,2026-02-15,95
"""

cases = []


def add(case_id, tags, files, args):
    if "rates.csv" not in files and not any(a.startswith("--rates") for a in args):
        files = dict(files, **{"rates.csv": BASE_RATES})
    cases.append({"id": case_id, "tags": tags, "files": files, "args": args})


def ts(*lines):
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------
# Hand-written cases: each targets one documented behavior.
# ----------------------------------------------------------------------------

BASIC = ts(
    "2026-03-02 dana.k ACME-WEB 09:00-12:30 planning",
    "2026-03-02 bob ACME-WEB 13:00-17:45",
    "2026-03-03 bob GLOBEX 08:15-11:40 migration",
    "2026-03-03 chen INITECH-2 10:00-12:00",
)
for fmt in ("table", "csv", "json"):
    add(f"basic-{fmt}", ["basic", fmt], {"a.ts": BASIC}, ["--format", fmt, "a.ts"])
add("basic-by-employee", ["basic", "grouping"], {"a.ts": BASIC}, ["--by", "employee", "a.ts"])

# --- segments / midnight
MID = ts(
    "2026-03-04 raj INITECH-2 22:30-01:15 release",
    "2026-03-05 raj INITECH-2 09:00-10:00",
)
add("midnight-split-day", ["midnight", "grouping"], {"a.ts": MID}, ["--by", "day", "a.ts"])
add("midnight-split-json", ["midnight", "json"], {"a.ts": MID}, ["--format=json", "a.ts"])
add("midnight-end-0000", ["midnight", "json"],
    {"a.ts": ts("2026-03-04 raj INITECH-2 22:00-00:00", "2026-03-05 raj INITECH-2 00:00-01:00")},
    ["--by", "day", "--format", "json", "a.ts"])
add("midnight-month-boundary", ["midnight", "grouping"],
    {"a.ts": ts("2026-03-31 lee ACME-WEB 23:10-02:20", "2026-12-31 lee ACME-WEB 21:00-03:00")},
    ["--by", "month", "a.ts"])
add("midnight-rate-change", ["midnight", "rates"],
    {"a.ts": ts("2026-03-04 lee ACME-WEB 20:00-04:00"),
     "rates.csv": BASE_RATES + "ACME-WEB,*,2026-03-05,200\n"},
    ["--by", "day", "--format", "csv", "a.ts"])
add("midnight-first-half-no-rate", ["midnight", "rates", "errors"],
    {"a.ts": ts("2026-02-14 lee INITECH-2 23:00-01:00")}, ["a.ts"])
add("midnight-filter-second-half", ["midnight", "filters"],
    {"a.ts": MID}, ["--from", "2026-03-05", "--format", "json", "a.ts"])

# --- rounding
ROUND = ts(
    "2026-03-02 bob ACME-WEB 09:00-09:25",
    "2026-03-02 bob ACME-WEB 10:00-10:14",
    "2026-03-02 bob GLOBEX 11:00-11:07",
    "2026-03-02 bob GLOBEX 13:00-13:45",
)
for n in ("10", "15", "30", "7", "60"):
    add(f"rounding-{n}", ["rounding", "json"], {"a.ts": ROUND}, ["--round", n, "--format", "json", "a.ts"])
add("rounding-before-overtime", ["rounding", "overtime"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 08:00-12:00", "2026-03-02 bob ACME-WEB 12:22-16:20",
                "2026-03-02 bob GLOBEX 16:30-16:40")},
    ["--round", "15", "--format", "json", "a.ts"])
add("rounding-midnight-halves", ["rounding", "midnight"],
    {"a.ts": ts("2026-03-04 raj INITECH-2 23:53-00:07")},
    ["--round", "15", "--by", "day", "--format", "json", "a.ts"])

# --- overtime
add("overtime-split", ["overtime", "json"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 08:00-14:00", "2026-03-02 bob GLOBEX 14:30-17:30")},
    ["--format", "json", "a.ts"])
add("overtime-file-order", ["overtime"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 15:00-19:00", "2026-03-02 bob ACME-WEB 07:00-13:00")},
    ["--format", "json", "a.ts"])
add("overtime-nb-counts", ["overtime", "nb"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 5h internal [nb]", "2026-03-02 bob ACME-WEB 13:00-17:00")},
    ["--format", "json", "a.ts"])
add("overtime-midnight", ["overtime", "midnight"],
    {"a.ts": ts("2026-03-04 raj INITECH-2 14:00-21:00", "2026-03-04 raj INITECH-2 22:00-02:00",
                "2026-03-05 raj INITECH-2 08:00-15:00")},
    ["--by", "day", "--format", "json", "a.ts"])
add("overtime-per-employee", ["overtime"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 08:00-14:00", "2026-03-02 chen ACME-WEB 08:00-14:00",
                "2026-03-02 bob ACME-WEB 15:00-18:00", "2026-03-02 chen ACME-WEB 15:00-17:00")},
    ["--by", "employee", "a.ts"])
add("overtime-across-files", ["overtime", "multifile"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 08:00-15:00"), "b.ts": ts("2026-03-02 bob ACME-WEB 06:00-08:00")},
    ["--format", "json", "a.ts", "b.ts"])
add("overtime-across-files-reversed", ["overtime", "multifile"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 08:00-15:00"), "b.ts": ts("2026-03-02 bob ACME-WEB 06:00-08:00")},
    ["--format", "json", "b.ts", "a.ts"])
add("overtime-before-filter", ["overtime", "filters"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 08:00-15:00", "2026-03-02 bob ACME-WEB 15:00-18:00")},
    ["--project", "ACME-WEB", "--format", "json", "a.ts"])
add("overtime-duration-entries", ["overtime", "parsing"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 4h", "2026-03-02 bob ACME-WEB 3h30m", "2026-03-02 bob ACME-WEB 90m")},
    ["a.ts"])

# --- daily double time, weekly overtime, holidays
add("double-time-split", ["double", "json"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 06:00-16:00", "2026-03-02 bob GLOBEX 16:00-20:30")},
    ["--format", "json", "a.ts"])
add("double-time-one-long-entry", ["double"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 05:00-23:00")}, ["--format", "json", "a.ts"])
add("double-time-nb-counts", ["double", "nb"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 10h prep [nb]", "2026-03-02 bob GLOBEX 4h")},
    ["--format", "json", "a.ts"])
add("double-time-input-order", ["double", "overtime"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 18:00-23:00", "2026-03-02 bob ACME-WEB 06:00-15:00")},
    ["--format", "json", "a.ts"])
WEEK = ts(*["2026-03-%02d bob ACME-WEB 09:00-17:30" % d for d in range(2, 8)])
add("weekly-sixth-day", ["weekly"], {"a.ts": WEEK}, ["--by", "day", "--format", "json", "a.ts"])
add("weekly-date-order", ["weekly"],
    {"a.ts": ts(*reversed(WEEK.strip().split("\n")))}, ["--by", "day", "--format", "json", "a.ts"])
add("weekly-date-order-projects", ["weekly"],
    {"a.ts": ts("2026-03-07 bob GLOBEX 8h", "2026-03-02 bob ACME-WEB 8h", "2026-03-03 bob ACME-WEB 8h",
                "2026-03-04 bob ACME-WEB 8h", "2026-03-05 bob ACME-WEB 8h", "2026-03-06 bob ACME-WEB 8h")},
    ["--format", "json", "a.ts"])
add("weekly-only-regular-counts", ["weekly", "overtime"],
    {"a.ts": ts(*["2026-03-%02d chen GLOBEX 07:00-18:00" % d for d in range(2, 7)],
                "2026-03-07 chen ACME-WEB 2h")},
    ["--by", "day", "--format", "json", "a.ts"])
add("weekly-straddling-segment", ["weekly"],
    {"a.ts": ts(*["2026-03-%02d bob GLOBEX 7h" % d for d in range(2, 7)], "2026-03-07 bob ACME-WEB 09:00-17:00")},
    ["--format", "json", "a.ts"])
add("weekly-iso-boundary", ["weekly", "week"],
    {"a.ts": ts(*["2026-12-%02d lee ACME-WEB 9h" % d for d in range(28, 32)],
                *["2027-01-%02d lee ACME-WEB 9h" % d for d in range(1, 5)])},
    ["--by", "week", "--format", "json", "a.ts"])
add("weekly-per-employee", ["weekly"],
    {"a.ts": ts(*["2026-03-%02d %s ACME-WEB 8h" % (d, e) for d in range(2, 8) for e in ("bob", "dana.k")])},
    ["--by", "employee", "a.ts"])
add("weekly-midnight-segments", ["weekly", "midnight"],
    {"a.ts": ts(*["2026-03-%02d raj INITECH-2 8h" % d for d in range(2, 7)], "2026-03-08 raj INITECH-2 22:00-02:00",
                "2026-03-07 raj INITECH-2 30m")},
    ["--by", "day", "--format", "json", "a.ts"])
add("weekly-with-filter", ["weekly", "filters"], {"a.ts": WEEK}, ["--from", "2026-03-07", "--format", "json", "a.ts"])
HOL = "# holidays\n2026-03-04 Founders Day\n\n2026-12-25\n2026-03-04 duplicate\n"
add("holiday-double-rate", ["holidays"],
    {"a.ts": ts("2026-03-04 bob ACME-WEB 2h", "2026-03-05 bob ACME-WEB 2h"), "hol.txt": HOL},
    ["--holidays", "hol.txt", "--by", "day", "--format", "json", "a.ts"])
add("holiday-no-daily-limits", ["holidays", "overtime"],
    {"a.ts": ts("2026-03-04 bob ACME-WEB 06:00-21:00"), "hol.txt": HOL},
    ["--holidays", "hol.txt", "--format", "json", "a.ts"])
add("holiday-not-in-weekly", ["holidays", "weekly"],
    {"a.ts": WEEK, "hol.txt": HOL}, ["--holidays=hol.txt", "--by", "day", "--format", "json", "a.ts"])
add("holiday-midnight-into-holiday", ["holidays", "midnight"],
    {"a.ts": ts("2026-03-03 raj INITECH-2 21:00-03:00"), "hol.txt": HOL},
    ["--holidays", "hol.txt", "--by", "day", "a.ts"])
add("holiday-nb", ["holidays", "nb"],
    {"a.ts": ts("2026-12-25 lee TRAINING 3h [nb]", "2026-12-25 lee ACME-WEB 1h"), "hol.txt": HOL},
    ["--holidays", "hol.txt", "--format", "json", "a.ts"])
add("holiday-unused-file", ["holidays"], {"a.ts": BASIC, "hol.txt": "2025-01-01\n"}, ["--holidays", "hol.txt", "a.ts"])
for i, (hol, tag) in enumerate([
    ("2026-03-04\n2026-02-30 bad\n", "date"),
    ("2026-03-04\n   Christmas 2026-12-25\n", "date"),
    ("2026-3-4\n", "date"),
]):
    add(f"holiday-error-{i}-{tag}", ["holidays", "errors"], {"a.ts": BASIC, "h.txt": hol}, ["--holidays", "h.txt", "a.ts"])
add("holiday-error-order", ["holidays", "errors"],
    {"a.ts": ts("2026-03-02 bob acme 1h"), "h.txt": "x\n", "rates.csv": BASE_RATES + "A,*,x,1\n"},
    ["--holidays", "h.txt", "a.ts"])
add("holiday-error-after-rates", ["holidays", "errors"],
    {"a.ts": ts("2026-03-02 bob acme 1h"), "h.txt": "x\n"}, ["--holidays", "h.txt", "a.ts"])
add("holiday-missing-file", ["holidays", "errors"], {"a.ts": BASIC}, ["--holidays", "nope.txt", "a.ts"])

# --- overlapping entries
def ov(case_id, lines, args=("--format", "json", "a.ts"), extra=None, tags=()):
    files = {"a.ts": ts(*lines)}
    files.update(extra or {})
    add(case_id, ["overlap", *tags], files, list(args))

ov("overlap-chain", ["2026-03-02 bob ACME-WEB 09:00-12:00", "2026-03-02 bob GLOBEX 10:00-13:00",
                     "2026-03-02 bob INITECH-2 11:00-14:00"])
ov("overlap-contained", ["2026-03-02 bob ACME-WEB 09:00-17:00", "2026-03-02 bob GLOBEX 10:00-11:00"])
ov("overlap-earlier-start-listed-later", ["2026-03-02 bob GLOBEX 10:00-13:00", "2026-03-02 bob ACME-WEB 09:00-12:00"])
ov("overlap-same-start", ["2026-03-02 bob GLOBEX 09:00-11:00", "2026-03-02 bob ACME-WEB 09:00-12:00"])
ov("overlap-same-start-reversed", ["2026-03-02 bob ACME-WEB 09:00-12:00", "2026-03-02 bob GLOBEX 09:00-11:00"])
ov("overlap-across-midnight", ["2026-03-02 bob ACME-WEB 22:00-02:00", "2026-03-03 bob GLOBEX 01:00-03:00"],
   ("--by", "day", "--format", "json", "a.ts"), tags=("midnight",))
ov("overlap-across-midnight-reversed", ["2026-03-03 bob GLOBEX 01:00-03:00", "2026-03-02 bob ACME-WEB 22:00-02:00"],
   ("--by", "day", "--format", "json", "a.ts"), tags=("midnight",))
ov("overlap-trimmed-into-next-day", ["2026-03-02 bob ACME-WEB 22:00-00:30", "2026-03-02 bob GLOBEX 23:00-01:00"],
   ("--by", "day", "--format", "json", "a.ts"), tags=("midnight",))
ov("overlap-adjacent-at-midnight", ["2026-03-02 bob ACME-WEB 22:00-00:00", "2026-03-03 bob GLOBEX 00:00-01:00"],
   ("--by", "day", "--format", "json", "a.ts"), tags=("midnight",))
add("overlap-across-files", ["overlap", "multifile"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 10:00-14:00"), "b.ts": ts("2026-03-02 bob ACME-WEB 08:00-11:30")},
    ["--format", "json", "a.ts", "b.ts"])
ov("overlap-other-employee", ["2026-03-02 bob ACME-WEB 09:00-12:00", "2026-03-02 chen ACME-WEB 09:00-12:00"],
   ("--by", "employee", "a.ts"))
ov("overlap-nb-first", ["2026-03-02 bob TRAINING 09:00-12:00 [nb]", "2026-03-02 bob ACME-WEB 10:00-13:00"],
   tags=("nb",))
ov("overlap-durations-never-overlap", ["2026-03-02 bob ACME-WEB 09:00-17:00", "2026-03-02 bob GLOBEX 3h"])
ov("overlap-then-rounding", ["2026-03-02 bob ACME-WEB 09:00-10:07", "2026-03-02 bob GLOBEX 10:00-10:38"],
   ("--round", "15", "--format", "json", "a.ts"), tags=("rounding",))
ov("overlap-then-overtime", ["2026-03-02 bob ACME-WEB 06:00-15:00", "2026-03-02 bob GLOBEX 14:00-20:00",
                             "2026-03-02 bob ACME-WEB 13:00-19:30"], tags=("overtime",))
ov("overlap-covered-still-needs-rate", ["2026-03-02 bob ACME-WEB 09:00-17:00", "2026-03-02 bob NEWCO 10:00-11:00"],
   ("a.ts",), tags=("errors", "rates"))
ov("overlap-many", ["2026-03-02 bob ACME-WEB 09:00-10:00", "2026-03-02 bob GLOBEX 08:30-09:15",
                    "2026-03-02 bob ACME-WEB 09:50-11:00", "2026-03-02 bob INITECH-2 07:00-08:45",
                    "2026-03-02 bob GLOBEX 10:30-10:45", "2026-03-02 bob ACME-WEB 10:59-12:00"],
   ("--by", "project", "--format", "csv", "a.ts"))

# --- rates
add("rate-specific-beats-newer-default", ["rates"],
    {"a.ts": ts("2026-03-10 dana.k ACME-WEB 09:00-11:00", "2026-03-10 bob ACME-WEB 09:00-11:00"),
     "rates.csv": BASE_RATES + "ACME-WEB,*,2026-03-01,300\n"},
    ["--by", "employee", "a.ts"])
add("rate-effective-dates", ["rates"],
    {"a.ts": ts("2026-03-04 bob ACME-WEB 2h", "2026-03-05 bob ACME-WEB 2h", "2026-03-06 bob ACME-WEB 2h"),
     "rates.csv": BASE_RATES + "ACME-WEB,*,2026-03-05,125.50\nACME-WEB,bob,2026-03-06,99.99\n"},
    ["--by", "day", "a.ts"])
add("rate-default-then-specific", ["rates"],
    {"a.ts": ts("2026-02-20 raj INITECH-2 3h", "2026-03-04 raj INITECH-2 3h"),
     "rates.csv": BASE_RATES + "INITECH-2,raj,2026-03-04,110.25\n"},
    ["--by", "day", "--format", "json", "a.ts"])
add("rate-zero", ["rates", "money"],
    {"a.ts": ts("2026-03-02 bob PRO-BONO 2h"), "rates.csv": BASE_RATES + "PRO-BONO,*,2020-01-01,0\n"},
    ["a.ts"])
add("rate-custom-path", ["rates", "cli"],
    {"a.ts": BASIC, "billing/r2026.csv": BASE_RATES.replace("120.00", "121.5")},
    ["a.ts", "--rates", "billing/r2026.csv"])
add("rate-blank-lines", ["rates"],
    {"a.ts": BASIC, "rates.csv": BASE_RATES.replace("\nGLOBEX", "\n\n   \nGLOBEX") + "\n\n"},
    ["a.ts"])
add("rate-file-order-irrelevant", ["rates"],
    {"a.ts": ts("2026-03-10 bob ACME-WEB 2h"),
     "rates.csv": "project,employee,effective,rate\nACME-WEB,*,2026-03-01,130\nACME-WEB,*,2026-01-01,120\n"},
    ["a.ts"])

# --- non-billable
add("nb-without-rate", ["nb", "rates"],
    {"a.ts": ts("2026-03-02 bob TRAINING 3h course [nb]", "2026-03-02 bob ACME-WEB 2h")},
    ["--format", "json", "a.ts"])
add("nb-tag-not-exact", ["nb", "errors"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 1h x[nb]", "2026-03-02 bob TRAINING 3h [NB]")}, ["a.ts"])
add("nb-tag-anywhere-in-note", ["nb"],
    {"a.ts": ts("2026-03-02 bob TRAINING 3h onboarding [nb] week 1", "2026-03-02 bob ACME-WEB 1h note [nb]x")},
    ["--format", "json", "a.ts"])

# --- money
add("money-half-cent", ["money"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 10:00-10:03", "2026-03-02 bob GLOBEX 11:00-11:09")},
    ["--format", "json", "a.ts"])
add("money-per-segment-rounding", ["money"],
    {"a.ts": ts(*["2026-03-02 bob GLOBEX %02d:00-%02d:01" % (h, h) for h in range(8, 20)])},
    ["--format", "csv", "a.ts"])
add("money-thousands", ["money", "table"],
    {"a.ts": ts(*["2026-04-%02d lee BIGCO 07:00-23:00" % d for d in range(1, 29)]),
     "rates.csv": BASE_RATES + "BIGCO,*,2026-01-01,2500.75\n"},
    ["--by", "week", "a.ts"])
add("money-overtime-half-cent", ["money", "overtime"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 08:00-16:00", "2026-03-02 bob GLOBEX 16:00-16:01")},
    ["--format", "json", "a.ts"])

# --- output formats
add("csv-decimal-hours", ["csv"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 1m", "2026-03-03 bob ACME-WEB 7m", "2026-03-04 bob ACME-WEB 59m",
                "2026-03-05 bob ACME-WEB 61m", "2026-03-06 bob ACME-WEB 23h59m")},
    ["--by", "day", "--format", "csv", "a.ts"])
add("table-wide-hours", ["table"],
    {"a.ts": ts(*["2026-05-%02d chen GLOBEX 00:00-23:59" % d for d in range(1, 31)])},
    ["--by", "employee", "a.ts"])
add("table-long-key", ["table"],
    {"a.ts": ts("2026-03-02 a.very.long-employee_name GLOBEX 1h", "2026-03-02 bob GLOBEX 2h")},
    ["--by", "employee", "a.ts"])

# --- grouping and sorting
add("week-iso-year-boundary", ["grouping", "week"],
    {"a.ts": ts("2026-12-27 bob ACME-WEB 1h", "2026-12-28 bob ACME-WEB 1h", "2027-01-01 bob ACME-WEB 1h",
                "2027-01-03 bob ACME-WEB 1h", "2027-01-04 bob ACME-WEB 1h", "2024-12-30 bob ACME-WEB 1h",
                "2025-12-31 bob ACME-WEB 1h", "2026-01-05 bob ACME-WEB 1h")},
    ["--by", "week", "--format", "csv", "a.ts"])
add("month-leap-day", ["grouping", "parsing"],
    {"a.ts": ts("2028-02-28 bob ACME-WEB 1h", "2028-02-29 bob ACME-WEB 23:00-01:00", "2028-03-01 bob ACME-WEB 1h")},
    ["--by", "month", "--format", "json", "a.ts"])
SORT = ts(
    "2026-03-02 bob ACME-WEB 2h", "2026-03-02 chen GLOBEX 1h", "2026-03-02 alice HOOLI 3h",
    "2026-03-02 dana.k UMBRELLA 1h",
)
SORT_RATES = BASE_RATES + "HOOLI,*,2026-01-01,80\nUMBRELLA,*,2026-01-01,240\n"
for sort in ("amount", "hours", "key"):
    add(f"sort-{sort}", ["sort"], {"a.ts": SORT, "rates.csv": SORT_RATES}, ["--sort", sort, "a.ts"])
add("sort-default-employee", ["sort"], {"a.ts": SORT, "rates.csv": SORT_RATES}, ["--by", "employee", "a.ts"])
add("sort-default-day-is-key", ["sort"],
    {"a.ts": ts("2026-03-05 bob ACME-WEB 1h", "2026-03-02 bob ACME-WEB 5h", "2026-03-03 bob ACME-WEB 3h")},
    ["--by", "day", "a.ts"])
add("sort-day-by-amount", ["sort"],
    {"a.ts": ts("2026-03-05 bob ACME-WEB 1h", "2026-03-02 bob ACME-WEB 5h", "2026-03-03 bob ACME-WEB 5h")},
    ["--by", "day", "--sort", "amount", "a.ts"])

# --- filters
add("filter-project-employee", ["filters"], {"a.ts": BASIC},
    ["--project", "ACME-WEB", "--employee", "bob", "--format", "csv", "a.ts"])
add("filter-from-to-inclusive", ["filters"],
    {"a.ts": ts("2026-03-01 bob ACME-WEB 1h", "2026-03-02 bob ACME-WEB 2h", "2026-03-03 bob ACME-WEB 3h",
                "2026-03-04 bob ACME-WEB 4h")},
    ["--from", "2026-03-02", "--to", "2026-03-03", "--by", "day", "a.ts"])
add("filter-no-match", ["filters", "exit"], {"a.ts": BASIC}, ["--employee", "nobody", "a.ts"])
add("filter-from-after-to", ["filters", "exit"], {"a.ts": BASIC}, ["--from", "2026-03-05", "--to", "2026-03-01", "a.ts"])
add("filter-error-outside-range", ["filters", "errors"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 1h", "2026-04-01 bob ACME-WEB 9:00-10:00")},
    ["--to", "2026-03-10", "a.ts"])
add("empty-timesheet", ["exit", "parsing"], {"a.ts": ts("# nothing yet", "", "   # indented comment")}, ["a.ts"])

# --- parsing
add("parsing-whitespace", ["parsing"],
    {"a.ts": "  2026-03-02\tbob\t ACME-WEB   09:00-10:00   # not a comment\n\t# comment\n\n2026-03-02 bob GLOBEX 1h\t\n"},
    ["--format", "json", "a.ts"])
add("parsing-no-trailing-newline", ["parsing"], {"a.ts": "2026-03-02 bob ACME-WEB 1h"}, ["a.ts"])
add("parsing-durations", ["parsing"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 2h", "2026-03-03 bob ACME-WEB 45m", "2026-03-04 bob ACME-WEB 90m",
                "2026-03-05 bob ACME-WEB 1h30m", "2026-03-06 bob ACME-WEB 24h", "2026-03-07 bob ACME-WEB 1440m",
                "2026-03-08 bob ACME-WEB 0h5m", "2026-03-09 bob ACME-WEB 007m")},
    ["--by", "day", "--format", "json", "a.ts"])

# --- command line
add("cli-equals-and-trailing-options", ["cli"], {"a.ts": BASIC}, ["a.ts", "--by=employee", "--format=csv"])
add("cli-last-wins", ["cli"], {"a.ts": BASIC}, ["--by", "day", "a.ts", "--by", "employee", "--format", "json", "--format", "csv"])
add("cli-options-between-files", ["cli", "multifile"],
    {"a.ts": BASIC, "b.ts": MID}, ["a.ts", "--by", "employee", "b.ts"])
for i, (args, tag) in enumerate([
    (["--group", "project", "a.ts"], "unknown"),
    (["--by=week", "--Format=csv", "a.ts"], "unknown"),
    (["--formats=csv", "a.ts"], "unknown"),
    (["a.ts", "--by"], "missing-value"),
    (["--by", "quarter", "a.ts"], "invalid-by"),
    (["--sort", "size", "a.ts"], "invalid-sort"),
    (["--format", "xml", "a.ts"], "invalid-format"),
    (["--format=", "a.ts"], "invalid-format"),
    (["--round", "0", "a.ts"], "invalid-round"),
    (["--round", "61", "a.ts"], "invalid-round"),
    (["--round", "abc", "a.ts"], "invalid-round"),
    (["--round=1.5", "a.ts"], "invalid-round"),
    (["--from", "2026-02-30", "a.ts"], "invalid-date"),
    (["--to", "2026-3-01", "a.ts"], "invalid-date"),
    (["--by", "week"], "no-files"),
    ([], "no-files"),
    (["missing.ts"], "cannot-read"),
    (["a.ts", "missing.ts"], "cannot-read"),
    (["--rates", "nope.csv", "a.ts"], "cannot-read"),
    (["--by", "quarter", "--round", "0", "a.ts"], "order"),
    (["--round", "0"], "order"),
    (["--rates", "nope.csv", "missing.ts"], "order"),
]):
    add(f"cli-error-{i:02d}-{tag}", ["cli", "errors"], {"a.ts": BASIC}, args)

# --- timesheet errors
for i, (line, tag) in enumerate([
    ("2026-03-02 bob ACME-WEB", "fields"),
    ("2026-02-29 bob ACME-WEB 1h", "date"),
    ("2026-3-02 bob ACME-WEB 1h", "date"),
    ("2026-13-01 bob ACME-WEB 1h", "date"),
    ("Bob 2026-03-02 ACME-WEB 1h", "date"),
    ("2026-03-02 Bob ACME-WEB 1h", "employee"),
    ("2026-03-02 1bob ACME-WEB 1h", "employee"),
    ("2026-03-02 bob acme-web 1h", "project"),
    ("2026-03-02 bob ACME_WEB 1h", "project"),
    ("2026-03-02 bob ACME-WEB 9:00-10:00", "span"),
    ("2026-03-02 bob ACME-WEB 24:00-01:00", "span"),
    ("2026-03-02 bob ACME-WEB 10:60-11:00", "span"),
    ("2026-03-02 bob ACME-WEB 1h60m", "span"),
    ("2026-03-02 bob ACME-WEB 25h", "span"),
    ("2026-03-02 bob ACME-WEB 1441m", "span"),
    ("2026-03-02 bob ACME-WEB 1.5h", "span"),
    ("2026-03-02 bob ACME-WEB 30m1h", "span"),
    ("2026-03-02 bob ACME-WEB 10:00-11:00x", "span"),
    ("2026-03-02 bob ACME-WEB 10:00-10:00", "empty"),
    ("2026-03-02 bob ACME-WEB 0m", "empty"),
    ("2026-03-02 bob ACME-WEB 0h0m", "empty"),
    ("2026-03-02 bob ACME-WEB 99:99-99:99", "span-before-empty"),
    ("2026-03-02 bob NEWCO 1h", "no-rate"),
    ("2026-02-14 bob INITECH-2 1h", "no-rate"),
    ("2026-02-31 Bob acme 25h", "first-field-wins"),
    ("2026-03-02 bob acme 25h", "project-before-span"),
]):
    add(f"ts-error-{i:02d}-{tag}", ["errors"],
        {"a.ts": ts("# header", "2026-03-02 bob ACME-WEB 1h", line, "2026-03-03 bob ACME-WEB 1h")}, ["a.ts"])
add("ts-error-first-line-wins", ["errors"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 1h", "2026-03-02 bob NEWCO 1h", "2026-03-02 bob ACME-WEB 9h99m")}, ["a.ts"])
add("ts-error-first-file-wins", ["errors", "multifile"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 1h", "2026-03-02 bob ACME-WEB 1h", "2026-03-02 bob ACME-WEB 0m"),
     "b.ts": ts("2026-03-02 bob acme 1h")},
    ["a.ts", "b.ts"])
add("ts-error-rates-before-timesheet", ["errors", "rates"],
    {"a.ts": ts("2026-03-02 bob acme 1h"), "rates.csv": BASE_RATES + "GLOBEX,*,2026-01-01,12.345\n"},
    ["a.ts"])
add("ts-error-in-nb-entry", ["errors", "nb"],
    {"a.ts": ts("2026-03-02 bob TRAINING 25h [nb]")}, ["a.ts"])
add("ts-error-path-as-given", ["errors"],
    {"sheets/march.ts": ts("2026-03-02 bob ACME-WEB 1h", "2026-03-02 bob ACME-WEB 1hr")},
    ["./sheets/march.ts"])

# --- rates errors
for i, (rates, tag) in enumerate([
    ("project, employee, effective, rate\nACME-WEB,*,2026-01-01,120\n", "header"),
    ("project,employee,effective\nACME-WEB,*,2026-01-01,120\n", "header"),
    ("", "header-empty"),
    ("\nproject,employee,effective,rate\nACME-WEB,*,2026-01-01,120\n", "header-blank-first"),
    (BASE_RATES + "GLOBEX,*,2026-01-01\n", "fields"),
    (BASE_RATES + "GLOBEX,*,2026-01-01,90,USD\n", "fields"),
    (BASE_RATES + "globex,*,2026-01-01,90\n", "project"),
    (BASE_RATES + "GLOBEX,Bob,2026-01-01,90\n", "employee"),
    (BASE_RATES + "GLOBEX,**,2026-01-01,90\n", "employee"),
    (BASE_RATES + "GLOBEX,*,2026-02-30,90\n", "date"),
    (BASE_RATES + "GLOBEX,*,2026-01-01,12.345\n", "rate"),
    (BASE_RATES + "GLOBEX,*,2026-01-01,.5\n", "rate"),
    (BASE_RATES + "GLOBEX,*,2026-01-01,12.\n", "rate"),
    (BASE_RATES + "GLOBEX,*,2026-01-01,-5\n", "rate"),
    (BASE_RATES + "GLOBEX,*,2026-01-01, 90\n", "rate"),
    (BASE_RATES + "GLOBEX,*,2025-07-01,90\n", "duplicate"),
    (BASE_RATES + "ACME-WEB,dana.k,2026-01-01,150.00\n", "duplicate"),
    (BASE_RATES + "GLOBEX,bob,2025-07-01,90\nGLOBEX,bob,2025-07-02,91\n", "not-duplicate"),
    (BASE_RATES + "GLOBEX,*,2026-01-01,1e3\nGLOBEX,Bob,x,y\n", "first-error"),
]):
    add(f"rates-error-{i:02d}-{tag}", ["rates", "errors"], {"a.ts": BASIC, "rates.csv": rates}, ["a.ts"])


# --- expenses
EXP = ts(
    "2026-03-02 dana.k ACME-WEB 09:00-12:30 planning",
    "2026-03-02 bob GLOBEX $86.40 train to client",
    "2026-03-03 bob GLOBEX 08:15-11:40 migration",
    "2026-03-03 chen INITECH-2 $42 licence",
)
for fmt in ("table", "csv", "json"):
    add(f"expense-basic-{fmt}", ["expenses", fmt], {"a.ts": EXP}, ["--format", fmt, "a.ts"])
add("expense-by-day", ["expenses", "grouping"], {"a.ts": EXP}, ["--by", "day", "a.ts"])
add("expense-by-employee-hours", ["expenses", "sort"], {"a.ts": EXP}, ["--by", "employee", "--sort", "hours", "a.ts"])
add("expense-credit-only-group", ["expenses", "money"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 1h", "2026-03-02 bob GLOBEX $-25.00 goodwill")}, ["a.ts"])
add("expense-credit-csv-json", ["expenses", "money", "json"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 1h", "2026-03-02 bob GLOBEX $-25.00 goodwill")},
    ["--format", "json", "a.ts"])
add("expense-small-credit", ["expenses", "money"],
    {"a.ts": ts("2026-03-02 bob GLOBEX $-0.40 rounding credit", "2026-03-03 bob GLOBEX $-0.05")},
    ["--by", "day", "a.ts"])
add("expense-small-credit-csv", ["expenses", "money", "csv"],
    {"a.ts": ts("2026-03-02 bob GLOBEX $-0.40", "2026-03-03 bob GLOBEX $-0.05")},
    ["--by", "day", "--format", "csv", "a.ts"])
add("expense-large-credit-table", ["expenses", "money", "table"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 2h", "2026-03-02 bob GLOBEX $-1234.50 refund",
                "2026-03-04 bob ACME-WEB $1000000")}, ["--by", "day", "a.ts"])
add("expense-large-credit-csv", ["expenses", "money", "csv"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 2h", "2026-03-02 bob GLOBEX $-1234.50 refund")}, ["--format", "csv", "a.ts"])
add("expense-net-negative-total", ["expenses", "money"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 30m", "2026-03-02 bob GLOBEX $-500")}, ["--by", "employee", "a.ts"])
add("expense-sorted-last", ["expenses", "sort"],
    {"a.ts": ts("2026-03-02 bob GLOBEX $-5", "2026-03-02 bob ACME-WEB $0.01", "2026-03-02 bob INITECH-2 $-4.99")},
    ["a.ts"])
add("expense-no-rate-needed", ["expenses", "rates"],
    {"a.ts": ts("2026-03-02 bob NEWCO $310.00 hotel", "2026-03-02 bob GLOBEX 1h")}, ["a.ts"])
add("expense-time-still-needs-rate", ["expenses", "rates", "errors"],
    {"a.ts": ts("2026-03-02 bob NEWCO $310.00 hotel", "2026-03-02 bob NEWCO 1h")}, ["a.ts"])
add("expense-nb", ["expenses", "nb"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h", "2026-03-02 bob GLOBEX $99.00 team lunch [nb]")}, ["a.ts"])
add("expense-nb-json", ["expenses", "nb", "json"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h", "2026-03-02 bob GLOBEX $99.00 team lunch [nb]")},
    ["--format", "json", "a.ts"])
add("expense-nb-only-column", ["expenses", "nb", "table"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 2h", "2026-03-02 bob GLOBEX $15 [nb]")}, ["--by", "employee", "a.ts"])
add("expense-holiday-no-premium", ["expenses", "holidays"],
    {"a.ts": ts("2026-03-04 bob GLOBEX 2h", "2026-03-04 bob GLOBEX $50.00"), "h.txt": "2026-03-04\n"},
    ["--holidays", "h.txt", "--format", "json", "a.ts"])
add("expense-not-rounded", ["expenses", "rounding"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 07:00-07:20", "2026-03-02 bob GLOBEX $12.34")},
    ["--round", "60", "--format", "json", "a.ts"])
add("expense-no-overtime", ["expenses", "overtime"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 8h", "2026-03-02 bob GLOBEX $40", "2026-03-02 bob GLOBEX 1h")},
    ["--format", "json", "a.ts"])
add("expense-filtered-out-no-column", ["expenses", "filters", "table"],
    {"a.ts": EXP}, ["--employee", "dana.k", "a.ts"])
add("expense-filtered-out-date", ["expenses", "filters", "table"],
    {"a.ts": EXP}, ["--to", "2026-03-02", "--project", "ACME-WEB", "a.ts"])
add("expense-filtered-in", ["expenses", "filters"], {"a.ts": EXP}, ["--project", "INITECH-2", "a.ts"])
add("expense-week-month", ["expenses", "week"],
    {"a.ts": ts("2026-12-31 bob GLOBEX $10", "2027-01-01 bob GLOBEX $20.50", "2027-01-04 bob GLOBEX 1h")},
    ["--by", "week", "a.ts"])
add("expense-leading-zeros", ["expenses", "parsing"],
    {"a.ts": ts("2026-03-02 bob GLOBEX $007.50", "2026-03-02 bob GLOBEX $-0012")}, ["--format", "csv", "a.ts"])
add("expense-only-input", ["expenses"], {"a.ts": ts("2026-03-02 bob GLOBEX $1.00")}, ["--by", "month", "a.ts"])
for i, bad in enumerate(["$4.5", "$", "$1.", "$+5", "$1,000", "4.50$", "$1.234", "$-", "$--5", "$.50", "€5", "$5.00.00"]):
    add(f"expense-invalid-{i:02d}", ["expenses", "errors"],
        {"a.ts": ts("2026-03-02 bob GLOBEX 1h", f"2026-03-02 bob GLOBEX {bad} note")}, ["a.ts"])
for i, bad in enumerate(["$0", "$0.00", "$-0", "$-0.00", "$000"]):
    add(f"expense-empty-{i}", ["expenses", "errors"], {"a.ts": ts(f"2026-03-02 bob GLOBEX {bad}")}, ["a.ts"])
add("expense-span-error-before-rate", ["expenses", "errors"],
    {"a.ts": ts("2026-03-02 bob NEWCO $4.5")}, ["a.ts"])

# --- repeated options and "--"
add("cli-repeat-project-union", ["cli", "filters"], {"a.ts": BASIC},
    ["--project", "GLOBEX", "--project=INITECH-2", "a.ts"])
add("cli-repeat-employee-union", ["cli", "filters"], {"a.ts": BASIC},
    ["--employee", "chen", "a.ts", "--employee", "dana.k", "--by", "employee"])
add("cli-repeat-project-same", ["cli", "filters"], {"a.ts": BASIC}, ["--project", "GLOBEX", "--project", "GLOBEX", "a.ts"])
add("cli-repeat-project-unknown", ["cli", "filters"], {"a.ts": BASIC}, ["--project", "NOPE", "--project", "GLOBEX", "a.ts"])
add("cli-repeat-project-and-employee", ["cli", "filters"], {"a.ts": BASIC},
    ["--project", "ACME-WEB", "--employee", "bob", "--project", "GLOBEX", "--by", "employee", "a.ts"])
add("cli-repeat-last-wins", ["cli"], {"a.ts": BASIC}, ["--by", "day", "--format", "csv", "--by", "employee", "a.ts"])
add("cli-repeat-earlier-invalid", ["cli", "errors"], {"a.ts": BASIC}, ["--round", "0", "--round", "15", "a.ts"])
add("cli-repeat-later-invalid", ["cli", "errors"], {"a.ts": BASIC}, ["--by", "week", "--by", "quarter", "a.ts"])
add("cli-repeat-from-invalid-first", ["cli", "errors"], {"a.ts": BASIC},
    ["--from", "2026-02-30", "a.ts", "--from", "2026-03-01"])
add("cli-dashdash-file", ["cli"], {"--odd.ts": BASIC}, ["--by", "employee", "--", "--odd.ts"])
add("cli-dashdash-option-after", ["cli", "errors"], {"a.ts": BASIC}, ["a.ts", "--", "--by", "day"])
add("cli-dashdash-alone", ["cli", "errors"], {"a.ts": BASIC}, ["--by", "day", "--"])
add("cli-dashdash-twice", ["cli", "errors"], {"a.ts": BASIC}, ["--", "a.ts", "--"])
add("cli-dashdash-before-everything", ["cli"], {"a.ts": BASIC}, ["--", "a.ts"])
add("cli-dashdash-as-value", ["cli", "errors"], {"a.ts": BASIC}, ["--rates", "--", "a.ts"])
add("cli-dashdash-equals-is-option", ["cli", "errors"], {"a.ts": BASIC}, ["--=x", "a.ts"])
add("cli-check-not-first", ["cli", "check", "errors"], {"a.ts": BASIC}, ["a.ts", "check"])
add("cli-check-after-option", ["cli", "check", "errors"], {"a.ts": BASIC}, ["--by", "day", "check", "a.ts"])
add("cli-check-alone", ["cli", "check", "errors"], {"a.ts": BASIC}, ["check"])
add("cli-check-bad-option", ["cli", "check", "errors"], {"a.ts": BASIC}, ["check", "--by", "quarter", "a.ts"])
add("cli-check-options-ignored", ["cli", "check"], {"a.ts": BASIC},
    ["check", "--round", "15", "--format", "json", "--project", "NOPE", "a.ts"])
add("cli-check-uppercase-is-file", ["cli", "check", "errors"], {"a.ts": BASIC}, ["CHECK", "a.ts"])

# --- byte order marks and CRLF line endings
BOM = "\ufeff"
add("bom-timesheet", ["bom", "parsing"], {"a.ts": BOM + BASIC}, ["a.ts"])
add("bom-rates", ["bom", "rates"], {"a.ts": BASIC, "rates.csv": BOM + BASE_RATES}, ["a.ts"])
add("bom-holidays", ["bom", "holidays"], {"a.ts": BASIC, "h.txt": BOM + "2026-03-02 Day\n"},
    ["--holidays", "h.txt", "--format", "json", "a.ts"])
add("bom-second-file", ["bom", "multifile"], {"a.ts": BASIC, "b.ts": BOM + ts("2026-03-05 bob GLOBEX 1h")},
    ["a.ts", "b.ts"])
add("bom-comment-first-line", ["bom", "parsing"], {"a.ts": BOM + "# header\n" + BASIC}, ["a.ts"])
add("bom-mid-file", ["bom", "errors"], {"a.ts": BASIC + BOM + "2026-03-05 bob GLOBEX 1h\n"}, ["a.ts"])
add("bom-twice", ["bom", "errors"], {"a.ts": BOM + BOM + BASIC}, ["a.ts"])
add("crlf-timesheet", ["crlf", "parsing"], {"a.ts": BASIC.replace("\n", "\r\n")}, ["--format", "csv", "a.ts"])
add("crlf-rates", ["crlf", "rates"], {"a.ts": BASIC, "rates.csv": BASE_RATES.replace("\n", "\r\n")}, ["a.ts"])
add("crlf-holidays", ["crlf", "holidays"], {"a.ts": BASIC, "h.txt": "2026-03-03\r\n"},
    ["--holidays", "h.txt", "a.ts"])
add("crlf-bom-error-line", ["crlf", "bom", "errors"],
    {"a.ts": BOM + ts("2026-03-02 bob GLOBEX 1h", "", "2026-03-02 bob GLOBEX 1h99m").replace("\n", "\r\n")}, ["a.ts"])
add("crlf-mixed", ["crlf", "parsing"],
    {"a.ts": "2026-03-02 bob GLOBEX 1h\r\n2026-03-03 bob GLOBEX 2h\n2026-03-04 bob GLOBEX 3h  \r\n"},
    ["--by", "day", "a.ts"])
add("crlf-no-final-newline", ["crlf", "parsing"], {"a.ts": "2026-03-02 bob GLOBEX 1h\r\n2026-03-03 bob GLOBEX $5\r"},
    ["--by", "day", "a.ts"])
add("crlf-blank-line-cr-only", ["crlf", "parsing"], {"a.ts": "2026-03-02 bob GLOBEX 1h\r\n\r\n \t\r\n"}, ["a.ts"])

# --- check mode
CLEAN = BASIC
add("check-clean", ["check"], {"a.ts": CLEAN}, ["check", "a.ts"])
add("check-clean-multi", ["check", "multifile"], {"a.ts": CLEAN, "b.ts": EXP}, ["check", "a.ts", "b.ts"])
add("check-empty-file", ["check"], {"a.ts": "# nothing yet\n"}, ["check", "a.ts"])
add("check-samples-draft", ["check"], {"draft.ts": ts(
    "# Draft timesheet, week of 2026-03-16 (not yet checked)",
    "2026-03-16  lee     ACME-WEB   07:30-12:30",
    "2026-03-16  lee     GLOBEX     12:00-13:00  client call",
    "2026-03-16  lee     ACME-WEB   12:45-01:15  release night",
    "2026-03-17  dana.k  GLOBEX     $86.40       train to client",
    "2026-03-17  dana.k  GLOBEX     $86.40       train (entered twice)",
    "2026-03-18  raj     INITECH-2  2h30",
    "2026-03-19  raj     UMBRELLA   3h",
    "2026-03-19  raj     GLOBEX     $-25.00      goodwill credit")}, ["check", "draft.ts"])
MANY_ERRORS = ts(
    "2026-03-02 bob GLOBEX 1h",
    "2026-02-30 bob GLOBEX 1h",
    "2026-03-02 Bob GLOBEX 1h",
    "2026-03-02 bob globex 1h",
    "2026-03-02 bob GLOBEX 25h",
    "2026-03-02 bob GLOBEX 10:00-10:00",
    "2026-03-02 bob NEWCO 1h",
    "2026-03-02 bob GLOBEX",
    "2026-02-30 Bob globex 25h",
    "2026-03-02 bob GLOBEX $4.5",
    "2026-03-02 bob GLOBEX 2h",
)
add("check-many-errors", ["check", "errors"], {"a.ts": MANY_ERRORS}, ["check", "a.ts"])
add("check-errors-two-files", ["check", "errors", "multifile"],
    {"a.ts": MANY_ERRORS, "b.ts": ts("2026-03-03 bob GLOBEX 1h99m", "2026-03-03 bob GLOBEX 1h")},
    ["check", "b.ts", "a.ts"])
add("check-unreadable-middle", ["check", "errors", "multifile"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h", "x"), "c.ts": ts("2026-03-02 bob GLOBEX 1h99m")},
    ["check", "a.ts", "missing.ts", "c.ts"])
add("check-not-utf8", ["check", "errors"], {"a.ts": BASIC, "b.ts": "2026-03-02 bob GLOBEX 1h caf\udce9\n"},
    ["check", "a.ts", "b.ts"])
add("check-rates-missing", ["check", "rates", "errors"],
    {"a.ts": ts("2026-03-02 bob NEWCO 1h", "2026-03-02 bob GLOBEX 1hh")}, ["check", "--rates", "none.csv", "a.ts"])
add("check-rates-bad-header", ["check", "rates", "errors"],
    {"a.ts": ts("2026-03-02 bob NEWCO 1h", "2026-03-02 bob GLOBEX 1hh"),
     "rates.csv": "project,employee,rate,effective\nGLOBEX,*,2026-01-01,90\n"}, ["check", "a.ts"])
add("check-rates-row-errors", ["check", "rates", "errors"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h", "2026-03-02 bob ACME-WEB 1h", "2026-03-02 bob INITECH-2 1h"),
     "rates.csv": "project,employee,effective,rate\nGLOBEX,*,2026-01-01\nACME-WEB,*,2026-01-01,1.234\n"
                  "INITECH-2,*,2026-01-01,95\nINITECH-2,*,2026-01-01,99\nacme,*,2026-01-01,5\n"}, ["check", "a.ts"])
add("check-rates-later-row-loaded", ["check", "rates", "errors"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h", "2026-03-02 bob ACME-WEB 1h"),
     "rates.csv": "project,employee,effective,rate\nGLOBEX,*,2026-13-01,90\nGLOBEX,bob,2026-03-01,90\n"
                  "ACME-WEB,*,2026-03-03,80\n"}, ["check", "a.ts"])
add("check-holidays-errors", ["check", "holidays", "errors"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h99m"), "h.txt": "2026-03-02\nxmas\n# ok\n2026-02-29 leap\n"},
    ["check", "a.ts", "--holidays", "h.txt"])
add("check-holidays-missing", ["check", "holidays", "errors"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h")}, ["check", "--holidays", "nope.txt", "a.ts"])
add("check-order-rates-holidays-files", ["check", "errors", "multifile"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h", "2026-03-02 bob GLOBEX 1h [nb]"), "b.ts": ts("bad line here"),
     "h.txt": "never\n", "rates.csv": BASE_RATES + "GLOBEX,*,2025-07-01,9\n"},
    ["check", "b.ts", "--holidays", "h.txt", "a.ts"])
add("check-one-error-per-line", ["check", "errors"],
    {"a.ts": ts("2026-02-30 Bob globex 1h99m", "2026-03-02 bob NEWCO 25h", "2026-03-02 bob NEWCO 22:00-01:00")},
    ["check", "a.ts"])
add("check-no-rate-second-half", ["check", "errors", "midnight"],
    {"a.ts": ts("2026-02-14 bob INITECH-2 23:00-01:00", "2026-02-15 bob INITECH-2 23:00-01:00"),
     "rates.csv": BASE_RATES.replace("2026-02-15", "2026-02-16")}, ["check", "a.ts"])
add("check-nb-no-rate-ok", ["check", "nb"], {"a.ts": ts("2026-03-02 bob NEWCO 1h [nb]")}, ["check", "a.ts"])
add("check-dup-clock", ["check", "duplicates"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-10:00", "2026-03-02 bob GLOBEX 09:00-10:00 again")}, ["check", "a.ts"])
add("check-dup-duration", ["check", "duplicates"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h", "2026-03-02 bob GLOBEX 1h", "2026-03-02 bob GLOBEX 60m")}, ["check", "a.ts"])
add("check-dup-expense", ["check", "duplicates", "expenses"],
    {"a.ts": ts("2026-03-02 bob GLOBEX $12.00", "2026-03-02 bob GLOBEX $12", "2026-03-02 bob GLOBEX $12.00 taxi")},
    ["check", "a.ts"])
add("check-dup-nb-note", ["check", "duplicates", "nb"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 13:00-14:00", "2026-03-02 bob GLOBEX 13:00-14:00 [nb]")}, ["check", "a.ts"])
add("check-dup-names-first", ["check", "duplicates", "multifile"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 2h"), "b.ts": ts("2026-03-02 bob GLOBEX 2h", "2026-03-02 bob GLOBEX 2h")},
    ["check", "a.ts", "b.ts"])
add("check-dup-different-project", ["check", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-10:00", "2026-03-02 bob ACME-WEB 09:00-10:00")}, ["check", "a.ts"])
add("check-dup-different-employee", ["check", "duplicates"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-10:00", "2026-03-02 chen GLOBEX 09:00-10:00")}, ["check", "a.ts"])
add("check-dup-of-error-line", ["check", "duplicates", "errors"],
    {"a.ts": ts("2026-03-02 bob NEWCO 1h", "2026-03-02 bob NEWCO 1h", "2026-03-02 bob GLOBEX 1h",
                "2026-03-02 bob GLOBEX 1h")}, ["check", "a.ts"])
add("check-dup-whitespace", ["check", "duplicates"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h", "  2026-03-02\tbob   GLOBEX 1h  ")}, ["check", "a.ts"])
add("check-overlap-partial", ["check", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-12:00", "2026-03-02 bob ACME-WEB 11:15-13:00")}, ["check", "a.ts"])
add("check-overlap-full", ["check", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-17:00", "2026-03-02 bob ACME-WEB 10:00-11:30")}, ["check", "a.ts"])
add("check-overlap-earlier-listed-later", ["check", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 10:00-13:00", "2026-03-02 bob ACME-WEB 09:00-12:00")}, ["check", "a.ts"])
add("check-overlap-chain", ["check", "overlap"],
    {"a.ts": ts("2026-03-02 bob ACME-WEB 09:00-12:00", "2026-03-02 bob GLOBEX 10:00-13:00",
                "2026-03-02 bob INITECH-2 11:00-14:00", "2026-03-02 bob GLOBEX 08:00-08:30")}, ["check", "a.ts"])
add("check-overlap-same-start", ["check", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-11:00", "2026-03-02 bob ACME-WEB 09:00-12:00")}, ["check", "a.ts"])
add("check-overlap-midnight", ["check", "overlap", "midnight"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 22:00-02:00", "2026-03-03 bob ACME-WEB 01:00-03:00",
                "2026-03-03 bob ACME-WEB 00:00-00:30")}, ["check", "a.ts"])
add("check-overlap-across-files", ["check", "overlap", "multifile"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 13:00-15:00"), "b.ts": ts("2026-03-02 bob ACME-WEB 12:00-14:00")},
    ["check", "a.ts", "b.ts"])
add("check-overlap-durations-ignored", ["check", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-17:00", "2026-03-02 bob ACME-WEB 8h", "2026-03-02 bob ACME-WEB $5")},
    ["check", "a.ts"])
add("check-overlap-other-employee", ["check", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-17:00", "2026-03-02 chen GLOBEX 10:00-11:00")}, ["check", "a.ts"])
add("check-overlap-skips-error-lines", ["check", "overlap", "errors"],
    {"a.ts": ts("2026-03-02 bob NEWCO 09:00-17:00", "2026-03-02 bob GLOBEX 10:00-11:00")}, ["check", "a.ts"])
add("check-overlap-nb", ["check", "overlap", "nb"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-12:00 [nb]", "2026-03-02 bob GLOBEX 10:00-12:30")}, ["check", "a.ts"])
LONG = ["2026-03-02 bob GLOBEX 06:00-14:00", "2026-03-02 bob ACME-WEB 14:00-22:00"]
add("check-day-exactly-16", ["check", "longday"], {"a.ts": ts(*LONG)}, ["check", "a.ts"])
add("check-day-16-01", ["check", "longday"], {"a.ts": ts(*LONG, "2026-03-02 bob GLOBEX 1m")}, ["check", "a.ts"])
add("check-day-crossing-entry-middle", ["check", "longday"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 10h", "2026-03-02 bob GLOBEX 7h", "2026-03-02 bob GLOBEX 2h")}, ["check", "a.ts"])
add("check-day-input-order", ["check", "longday"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 20:00-23:00", "2026-03-02 bob GLOBEX 03:00-17:00")}, ["check", "a.ts"])
add("check-day-midnight-next-day", ["check", "longday", "midnight"],
    {"a.ts": ts("2026-03-03 bob GLOBEX 06:00-21:30", "2026-03-02 bob ACME-WEB 23:00-02:00")}, ["check", "a.ts"])
add("check-day-midnight-both-days", ["check", "longday", "midnight"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 15h50m", "2026-03-03 bob GLOBEX 15h50m",
                "2026-03-02 bob ACME-WEB 23:30-00:30")}, ["check", "a.ts"])
add("check-day-overlap-reduces", ["check", "longday", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 06:00-20:00", "2026-03-02 bob ACME-WEB 12:00-22:30")}, ["check", "a.ts"])
add("check-day-overlap-still-long", ["check", "longday", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 06:00-20:00", "2026-03-02 bob ACME-WEB 12:00-22:30",
                "2026-03-02 bob ACME-WEB 2h30m")}, ["check", "a.ts"])
add("check-day-nb-counts", ["check", "longday", "nb"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 12h", "2026-03-02 bob GLOBEX 5h [nb]")}, ["check", "a.ts"])
add("check-day-expenses-dont", ["check", "longday", "expenses"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 16h", "2026-03-02 bob GLOBEX $500")}, ["check", "a.ts"])
add("check-day-dup-duration-counts", ["check", "longday", "duplicates"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 9h", "2026-03-02 bob GLOBEX 9h")}, ["check", "a.ts"])
add("check-day-dup-clock-no-credit", ["check", "longday", "duplicates"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 02:00-11:00", "2026-03-02 bob GLOBEX 02:00-11:00",
                "2026-03-02 bob GLOBEX 7h")}, ["check", "a.ts"])
add("check-day-two-employees", ["check", "longday"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 17h", "2026-03-02 chen GLOBEX 16h", "2026-03-02 chen GLOBEX 30m",
                "2026-03-03 bob GLOBEX 24h")}, ["check", "a.ts"])
add("check-day-not-rounded", ["check", "longday", "rounding"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 16h", "2026-03-02 bob GLOBEX 07:00-07:01")}, ["check", "--round", "60", "a.ts"])
add("check-warning-order-same-line", ["check", "longday", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 08:00-23:00", "2026-03-03 bob GLOBEX 15h50m",
                "2026-03-02 bob ACME-WEB 22:00-01:00")}, ["check", "a.ts"])
add("check-warnings-only-status", ["check", "overlap"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-12:00", "2026-03-02 bob GLOBEX 11:00-12:00")}, ["check", "a.ts"])
add("check-one-error-singular", ["check", "errors"], {"a.ts": ts("2026-03-02 bob GLOBEX 1hh")}, ["check", "a.ts"])
add("check-mixed-interleaved", ["check", "errors", "overlap", "duplicates"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 09:00-12:00", "2026-03-02 bob GLOBEX 1h99m",
                "2026-03-02 bob ACME-WEB 11:00-13:00", "2026-03-02 bob GLOBEX 09:00-12:00", "x y"),
     "b.ts": ts("2026-03-02 bob GLOBEX 09:00-12:00", "2026-03-02 Bob GLOBEX 1h")}, ["check", "a.ts", "b.ts"])
add("check-bom-crlf", ["check", "bom", "crlf"],
    {"a.ts": BOM + ts("2026-03-02 bob GLOBEX 1h", "2026-03-02 bob GLOBEX 1h").replace("\n", "\r\n"),
     "rates.csv": BOM + BASE_RATES}, ["check", "a.ts"])
add("check-dashdash", ["check", "cli"], {"--x.ts": ts("2026-03-02 bob GLOBEX 1hx")}, ["check", "--", "--x.ts"])


# --- budgets
BUD = ts(
    "2026-03-02 dana.k ACME-WEB 09:00-12:30",
    "2026-03-03 bob ACME-WEB 4h",
    "2026-03-04 dana.k ACME-WEB 2h",
    "2026-03-05 bob GLOBEX 3h",
    "2026-03-31 bob ACME-WEB 1h",
    "2026-04-01 bob ACME-WEB 1h",
)
for fmt in ("table", "csv", "json"):
    add(f"budget-basic-{fmt}", ["budgets", fmt], {"a.ts": BUD, "b.txt": "ACME-WEB 2026-03 1000\n"},
        ["--budgets", "b.txt", "--format", fmt, "a.ts"])
add("budget-by-employee", ["budgets", "grouping"], {"a.ts": BUD, "b.txt": "ACME-WEB 2026-03 1000\n"},
    ["--budgets", "b.txt", "--by", "employee", "a.ts"])
add("budget-by-day", ["budgets", "grouping"], {"a.ts": BUD, "b.txt": "ACME-WEB 2026-03 1000\n"},
    ["--budgets", "b.txt", "--by", "day", "a.ts"])
add("budget-not-reached-column", ["budgets", "table"], {"a.ts": BUD, "b.txt": "ACME-WEB 2026-03 100000\n"},
    ["--budgets", "b.txt", "a.ts"])
add("budget-empty-file-column", ["budgets", "table"], {"a.ts": BUD, "b.txt": "# none yet\n"},
    ["--budgets", "b.txt", "--by", "month", "a.ts"])
add("budget-exactly-reached", ["budgets"], {"a.ts": ts("2026-03-02 bob GLOBEX 2h", "2026-03-03 bob GLOBEX 1h"),
                                             "b.txt": "GLOBEX 2026-03 175\n"}, ["--budgets", "b.txt", "--by", "day", "a.ts"])
add("budget-zero", ["budgets"], {"a.ts": BUD, "b.txt": "ACME-WEB 2026-03 0\nGLOBEX 2026-03 0.00\n"},
    ["--budgets", "b.txt", "--format", "json", "a.ts"])
add("budget-date-order-not-input", ["budgets", "grouping"],
    {"a.ts": ts("2026-03-20 bob GLOBEX 4h", "2026-03-02 chen GLOBEX 4h", "2026-03-10 dana.k GLOBEX 4h"),
     "b.txt": "GLOBEX  2026-03  500\n"}, ["--budgets", "b.txt", "--by", "employee", "a.ts"])
add("budget-same-day-input-order", ["budgets", "grouping"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 15:00-17:00", "2026-03-02 chen GLOBEX 09:00-11:00"),
     "b.txt": "GLOBEX 2026-03 200\n"}, ["--budgets", "b.txt", "--by", "employee", "--format", "csv", "a.ts"])
add("budget-credit-frees-budget", ["budgets", "expenses"],
    {"a.ts": ts("2026-03-02 bob GLOBEX $600", "2026-03-03 bob GLOBEX $-200 discount", "2026-03-04 bob GLOBEX $300"),
     "b.txt": "GLOBEX 2026-03 700\n"}, ["--budgets", "b.txt", "--by", "day", "a.ts"])
add("budget-credit-when-over", ["budgets", "expenses"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 8h", "2026-03-03 bob GLOBEX $-50", "2026-03-04 bob GLOBEX 1h"),
     "b.txt": "GLOBEX 2026-03 300\n"}, ["--budgets", "b.txt", "--by", "day", "--format", "json", "a.ts"])
add("budget-credit-first", ["budgets", "expenses"],
    {"a.ts": ts("2026-03-01 bob GLOBEX $-100", "2026-03-02 bob GLOBEX 4h"), "b.txt": "GLOBEX 2026-03 200\n"},
    ["--budgets", "b.txt", "--by", "day", "a.ts"])
add("budget-zero-with-credit", ["budgets", "expenses"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h", "2026-03-03 bob GLOBEX $-25", "2026-03-04 bob GLOBEX 1h"),
     "b.txt": "GLOBEX 2026-03 0\n"}, ["--budgets", "b.txt", "--by", "day", "a.ts"])
add("budget-expense-partly-written-off", ["budgets", "expenses"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 2h", "2026-03-02 bob GLOBEX $99.99 hotel"), "b.txt": "GLOBEX 2026-03 200\n"},
    ["--budgets", "b.txt", "a.ts"])
add("budget-midnight-month-boundary", ["budgets", "midnight"],
    {"a.ts": ts("2026-03-31 bob GLOBEX 20:00-04:00"), "b.txt": "GLOBEX 2026-03 200\nGLOBEX 2026-04 100\n"},
    ["--budgets", "b.txt", "--by", "day", "a.ts"])
add("budget-other-month-only", ["budgets"], {"a.ts": BUD, "b.txt": "ACME-WEB 2026-04 50\nACME-WEB 2026-02 1\n"},
    ["--budgets", "b.txt", "--by", "month", "a.ts"])
add("budget-overtime-before-cap", ["budgets", "overtime"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 10h", "2026-03-02 bob GLOBEX 3h"), "b.txt": "GLOBEX 2026-03 1000\n"},
    ["--budgets", "b.txt", "--format", "json", "a.ts"])
add("budget-holiday-before-cap", ["budgets", "holidays"],
    {"a.ts": ts("2026-03-04 bob GLOBEX 4h", "2026-03-05 bob GLOBEX 4h"), "b.txt": "GLOBEX 2026-03 800\n",
     "h.txt": "2026-03-04\n"}, ["--holidays", "h.txt", "--budgets", "b.txt", "--by", "day", "a.ts"])
add("budget-nb-unaffected", ["budgets", "nb"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 3h [nb]", "2026-03-03 bob GLOBEX 3h"), "b.txt": "GLOBEX 2026-03 100\n"},
    ["--budgets", "b.txt", "--by", "day", "--format", "csv", "a.ts"])
add("budget-filter-employee", ["budgets", "filters"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 4h", "2026-03-03 chen GLOBEX 4h"), "b.txt": "GLOBEX 2026-03 500\n"},
    ["--budgets", "b.txt", "--employee", "chen", "a.ts"])
add("budget-filter-from", ["budgets", "filters"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 4h", "2026-03-03 chen GLOBEX 4h"), "b.txt": "GLOBEX 2026-03 500\n"},
    ["--budgets", "b.txt", "--from", "2026-03-03", "--format", "json", "a.ts"])
add("budget-rounding-before-cap", ["budgets", "rounding"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 07:00-07:50", "2026-03-03 bob GLOBEX 07:00-07:20"), "b.txt": "GLOBEX 2026-03 100\n"},
    ["--budgets", "b.txt", "--round", "60", "--by", "day", "a.ts"])
add("budget-sort-by-billed", ["budgets", "sort"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 10h", "2026-03-02 chen ACME-WEB 6h"), "b.txt": "GLOBEX 2026-03 400\n"},
    ["--budgets", "b.txt", "a.ts"])
add("budget-repeated-last-wins", ["budgets", "cli"],
    {"a.ts": BUD, "b.txt": "ACME-WEB 2026-03 1000\n", "c.txt": "ACME-WEB 2026-03 10\n"},
    ["--budgets", "b.txt", "--budgets=c.txt", "a.ts"])
add("budget-bom-crlf", ["budgets", "bom", "crlf"],
    {"a.ts": BUD, "b.txt": "﻿# budgets\r\nACME-WEB\t2026-03\t1000.5\r\n"}, ["--budgets", "b.txt", "a.ts"])
for i, bad in enumerate(["ACME-WEB 2026-03", "ACME-WEB 2026-03 100 extra", "acme 2026-03 100", "ACME-WEB 2026-13 100",
                         "ACME-WEB 2026-3 100", "ACME-WEB 0000-01 100", "ACME-WEB 2026-00 100", "ACME-WEB 2026-03-01 100",
                         "ACME-WEB 2026-03 1.234", "ACME-WEB 2026-03 -5", "ACME-WEB 2026-03 1,000", "ACME-WEB 2026-03 $100"]):
    add(f"budget-error-{i:02d}", ["budgets", "errors"],
        {"a.ts": BUD, "b.txt": "GLOBEX 2026-03 5\n" + bad + "\n"}, ["--budgets", "b.txt", "a.ts"])
add("budget-error-duplicate", ["budgets", "errors"],
    {"a.ts": BUD, "b.txt": "GLOBEX 2026-03 5\nGLOBEX  2026-03  6\n"}, ["--budgets", "b.txt", "a.ts"])
add("budget-missing-file", ["budgets", "errors"], {"a.ts": BUD}, ["--budgets", "nope.txt", "a.ts"])
add("budget-error-after-holidays", ["budgets", "holidays", "errors"],
    {"a.ts": BUD, "b.txt": "x\n", "h.txt": "bad\n"}, ["--budgets", "b.txt", "--holidays", "h.txt", "a.ts"])
add("budget-error-before-timesheet", ["budgets", "errors"],
    {"a.ts": ts("2026-03-02 Bob GLOBEX 1h"), "b.txt": "GLOBEX 2026-3 5\n"}, ["a.ts", "--budgets", "b.txt"])
add("check-budgets-errors", ["check", "budgets", "errors"],
    {"a.ts": ts("2026-03-02 bob GLOBEX 1h99m", "2026-03-02 bob GLOBEX 1h"), "h.txt": "2026-02-30\n",
     "b.txt": "GLOBEX 2026-03 5\nGLOBEX 2026-03 6\nnope\nGLOBEX 2026-04 x\n"},
    ["check", "--budgets", "b.txt", "a.ts", "--holidays", "h.txt"])
add("check-budgets-missing", ["check", "budgets", "errors"], {"a.ts": BASIC}, ["check", "--budgets", "gone.txt", "a.ts"])

# --- check mode: weeks over 60 hours
FIVE_TWELVES = [f"2026-03-0{d} bob GLOBEX 12h" for d in range(2, 7)]
add("check-week-exactly-60", ["check", "longweek"], {"a.ts": ts(*FIVE_TWELVES)}, ["check", "a.ts"])
add("check-week-60-01", ["check", "longweek"], {"a.ts": ts(*FIVE_TWELVES, "2026-03-08 bob GLOBEX 1m")}, ["check", "a.ts"])
add("check-week-date-order", ["check", "longweek"],
    {"a.ts": ts("2026-03-07 bob GLOBEX 1h", *FIVE_TWELVES)}, ["check", "a.ts"])
add("check-week-same-day-input-order", ["check", "longweek"],
    {"a.ts": ts("2026-03-08 bob ACME-WEB 2h", *FIVE_TWELVES[:4], "2026-03-08 bob GLOBEX 13h")}, ["check", "a.ts"])
add("check-week-full-total", ["check", "longweek"],
    {"a.ts": ts(*FIVE_TWELVES, "2026-03-07 bob GLOBEX 30m", "2026-03-08 bob GLOBEX 5h")}, ["check", "a.ts"])
add("check-week-and-day-same-line", ["check", "longweek", "longday"],
    {"a.ts": ts(*[f"2026-03-0{d} bob GLOBEX 11h" for d in range(2, 7)], "2026-03-07 bob GLOBEX 17h")}, ["check", "a.ts"])
add("check-week-midnight-sunday", ["check", "longweek", "midnight"],
    {"a.ts": ts(*FIVE_TWELVES[:4], "2026-03-08 bob GLOBEX 11h", "2026-03-09 bob GLOBEX 12h", "2026-03-10 bob GLOBEX 12h",
                "2026-03-11 bob GLOBEX 12h", "2026-03-12 bob GLOBEX 12h", "2026-03-13 bob GLOBEX 11h",
                "2026-03-08 bob ACME-WEB 22:00-03:00")}, ["check", "a.ts"])
add("check-week-iso-year", ["check", "longweek"],
    {"a.ts": ts(*[f"{d} chen GLOBEX 13h" for d in ("2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31",
                                                     "2027-01-01")])}, ["check", "a.ts"])
add("check-week-overlap-reduces", ["check", "longweek", "overlap"],
    {"a.ts": ts(*FIVE_TWELVES[:4], "2026-03-06 bob GLOBEX 06:00-18:30", "2026-03-06 bob ACME-WEB 08:00-09:00")},
    ["check", "a.ts"])
add("check-week-two-employees", ["check", "longweek"],
    {"a.ts": ts(*FIVE_TWELVES, *[l.replace("bob", "chen").replace("12h", "13h") for l in FIVE_TWELVES])},
    ["check", "a.ts"])
add("check-week-nb-and-durations", ["check", "longweek", "nb"],
    {"a.ts": ts(*FIVE_TWELVES[:4], "2026-03-06 bob GLOBEX 06:00-20:00 [nb]", "2026-03-07 bob GLOBEX $500")},
    ["check", "a.ts"])


# --- night and weekend premiums (staff agreement, undocumented)
NW_RATES = BASE_RATES + "X,*,2026-01-01,100\n"
def nw(case_id, lines, args=("--by", "day", "--format", "csv", "a.ts"), extra=None, tags=()):
    files = {"a.ts": ts(*lines), "rates.csv": NW_RATES}
    files.update(extra or {})
    add(case_id, ["premiums", *tags], files, list(args))
nw("prem-saturday", ["2026-03-07 bob X 2h"])
nw("prem-sunday", ["2026-03-08 bob X 09:00-11:00"])
nw("prem-weekday", ["2026-03-09 bob X 09:00-11:00"])
nw("prem-fri-into-sat", ["2026-03-06 bob X 22:00-02:00"])
nw("prem-sun-into-mon", ["2026-03-08 bob X 20:00-03:00"])
nw("prem-night-full", ["2026-03-03 bob X 23:00-05:00"])
nw("prem-night-exactly-half", ["2026-03-03 bob X 21:00-23:00"])
nw("prem-night-just-under-half", ["2026-03-03 bob X 20:59-23:00"])
nw("prem-night-just-over-half", ["2026-03-03 bob X 21:01-23:00"])
nw("prem-night-morning-half", ["2026-03-03 bob X 05:00-07:00"])
nw("prem-night-morning-under", ["2026-03-03 bob X 04:59-07:01"])
nw("prem-night-morning-two-thirds", ["2026-03-03 bob X 04:00-07:00"])
nw("prem-night-after-six", ["2026-03-03 bob X 06:00-08:00"])
nw("prem-night-two-minutes", ["2026-03-03 bob X 21:59-22:01"])
nw("prem-night-long-shift-half", ["2026-03-03 bob X 18:00-02:00"])
nw("prem-night-long-shift-under", ["2026-03-03 bob X 17:59-02:00"])
nw("prem-night-sixteen-hours", ["2026-03-03 bob X 16:00-08:00"])
nw("prem-night-over-sixteen", ["2026-03-03 bob X 15:59-08:00"])
nw("prem-night-very-long-evening", ["2026-03-03 bob X 14:00-08:00"])
nw("prem-night-very-long-morning", ["2026-03-03 bob X 20:00-14:00"])
nw("prem-night-ends-midnight", ["2026-03-03 bob X 20:00-00:00"])
nw("prem-night-duration-none", ["2026-03-03 bob X 6h night shift"])
nw("prem-weekend-duration", ["2026-03-07 bob X 6h", "2026-03-08 bob X 30m"])
nw("prem-night-as-written-overlap", ["2026-03-03 bob X 20:00-00:30", "2026-03-03 bob X 21:00-01:00"])
nw("prem-night-overlap-day-left", ["2026-03-03 bob X 22:00-02:00", "2026-03-03 bob X 23:00-07:30"])
nw("prem-night-written-not-credited", ["2026-03-03 bob X 21:00-05:00", "2026-03-03 bob Y 22:00-09:00"],
   extra={"rates.csv": NW_RATES + "Y,*,2026-01-01,40\n"}, args=("--by", "project", "--format", "csv", "a.ts"))
nw("prem-night-credited-not-written", ["2026-03-03 bob X 18:00-23:00", "2026-03-03 bob Y 18:00-01:00"],
   extra={"rates.csv": NW_RATES + "Y,*,2026-01-01,40\n"}, args=("--by", "project", "--format", "csv", "a.ts"))
nw("prem-night-overtime", ["2026-03-03 bob X 08:00-16:00", "2026-03-03 bob X 21:00-23:30"],
   ("--format", "json", "a.ts"))
nw("prem-night-double", ["2026-03-03 bob X 06:00-18:00", "2026-03-03 bob X 21:30-23:30"], ("--format", "json", "a.ts"))
nw("prem-weekend-overtime", ["2026-03-07 bob X 10h"], ("--format", "json", "a.ts"))
nw("prem-weekend-night-stack", ["2026-03-07 bob X 22:00-23:00", "2026-03-08 bob X 01:00-03:00"])
nw("prem-holiday-overrides", ["2026-03-07 bob X 22:00-23:30", "2026-03-04 bob X 23:00-01:00"],
   ("--holidays", "h.txt", "--by", "day", "--format", "csv", "a.ts"), {"h.txt": "2026-03-07\n2026-03-04\n"})
nw("prem-holiday-weekday-night-next", ["2026-03-03 bob X 22:00-02:00"],
   ("--holidays", "h.txt", "--by", "day", "a.ts"), {"h.txt": "2026-03-04\n"})
nw("prem-nb-night", ["2026-03-03 bob X 22:00-02:00 [nb]", "2026-03-07 bob X 1h [nb]"])
nw("prem-expense-weekend", ["2026-03-07 bob X $50.00", "2026-03-07 bob X 1h"])
nw("prem-rounding", ["2026-03-07 bob X 07:00-07:40", "2026-03-03 bob X 22:10-22:50"], ("--round", "60", "--by", "day", "a.ts"))
nw("prem-weekly-limit-unchanged", [f"2026-03-0{d} bob X 22:00-07:00" for d in range(2, 9)], ("--format", "json", "a.ts"))
nw("prem-budget-after", ["2026-03-07 bob X 4h", "2026-03-09 bob X 4h"],
   ("--budgets", "b.txt", "--by", "day", "a.ts"), {"b.txt": "X 2026-03 700\n"})
nw("prem-filter-from", ["2026-03-06 bob X 22:00-02:00"], ("--from", "2026-03-07", "a.ts"))
nw("prem-by-employee-table", ["2026-03-07 bob X 2h", "2026-03-03 chen X 23:00-01:00", "2026-03-03 dana.k X 2h"],
   ("--by", "employee", "a.ts"))


# ----------------------------------------------------------------------------
# Random cases: realistic timesheets with random option combinations, some
# with one injected fault.
# ----------------------------------------------------------------------------

EMPLOYEES = ["alice", "bob", "chen", "dana.k", "eli-r", "f_ito", "raj", "lee"]
PROJECTS = ["ACME-WEB", "GLOBEX", "INITECH-2", "UMBRELLA", "HOOLI", "X1"]
RATE_VALUES = ["120.00", "87.50", "95", "110.25", "150", "62.40", "199.99", "45.1", "1000", "133.33",
               "72.5", "2500.75", "0", "18.05"]
NOTES = ["standup", "code review", "deploy", "on-call", "support #412", "design", "client call",
         "migration", "hotfix", "[nb]", "training [nb]", "1:1", "x"]
WINDOWS = ["2026-03-02", "2026-12-24", "2028-02-24", "2026-06-26", "2025-12-29", "2026-01-26"]


def fmt_time(minutes):
    return "%02d:%02d" % (minutes // 60, minutes % 60)


def random_span(rng):
    kind = rng.random()
    if kind < 0.12:
        h, m = rng.randint(0, 6), rng.randint(0, 59)
        if h == 0 and m == 0:
            m = 30
        return rng.choice([f"{h}h{m}m" if h else f"{m}m", f"{h * 60 + m}m", f"{h}h" if h else f"{m}m"])
    if kind < 0.27:  # crosses midnight (or ends exactly at 00:00)
        start = rng.randint(19 * 60, 23 * 60 + 55)
        end = rng.choice([0, rng.randint(1, 4 * 60)])
        return f"{fmt_time(start)}-{fmt_time(end)}"
    start = rng.randint(6 * 60, 18 * 60)
    length = rng.choice([rng.randint(1, 60), rng.randint(30, 300), rng.randint(200, 600)])
    end = min(start + length, 23 * 60 + 59)
    return f"{fmt_time(start)}-{fmt_time(end)}"


def random_expense(rng):
    cents = rng.choice([rng.randint(1, 99), rng.randint(100, 20000), rng.randint(20000, 300000)])
    sign = "-" if rng.random() < 0.25 else ""
    if cents % 100 == 0 and rng.random() < 0.5:
        return f"${sign}{cents // 100}"
    if rng.random() < 0.05:
        return f"${sign}00{cents // 100}.{cents % 100:02d}"
    return f"${sign}{cents // 100}.{cents % 100:02d}"


def random_case(seed):
    rng = random.Random(seed)
    start = datetime.date.fromisoformat(rng.choice(WINDOWS))
    span_days = rng.choice([3, 6, 12, 40])
    employees = rng.sample(EMPLOYEES, rng.randint(1, 4))
    projects = rng.sample(PROJECTS, rng.randint(1, 4))

    rates = ["project,employee,effective,rate"]
    used = set()

    def rate_row(project, who, day):
        if (project, who, day) in used:
            return
        used.add((project, who, day))
        rates.append(f"{project},{who},{day.isoformat()},{rng.choice(RATE_VALUES)}")

    for project in projects:
        rate_row(project, "*", start - datetime.timedelta(days=rng.randint(0, 400)))
        if rng.random() < 0.5:
            rate_row(project, "*", start + datetime.timedelta(days=rng.randint(1, span_days)))
        for who in employees:
            if rng.random() < 0.3:
                rate_row(project, who, start + datetime.timedelta(days=rng.randint(-30, span_days)))
    header, body = rates[0], rates[1:]
    rng.shuffle(body)
    rates = [header] + body

    entries = []
    if rng.random() < 0.35:  # a heavy week for one employee, to exercise the weekly limit
        heavy = rng.choice(employees)
        monday = start + datetime.timedelta(days=(7 - start.weekday()) % 7)
        for offset in rng.sample(range(7), rng.randint(5, 7)):
            day = monday + datetime.timedelta(days=offset)
            for _ in range(rng.randint(1, 3)):
                begin = rng.randint(5 * 60, 15 * 60)
                end = min(begin + rng.randint(120, 600), 23 * 60 + 59)
                entries.append((day, heavy, rng.choice(projects), f"{fmt_time(begin)}-{fmt_time(end)}", ""))
    for _ in range(rng.randint(3, 28)):
        day = start + datetime.timedelta(days=rng.randint(0, span_days))
        employee = rng.choice(employees)
        if rng.random() < 0.3 and entries:  # pile onto an existing day to trigger overtime
            day, employee = entries[rng.randrange(len(entries))][:2]
        project = rng.choice(projects)
        note = rng.choice(NOTES) if rng.random() < 0.6 else ""
        span = random_expense(rng) if rng.random() < 0.12 else random_span(rng)
        entries.append((day, employee, project, span, note))

    lines = []
    for day, employee, project, span, note in entries:
        if rng.random() < 0.06:
            lines.append(rng.choice(["", "# " + rng.choice(NOTES), "   # break"]))
        sep = rng.choice([" ", "  ", "\t", "   "])
        lines.append(sep.join(x for x in (day.isoformat(), employee, project, span, note) if x))

    args = []
    if rng.random() < 0.8:
        args += ["--by", rng.choice(["project", "employee", "day", "week", "month"])]
    if rng.random() < 0.35:
        args += ["--sort", rng.choice(["amount", "hours", "key"])]
    if rng.random() < 0.5:
        args += ["--round", rng.choice(["5", "6", "10", "15", "30", "7", "60", "1"])]
    args += ["--format", rng.choice(["table", "table", "csv", "json"])]
    if rng.random() < 0.3:
        args += ["--from", (start + datetime.timedelta(days=rng.randint(0, span_days))).isoformat()]
    if rng.random() < 0.3:
        args += ["--to", (start + datetime.timedelta(days=rng.randint(0, span_days + 1))).isoformat()]
    if rng.random() < 0.15:
        args += ["--project", rng.choice(projects)]
        if rng.random() < 0.4:
            args += ["--project", rng.choice(projects + ["NOPE"])]
    if rng.random() < 0.15:
        args += ["--employee", rng.choice(employees)]
        if rng.random() < 0.4:
            args += ["--employee", rng.choice(employees)]

    tags = ["random"]
    if any(e[3].startswith("$") for e in entries):
        tags.append("expenses")
    files = {}
    names = ["sheet.ts"]
    if rng.random() < 0.25 and len(lines) > 2:
        cut = rng.randint(1, len(lines) - 1)
        files["sheet.ts"], files["more.ts"] = ts(*lines[:cut]), ts(*lines[cut:])
        names.append("more.ts")
        tags.append("multifile")
    else:
        files["sheet.ts"] = ts(*lines)
    rates_name = "rates.csv"
    if rng.random() < 0.15:
        rates_name = "cfg/rates-2026.csv"
        args += ["--rates", rates_name]
    files[rates_name] = "\n".join(rates) + "\n"

    if rng.random() < 0.25:
        budget_lines = ["# budgets"]
        for project in rng.sample(projects, rng.randint(1, len(projects))):
            month = start + datetime.timedelta(days=rng.choice([0, 0, span_days]))
            amount = rng.choice([0, 40, 250, 800, 1500, 4000, 12000]) * 100 + rng.choice([0, 0, rng.randint(1, 99)])
            line = f"{project} {month.year:04d}-{month.month:02d} {amount // 100}"
            if amount % 100:
                line += f".{amount % 100:02d}"
            if line.split()[:2] not in [l.split()[:2] for l in budget_lines[1:]]:
                budget_lines.append(line)
        files["budgets.txt"] = "\n".join(budget_lines) + "\n"
        args += ["--budgets", "budgets.txt"]
        tags.append("budgets")

    days = sorted({e[0] for e in entries})
    if rng.random() < 0.3 and days:
        holidays = ["# company holidays"] + [
            f"{d.isoformat()}  {rng.choice(['Holiday', 'Founders Day', 'Closure', ''])}".rstrip()
            for d in rng.sample(days, min(len(days), rng.randint(1, 3)))]
        files["holidays.txt"] = "\n".join(holidays) + "\n"
        args += ["--holidays", "holidays.txt"]
        tags.append("holidays")

    if rng.random() < 0.25:
        tags.append("errors")
        inject_fault(rng, files, names, rates_name)

    for name in list(files):
        if rng.random() < 0.08:
            files[name] = "\ufeff" + files[name]
            tags.append("bom")
        if rng.random() < 0.1:
            files[name] = files[name].replace("\n", "\r\n")
            tags.append("crlf")

    # options as "--k=v" sometimes, and scattered among the file names, or all
    # before a "--" that ends the options
    tokens = []
    i = 0
    while i < len(args):
        if rng.random() < 0.3:
            tokens.append([f"{args[i]}={args[i + 1]}"])
        else:
            tokens.append([args[i], args[i + 1]])
        i += 2
    if rng.random() < 0.1:
        tokens.append(["--"])
        tokens.extend([name] for name in names)
        tags.append("cli")
    else:
        for name in names:
            tokens.insert(rng.randint(0, len(tokens)), [name])
    return {"id": f"random-{seed:03d}", "tags": sorted(set(tags), key=tags.index), "files": files,
            "args": [t for group in tokens for t in group]}


FAULTS = {
    "date": ["2026-02-29", "2026-04-31", "2026-1-05", "20260105"],
    "employee": ["Bob", "_x", "9lee", "dana k"],
    "project": ["acme", "ACME_WEB", "X.1", "-X"],
    "span": ["9:00-10:00", "10:00-24:00", "08:61-09:00", "1h99m", "30h", "2.5h", "1h-", "10:00",
             "$4.5", "$", "$1,000", "$+5"],
    "empty": ["10:00-10:00", "0m", "0h", "0h0m", "$0", "$-0.00"],
}


def inject_fault(rng, files, names, rates_name):
    kind = rng.choice(["timesheet", "timesheet", "timesheet", "rates", "no-rate"])
    if kind == "rates":
        lines = files[rates_name].rstrip("\n").split("\n")
        pos = rng.randint(1, len(lines))
        bad = rng.choice(["GLOBEX,*,2026-01-01", "GLOBEX,*,2026-01-01,9.999", "Globex,*,2026-01-01,9",
                          "GLOBEX,*,2026-13-01,9", "GLOBEX,Bob,2026-01-01,9", lines[-1] if len(lines) > 1 else "X,*,x,1"])
        lines.insert(pos, bad)
        files[rates_name] = "\n".join(lines) + "\n"
        return
    name = rng.choice(names)
    lines = files[name].rstrip("\n").split("\n")
    pos = rng.randint(0, len(lines))
    date = "2026-03-02"
    if kind == "no-rate":
        lines.insert(pos, f"{date} bob NORATE-{rng.randint(1, 9)} 1h")
    else:
        fields = [date, "bob", "GLOBEX", "1h"]
        which = rng.choice(list(FAULTS))
        index = {"date": 0, "employee": 1, "project": 2, "span": 3, "empty": 3}[which]
        fields[index] = rng.choice(FAULTS[which])
        if rng.random() < 0.15:
            fields = fields[:3]
        lines.insert(pos, " ".join(fields))
    files[name] = "\n".join(lines) + "\n"


def random_check_case(seed):
    """A random timesheet set checked with `tally check`: several faults,
    repeated lines, long days, sometimes a broken rates or holidays file."""
    rng = random.Random(10_000 + seed)
    case = random_case(10_000 + seed)
    files = case["files"]
    names = [n for n in files if n.endswith(".ts")]
    rates_name = next(n for n in files if n.endswith(".csv"))
    tags = ["check"] + [t for t in case["tags"] if t not in ("random", "errors")]

    def edit(name, change):
        text = files[name]
        bom = text.startswith("\ufeff")
        crlf = "\r\n" in text
        lines = text.lstrip("\ufeff").replace("\r\n", "\n").rstrip("\n").split("\n")
        change(lines)
        out = "\n".join(lines) + "\n"
        files[name] = ("\ufeff" if bom else "") + (out.replace("\n", "\r\n") if crlf else out)

    def entry_lines(lines):
        return [i for i, l in enumerate(lines) if l.strip() and not l.strip().startswith("#")]

    for _ in range(rng.randint(0, 3)):  # repeated lines, sometimes with another note
        name = rng.choice(names)

        def repeat(lines):
            pool = entry_lines(lines)
            if pool:
                line = lines[rng.choice(pool)]
                fields = line.split()[:4]
                note = rng.choice(["", "", "again", "[nb]", "copy [nb]"])
                lines.insert(rng.randint(0, len(lines)), " ".join(fields + ([note] if note else [])))
        edit(name, repeat)
        tags.append("duplicates")
    if rng.random() < 0.45:  # a long day for one employee
        name = rng.choice(names)

        def long_day(lines):
            pool = entry_lines(lines)
            if not pool:
                return
            fields = lines[rng.choice(pool)].split()
            date, who = fields[0], fields[1]
            project = rng.choice([l.split()[2] for l in (lines[i] for i in pool)])
            for _ in range(rng.randint(2, 4)):
                if rng.random() < 0.5:
                    span = f"{rng.randint(3, 9)}h{rng.choice(['', '30m', '15m', '1m'])}"
                else:
                    begin = rng.randint(0, 20 * 60)
                    span = f"{fmt_time(begin)}-{fmt_time((begin + rng.randint(60, 600)) % 1440)}"
                lines.insert(rng.randint(0, len(lines)), f"{date} {who} {project} {span}")
        edit(name, long_day)
        tags.append("longday")
    for _ in range(rng.choice([0, 0, 0, 1, 2, 3])):
        inject_fault(rng, files, names, rates_name)
        tags.append("errors")
    args = [a for a in case["args"] if a != "--"]
    roll = rng.random()
    if roll < 0.05:
        files[rates_name] = files[rates_name].replace("project,employee,effective,rate", "project,employee,rate", 1)
        tags.append("rates")
    elif roll < 0.09:
        del files[rates_name]
        tags.append("rates")
    if rng.random() < 0.15:
        files["hol.txt"] = "# holidays\n2026-03-04\n" + rng.choice(["2026-02-30 bad\n", "x\n", "\n"]) + "2026-12-25 Xmas\n"
        args += ["--holidays", "hol.txt"]
        tags.append("holidays")
    if "budgets.txt" in files and rng.random() < 0.4:
        files["budgets.txt"] += rng.choice(["GLOBEX 2026-13 5\n", "x\n", "ACME-WEB 2026-03 1.234\n", "acme 2026-03 1\n"])
        tags.append("errors")
    if rng.random() < 0.08:
        args.insert(rng.randint(0, len(args)), "gone.ts")
    return {"id": f"random-check-{seed:03d}", "tags": sorted(set(tags), key=tags.index), "files": files,
            "args": ["check"] + args}


for seed in range(200):
    cases.append(random_case(seed))
for seed in range(150):
    cases.append(random_check_case(seed))

ids = [c["id"] for c in cases]
assert len(ids) == len(set(ids)), "duplicate case ids"
OUT.write_text(json.dumps(cases, indent=1) + "\n")
print(f"wrote {len(cases)} cases to {OUT}")
