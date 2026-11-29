# Recover a legacy point-of-sale transaction log

Our stores ran a decommissioned point-of-sale system (RetailPulse POS 4.x). Its transaction logs are in an
undocumented binary format (`.txl`). The vendor is gone, and only part of the format documentation survives.
Finance needs the transactions as CSV, and we need a converter we can run on any other `.txl` files we find later.

What is in `/app`:

- `/app/docs/VENDOR_NOTE.txt`: the surviving fragment of the vendor documentation. It covers the file header and
  block framing only. How the payloads are encoded is not documented.
- `/app/exports/samples/`: three logs (`reg01.txl`, `reg02.txl`, `reg03.txl`). Each has the CSV report the old
  system printed for it (`regNN.csv`). These reports are the ground truth for what the output must look like. Some record types are rare: they appear only a
  few times, but every record type that exists in this format appears at least once in the samples.
- `/app/exports/pending/`: four more logs (`reg04.txl` … `reg07.txl`) that were never exported.

## What you must deliver

1. **A converter at `/app/convert.py`**, run as `python3 /app/convert.py INPUT.txl OUTPUT.csv`. It must use only the
   Python 3 standard library and work on *any* valid `.txl` file of this format, not just the ones here. We will run
   it on other logs from the same system that you have not seen. Those logs can contain store and item names that do
   not appear in the samples.
2. **The converted pending logs**: `/app/out/reg04.csv` … `/app/out/reg07.csv`, one for each file in
   `/app/exports/pending/`.

## Output format

Every CSV must have the same content as the sample reports produced by the old system:

- Header row `txid,time,store,item,currency,amount,refunded,status`, then one row per sale, in the order the sales
  appear in the log.
- The values in each field must match exactly what the old system would print: the same timestamp format, the same
  number of decimal places per currency, the same status words, and the same store and item text.
- Standard CSV quoting (as written by Python's `csv` module) is expected. Quoting style is not graded; field values are.

Your converter's output for each sample `.txl` must reproduce its `.csv` report. Use that to check your work.
