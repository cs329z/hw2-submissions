# Migrate the Ledgerly database to the v2 schema

We are moving Ledgerly, our invoicing app, from its legacy v1 SQLite database to
a new, strict v2 schema. Write the migration script.

- `/app/MIGRATION.md` is the migration spec.
- `/app/schema_v2.sql` is the target schema.
- `/app/data/ledgerly_v1.db` is a production snapshot of the v1 database. It is
  a sample: some rules in the spec apply to no row in it.
- `/app/migrate.py` is a stub. Replace it with a working migration.

The script must run as:

```
python3 /app/migrate.py <v1_db_path> <v2_db_path>
```

It must create a new v2 database at `<v2_db_path>` that follows the spec
exactly, using only the Python standard library, without modifying the v1
database. Every table in the v2 output must be exactly what the spec
prescribes.

Payment allocation is the one part the spec cannot write out: it must reproduce
our legacy billing engine, whose code is lost. The engine's output for the
snapshot is saved in the snapshot's `legacy_allocations` and `legacy_credits`
tables, which the finance team later edited by hand for a few customers (spec
section 2.9). Your migration has to compute allocations itself, the way the
engine does.

Your script will be run against this snapshot and against other v1 databases
with the same schema but without the `legacy_*` tables. Those databases contain
every situation the spec describes, including ones the snapshot does not show,
and one of them is at full production size (about 100 times the snapshot) and
must be migrated in under 60 seconds (spec section "Performance"). Implement
the rules; don't special-case the rows you see.
