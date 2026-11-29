# Changelog

## Filter spec v2 (unreleased in logq)

Spec v2 matches the dashboard's query bar. Summary of the differences from
v1; see `docs/spec-v2.md` (still a draft) and the dashboard itself (`dashq`)
for the exact rules.

- Precedence: `not` > `and` > `or` (v1 applied `and`/`or` left to right). (§2.1)
- Keywords are case-insensitive; `true` and `false` are boolean literals. (§1.2, §2.2)
- Negative numbers and duration suffixes (`250ms`, `1.5s`, `2m`, `1h`). (§1.4)
- String escapes, including `\*` and `\?` for literal wildcards. (§1.5)
- Comparisons treat `null` like a missing field, every comparison on a
  missing field is false (v1: `!=` was true), and `exists(path)` is new. (§3, §4.1)
- Numbers and numeric strings compare as numbers; booleans never equal
  numbers. (§4.2–4.4)
- Comparisons on array fields are true when any element satisfies them. (§4.5)
- `~` matches the whole value (v1: anywhere in it) and supports `?`; no
  other pattern character is special. (§4.8)
- `QueryError.column` and `column N:` messages. (§5)
- CLI: several files, `-` for stdin, `--count`, invalid lines are skipped,
  exit status 0/1/2. (§6)
- CLI: `--fields LIST` prints just those fields as JSON, and `--sort [-]FIELD`
  orders the output. (§6.4, §6.5)

## logq 1.4.2

- Fix crash on blank lines in input.

## logq 1.4.0

- Dotted paths reach into nested objects (`user.region`).

## logq 1.3.0

- `in` lists.
