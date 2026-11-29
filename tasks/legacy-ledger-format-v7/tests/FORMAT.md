# LedgerPro 3 `.dat` export format, version 5 (grader reference; not given to the agent)

All multi-byte fixed-width integers are little-endian.

## Layout
| Offset | Size | Field |
|---|---|---|
| 0 | 4 | magic `4C 50 33 1A` (`"LP3\x1a"`) |
| 4 | 1 | version, always 5 |
| 5 | 1 | `scale`: number of decimal places in amounts (0, 2 or 3) |
| 6 | 4 | `base_day` u32: days since 1900-01-01 |
| 10 | 3 | default currency code, ASCII |
| 13 | 2 | `n_records` u16: number of records (all tags, including padding and continuations) |
| 15 | 4 | `strtab_off` u32: byte offset of the string table |
| 19 | 1 | `key`: keystream seed for the scrambled record region |
| 20 | … | `n_records` records, scrambled (see below) |
| `strtab_off` | … | string table (not scrambled) |
| end − 4 | 4 | CRC-32 (zlib) of all preceding bytes, as stored (scrambled); decoders may ignore it |

**Primitives.**
- *varint*: unsigned LEB128. Each byte carries 7 value bits, least-significant group first. The high bit is set on every byte except the last.
- *ZigZag*: a signed integer `n` is stored as the unsigned `z`. Decode with `n = z >> 1` if `z` is even, else `-(z >> 1) - 1`. A *zz* field is a varint holding a ZigZag value.

**Scrambling.** The record region, from byte 20 up to `strtab_off`, is XORed with a keystream. Byte `j` of the region, counting from 0 at offset 20, is XORed with `(key + 61·j) mod 256`. Descramble it first, then parse the records below. The header, the string table and the CRC are not scrambled.

**String table.**
- A varint count, then for each string a `shared` varint, a `suffix_len` varint and `suffix_len` bytes.
- Each string's UTF-8 bytes are the first `shared` bytes of the previous string's bytes, followed by the suffix. For the first string, `shared` is 0.
- Strings are sorted by their UTF-8 bytes and are referenced by 0-based index in that order.

## Records
Every record starts with one *head* byte:
- bits 0–1: the tag (0 PADDING, 1 ENTRY, 2 CONTINUATION, 3 REVERSAL);
- bit 2: counterparty present (ENTRY only);
- bit 3: currency present (ENTRY only);
- bits 4–7: `dz`, the ZigZag-encoded date delta (ENTRY and REVERSAL only).

**Escaped date delta.** If `dz` is 15, the real ZigZag value follows as a varint immediately after `id_delta`. Otherwise no date field follows. The date delta is `unzz(dz)`.

- **PADDING (tag 0).** No payload. Produces no row.
- **ENTRY (tag 1).** Fields in order: head, `id_delta` varint, [escaped `dz`], `account` varint (string index), [`counterparty` varint, if bit 2], [`currency` varint, if bit 3], `amount` zz in the smallest currency unit (the value × 10^scale), memo field.
- **CONTINUATION (tag 2).** Head, then a memo field, always inline. Its text is appended to the memo of the immediately preceding ENTRY. Produces no row.
- **REVERSAL (tag 3).** Head, `id_delta` varint, [escaped `dz`], `ref_back` varint. Produces one row. It reverses the ENTRY whose `entry_id` is `this entry_id − ref_back`.

**Running state.**
- `id` starts at 0, and `day` starts at `base_day`.
- Every ENTRY and REVERSAL first adds its `id_delta` to `id` and its date delta to `day`.
- The row's `entry_id` is `id`, and its date is 1900-01-01 + `day` days.

**Memo field.** A varint `m`:
- If `m` is even, `m >> 1` bytes of UTF-8 text follow, and that text is the memo. `m = 0` means an empty memo.
- If `m` is odd, the memo equals the final memo, after any continuations, of the ENTRY that is `m >> 1` ENTRY records before this one. Only ENTRY records count toward that number, not reversals, continuations or padding.

The legacy encoder splits memos longer than 24 bytes into an inline first chunk plus CONTINUATION records, always splitting at UTF-8 character boundaries. It encodes a non-empty memo as a back-reference when the same text occurs among the previous 63 entries, using the nearest one.

**Invariants of the legacy encoder.** These hold in every sample and hidden file, so decoders need not handle their violation:
- `id_delta` ≥ 1, so entry ids are strictly increasing.
- A back-reference has `m >> 1` between 1 and 63.
- A REVERSAL always targets an earlier ENTRY, never another REVERSAL, and each ENTRY is reversed at most once.
- CONTINUATION records come immediately after the ENTRY they extend, and only after an inline memo.
- Amounts are never zero.
- An escaped `dz` is always ≥ 15; values 0–14 always use the head nibble.
- Head bits 2–3 are clear on REVERSAL, CONTINUATION and PADDING records, and bits 4–7 are clear on CONTINUATION and PADDING.
- The record walk ends exactly at `strtab_off`.

## Output (one row per ENTRY and REVERSAL, in file order)
| Column | ENTRY | REVERSAL |
|---|---|---|
| `entry_id` | decimal `id` | decimal `id` |
| `date` | `YYYY-MM-DD` | `YYYY-MM-DD` |
| `kind` | `ENTRY` | `REVERSAL` |
| `account` | string | the original's |
| `counterparty` | string, or empty if absent | the original's |
| `currency` | override string, or the header default | the original's |
| `amount` | integer ÷ 10^scale, printed with exactly `scale` decimals and a leading `-` if negative (scale 0 prints an integer) | the original's amount negated |
| `memo` | final memo | `REVERSAL of #<original entry_id>` |
