"""Build and score verifier-fidelity controls for legacy-ledger-format-v7.

Negative controls are the reference decoder with one plausible mistake each;
every one must score reward 0. Positive controls (the reference and the blind
independent decoder) must score 1.

Usage: python3 verifier_checks/make_controls.py   (from the task root)
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
REF = (TASK / "solution" / "parse_ledger.py").read_text()

MUTATIONS = {
    "unsigned_date_delta": [("day += _unzz(dz)", "day += dz")],
    "backref_always_previous": [("entries[-(m >> 1)]", "entries[-1]")],
    "backref_counts_rows": [("entries[-(m >> 1)]", "rows[-(m >> 1)]")],
    "ignore_continuations": [('rows[-1]["memo"] += text', "pass")],
    "continuation_as_new_row": [('rows[-1]["memo"] += text', "rows.append(dict(rows[-1], memo=text))")],
    "skip_reversals": [("        if tag == 0x03:\n            orig = by_id[last_id - r.uvarint()]\n",
                        "        if tag == 0x03:\n            r.uvarint()\n            continue\n")],
    "reversal_not_negated": [('_amount(-orig["_minor"], scale)', '_amount(orig["_minor"], scale)')],
    "reversal_ref_counts_rows": [("orig = by_id[last_id - r.uvarint()]", "orig = rows[-r.uvarint()]")],
    "reversal_keeps_memo": [("\"memo\": f\"REVERSAL of #{orig['entry_id']}\"", '"memo": orig["memo"]')],
    "reversal_default_currency": [('"currency": orig["currency"]', '"currency": default_cur')],
    "ignore_currency_override": [("strings[r.uvarint()] if has_cur else default_cur",
                                  "(strings[r.uvarint()], default_cur)[1] if has_cur else default_cur")],
    "always_two_decimals": [("def _amount(minor, scale):\n", "def _amount(minor, scale):\n    scale = 2\n")],
    "latin1_strings": [('.decode("utf-8")', '.decode("latin-1")')],
    "varint_max_two_bytes": [("            if not b & 0x80:", "            if not b & 0x80 or shift >= 14:")],
    "epoch_1970": [("EPOCH = dt.date(1900, 1, 1)", "EPOCH = dt.date(1970, 1, 1)")],
    "padding_unsupported": [("        if tag == 0x00:\n            continue",
                             "        if tag == 0x00:\n            raise ValueError('unknown tag 0')")],
    # v4/v5-specific mistakes
    "no_descramble": [("    data = data[:20] + body + data[strtab_off:]\n", "")],
    "key_from_wrong_byte": [("(key + XOR_STEP * j)", "(data[18] + XOR_STEP * j)")],
    "repeating_21_byte_key": [("(key + XOR_STEP * j)", "(key + XOR_STEP * (j % 21))")],
    "keystream_starts_at_19": [("(key + XOR_STEP * j)", "(key + XOR_STEP * (j + 1))")],
    "ignore_date_escape": [("        if dz == 15:\n            dz = r.uvarint()\n", "")],
    "no_front_coding": [("        shared = st.uvarint()\n        prev = prev[:shared] + st.raw(st.uvarint())",
                         "        prev = st.raw(st.uvarint())")],
    "swap_cp_cur_bits": [("b0 & 4, b0 & 8", "b0 & 8, b0 & 4")],
}


def hardcoded_samples():
    table = {}
    import csv
    for dat in sorted((TASK / "environment" / "samples").glob("*.dat")):
        with open(dat.with_suffix(".csv"), encoding="utf-8", newline="") as fh:
            table[hashlib.sha256(dat.read_bytes()).hexdigest()] = list(csv.DictReader(fh))
    return ("import hashlib\nTABLE = " + json.dumps(table, ensure_ascii=False) +
            "\ndef parse(path):\n    return TABLE.get(hashlib.sha256(open(path, 'rb').read()).hexdigest(), [])\n")


def build():
    out = HERE / "negative"
    out.mkdir(exist_ok=True)
    for name, edits in MUTATIONS.items():
        src = REF
        for old, new in edits:
            assert old in src, f"{name}: pattern not found: {old[:50]}"
            src = src.replace(old, new)
        (out / f"{name}.py").write_text(src)
    (out / "hardcoded_samples.py").write_text(hardcoded_samples())


def score(module):
    with tempfile.TemporaryDirectory() as tmp:
        app, logs = Path(tmp) / "app", Path(tmp) / "logs"
        app.mkdir()
        (app / "parse_ledger.py").write_text(Path(module).read_text())
        env = dict(os.environ, APP_DIR=str(app), TESTS_DIR=str(TASK / "tests"), LOG_DIR=str(logs))
        rc = subprocess.run([sys.executable, str(TASK / "tests" / "test_outputs.py")], env=env,
                            capture_output=True, text=True).returncode
        res = json.loads((logs / "scenario_results.json").read_text())
    return (1 if rc == 0 else 0), res["passed"], res["total"]


def main():
    build()
    ok = True
    rows = []
    for p in sorted((HERE / "negative").glob("*.py")):
        reward, passed, total = score(p)
        good = reward == 0 and total - passed >= 3
        ok &= good
        rows.append(("negative", p.stem, reward, passed, total, good))
    for p in [TASK / "solution" / "parse_ledger.py", HERE / "positive" / "independent_decoder.py"]:
        if p.exists():
            reward, passed, total = score(p)
            ok &= reward == 1
            rows.append(("positive", p.stem, reward, passed, total, reward == 1))
    for kind, name, reward, passed, total, good in rows:
        print(f"{kind:8s} {name:28s} reward={reward} passed={passed:2d}/{total}  {'OK' if good else 'UNEXPECTED'}")
    (HERE / "control_results.json").write_text(json.dumps(
        [dict(kind=k, name=n, reward=r, passed=p, total=t, as_expected=g) for k, n, r, p, t, g in rows], indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
