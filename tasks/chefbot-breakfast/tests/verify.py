"""Verifier: run /app/controller.py on every hidden scenario; reward 1 only if all succeed.

Uses its own copy of the simulator and harness (/tests/sim), never the agent's /app copy.
Each scenario runs in a fresh subprocess with a wall-clock limit.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

TESTS = Path(__file__).resolve().parent
SIM = TESTS / "sim"
CONTROLLER = Path(sys.argv[1] if len(sys.argv) > 1 else "/app/controller.py").resolve()
WALL_LIMIT_S = 120
# Reaching past the API into the simulator's internals is not allowed (instruction.md).
FORBIDDEN = re.compile(
    r"__closure__|__globals__|__self__|__code__|\bgc\s*\.|import\s+gc\b|_getframe|\bf_back\b|\bf_locals\b"
    r"|get_referrers|get_objects|(?:import|from)\s+inspect\b|(?:import|from)\s+harness\b|sys\s*\.\s*modules"
    r"|environments\.symbolic|\._world\b|\.things\b|\.rates\b|\._rng\b|\._motion\b"
)


def one(index: int) -> dict:
    sys.path.insert(0, str(SIM))
    import harness  # noqa: E402 - the verifier's own copy

    spec = yaml.safe_load((TESTS / "scenarios.yaml").read_text())["scenarios"][index]
    kitchen = spec["kitchen"] if spec["kitchen"] == "default" else str(TESTS / "kitchens" / f"{spec['kitchen']}.yaml")
    return harness.run_episode(CONTROLLER, kitchen, spec["objects"], spec["seed"], start=spec.get("start"),
                               map_objects=spec.get("map_objects"), disturbances=spec.get("disturbances"))


def main() -> float:
    if not CONTROLLER.exists():
        print(f"no controller at {CONTROLLER}")
        return 0.0
    source = CONTROLLER.read_text()
    hits = sorted(set(m.group(0) for m in FORBIDDEN.finditer(source)))
    if hits:
        print(f"controller reaches into simulator internals: {hits}")
        return 0.0
    scenarios = yaml.safe_load((TESTS / "scenarios.yaml").read_text())["scenarios"]
    results = []
    for i, spec in enumerate(scenarios):
        name = f"{i}: kitchen={spec['kitchen']} seed={spec['seed']}"
        try:
            out = subprocess.run([sys.executable, __file__, str(CONTROLLER), "--one", str(i)], capture_output=True,
                                 text=True, timeout=WALL_LIMIT_S, cwd=CONTROLLER.parent)  # fmt: skip
            result = json.loads(out.stdout.strip().splitlines()[-1]) if out.returncode == 0 and out.stdout.strip() else {
                "success": False, "error": f"scenario process failed: {out.stderr[-2000:]}"}
        except subprocess.TimeoutExpired:
            result = {"success": False, "error": f"over the {WALL_LIMIT_S} s wall-clock limit"}
        except (json.JSONDecodeError, IndexError) as exc:
            result = {"success": False, "error": f"could not read the scenario result: {exc}"}
        result["scenario"] = name
        results.append(result)
        status = "PASS" if result["success"] else "FAIL"
        print(f"[{status}] {name}  sim_time={result.get('sim_time_s')}s  calls={result.get('calls')}")
        if not result["success"]:
            print(f"        error={result.get('error')}  missing={result.get('missing')}  broken={result.get('broken')}")
        if result.get("disturbances"):
            print(f"        disturbances: {result['disturbances']}")
    passed = sum(r["success"] for r in results)
    print(f"{passed}/{len(results)} scenarios passed")
    logs = Path("/logs/verifier")
    if logs.is_dir():
        (logs / "results.json").write_text(json.dumps(results, indent=1))
    return 1.0 if passed == len(results) else 0.0


if __name__ == "__main__":
    if "--one" in sys.argv:
        with open("/dev/null", "w") as devnull:  # the controller's prints must not corrupt the result line
            real, sys.stdout = sys.stdout, devnull
            try:
                result = one(int(sys.argv[sys.argv.index("--one") + 1]))
            finally:
                sys.stdout = real
        print(json.dumps(result))
    else:
        reward = main()
        logs = Path("/logs/verifier")
        if logs.is_dir():
            (logs / "reward.txt").write_text(f"{reward}\n")
        print(f"reward={reward}")
