# Cairn disk protocol v1

This format is a compatibility requirement, not an implementation suggestion.
All disk I/O below occurs under an exclusive `fcntl.flock` on `directory/LOCK`.
Never unlink/replace LOCK: existing handles must continue to use the same inode.
Readers may use exclusive locks too. When MANIFEST exists, ignore unrelated
filenames not named below; compaction need only clean the recognized filenames.

## Files

- `MANIFEST`: UTF-8 JSON object `{"generation": G}`, a nonnegative integer.
- `snapshot.G`: exactly one frame, with payload
  `{"sequence": S, "entries": [[key, last_modified, value_or_null], ...]}`.
  Entries are sorted by key, unique, and include tombstones. S >= 0 and each
  last_modified is in [1,S]. Empty entries at S > 0 are valid.
- `wal.G`: zero or more frames. Each payload is
  `{"sequence": N, "writes": [[key, value_or_null], ...]}`.
  Writes are nonempty, sorted by key and unique. N is exactly one greater than
  the previous sequence, starting at snapshot.sequence + 1. Apply all writes
  atomically, assigning their last-modified sequences to N.

A frame is `struct.pack(">II", len(payload), zlib.crc32(payload)) + payload`.
Payload is UTF-8 JSON, with length in [1, 8388608]. Whitespace/JSON key order
are immaterial; reject extra/missing object fields, wrong types (booleans are
not integers here), invalid UTF-8, invalid JSON, invalid shapes, bad checksums,
duplicate/unsorted keys, or invalid sequences with `Corruption`.
JSON string escapes are ordinary JSON escapes. Do not require canonical bytes
on input. Each snapshot must end immediately after its frame; no trailing bytes.

### Tail recovery

Only an incomplete final WAL frame is recoverable: fewer than 8 header bytes, or
a valid-length header with fewer payload bytes than its declared length. Truncate
to the end of the preceding complete frame before allowing a new append; fsync
the repaired WAL. A complete frame with a bad checksum/JSON/sequence, or a header
with length zero or over the maximum, is corruption even at EOF. Validate the
published snapshot and ALL complete WAL records before repairing a tail. Preserve
the original bytes if any corruption is found. Missing/unparseable MANIFEST or
missing published files are corruption; missing MANIFEST in an otherwise empty
directory is the sole create-new case. LOCK alone counts as empty. Unreferenced
snapshot.N/wal.N and MANIFEST.tmp are ignored when MANIFEST exists.

## Compaction publication

Starting with generation G under LOCK:
1. Write `snapshot.(G+1)` with current sequence and latest entries, fsync it.
2. Write an empty `wal.(G+1)`, fsync it and the directory.
3. Write `MANIFEST.tmp`, fsync it, atomically replace MANIFEST, fsync directory.
4. Remove old/orphan snapshot.N and wal.N files and MANIFEST.tmp, fsync directory.

Do not mutate the old active pair before step 3. Any existing G+1 files before
step 1 are unpublished orphans and may be replaced. Recovery always trusts the
published manifest. Old active WAL frames must never be replayed over the new
snapshot. New stores use generation 0 with sequence 0 and an empty WAL; persist
their files before returning from Store(). No injection during initialization.

## Deterministic crash interface

`cairn/hooks.py` supplies `hit(name)`. Preserve this interface. With environment
variable `CAIRN_CRASH_AT=name`, it must terminate with `os._exit(86)` at these
boundaries (ordinary operation is unchanged when the variable is unset):

| name | Exact boundary | Recovery result |
|---|---|---|
| `commit.partial` | Write+fsync the first half of the encoded WAL frame, before writing its remainder | Entire new transaction absent |
| `commit.durable` | Write+fsync the entire frame, before returning success | Entire new transaction present |
| `compact.snapshot` | After step 1, before step 2 | All prior commits present |
| `compact.ready` | After step 2, before step 3 | All prior commits present |
| `compact.publish` | After step 3, before step 4 | All prior commits present |
| `compact.cleanup` | After step 4, before returning | All prior commits present |

Use `frame[:len(frame)//2]` for the first half. All frames in the workload are
longer than 8 bytes. The verifier checks both exit 86 and disk state at each hook,
then reopens, writes, and compacts again. Hooks must be reached during normal
nonempty commits / compact calls; exiting without doing the specified writes is
incorrect. This models a process crash on a local filesystem, not power loss or
arbitrary hardware corruption. Header/payload truncation and complete corruption
are also tested using independent fixture files.
