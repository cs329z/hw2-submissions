"""Generate tests/cases.json: hidden cases whose expected results come from dashq.

    docker run --rm -v "$PWD":/task logq-task:dev python /task/dev/gen_cases.py

Curated cases cover every rule (documented and undocumented); fuzz cases are
random queries over random records. Expected values are whatever dashq does,
never hand-written, so the verifier checks agreement with the dashboard.
"""

from __future__ import annotations

import json
import random
import subprocess
import sys

sys.path.insert(0, "/task/dev")
from fuzz import dashq_matches, distinct_records, rand_bad_query, rand_query  # noqa: E402

# (area, query, [records]) -- each record becomes one case.
CURATED = [
    # Documented in the draft (§2.1 precedence, keywords, literals).
    ("precedence", "a = 1 or b = 1 and c = 1", [{"a": 1, "b": 0, "c": 0}, {"a": 1, "b": 1, "c": 0}, {"a": 0, "b": 1, "c": 0}]),
    ("precedence", "a = 1 or b = 1 and c = 1 or d = 1", [{"a": 1, "c": 0, "d": 0}]),
    ("precedence", "x = 1 or y = 1 and not z = 1", [{"x": 1, "z": 1}, {"y": 1, "z": 1}]),
    ("precedence", "not a = 1 and b = 1", [{"a": 1, "b": 1}, {"a": 2, "b": 1}]),
    ("precedence", "(a = 1 or b = 1) and c = 1", [{"a": 1, "c": 0}]),
    ("precedence", "not not a = 1", [{"a": 1}]),
    ("keywords", "a = 1 OR b = 1", [{"a": 0, "b": 1}]),
    ("keywords", "NOT a = 1 And b = 2", [{"a": 2, "b": 2}]),
    ("keywords", "level In [warn, error]", [{"level": "warn"}]),
    ("keywords", "ok = TRUE", [{"ok": True}, {"ok": "true"}]),
    ("literals", "latency_ms > 1.5s", [{"latency_ms": 1600}, {"latency_ms": 1400}]),
    ("literals", "latency_ms <= 250ms", [{"latency_ms": 250}]),
    ("literals", "uptime_ms = 2h", [{"uptime_ms": 7200000}]),
    ("literals", "window = 1m", [{"window": 60000}]),
    ("literals", "delta < -5", [{"delta": -10}]),
    ("literals", "delta = -0.5", [{"delta": -0.5}]),
    ("literals", r'msg = "say \"hi\""', [{"msg": 'say "hi"'}]),
    ("literals", r'msg = "a\\b"', [{"msg": "a\\b"}]),
    ("literals", r'msg = "line1\nline2"', [{"msg": "line1\nline2"}]),
    ("literals", r'name = "a\*b"', [{"name": "a*b"}]),
    ("literals", "level = error", [{"level": "error"}, {"level": "Error"}]),
    ("literals", "ok = false", [{"ok": False}, {"ok": 0}]),
    # Missing fields and null.
    ("missing", "region != eu", [{}, {"region": "us"}]),
    ("missing", "not region = eu", [{}]),
    ("missing", "region < m", [{}]),
    ("missing", "region in [eu]", [{}]),
    ("missing", 'region ~ "*"', [{}]),
    ("missing", "user.region = eu", [{"user": {"region": "eu"}}, {"user": "bob"}, {"user": None}]),
    ("missing", "items.id = 1", [{"items": [{"id": 1}]}]),
    ("null", "region != eu", [{"region": None}]),
    ("null", "not region = eu", [{"region": None}]),
    ("null", "exists(region)", [{"region": None}, {"region": "x"}, {"region": False}, {}]),
    ("null", "exists(user.id)", [{"user": {"id": None}}, {"user": None}, {"user": {}}]),
    ("null", "exists(trace_id) and not trace_id = x", [{"trace_id": None}, {"trace_id": "y"}]),
    ("null", "tags = x", [{"tags": [None, "x"]}]),
    # Numbers vs strings.
    ("coercion", "status = 503", [{"status": "503"}, {"status": " 503 "}, {"status": "503\t"}, {"status": "503.0"}, {"status": "0503"}]),
    ("coercion", "status = 500", [{"status": "5e2"}, {"status": "5E2"}, {"status": "500ms"}]),
    ("coercion", "n = 5", [{"n": "+5"}, {"n": "5."}, {"n": " +5. "}]),
    ("coercion", "n = 0.5", [{"n": ".5"}, {"n": "0.50"}]),
    ("coercion", "n = 31", [{"n": "0x1f"}, {"n": "0X1F"}, {"n": "0b11111"}, {"n": "0o37"}, {"n": "037"}]),
    ("coercion", "n = 0", [{"n": ""}, {"n": "   "}, {"n": "0"}, {"n": "-0"}]),
    ("coercion", "n != 0", [{"n": ""}, {"n": "abc"}]),
    ("coercion", "n < 1", [{"n": ""}, {"n": " "}]),
    ("coercion", "n = 1000", [{"n": "1_000"}, {"n": "1,000"}, {"n": "1e3"}]),
    ("coercion", "n > 1000000", [{"n": "Infinity"}, {"n": "-Infinity"}, {"n": "infinity"}]),
    ("coercion", 'code = "007"', [{"code": 7}]),
    ("coercion", 'n = " 42 "', [{"n": 42}, {"n": "42"}]),
    ("coercion", "status >= 500", [{"status": "503"}, {"status": " 404 "}, {"status": "5e2"}]),
    ("coercion", "ratio > 0.5", [{"ratio": "0.75"}, {"ratio": ".75"}]),
    ("coercion", "duration_ms < 1s", [{"duration_ms": "999"}, {"duration_ms": "1e3"}]),
    ("coercion", 'version > "10"', [{"version": "9"}]),
    ("coercion", "id = 9007199254740993", [{"id": 9007199254740992}]),
    ("booleans", "ok = true", [{"ok": 1}, {"ok": True}, {"ok": "true"}]),
    ("booleans", "count = 1", [{"count": True}]),
    ("booleans", "count != 1", [{"count": True}]),
    ("booleans", "count >= 0", [{"count": False}]),
    ("objects", "user = x", [{"user": {"x": 1}}]),
    ("objects", "user != x", [{"user": {}}]),
    ("objects", "user > 1", [{"user": {"id": 2}}]),
    # String ordering.
    ("ordering", "name < b", [{"name": "apple"}, {"name": "B"}, {"name": "c"}]),
    ("ordering", 'name > "e"', [{"name": "é"}, {"name": "E"}]),
    ("ordering", 'name < "～"', [{"name": "😀"}, {"name": "ｚ"}]),
    ("ordering", 'name >= "😀"', [{"name": "￿"}, {"name": "😁"}]),
    # Arrays.
    ("arrays", "tags = slow", [{"tags": ["fast", "slow"]}, {"tags": []}, {"tags": [["slow"]]}]),
    ("arrays", "tags != slow", [{"tags": ["fast", "slow"]}, {"tags": ["slow"]}, {"tags": ["slow", "slow"]}, {"tags": []}, {"tags": [None]}, {"tags": ["slow", None]}, {"tags": [["slow"]]}]),
    ("arrays", "codes != 503", [{"codes": ["503", 503]}, {"codes": ["503", "504"]}]),
    ("arrays", "not tags = slow", [{"tags": ["slow"]}, {"tags": []}]),
    ("arrays", "codes > 500", [{"codes": [200, 503]}, {"codes": [200, 404]}, {"codes": [" 501 "]}]),
    ("arrays", "codes = 503", [{"codes": ["503"]}]),
    ("arrays", 'tags ~ "sl*"', [{"tags": ["fast", "SLOW"]}, {"tags": [1, 2]}]),
    ("arrays", "flags = true", [{"flags": [1, True]}]),
    ("arrays", "tags in [slow, retry]", [{"tags": ["retry"]}, {"tags": ["canary"]}, {"tags": []}]),
    ("lists", "status in [500, 503]", [{"status": "503"}, {"status": " 500"}]),
    ("lists", 'level in [error, "warn"]', [{"level": "warn"}, {"level": "WARN"}]),
    ("lists", "flag in [true]", [{"flag": 1}]),
    # Patterns.
    ("patterns", 'path ~ "/api/*"', [{"path": "/api/users"}, {"path": "/v2/api/users"}, {"path": "/API/Users"}]),
    ("patterns", 'path ~ "/api"', [{"path": "/api/users"}]),
    ("patterns", 'file ~ "app.log"', [{"file": "appXlog"}, {"file": "APP.LOG"}]),
    ("patterns", 'id ~ "a?c"', [{"id": "abc"}, {"id": "ac"}, {"id": "abbc"}, {"id": "AbC"}]),
    ("patterns", r'name ~ "a\*"', [{"name": "a*"}, {"name": "ab"}, {"name": "A*"}]),
    ("patterns", r'name ~ "what\?"', [{"name": "what?"}, {"name": "whats"}]),
    ("patterns", 'name ~ "[x]*"', [{"name": "[x]yz"}, {"name": "x"}]),
    ("patterns", 'name ~ "(a+)"', [{"name": "(A+)"}]),
    ("patterns", 'name ~ "*"', [{"name": ""}]),
    ("patterns", 'status ~ "5*"', [{"status": 503}, {"status": "503"}]),
    ("patterns", 'name ~ "A*"', [{"name": "abc"}, {"name": "xabc"}]),
    ("patterns", 'name ~ "CAF?"', [{"name": "café"}, {"name": "CAFÉ"}]),
    ("patterns", 'name ~ "?"', [{"name": "😀"}, {"name": "é"}]),
    ("patterns", 'name ~ "??"', [{"name": "😀"}, {"name": "ab"}]),
    ("patterns", 'name ~ "a?b"', [{"name": "a😀b"}, {"name": "aéb"}]),
    ("patterns", 'name ~ "a??b"', [{"name": "a😀b"}]),
    ("patterns", 'name ~ "*😀"', [{"name": "hi 😀"}]),
    ("patterns", 'msg ~ "a*b"', [{"msg": "a\nb"}]),
    ("patterns", 'name ~ "x"', [{"name": "X"}]),
    # v1 behavior that is unchanged.
    ("unchanged", "level = error and status >= 500", [{"level": "error", "status": 503}]),
    ("unchanged", "user.id = 42", [{"user": {"id": 42}}]),
    ("unchanged", "level in [warn, error]", [{"level": "info"}]),
    ("unchanged", "(level = warn or level = error) and status = 200", [{"level": "error", "status": 200}]),
]

CURATED_ERRORS = [
    ("errors", q) for q in [
        "status = ", 'status = "abc', r'msg = "a\qb"', 'msg = "abc\\', "a = 1 b = 2", "a ! 1", "a == 1",
        "a = and", "latency > 5x", "a = 1.", "a = -1.2.3", "a > 3sec", "a = 5e2", "-x = 1", "user. = 1",
        "count(a)", "a = 1 and Exists(b)", "a ~ abc", "a ~ 5", "(a = 1", "a in []", "a in [1,]",
        "a = 1 and", "exists()", "", "a ~", 'a = = 1 and b = "x',
    ]
] + [
    ("error columns", q) for q in [
        'path ~ "/café" and', 'path ~ "/😀" and', 'name = "😀😀" or', 'a = "😀" b',
        'a = "😀" and #', 'x = 😀', 'tag = "🚀🚀🚀" and status = 5x', '"😀" = a',
        'a = "é😀é" and (b = 1', 'a = "😀\\q"', 'a = "😀" and b = "unterminated',
        'a = "😀" and count(b)', 'a = "😀" and c ~ 5', 'a = "😀" and d in []', 'name ~ "😀" and',
    ]
]

SAMPLE = [
    '{"level": "error", "status": 503, "path": "/api/users"}',
    '{"level": "info",  "status": 200, "path": "/health"}',
    "",
    "not json at all",
    "[1, 2, 3]",
    '{"level": "error", "status": " 500 ", "path": "/API/orders", "tags": ["retry", null]}',
    '{"level": "warn", "status": 429, "path": "/api/orders", "tags": ["retry"], "note": null}',
    '{"level": "info", "status": NaN}',
]

CLI_CASES = [
    # (name, args using {a} and {b} for files, stdin)
    ("filters a file, skipping invalid lines", ["status >= 500", "{a}"], ""),
    ("prints lines exactly as read", ["level = info", "{a}"], ""),
    ("no match exits 1", ["status = 418", "{a}"], ""),
    ("--count", ["--count", "level = error", "{a}"], ""),
    ("--count with no match", ["--count", "status = 418", "{a}"], ""),
    ("reads stdin", ["status = 429"], "\n".join(SAMPLE) + "\n"),
    ("several files in order", ["level = error", "{b}", "{a}"], ""),
    ("- means stdin", ["status = 502", "{a}", "-"], '{"status": 502}\n'),
    ("patterns and arrays", ['path ~ "/api/*" and tags != retry', "{a}"], ""),
    ("exists with null", ["exists(note)", "{a}"], ""),
    ("invalid query", ["status >= "], ""),
    ("invalid query column", ['path ~ "/😀" and', "{a}"], ""),
    ("unreadable file", ["level = error", "{missing}"], ""),
]


# A log for --fields/--sort: numbers at many magnitudes, mixed types, nested
# objects with numeric keys, strings that need escaping.
OUTPUT_LOG = [
    '{"id": 1, "lat": 5.0, "path": "/api/users", "user": {"region": "eu", "id": 7}}',
    '{"id": 2, "lat": " 3 ", "path": "/health"}',
    '{"id": 3, "lat": 1e21, "path": "/api/orders", "user": {"region": null}}',
    '{"id": 4, "lat": 0.00001, "path": "/api/orders/17"}',
    '{"id": 5, "lat": -0.0, "path": "/v2/api/search"}',
    '{"id": 6, "lat": 1e16, "path": "/static/app.js"}',
    '{"id": 7, "lat": "zeta", "path": "/api/café"}',
    '{"id": 8, "lat": [10, 9], "path": "/api/users"}',
    '{"id": 9, "lat": true, "path": "/health"}',
    '{"id": 10, "lat": null, "path": "/api/users"}',
    '{"id": 11, "path": "/api/orders"}',
    '{"id": 12, "lat": "0x10", "path": "/api/x"}',
    '{"id": 13, "lat": 1.5e-7, "path": "/api/y"}',
    '{"id": 14, "lat": {"b": 1, "2": 0, "a": [1e300, -1e-9]}, "path": "/api/z"}',
    '{"id": 15, "lat": "", "path": "/api/w"}',
    '{"id": 16, "lat": 123456789012345678901234, "path": "/api/v"}',
    '{"id": 17, "lat": 9007199254740993, "path": "/api/u", "note": "tab\\there \\u2028 ctl\\u0001 \\"q\\""}',
    '{"id": 18, "lat": "Infinity", "path": "/api/t", "tags": ["😀", "é", null]}',
    '{"id": 19, "lat": 3, "path": "/api/s", "user": {"10": "x", "9": "y", "region": "us"}}',
    '{"id": 20, "lat": 1e400, "path": "/api/r"}',
    '{"id": 21, "lat": "b", "path": "/api/q"}',
    '{"id": 22, "lat": "B", "path": "/api/p"}',
    '{"id": 23, "lat": "😀", "path": "/api/o"}',
    '{"id": 24, "lat": "～", "path": "/api/n"}',
]
OUTPUT_CLI_CASES = [
    ("fields: numbers", ["--fields", "id,lat", "exists(id)", "{out}"]),
    ("fields: nested and null", ["--fields", "path,user.region,user", "exists(user)", "{out}"]),
    ("fields: escapes and arrays", ["--fields", "note,tags", "id >= 17", "{out}"]),
    ("fields: spaces and repeats", ["--fields", " lat , id,lat", "id < 4", "{out}"]),
    ("fields: later --fields wins", ["--fields", "lat", "--fields", "id", "id < 3", "{out}"]),
    ("fields: missing everywhere", ["--fields", "nope", "id < 3", "{out}"]),
    ("sort ascending", ["--sort", "lat", "exists(id)", "{out}"]),
    ("sort descending", ["--sort", "-lat", "exists(id)", "{out}"]),
    ("sort with fields", ["--fields", "id,lat", "--sort", "lat", "exists(id)", "{out}"]),
    ("sort descending with fields", ["--sort", "-lat", "--fields", "lat", "exists(id)", "{out}"]),
    ("sort by nested field", ["--sort", "user.region", "--fields", "id", "exists(id)", "{out}"]),
    ("sort by missing field keeps order", ["--sort", "nope", "--fields", "id", "id <= 5", "{out}"]),
    ("sort strings", ["--sort", "path", "--fields", "path", "exists(path)", "{out}"]),
    ("sort across files", ["--sort", "-lat", "--fields", "lat", "exists(lat)", "{b}", "{out}"]),
    ("sort and count", ["--count", "--sort", "lat", "exists(lat)", "{out}"]),
    ("invalid field", ["--fields", "id,,lat", "exists(id)", "{out}"]),
    ("invalid field name", ["--fields", "1id", "exists(id)", "{out}"]),
    ("invalid sort field", ["--sort", "-", "exists(id)", "{out}"]),
    ("unknown option", ["--limit", "3", "exists(id)", "{out}"]),
    ("option after query is a file", ["exists(id)", "--count"]),
]

def run_dashq_cli(args, stdin, files):
    real = [a.format(**files) for a in args]
    proc = subprocess.run(["dashq", *real], input=stdin, capture_output=True, text=True, timeout=30)
    return proc.returncode, proc.stdout, proc.stderr


def main() -> None:
    cases = {"match": [], "error": [], "cli": []}
    for area, query, records in CURATED:
        for record, result in zip(records, dashq_matches(query, records)):
            cases["match"].append({"area": area, "query": query, "record": record, "expected": result})

    rng = random.Random(329)
    pool = distinct_records(rng, 40)
    for _ in range(160):
        query = rand_query(rng)
        records = rng.sample(pool, 4)
        result = dashq_matches(query, records)
        if isinstance(result, tuple):
            continue
        for record, expected in zip(records, result):
            cases["match"].append({"area": "fuzz", "query": query, "record": record, "expected": expected})

    error_queries = list(CURATED_ERRORS)
    while len(error_queries) < len(CURATED_ERRORS) + 40:
        query = rand_bad_query(rng)
        if isinstance(dashq_matches(query, [{}]), tuple):
            error_queries.append(("fuzz errors", query))
    for area, query in error_queries:
        result = dashq_matches(query, [{}])
        assert isinstance(result, tuple), f"expected an error for {query!r}"
        cases["error"].append({"area": area, "query": query, "column": result[1]})

    import os
    import tempfile
    from fuzz import line_for, rand_options

    base_files = {"a": "\n".join(SAMPLE) + "\n", "b": '{"level": "error", "status": 502}\n',
                  "out": "\n".join(OUTPUT_LOG) + "\n"}
    plans = [(name, args, stdin, {}) for name, args, stdin in CLI_CASES]
    plans += [(name, args, "", {}) for name, args in OUTPUT_CLI_CASES]
    for k in range(60):
        text = "\n".join(line_for(rng) for _ in range(rng.randint(6, 20))) + "\n"
        query = rng.choice(["not exists(nope)", rand_query(rng)])
        plans.append((f"fuzz cli {k}", rand_options(rng) + [query, "{r}"], "", {"r": text}))

    with tempfile.TemporaryDirectory() as tmp:
        for name, args, stdin, extra in plans:
            contents = dict(base_files, **extra)
            files = {"missing": os.path.join(tmp, "missing.log")}
            for key, text in contents.items():
                files[key] = os.path.join(tmp, f"{key}.log")
                with open(files[key], "w", encoding="utf-8") as handle:
                    handle.write(text)
            code, out, err = run_dashq_cli(args, stdin, files)
            column = None
            if code == 2 and "error: column " in err:
                column = int(err.split("error: column ")[1].split(":")[0])
            cases["cli"].append({"name": name, "args": args, "stdin": stdin, "exit": code,
                                 "stdout": out, "error_column": column,
                                 "files": {k: v for k, v in contents.items() if "{" + k + "}" in " ".join(args)}})

    with open("/task/tests/cases.json", "w") as handle:
        json.dump(cases, handle, ensure_ascii=False, indent=1)
    by_area = {}
    for c in cases["match"] + cases["error"]:
        by_area[c["area"]] = by_area.get(c["area"], 0) + 1
    print(json.dumps(by_area, ensure_ascii=False))
    print({k: len(v) for k, v in cases.items() if isinstance(v, list)})


if __name__ == "__main__":
    main()
