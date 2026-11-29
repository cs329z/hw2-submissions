# Recover LedgerPro 3 Exports

Our finance team is migrating off **LedgerPro 3**, a discontinued accounting
system. The vendor no longer exists and there is no documentation of its file
format. Years of journal history exist only as LedgerPro's binary `.dat`
export files.

Before our license expired, the old system converted eight of these files to
CSV. Each pair is in `/app/samples/`: `sNN.dat` is the binary file, and
`sNN.csv` is exactly what LedgerPro exported for it. Thousands of other `.dat`
files were never converted.

LedgerPro also lightly obfuscated the record data in its `.dat` files, so much
of each file will not look like readable data. The sample CSVs are the only
plaintext you have.

Write `/app/parse_ledger.py` defining:

```python
def parse(path: str) -> list[dict[str, str]]:
    ...
```

Given the path to any LedgerPro 3 `.dat` file, it must return the rows that
LedgerPro would have exported for that file, in the same order. Each row is a
dict with exactly the CSV's column names as keys (`entry_id`, `date`, `kind`,
`account`, `counterparty`, `currency`, `amount`, `memo`), and each value is the
exact string that would appear in that column.

Your parser will be graded on many `.dat` files from the same system that you
have not seen. A file passes only if every row matches exactly, and every file
must pass. The samples are all the evidence there is, so make sure your parser
reproduces every one of them exactly and handles everything they show.
Use only the Python standard library. Each file must parse within 20 seconds.
