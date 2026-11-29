# Equipment checkout importer

The desk's current import sequence is:

```bash
python -m checkout import uploads/01-current.csv
python -m checkout import uploads/02-correction.csv
python -m checkout import uploads/03-late-records.csv
python -m checkout import uploads/04-reupload.csv
python -m checkout inventory
```

The inventory command prints a JSON array with one record per catalog item:
`item_id`, `name`, `status`, and `checked_out_to`. Inventory state is stored in
`/app/data/`. Use `--data-dir DIR` to isolate a run while investigating.

The importer's CSV fields and correction semantics are described in the task
instruction. The current import output is wrong; use the sample sequence to
reproduce it before changing the implementation.
