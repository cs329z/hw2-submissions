Our finance team bills clients with `tally`, an old command-line tool that turns
employee timesheets into billing reports. Its source code has been lost: all we
have is the compiled binary at `/app/bin/tally` and its manual at
`/app/MANUAL.md`. Example inputs are in `/app/samples/`.

We need to keep maintaining this tool, so please port it to Python. Write a
single self-contained file, `/app/tally.py`, such that

    python3 /app/tally.py ARGS...

behaves exactly like

    /app/bin/tally ARGS...

for every invocation the manual covers: reports and `tally check`, valid and
invalid timesheet, rates, holidays and budgets files, and any combination of
the documented options. "Exactly" means the same
standard output byte for byte, the same standard error byte for byte, and the
same exit status. Finance scripts parse this output, so small formatting
differences count as failures.

The manual was written for users: it documents the formats, options, messages
and billing rules, but not how every edge case is handled. Wherever it leaves
a detail open, the binary's behavior is the reference, and you can run it as
often as you like. In particular, the night and weekend premiums of the staff
agreement are not documented at all: you will have to work out from the
binary which work earns them, how much, and how they combine with the other
billing rules.

Requirements:

- Use only the Python 3.12 standard library.
- `tally.py` must not run other programs or load native code. The binary is
  deleted before grading, so your port cannot call it.

Your port will be graded by comparing its output with the binary's on many
timesheets, rates files and command lines you have not seen. It passes only if
every one of them matches.
