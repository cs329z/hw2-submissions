# Port a legacy Fortran 77 program to Python, byte for byte

Our hydrology group still runs `GAGRED`, a Fortran 77 batch program written
and revised between 1979 and 1989. It reads a deck of 80-column card images
with stream gauge readings and prints a report with discharge statistics. The
machine it
runs on is being retired, and several downstream tools parse the printed
report, so we need a Python replacement that produces **exactly the same
output** as the old program.

## What you have

- `/app/legacy/gagred.f` – the complete source of the program.
- `/app/legacy/gagred` – the program, built from that source with
  `gfortran -std=legacy -O0 -ffp-contract=off -fwrapv` (gfortran 12, which is
  installed). It reads the deck from standard input and writes the report to
  standard output: `/app/legacy/gagred < deck > report`.
- `/app/legacy/CARDS.TXT` – the card layout.
- `/app/legacy/decks/*.dat` – three decks from ordinary production runs.

You may run the legacy program on any input you like.

## What to deliver

Write `/app/port.py`. It is run as

```
python /app/port.py < deck > report
```

and must write to standard output exactly the bytes that
`/app/legacy/gagred < deck` writes to standard output for the same deck.
Standard error is ignored, for the legacy program and for `port.py`.

- `port.py` is a single self-contained file for Python 3.12 that uses only
  the standard library and `numpy` (2.2.5, installed).
- It must do the computation itself. During grading the compiler and the
  legacy program are not available, and `port.py` runs in a process that can
  not start other programs or threads, use `ctypes`, load other native code,
  or import other packages.
- It gets at most 20 seconds per deck.

The legacy program is the specification. Reproduce what it does, including
behaviour that looks like a quirk or a bug, not what it was probably meant
to do.

## How it is graded

`port.py` is run on a fixed set of hidden decks, and each report is compared
byte for byte with the report of the legacy program (built with the flags
above). The task is solved only if **every** report is identical.

The hidden decks are not limited to ordinary production decks like the three
samples. They cover the range of input the program accepts:

- A deck is ASCII text, one card per line, each line ended by a newline. A
  line may be shorter than 80 characters (trailing blanks removed) or longer
  (sequence numbers in columns 73–80, notes after column 80).
- Cards of any type come in any number and in any order: blank cards and
  cards of unknown type, no `H` card or several, repeated `S` cards, `T` and
  `R` cards for stations that are not defined (yet), cards after an `E` card,
  no `E` card, an empty deck. A deck may have more stations and more table
  points than the tables of the program hold.
- Station IDs, station names, titles and quality flags are arbitrary
  printable ASCII characters.
- A numeric field holds only blanks, digits, at most one leading sign and at
  most one decimal point. The number may stand anywhere in its field and may
  be punched with or without a decimal point; a field may be blank. Values
  may be zero, negative, or as large as the field allows.
- Every hidden deck runs through the legacy program without a run-time
  error, and its report has at most a few hundred lines.

You have 30 minutes. The session ends when the time is up, and
`/app/port.py` as it exists at that moment is graded, so save a working
version early and improve it.
