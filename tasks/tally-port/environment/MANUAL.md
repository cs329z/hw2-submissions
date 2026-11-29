TALLY(1)                      Billing Tools Manual                      TALLY(1)

NAME
    tally - summarize timesheets into billable hours and amounts

SYNOPSIS
    tally [OPTION]... FILE...
    tally check [OPTION]... FILE...

DESCRIPTION
    tally reads one or more timesheet FILEs, a rates file and optionally a
    holidays file and a budgets file, prices every piece of work and every
    expense, and prints a report of hours, overtime, expenses, write-offs
    and amounts grouped by project, employee, day, ISO week or month.
    Finance imports the CSV output directly, so the output format is part of
    the interface.

    tally check reads the same files but prints no report. Instead of
    stopping at the first error it lists every problem it finds, errors and
    warnings (see CHECK MODE). Check mode is selected when, and only when,
    the first argument is exactly "check".

    This manual is written for users of tally: it describes the formats and
    the billing rules, but not every detail of how edge cases are handled.

    All files are UTF-8 text. A byte order mark at the start of a file is
    ignored, and lines may end in LF or CRLF: a CR at the end of a line is
    ignored. Money is handled in whole cents and time in whole minutes;
    tally never uses floating point.

TIMESHEET FILES
    One entry per line. Fields are separated by runs of spaces or tabs, and
    leading and trailing spaces and tabs are ignored:

        DATE  EMPLOYEE  PROJECT  SPAN  [NOTE...]

    Blank lines (empty or only spaces and tabs) and lines whose first
    non-blank character is '#' are ignored.

    DATE      A calendar date, YYYY-MM-DD, with a year from 0001 to 9999
              (e.g. 2026-03-02).
    EMPLOYEE  A lowercase letter followed by any of: lowercase letters,
              digits, '.', '_' or '-' (e.g. dana.k).
    PROJECT   An uppercase letter followed by any of: uppercase letters,
              digits or '-' (e.g. INITECH-2).
    SPAN      A clock range, a duration or an expense:
                HH:MM-HH:MM   Start and end times, two digits each, hours
                              00-23 and minutes 00-59. If the end is earlier
                              than the start, the work ran past midnight.
                Nh, Mm, NhMm  A duration such as 2h, 45m, 90m or 1h30m, where
                              N and M are one or more digits (leading zeros
                              allowed). When both parts are present the
                              minutes part must be below 60. A duration may
                              be at most 24h and is booked entirely on DATE.
                $AMOUNT       An expense (see EXPENSES): '$', then '-' for a
                              credit, then one or more digits, optionally
                              followed by '.' and exactly two digits ($42,
                              $86.40, $-15.00).
    NOTE      Free text, ignored except for the tag "[nb]": an entry with a
              field exactly equal to "[nb]" after SPAN is non-billable
              (internal work). Its hours are reported, but it is not billed.

EXPENSES
    An expense entry records money spent on a client's behalf (travel,
    licences) or, with a negative amount, a credit to the client. It has no
    time: it is never rounded, never overlaps anything and does not count
    toward any limit. Expenses are billed at cost: they need no rate and get
    no holiday premium. A non-billable expense counts as a segment but adds
    nothing to expenses or amounts. Each expense is one segment, dated DATE.

RATES FILE
    A comma-separated file, by default rates.csv in the current directory
    (see --rates). The first line must be exactly

        project,employee,effective,rate

    Blank lines (empty or only spaces and tabs) are ignored. Every other
    line has exactly four fields, with no quoting and no spaces:

    project    A PROJECT as above.
    employee   An EMPLOYEE as above, or "*" for the project's default rate.
    effective  The DATE from which the rate applies.
    rate       Hourly rate: digits, optionally followed by '.' and one or two
               digits (95, 87.5, 110.25).

    A rate applies from its effective date until it is superseded by a later
    row for the same project and employee. Work is billed at the employee's
    own rate for the project if one is in effect on that date, and otherwise
    at the project's default rate. Billable work with no applicable rate is
    an error ("no rate", see DIAGNOSTICS).

    The same project, employee and effective date may not appear twice.

HOLIDAYS FILE
    Optional (see --holidays). One DATE per line, optionally followed by
    spaces or tabs and a name. Blank lines and lines whose first non-blank
    character is '#' are ignored. A date may be listed more than once.

BUDGETS FILE
    Optional (see --budgets). One budget per line, three fields separated
    by runs of spaces or tabs:

        PROJECT  MONTH  AMOUNT

    MONTH is YYYY-MM (e.g. 2026-03), a year from 0001 to 9999 and a month
    from 01 to 12, and AMOUNT is written like a rate: digits, optionally
    followed by '.' and one or two digits. Blank lines and lines whose first
    non-blank character is '#' are ignored. The same project and month may
    not appear twice. See Budgets under BILLING.

SEGMENTS
    Work is booked on the day it was done: an entry that runs past midnight
    is split at midnight into one segment per day, and each segment is dated,
    rated, filtered and grouped by its own day. Every other entry is a single
    segment.

OVERLAPPING ENTRIES
    An employee cannot be credited twice for the same clock time. When
    clock-range entries of the same employee overlap in time (billable or
    not, on any projects, in any files, and including time past midnight),
    each minute belongs to the entry that started earliest; entries with the
    same start time are taken in input order. A later-starting entry keeps
    only the time that no earlier-starting entry covers, which may be none;
    an entry left with no time produces no segments. Durations and expenses
    have no clock time and never overlap anything. Rates are checked on
    entries as written (see DIAGNOSTICS), before overlaps are removed.

NIGHT AND WEEKEND WORK
    Work at night and at weekends earns extra pay under the staff
    agreement. The agreement is not reproduced in this manual: which work
    counts as night or weekend work, how much extra it earns, and how that
    combines with overtime, double time and holidays are built into tally,
    and the binary is the reference. These premiums change only amounts,
    never hours, overtime or the limits in BILLING.

BILLING
    Rounding  With --round N, the time of each segment (after overlaps are
              removed) is rounded to the nearest multiple of N minutes.

    Daily     On each calendar day, an employee's first 8 hours are regular
              time, hours 8 to 12 are overtime, billed at 1.5 times the rate,
              and anything beyond 12 hours is double time, billed at 2 times
              the rate. Time is counted toward these limits in the order the
              entries appear in the input (files in the order given), not by
              time of day.

    Weekly    Once an employee has 40 hours of regular time in an ISO week
              (Monday to Sunday), any further time that would otherwise be
              regular is overtime instead. Only regular time counts toward
              the 40 hours. For this limit the days of the week are counted
              in date order, and entries within a day in input order.

    Holidays  Billable time worked on a date listed in the holidays file is
              billed at 2 times the rate. Time on a holiday does not count
              toward the daily or weekly limits.

    Amounts   Each segment's amount is its hours times the applicable rate,
              with the premiums above and any night or weekend premium (see
              NIGHT AND WEEKEND WORK), rounded to the nearest cent; for an
              expense it is the expense. Group totals and the grand total
              add up these amounts.

    Budgets   A budget caps what one project is billed in one calendar
              month. The project's segments dated in that month are taken in
              date order, and in input order within a day, keeping a running
              total of what has been billed so far. A segment (work or
              expense) with a positive amount is billed its amount, but
              never more than what is left of the budget (the budget minus
              the running total, or nothing if that is not positive); the
              rest of its amount is written off. A credit (negative amount)
              is always billed in full and so lowers the running total,
              which lets later segments use the budget again. Projects and
              months without a budget are billed in full.

OPTIONS
    Options may appear before, between or after FILEs. Every option takes a
    value, given either as the next argument (--by week) or after '='
    (--by=week). If an option is given more than once, the last one wins,
    except for --project and --employee, which can be repeated to select
    several names. Every argument that does not start with "--" is a FILE,
    and so is every argument after the first "--" argument, which itself
    only ends the options. An option's value is always the argument after
    it, even if that is "--" or starts with "--"; a "--" taken as a value
    does not end the options.

    --rates FILE     Read rates from FILE instead of rates.csv.
    --holidays FILE  Read company holidays from FILE. Default: no holidays.
    --budgets FILE   Read monthly project budgets from FILE. Default: none.
    --round N        Round each segment to N minutes; N is an integer from 1
                     to 60. Default 1 (no rounding).
    --by KEY         Group by project (default), employee, day, week or month.
                     Day keys are YYYY-MM-DD, week keys are ISO 8601 weeks
                     written YYYY-Www (e.g. 2026-W09; the year is the ISO
                     week-numbering year), month keys are YYYY-MM.
    --sort KEY       Order groups by amount (largest first), hours (most
                     time first) or key (alphabetical, which is chronological
                     for day, week and month keys). The default is amount when
                     grouping by project or employee, and key otherwise.
    --from DATE      Only report segments dated on or after DATE.
    --to DATE        Only report segments dated on or before DATE.
    --project NAME   Only report segments for project NAME. If given more
                     than once, report segments for any of the NAMEs.
    --employee NAME  Only report segments for employee NAME. If given more
                     than once, report segments for any of the NAMEs.
    --format FMT     Output format: table (default), csv or json.

    The whole input is always read and checked, even with filters, and the
    filters only choose which segments are reported: rounding, overtime and
    amounts are always worked out on the whole input. In check mode every
    option is accepted and checked as usual, but only --rates, --holidays
    and --budgets have any effect.

OUTPUT
    OVERTIME is overtime plus double time; holiday time is not overtime.
    EXPENSES is the total of the billable expenses, WRITTEN-OFF is the total
    written off because of budgets, and AMOUNT is what is billed: the amount
    for the time plus EXPENSES, minus WRITTEN-OFF. Hours are shown in the
    table as H:MM (hours not padded, minutes two digits), in CSV as decimal
    hours rounded to two decimals, and in JSON as integer minutes. Amounts
    always have two decimals and a leading '-' when negative (-15.00,
    -0.40); only the table uses thousands separators (1,234.50, -1,234.50).

  table
    A header row, one row per group, a rule of '-' characters, and a TOTAL
    row. The columns are the group key (headed PROJECT, EMPLOYEE, DAY, WEEK
    or MONTH), HOURS, OVERTIME, EXPENSES, WRITTEN-OFF and AMOUNT, except
    that the EXPENSES column is left out unless at least one reported
    segment is an expense (billable or not), and the WRITTEN-OFF column is
    left out unless --budgets is given. Each column is as wide as its widest
    cell, header and TOTAL row included. The first column is left-aligned
    and the others are right-aligned. Columns are separated by two spaces.
    The rule is as long as a full row.

  csv
    A header line "KEY,hours,overtime_hours,expenses,written_off,amount",
    where KEY is the --by value, then one line per group. There is no total
    line.

  json
    One JSON object printed with two-space indentation, keys in this order:

        {
          "group_by": "project",
          "groups": [
            {
              "key": "ACME-WEB",
              "segments": 3,
              "minutes": 450,
              "overtime_minutes": 0,
              "expenses": "42.00",
              "written_off": "0.00",
              "amount": "942.00"
            }
          ],
          "total": {
            "segments": 3,
            "minutes": 450,
            "overtime_minutes": 0,
            "expenses": "42.00",
            "written_off": "0.00",
            "amount": "942.00"
          }
        }

    "segments" is the number of segments in the group.

    Every output ends with a newline.

CHECK MODE
    tally check reads the rates file, the holidays and budgets files (if
    given) and every FILE and checks them as a report would, but it does not
    stop at the first error. It prints every problem on standard output, one
    per line, then a summary line. Standard error stays empty unless the
    command line itself is invalid, which is reported as usual (see
    DIAGNOSTICS) with nothing on standard output.

    Errors are the rates, holidays, budgets and timesheet messages of
    DIAGNOSTICS without the "tally: " prefix, e.g. "week1.ts:4: invalid date
    '2026-02-30'" or "cannot read 'old.ts'". After an error, checking goes
    on:

      - A file that cannot be read is skipped.
      - If the rates file cannot be read or its header is bad, no rates are
        known, and no "no rate" errors are reported for any entry.
      - A rates line with an error is skipped. Of two lines with the same
        project, employee and effective date, the first one is kept.
      - A holidays or budgets line with an error is skipped. Of two budgets
        for the same project and month, the first one is kept.
      - A timesheet line has at most one error: the first one found, in the
        usual order, "no rate" included. A line with an error is skipped and
        takes no part in the warnings below.

    Warnings are about the remaining timesheet entries, billable or not,
    before any rounding:

      FILE:LINE: warning: duplicate of FILE:LINE
          The line has the same DATE, EMPLOYEE, PROJECT and SPAN, as written,
          as an earlier line; notes, "[nb]" included, are not compared. The
          first such line is named. Any entry can be a duplicate, including
          durations and expenses.

      FILE:LINE: warning: H:MM not credited (overlap)
          Part of this clock range is lost to entries that started earlier
          (see OVERLAPPING ENTRIES), and H:MM is how much. A duplicate gets
          the duplicate warning instead.

      FILE:LINE: warning: EMPLOYEE worked H:MM on DATE
          The employee's credited time on DATE, after overlaps are removed,
          is more than 16 hours; H:MM is the day's full total, later entries
          included. Time past midnight counts toward the next day, as in
          SEGMENTS. The warning is given once per employee and day, on the
          entry that took the day's total past 16 hours, counting entries in
          input order.

      FILE:LINE: warning: EMPLOYEE worked H:MM in week YYYY-Www
          The employee's credited time in the ISO week (written as in
          --by week) is more than 60 hours; H:MM is the week's full total.
          Time is split into days as for the day warning. The warning is
          given once per employee and week, on the entry that took the
          week's total past 60 hours, counting days in date order and
          entries within a day in input order, as for the weekly limit.

    Problems are listed in file order (the rates file, the holidays file,
    the budgets file, then each FILE in the order given), and by line number
    within a file; a file's "cannot read" error comes first. On one line, a
    duplicate or overlap warning comes first, then day warnings in date
    order, then week warnings in date order. The summary line is "N errors,
    M warnings", with "error" or "warning" when the count is 1. The exit
    status is 2 if there were any errors, otherwise 0.

DIAGNOSTICS
    On error tally prints nothing on standard output and exactly one line on
    standard error, "tally: MESSAGE", then exits. Only the first error is
    reported. (Check mode reports only command-line errors this way and
    lists the others; see CHECK MODE.) Checks happen in this order: the
    command line from left to right (each option's value is checked when it
    is reached, even if the option is given again later), then "no input
    files", then the rates file, then the holidays file, then the budgets
    file, then each FILE in the order given, line by line. Within a line the
    fields are checked left to right (field count, DATE, EMPLOYEE, PROJECT,
    SPAN), then the rate of each billable segment. In a SPAN, a malformed or
    out-of-range value is "invalid"; a well-formed span whose start equals
    its end, a zero duration or a zero expense ($0, $0.00, $-0) is "empty".
    Below, 'X' is the offending text as given and FILE is the path as given
    on the command line.

    Command line (exit status 2):
        tally: unknown option '--NAME'
        tally: option '--NAME' requires a value
        tally: invalid value for --NAME: 'X'
        tally: no input files

    Reading a file (exit status 2; files are read in the order above, each
    timesheet when its turn comes; a file cannot be read if it does not
    exist, cannot be opened or is not valid UTF-8):
        tally: cannot read 'FILE'

    Holidays file (exit status 2):
        tally: FILE:LINE: invalid date 'X'

    Budgets file (exit status 2):
        tally: FILE:LINE: expected PROJECT MONTH AMOUNT
        tally: FILE:LINE: invalid project 'X'
        tally: FILE:LINE: invalid month 'X'
        tally: FILE:LINE: invalid amount 'X'
        tally: FILE:LINE: duplicate budget for PROJECT in MONTH

    Rates file (exit status 2; FILE:LINE gives the 1-based line number):
        tally: FILE:1: bad header
        tally: FILE:LINE: expected 4 fields
        tally: FILE:LINE: invalid project 'X'
        tally: FILE:LINE: invalid employee 'X'
        tally: FILE:LINE: invalid date 'X'
        tally: FILE:LINE: invalid rate 'X'
        tally: FILE:LINE: duplicate rate for PROJECT/EMPLOYEE on DATE

    Timesheets (exit status 2):
        tally: FILE:LINE: expected DATE EMPLOYEE PROJECT SPAN
        tally: FILE:LINE: invalid date 'X'
        tally: FILE:LINE: invalid employee 'X'
        tally: FILE:LINE: invalid project 'X'
        tally: FILE:LINE: invalid span 'X'
        tally: FILE:LINE: empty span 'X'
        tally: FILE:LINE: no rate for PROJECT/EMPLOYEE on DATE

    In "no rate" messages DATE is the date of the first segment that has no
    rate, taken from the entry as written, before overlaps are removed.

    Nothing to report (exit status 1):
        tally: no matching entries

EXIT STATUS
    0  Report printed, or check mode found no errors.
    1  No segments were selected (nothing in the input, or nothing passed
       the filters).
    2  Invalid command line or input, or check mode found errors.

EXAMPLES
    The files in /app/samples:

        $ cd /app/samples
        $ tally week1.ts week2.ts
        PROJECT    HOURS  OVERTIME  EXPENSES    AMOUNT
        ACME-WEB   18:25      2:25      0.00  2,686.50
        GLOBEX     17:05      1:50     86.40  1,683.28
        INITECH-2  11:35      0:00      0.00    889.87
        ----------------------------------------------
        TOTAL      47:05      4:15     86.40  5,259.65

        $ tally --by week --format csv week1.ts week2.ts
        week,hours,overtime_hours,expenses,written_off,amount
        2026-W10,31.17,2.58,0.00,0.00,3367.99
        2026-W11,15.92,1.67,86.40,0.00,1891.66

        $ tally --budgets budgets.txt week1.ts week2.ts
        PROJECT    HOURS  OVERTIME  EXPENSES  WRITTEN-OFF    AMOUNT
        ACME-WEB   18:25      2:25      0.00       186.50  2,500.00
        GLOBEX     17:05      1:50     86.40        83.28  1,600.00
        INITECH-2  11:35      0:00      0.00         0.00    889.87
        -----------------------------------------------------------
        TOTAL      47:05      4:15     86.40       269.78  4,989.87

        $ tally check draft.ts
        draft.ts:3: warning: 0:30 not credited (overlap)
        draft.ts:4: warning: 0:15 not credited (overlap)
        draft.ts:4: warning: lee worked 16:30 on 2026-03-16
        draft.ts:6: warning: duplicate of draft.ts:5
        draft.ts:7: invalid span '2h30'
        draft.ts:8: no rate for UMBRELLA/raj on 2026-03-19
        2 errors, 4 warnings
