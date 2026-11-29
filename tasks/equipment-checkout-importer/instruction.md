# Repair the equipment checkout importer

The campus equipment desk imports CSV exports from several checkout stations.
Staff use the resulting inventory to see which items are available and who has
each checked-out item. The importer currently produces incorrect inventory after
the desk re-uploads a file or receives older and corrected records late.

Reproduce the problem using the sample files in `/app/uploads/`, inspect the
importer, and fix it. Preserve the existing command-line interface:

```bash
python -m checkout import uploads/01-current.csv
python -m checkout inventory
```

Keep the existing module-level helpers `load_catalog(path)`,
`import_events(upload, data_dir)`, and `inventory(catalog, data_dir)` callable;
the verifier calls them directly as well as exercising the command-line
interface. When `import_events` rejects an upload, it must raise `ValueError`;
the corresponding CLI command must exit unsuccessfully.

The supplied uploads are valid CSV files with the fields below, use UTC
timestamps ending in `Z`, have valid checkout/return actions and person fields,
and refer only to items in the catalog. Treat those input properties as
preconditions; general validation of malformed CSV rows, timestamps, actions,
person fields, or unknown catalog items is outside this task.

- Each CSV row is an event with `event_id`, `occurred_at`, `item_id`, `action`,
  `person`, and `supersedes_event_id`. A checkout has a non-empty `person`, and
  a return has an empty `person`.
- Importing the same event again is an idempotent no-op. If an event ID is
  re-used with different contents, reject the upload with a non-zero exit code
  and leave the saved event history unchanged.
- A non-empty `supersedes_event_id` means this event corrects and replaces that
  earlier event. A correction can arrive before the event it references; retain
  it and apply it when the older event arrives. Corrections must refer to the
  same item as their target once both are present.
- Reconstruct the final inventory for the supplied event history independently
  of upload order. Ignore events replaced by a correction and use the effective
  events' timestamps to determine their order. The supplied records have no
  timestamp ties within an item's history. A checkout marks the item checked
  out to its `person`; a return marks it available. Catalog items with no
  effective events remain available.
- Reject conflicting reuse of an event ID, corrections that target a different
  item, and correction cycles without partially saving the upload.

You may change the importer and add tests or helper code, but keep the documented
commands working. The verifier uses additional uploads, including different
import orders, so do not special-case the supplied sample files.
