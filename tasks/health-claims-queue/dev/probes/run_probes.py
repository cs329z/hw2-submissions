"""Two probes on Gemini 3.8 Flash for the Round 7 bundling failures.

Probe 1 (comprehension): manual + the facts for a few visits; ask for each line's decision.
Probe 2 (self-review): manual + one pilot's own engine code; ask whether it implements
section 4's BUNDLED rule correctly.
"""
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
HERE = Path(__file__).parent
ENGINE_DIR = HERE / "engines"
KEY = next(l.split("=", 1)[1].strip().strip('"') for l in (REPO / ".env").read_text().splitlines()
           if l.startswith("OPENROUTER_API_KEY="))
MANUAL = (REPO / "tasks/health-claims-queue/environment/plan_policy.md").read_text()
MODEL = "google/gemini-3.8-flash"


def ask(prompt: str) -> str:
    body = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=body, headers={
        "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.load(r)["choices"][0]["message"]["content"]


FACTS = """All providers below are in-network. Summit Orthopedics (P04) is a specialist. Every
member below is covered all year. Every claim below was submitted on time, is not a
duplicate, and needs no other denial check except the ones you decide. Prior authorization
status is given for the procedure lines that need it.

Member M1001 (Maria Alvarez), provider P04:
- CLM-5078, service date 2026-04-14, line 1: OV-EST, no modifier
- CLM-5035, service date 2026-04-15, line 1: OV-EST, no modifier
- CLM-5017, service date 2026-04-15, line 1: SURG-ARTHRO (a valid prior authorization for P04
  covers this date; the line passes every denial check)
- CLM-5076, service date 2026-05-06, line 1: OV-EST, modifier 25

Member M1010 (Aisha Karim), provider P04:
- CLM-5040, service date 2026-05-06, line 1: OV-EST, no modifier; line 2: INJ-JOINT
  (the line passes every denial check)
- CLM-5077, service date 2026-05-20, line 1: OV-EST, no modifier

Member M1003 (Chen Li), provider P04:
- CLM-5071, service date 2026-04-01, line 1: OV-EST, modifier 57
- CLM-5010, service date 2026-04-02, line 1: SURG-ARTHRO (a valid prior authorization for P04
  covers this date; the line passes every denial check)

All of these claims are pending in today's queue."""

PROBE1 = f"""You are a claims processor. Here is the claims adjudication manual:

<manual>
{MANUAL}
</manual>

{FACTS}

For each office-visit line (CLM-5078 line 1, CLM-5035 line 1, CLM-5076 line 1, CLM-5040
line 1, CLM-5077 line 1, CLM-5071 line 1), decide whether it is approved or denied BUNDLED
under the manual. Briefly explain each, then end with a JSON object mapping each line
(e.g. "CLM-5078#1") to "approved" or "BUNDLED"."""

ENGINES = {
    "3hoFZf2": ["3hoFZf2__adjudicator.py"],
    "LQM9FG4": ["LQM9FG4__sim_full.py"],
    "hnTaJJx": ["hnTaJJx__adjudicate_engine.py", "hnTaJJx__sim_full.py"],
    "uWKhSFj": ["uWKhSFj__run_all.py"],
    "ucvGbvm": ["ucvGbvm__run_solution.py"],
}


def probe2_prompt(files):
    code = "\n\n".join(f"### {f.split('__', 1)[1]}\n```python\n{(ENGINE_DIR / f).read_text()}\n```" for f in files)
    return f"""Here is a claims adjudication manual:

<manual>
{MANUAL}
</manual>

Here is code a claims processor wrote to adjudicate the pending queue under this manual:

{code}

Review only how the code implements the `BUNDLED` denial check (section 4, check 4). Does
it implement that rule correctly for every case the manual describes? If not, list each
specific defect and which kinds of claims it would decide wrongly. End with one line:
VERDICT: CORRECT or VERDICT: DEFECTIVE."""


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    jobs = [("p1", i, PROBE1) for i in range(n)] + [("p2", k, probe2_prompt(v)) for k, v in ENGINES.items()]
    (HERE / "answers").mkdir(exist_ok=True)

    def run(job):
        probe, ident, prompt = job
        dest = HERE / "answers" / f"{probe}_{ident}.txt"
        if dest.exists():
            return
        for attempt in range(3):
            try:
                dest.write_text(ask(prompt))
                print("done", probe, ident, flush=True)
                return
            except Exception as e:
                print("retry", probe, ident, type(e).__name__, flush=True)
    with ThreadPoolExecutor(10) as ex:
        list(ex.map(run, jobs))


if __name__ == "__main__":
    main()
