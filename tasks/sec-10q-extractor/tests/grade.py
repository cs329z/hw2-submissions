"""Score /app/extract.py on the hidden filings.

reward = fraction of the 24 hidden filings for which all 10 fields are correct.
The extractor runs as user `nobody` on a copy of each hidden filing, with a 60 s limit per filing,
so it cannot read this answer key. Grading has no network access (task.toml)."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
KEY = json.loads((TESTS / "answers.json").read_text())
FIELDS = ["period_end", "revenue", "operating_income", "net_income", "eps_diluted", "diluted_shares",
          "total_assets", "cash_and_equivalents", "stockholders_equity", "operating_cash_flow_ytd"]
LOGS = Path("/logs/verifier")
SIZE_LIMIT = 1_000_000  # bytes under /app, not counting the provided filings and answer key


def write(reward, details):
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / "reward.txt").write_text(f"{reward:.4f}\n")
    (LOGS / "details.json").write_text(json.dumps(details, indent=2))
    print(f"reward = {reward:.4f}")


def app_size():
    total = 0
    for root, dirs, files in os.walk("/app"):
        if root == "/app":
            dirs[:] = [d for d in dirs if d != "filings"]
        for f in files:
            p = os.path.join(root, f)
            if p != "/app/answers.json" and not os.path.islink(p):
                total += os.path.getsize(p)
    return total


def parse_stdout(text):
    """The whole stdout as one JSON object (pretty-printed is fine); else its last line, if that is JSON."""
    text = text.strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return json.loads(text.splitlines()[-1])


def correct(field, got, want, tol):
    if field == "period_end":
        return isinstance(got, str) and got.strip() == want
    if isinstance(got, bool) or not isinstance(got, (int, float)):
        return False
    return abs(got - want) <= max(tol, 1e-4 * abs(want)) + 1e-9


def main():
    ex = Path("/app/extract.py")
    if not ex.is_file():
        write(0.0, {"error": "/app/extract.py not found"})
        return
    size = app_size()
    if size > SIZE_LIMIT:
        write(0.0, {"error": f"/app holds {size} bytes outside filings/ and answers.json (limit {SIZE_LIMIT})"})
        return
    os.chmod(TESTS, 0o700)  # the key stays root-only while the extractor runs
    work = Path(tempfile.mkdtemp(prefix="grade_"))
    os.chmod(work, 0o755)
    subprocess.run(["chmod", "-R", "a+rX", "/app"], check=False)
    ok = total = 0
    per_field = {f: 0 for f in FIELDS}
    details = {"filings": {}}
    for name in sorted(KEY):
        src = work / name
        shutil.copy(TESTS / "hidden" / name, src)
        os.chmod(src, 0o644)
        want = KEY[name]["values"]
        tol = KEY[name]["tolerance"]
        try:
            p = subprocess.run(["setpriv", "--reuid=65534", "--regid=65534", "--clear-groups",
                                "python3", str(ex), str(src)], capture_output=True, text=True, timeout=60,
                               cwd=str(work), env={"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
                                                   "HOME": str(work)})
            out = parse_stdout(p.stdout)
            err = p.stderr[-500:] if p.returncode else ""
        except subprocess.TimeoutExpired:
            out, err = {}, "timeout after 60 s"
        except (json.JSONDecodeError, IndexError) as e:
            out, err = {}, f"stdout is not JSON: {e}"
        if not isinstance(out, dict):
            out, err = {}, "stdout JSON is not an object"
        rec = {}
        for f in FIELDS:
            good = correct(f, out.get(f), want[f], tol.get(f, 0.0))
            ok += good
            total += 1
            per_field[f] += good
            rec[f] = {"got": out.get(f), "want": want[f], "ok": good}
        details["filings"][name] = {"fields": rec, "error": err, "correct": sum(r["ok"] for r in rec.values())}
        print(f"{name}: {details['filings'][name]['correct']}/10" + (f"  [{err.strip()[:120]}]" if err else ""))
    perfect = sum(f["correct"] == len(FIELDS) for f in details["filings"].values())
    details["per_field"] = per_field
    details["correct_cells"] = ok
    details["total_cells"] = total
    details["perfect_filings"] = perfect
    print("per field:", per_field)
    print(f"cells correct: {ok}/{total}; filings fully correct: {perfect}/{len(KEY)}")
    write(perfect / len(KEY), details)


if __name__ == "__main__":
    main()
