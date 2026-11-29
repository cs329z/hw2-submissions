#!/usr/bin/env python3
# Reference implementation of `tally`, the timesheet billing report tool.
#
# The Dockerfile compiles this file into the native executable /app/bin/tally
# (Cython --embed), so the agent sees only the binary and MANUAL.md. The same
# source is the oracle solution (solution/tally.py).

import datetime
import json
import re
import sys

DATE_RE = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")
EMPLOYEE_RE = re.compile(r"[a-z][a-z0-9._-]*")
PROJECT_RE = re.compile(r"[A-Z][A-Z0-9-]*")
TIMED_RE = re.compile(r"([0-9]{2}):([0-9]{2})-([0-9]{2}):([0-9]{2})")
DURATION_RE = re.compile(r"(?:([0-9]+)h)?(?:([0-9]+)m)?")
EXPENSE_RE = re.compile(r"\$(-?)([0-9]+)(?:\.([0-9]{2}))?")
RATE_RE = re.compile(r"([0-9]+)(?:\.([0-9]{1,2}))?")
MONTH_RE = re.compile(r"([0-9]{4})-([0-9]{2})")
ROUND_RE = re.compile(r"[0-9]+")
BLANKS_RE = re.compile(r"[ \t]+")

RATES_HEADER = "project,employee,effective,rate"
GROUP_KEYS = ("project", "employee", "day", "week", "month")
SORT_KEYS = ("amount", "hours", "key")
FORMATS = ("table", "csv", "json")
VALUE_OPTIONS = (
    "rates", "holidays", "budgets", "round", "by", "sort", "from", "to", "project", "employee",
    "format",
)
LIST_OPTIONS = ("project", "employee")

DAY_MINUTES = 1440
DAILY_REGULAR_MINUTES = 480  # first 8 hours of a day: regular
DAILY_OVERTIME_MINUTES = 720  # hours 8-12: overtime (1.5x); beyond: double time (2x)
WEEKLY_REGULAR_MINUTES = 2400  # regular time beyond 40 hours in an ISO week: overtime
LONG_DAY_MINUTES = 960  # check mode warns about days with more than 16 hours
LONG_WEEK_MINUTES = 3600  # ... and about ISO weeks with more than 60 hours
NIGHT_START, NIGHT_END = 22 * 60, 6 * 60  # night is 22:00-06:00


class TallyError(Exception):
    def __init__(self, message, status=2):
        super().__init__(message)
        self.message = message
        self.status = status


class Problems:
    """Report mode stops at the first error; check mode collects every error
    and warning, each tagged with where it belongs in the listing."""

    def __init__(self, collect):
        self.collect = collect
        self.listed = []  # (file rank, line, kind, sequence, message)
        self.errors = 0
        self.warnings = 0

    def error(self, rank, line, message):
        if not self.collect:
            raise TallyError(message)
        self.errors += 1
        self.listed.append((rank, line, 0, len(self.listed), message))

    def warning(self, rank, line, message):
        self.warnings += 1
        self.listed.append((rank, line, 1, len(self.listed), message))


class Entry:
    def __init__(self, index, source, employee, project, billable, pieces, interval, expense):
        self.index = index
        self.source = source  # (path, line number, file rank, (DATE, EMPLOYEE, PROJECT, SPAN))
        self.employee = employee
        self.project = project
        self.billable = billable
        self.pieces = pieces  # [(date, minutes)] as written, before overlaps
        self.interval = interval  # (start, end) in absolute minutes; None for durations
        self.expense = expense  # cents for an expense entry, else None
        # Staff agreement: a clock range is a night shift when at least half
        # of its time as written falls between 22:00 and 06:00.
        self.night = False
        if interval is not None:
            start, end = interval
            dark = sum(1 for m in range(start, end) if m % DAY_MINUTES >= NIGHT_START or m % DAY_MINUTES < NIGHT_END)
            self.night = 2 * dark >= end - start


class Segment:
    def __init__(self, date, employee, project, minutes, billable, rate, expense=None, night=False):
        self.date = date
        self.night = night
        self.employee = employee
        self.project = project
        self.minutes = minutes
        self.billable = billable
        self.rate = rate
        self.expense = expense
        self.regular = 0
        self.overtime = 0
        self.double = 0
        self.holiday = 0
        self.amount = 0
        self.written_off = 0


def div_half_up(numerator, denominator):
    """Integer division rounding halves up (all values are non-negative)."""
    quotient, remainder = divmod(numerator, denominator)
    if 2 * remainder >= denominator:
        quotient += 1
    return quotient


def parse_date(text):
    m = DATE_RE.fullmatch(text)
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def read_lines(path):
    """The file's lines, without a leading byte order mark or the CR of CRLF."""
    try:
        with open(path, "rb") as handle:
            text = handle.read().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        raise TallyError("cannot read '%s'" % path)
    if text.startswith("\ufeff"):
        text = text[1:]
    return [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]


def split_fields(line):
    stripped = line.strip(" \t")
    return BLANKS_RE.split(stripped) if stripped else []


# ---------------------------------------------------------------- command line


def parse_command_line(argv):
    mode = "report"
    if argv and argv[0] == "check":
        mode = "check"
        argv = argv[1:]
    options = {
        "rates": "rates.csv",
        "holidays": None,
        "budgets": None,
        "round": 1,
        "by": "project",
        "sort": None,
        "from": None,
        "to": None,
        "project": [],
        "employee": [],
        "format": "table",
    }
    files = []
    only_files = False
    i = 0
    while i < len(argv):
        arg = argv[i]
        if only_files or not arg.startswith("--"):
            files.append(arg)
            i += 1
            continue
        if arg == "--":
            only_files = True
            i += 1
            continue
        name, has_equals, value = arg[2:].partition("=")
        if name not in VALUE_OPTIONS:
            raise TallyError("unknown option '--%s'" % name)
        if not has_equals:
            if i + 1 >= len(argv):
                raise TallyError("option '--%s' requires a value" % name)
            i += 1
            value = argv[i]
        value = check_option(name, value)
        if name in LIST_OPTIONS:
            options[name].append(value)
        else:
            options[name] = value
        i += 1
    if not files:
        raise TallyError("no input files")
    return mode, options, files


def check_option(name, value):
    bad = TallyError("invalid value for --%s: '%s'" % (name, value))
    if name == "round":
        if not ROUND_RE.fullmatch(value) or not 1 <= int(value) <= 60:
            raise bad
        return int(value)
    if name == "by" and value not in GROUP_KEYS:
        raise bad
    if name == "sort" and value not in SORT_KEYS:
        raise bad
    if name == "format" and value not in FORMATS:
        raise bad
    if name in ("from", "to"):
        date = parse_date(value)
        if date is None:
            raise bad
        return date
    return value


# ------------------------------------------------------------- rates, holidays

RATES_RANK = 0
HOLIDAYS_RANK = 1
BUDGETS_RANK = 2


def load_rates(path, problems):
    """Return {(project, employee): {effective: cents}}, or None when the file
    is unusable (unreadable or bad header) and rates cannot be checked."""
    try:
        lines = read_lines(path)
    except TallyError as exc:
        problems.error(RATES_RANK, 0, exc.message)
        return None
    if lines[0] != RATES_HEADER:
        problems.error(RATES_RANK, 1, "%s:1: bad header" % path)
        return None
    rates = {}
    for number, line in enumerate(lines[1:], start=2):
        if line.strip(" \t") == "":
            continue
        where = "%s:%d: " % (path, number)
        fields = line.split(",")
        if len(fields) != 4:
            problems.error(RATES_RANK, number, where + "expected 4 fields")
            continue
        project, employee, effective_text, rate_text = fields
        if not PROJECT_RE.fullmatch(project):
            problems.error(RATES_RANK, number, where + "invalid project '%s'" % project)
            continue
        if employee != "*" and not EMPLOYEE_RE.fullmatch(employee):
            problems.error(RATES_RANK, number, where + "invalid employee '%s'" % employee)
            continue
        effective = parse_date(effective_text)
        if effective is None:
            problems.error(RATES_RANK, number, where + "invalid date '%s'" % effective_text)
            continue
        cents = parse_cents(rate_text)
        if cents is None:
            problems.error(RATES_RANK, number, where + "invalid rate '%s'" % rate_text)
            continue
        table = rates.setdefault((project, employee), {})
        if effective in table:
            problems.error(
                RATES_RANK,
                number,
                where + "duplicate rate for %s/%s on %s" % (project, employee, effective.isoformat()),
            )
            continue
        table[effective] = cents
    return rates


def load_holidays(path, problems):
    holidays = set()
    try:
        lines = read_lines(path)
    except TallyError as exc:
        problems.error(HOLIDAYS_RANK, 0, exc.message)
        return holidays
    for number, line in enumerate(lines, start=1):
        fields = split_fields(line)
        if not fields or fields[0].startswith("#"):
            continue
        date = parse_date(fields[0])
        if date is None:
            problems.error(HOLIDAYS_RANK, number, "%s:%d: invalid date '%s'" % (path, number, fields[0]))
            continue
        holidays.add(date)
    return holidays


def parse_cents(text):
    m = RATE_RE.fullmatch(text)
    if not m:
        return None
    return int(m.group(1)) * 100 + int((m.group(2) or "0").ljust(2, "0"))


def load_budgets(path, problems):
    """Return {(project, (year, month)): cents}."""
    budgets = {}
    try:
        lines = read_lines(path)
    except TallyError as exc:
        problems.error(BUDGETS_RANK, 0, exc.message)
        return budgets
    for number, line in enumerate(lines, start=1):
        fields = split_fields(line)
        if not fields or fields[0].startswith("#"):
            continue
        where = "%s:%d: " % (path, number)
        if len(fields) != 3:
            problems.error(BUDGETS_RANK, number, where + "expected PROJECT MONTH AMOUNT")
            continue
        project, month_text, amount_text = fields
        if not PROJECT_RE.fullmatch(project):
            problems.error(BUDGETS_RANK, number, where + "invalid project '%s'" % project)
            continue
        m = MONTH_RE.fullmatch(month_text)
        if not m or int(m.group(1)) < 1 or not 1 <= int(m.group(2)) <= 12:
            problems.error(BUDGETS_RANK, number, where + "invalid month '%s'" % month_text)
            continue
        cents = parse_cents(amount_text)
        if cents is None:
            problems.error(BUDGETS_RANK, number, where + "invalid amount '%s'" % amount_text)
            continue
        key = (project, (int(m.group(1)), int(m.group(2))))
        if key in budgets:
            problems.error(BUDGETS_RANK, number, where + "duplicate budget for %s in %s" % (project, month_text))
            continue
        budgets[key] = cents
    return budgets


def find_rate(rates, project, employee, date):
    # An employee-specific rate in effect beats the project default ("*").
    for who in (employee, "*"):
        table = rates.get((project, who), {})
        effective = [d for d in table if d <= date]
        if effective:
            return table[max(effective)]
    return None


# ------------------------------------------------------------------ timesheets


def parse_span(span, date):
    """Return ([(date, minutes), ...], interval, expense) for a span, or raise
    ValueError(message). interval is (start, end) in absolute minutes for a
    clock range, else None; expense is the amount in cents for an expense."""
    m = TIMED_RE.fullmatch(span)
    if m:
        sh, sm, eh, em = (int(g) for g in m.groups())
        if sh > 23 or eh > 23 or sm > 59 or em > 59:
            raise ValueError("invalid span '%s'" % span)
        start, end = sh * 60 + sm, eh * 60 + em
        if start == end:
            raise ValueError("empty span '%s'" % span)
        base = date.toordinal() * DAY_MINUTES
        if end > start:
            return [(date, end - start)], (base + start, base + end), None
        if end == 0:
            return [(date, DAY_MINUTES - start)], (base + start, base + DAY_MINUTES), None
        pieces = [(date, DAY_MINUTES - start), (date + datetime.timedelta(days=1), end)]
        return pieces, (base + start, base + DAY_MINUTES + end), None
    m = EXPENSE_RE.fullmatch(span)
    if m:
        cents = int(m.group(2)) * 100 + int(m.group(3) or "0")
        if cents == 0:
            raise ValueError("empty span '%s'" % span)
        return [(date, 0)], None, -cents if m.group(1) else cents
    m = DURATION_RE.fullmatch(span)
    if not m or (m.group(1) is None and m.group(2) is None):
        raise ValueError("invalid span '%s'" % span)
    hours = int(m.group(1) or "0")
    minutes = int(m.group(2) or "0")
    if m.group(1) is not None and m.group(2) is not None and minutes >= 60:
        raise ValueError("invalid span '%s'" % span)
    total = hours * 60 + minutes
    if total == 0:
        raise ValueError("empty span '%s'" % span)
    if total > DAY_MINUTES:
        raise ValueError("invalid span '%s'" % span)
    return [(date, total)], None, None


def load_timesheet(path, rank, rates, entries, problems):
    try:
        lines = read_lines(path)
    except TallyError as exc:
        problems.error(rank, 0, exc.message)
        return
    for number, line in enumerate(lines, start=1):
        fields = split_fields(line)
        if not fields or fields[0].startswith("#"):
            continue
        where = "%s:%d: " % (path, number)
        if len(fields) < 4:
            problems.error(rank, number, where + "expected DATE EMPLOYEE PROJECT SPAN")
            continue
        date_text, employee, project, span = fields[:4]
        date = parse_date(date_text)
        if date is None:
            problems.error(rank, number, where + "invalid date '%s'" % date_text)
            continue
        if not EMPLOYEE_RE.fullmatch(employee):
            problems.error(rank, number, where + "invalid employee '%s'" % employee)
            continue
        if not PROJECT_RE.fullmatch(project):
            problems.error(rank, number, where + "invalid project '%s'" % project)
            continue
        try:
            pieces, interval, expense = parse_span(span, date)
        except ValueError as exc:
            problems.error(rank, number, where + str(exc))
            continue
        billable = "[nb]" not in fields[4:]
        missing = None
        if billable and expense is None and rates is not None:
            for segment_date, _ in pieces:
                if find_rate(rates, project, employee, segment_date) is None:
                    missing = segment_date
                    break
        if missing is not None:
            problems.error(
                rank, number, where + "no rate for %s/%s on %s" % (project, employee, missing.isoformat())
            )
            continue
        source = (path, number, rank, (date_text, employee, project, span))
        entries.append(Entry(len(entries), source, employee, project, billable, pieces, interval, expense))


def resolve_overlaps(entries):
    # Each minute of an employee's clock time belongs to the entry that started
    # earliest (ties: input order). Earlier-starting entries cover a prefix of
    # a later entry, so trimming only ever moves an entry's start forward.
    timelines = {}
    for entry in entries:
        if entry.interval is not None:
            timelines.setdefault(entry.employee, []).append(entry)
    for timeline in timelines.values():
        timeline.sort(key=lambda e: (e.interval[0], e.index))
        covered = None
        for entry in timeline:
            start, end = entry.interval
            if covered is not None:
                entry.interval = (min(max(start, covered), end), end)
                covered = max(covered, end)
            else:
                covered = end


def credited_pieces(entry):
    """[(date, minutes)] of the entry's time after overlaps, split at midnight."""
    if entry.interval is None:
        return entry.pieces
    start, end = entry.interval
    pieces = []
    while start < end:
        stop = min(end, (start // DAY_MINUTES + 1) * DAY_MINUTES)
        pieces.append((datetime.date.fromordinal(start // DAY_MINUTES), stop - start))
        start = stop
    return pieces


def build_segments(entries, rates):
    segments = []
    for entry in entries:
        if entry.expense is not None:
            date = entry.pieces[0][0]
            cents = entry.expense if entry.billable else 0
            segments.append(Segment(date, entry.employee, entry.project, 0, entry.billable, None, cents))
            continue
        for date, minutes in credited_pieces(entry):
            rate = find_rate(rates, entry.project, entry.employee, date) if entry.billable else None
            segments.append(Segment(date, entry.employee, entry.project, minutes, entry.billable, rate,
                                    night=entry.night))
    return segments


# ------------------------------------------------------------------- reporting


def apply_rounding_and_overtime(segments, step, holidays):
    # Pass 1, input order: rounding, holidays, and the daily 8h / 12h limits.
    daily = {}
    for seg in segments:
        if seg.expense is not None:
            continue
        seg.minutes = div_half_up(seg.minutes, step) * step
        if seg.date in holidays:
            seg.holiday = seg.minutes
            continue
        key = (seg.employee, seg.date)
        before = daily.get(key, 0)
        after = before + seg.minutes
        daily[key] = after
        seg.regular = max(0, min(after, DAILY_REGULAR_MINUTES) - before)
        seg.double = max(0, after - max(before, DAILY_OVERTIME_MINUTES))
        seg.overtime = seg.minutes - seg.regular - seg.double

    # Pass 2, date order (input order within a day): the weekly 40h limit on
    # regular time. Only regular time counts toward the 40 hours.
    weekly = {}
    for index in sorted(range(len(segments)), key=lambda i: (segments[i].date, i)):
        seg = segments[index]
        if seg.expense is not None:
            continue
        iso = seg.date.isocalendar()
        key = (seg.employee, iso[0], iso[1])
        before = weekly.get(key, 0)
        moved = max(0, seg.regular - max(0, WEEKLY_REGULAR_MINUTES - before))
        seg.regular -= moved
        seg.overtime += moved
        weekly[key] = before + seg.regular

    for seg in segments:
        if seg.expense is not None:
            seg.amount = seg.expense
        elif seg.billable:
            # In quarter rates: regular 1, overtime 1.5, double time and holidays 2; on
            # other days weekend work adds 0.5 and a night shift 0.25 to every minute.
            weighted = 4 * seg.regular + 6 * seg.overtime + 8 * (seg.double + seg.holiday)
            if not seg.holiday:
                weighted += (2 * (seg.date.weekday() >= 5) + seg.night) * seg.minutes
            seg.amount = div_half_up(weighted * seg.rate, 240)


def apply_budgets(segments, budgets):
    # A project's segments in a budgeted month are billed in date order (input
    # order within a day) until the budget is used up; credits always count.
    used = {}
    for index in sorted(range(len(segments)), key=lambda i: (segments[i].date, i)):
        seg = segments[index]
        key = (seg.project, (seg.date.year, seg.date.month))
        if key not in budgets:
            continue
        so_far = used.get(key, 0)
        billed = seg.amount if seg.amount < 0 else min(seg.amount, max(0, budgets[key] - so_far))
        seg.written_off = seg.amount - billed
        seg.amount = billed
        used[key] = so_far + billed


def group_key(seg, by):
    if by == "project":
        return seg.project
    if by == "employee":
        return seg.employee
    if by == "day":
        return seg.date.isoformat()
    if by == "week":
        iso = seg.date.isocalendar()
        return "%04d-W%02d" % (iso[0], iso[1])
    return "%04d-%02d" % (seg.date.year, seg.date.month)


def hours_minutes(minutes):
    return "%d:%02d" % (minutes // 60, minutes % 60)


def decimal_hours(minutes):
    hundredths = div_half_up(minutes * 100, 60)
    return "%d.%02d" % (hundredths // 100, hundredths % 100)


def money(cents, grouped):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    whole = "{:,}".format(cents // 100) if grouped else str(cents // 100)
    return "%s%s.%02d" % (sign, whole, cents % 100)


def render_table(by, groups, total, with_expenses, with_written_off):
    def cells(label, g):
        row = [label, hours_minutes(g["minutes"]), hours_minutes(g["overtime"])]
        if with_expenses:
            row.append(money(g["expenses"], True))
        if with_written_off:
            row.append(money(g["written_off"], True))
        row.append(money(g["amount"], True))
        return row

    header = [by.upper(), "HOURS", "OVERTIME"]
    header += (["EXPENSES"] if with_expenses else []) + (["WRITTEN-OFF"] if with_written_off else [])
    header.append("AMOUNT")
    rows = [cells(key, g) for key, g in groups]
    total_row = cells("TOTAL", total)
    everything = [header] + rows + [total_row]
    count = len(header)
    widths = [max(len(row[i]) for row in everything) for i in range(count)]

    def line(row):
        out = [row[0].ljust(widths[0])] + [row[i].rjust(widths[i]) for i in range(1, count)]
        return "  ".join(out)

    out = [line(header)] + [line(row) for row in rows]
    out.append("-" * (sum(widths) + 2 * (count - 1)))
    out.append(line(total_row))
    return "\n".join(out) + "\n"


def render_csv(by, groups):
    out = ["%s,hours,overtime_hours,expenses,written_off,amount" % by]
    for key, g in groups:
        out.append(
            "%s,%s,%s,%s,%s,%s"
            % (
                key,
                decimal_hours(g["minutes"]),
                decimal_hours(g["overtime"]),
                money(g["expenses"], False),
                money(g["written_off"], False),
                money(g["amount"], False),
            )
        )
    return "\n".join(out) + "\n"


def render_json(by, groups, total):
    def entry(g):
        return {
            "segments": g["segments"],
            "minutes": g["minutes"],
            "overtime_minutes": g["overtime"],
            "expenses": money(g["expenses"], False),
            "written_off": money(g["written_off"], False),
            "amount": money(g["amount"], False),
        }

    document = {
        "group_by": by,
        "groups": [dict({"key": key}, **entry(g)) for key, g in groups],
        "total": entry(total),
    }
    return json.dumps(document, indent=2) + "\n"


def load_all(options, files, problems):
    rates = load_rates(options["rates"], problems)
    holidays = set()
    if options["holidays"] is not None:
        holidays = load_holidays(options["holidays"], problems)
    budgets = {}
    if options["budgets"] is not None:
        budgets = load_budgets(options["budgets"], problems)
    entries = []
    for position, path in enumerate(files):
        load_timesheet(path, BUDGETS_RANK + 1 + position, rates, entries, problems)
    return rates, holidays, budgets, entries


def report(options, files):
    rates, holidays, budgets, entries = load_all(options, files, Problems(False))
    resolve_overlaps(entries)
    segments = build_segments(entries, rates)
    apply_rounding_and_overtime(segments, options["round"], holidays)
    apply_budgets(segments, budgets)

    selected = [
        seg
        for seg in segments
        if (options["from"] is None or seg.date >= options["from"])
        and (options["to"] is None or seg.date <= options["to"])
        and (not options["project"] or seg.project in options["project"])
        and (not options["employee"] or seg.employee in options["employee"])
    ]
    if not selected:
        raise TallyError("no matching entries", status=1)

    by = options["by"]
    totals = {}

    def empty():
        return {"segments": 0, "minutes": 0, "overtime": 0, "expenses": 0, "written_off": 0, "amount": 0}

    grand = empty()
    for seg in selected:
        g = totals.setdefault(group_key(seg, by), empty())
        for target in (g, grand):
            target["segments"] += 1
            target["minutes"] += seg.minutes
            target["overtime"] += seg.overtime + seg.double
            if seg.expense is not None:
                target["expenses"] += seg.expense
            target["written_off"] += seg.written_off
            target["amount"] += seg.amount

    sort = options["sort"] or ("amount" if by in ("project", "employee") else "key")
    if sort == "amount":
        ordered = sorted(totals.items(), key=lambda kv: (-kv[1]["amount"], kv[0]))
    elif sort == "hours":
        ordered = sorted(totals.items(), key=lambda kv: (-kv[1]["minutes"], kv[0]))
    else:
        ordered = sorted(totals.items(), key=lambda kv: kv[0])

    fmt = options["format"]
    if fmt == "csv":
        return render_csv(by, ordered), 0
    if fmt == "json":
        return render_json(by, ordered, grand), 0
    with_expenses = any(seg.expense is not None for seg in selected)
    return render_table(by, ordered, grand, with_expenses, options["budgets"] is not None), 0


def check(options, files):
    problems = Problems(True)
    rates, holidays, budgets, entries = load_all(options, files, problems)

    # Repeated lines: same DATE, EMPLOYEE, PROJECT and SPAN as an earlier line.
    first_seen = {}
    duplicates = set()
    for entry in entries:
        path, number, rank, key = entry.source
        if key in first_seen:
            duplicates.add(entry.index)
            problems.warning(rank, number, "%s:%d: warning: duplicate of %s:%d" % ((path, number) + first_seen[key]))
        else:
            first_seen[key] = (path, number)

    written = {e.index: e.interval[1] - e.interval[0] for e in entries if e.interval is not None}
    resolve_overlaps(entries)
    for entry in entries:
        if entry.interval is None or entry.index in duplicates:
            continue
        lost = written[entry.index] - (entry.interval[1] - entry.interval[0])
        if lost > 0:
            path, number, rank, _ = entry.source
            problems.warning(rank, number, "%s:%d: warning: %s not credited (overlap)" % (path, number, hours_minutes(lost)))

    # Days over 16 hours, flagged on the entry that first takes the day past 16h.
    daily = {}
    flagged = {}
    for entry in entries:
        if entry.expense is not None:
            continue
        for date, minutes in credited_pieces(entry):
            key = (entry.employee, date)
            before = daily.get(key, 0)
            daily[key] = before + minutes
            if before <= LONG_DAY_MINUTES < before + minutes:
                flagged[key] = entry
    for (employee, date), entry in flagged.items():
        path, number, rank, _ = entry.source
        problems.warning(
            rank,
            number,
            "%s:%d: warning: %s worked %s on %s"
            % (path, number, employee, hours_minutes(daily[(employee, date)]), date.isoformat()),
        )

    # Weeks over 60 hours: days in date order, entries within a day in input
    # order, as for the weekly overtime limit.
    pieces = []
    for entry in entries:
        if entry.expense is None:
            for date, minutes in credited_pieces(entry):
                pieces.append((date, entry.index, minutes, entry))
    pieces.sort(key=lambda p: (p[0], p[1]))
    weekly = {}
    flagged = {}
    for date, _, minutes, entry in pieces:
        iso = date.isocalendar()
        key = (entry.employee, iso[0], iso[1])
        before = weekly.get(key, 0)
        weekly[key] = before + minutes
        if before <= LONG_WEEK_MINUTES < before + minutes:
            flagged[key] = entry
    for (employee, year, week), entry in flagged.items():
        path, number, rank, _ = entry.source
        problems.warning(
            rank,
            number,
            "%s:%d: warning: %s worked %s in week %04d-W%02d"
            % (path, number, employee, hours_minutes(weekly[(employee, year, week)]), year, week),
        )

    out = [item[4] for item in sorted(problems.listed)]
    out.append(
        "%d error%s, %d warning%s"
        % (problems.errors, "" if problems.errors == 1 else "s", problems.warnings, "" if problems.warnings == 1 else "s")
    )
    return "\n".join(out) + "\n", 2 if problems.errors else 0


def main(argv):
    try:
        mode, options, files = parse_command_line(argv)
        if mode == "check":
            output, status = check(options, files)
        else:
            output, status = report(options, files)
        sys.stdout.write(output)
        sys.stdout.flush()
        return status
    except TallyError as exc:
        sys.stdout.flush()
        sys.stderr.write("tally: %s\n" % exc.message)
        sys.stderr.flush()
        return exc.status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
