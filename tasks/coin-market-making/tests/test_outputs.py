"""Trusted, independent settlement verifier. Never imports submitted Python."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import random
import resource
import secrets
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time

TARGET = 587
CASES = [(v, theta, informed) for v in (5, 35) for theta in range(41)
         for informed in ("A", "B")]
WORKER = '''import importlib.util, json, pathlib, sys
source = pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0, str(source.parent))
spec = importlib.util.spec_from_file_location("coin_submission", source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
policy = getattr(module, "quote", None)
if not callable(policy):
    raise TypeError("trader.py must expose quote(observation)")
for line in sys.stdin:
    result = policy(json.loads(line))
    print(json.dumps(result, allow_nan=False, separators=(",", ":")), flush=True)
'''


class SubmissionError(Exception):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise SubmissionError("duplicate JSON field")
        result[key] = value
    return result


class TrustedGame:
    def __init__(self, value, theta, informed_id):
        self.value = value
        self.types = [bot == informed_id for bot in ("A", "B")]
        self.reservations = [value if informed else theta for informed in self.types]
        self.caps = [60 if informed else 40 for informed in self.types]
        self.executed = [0, 0]
        self.cash = self.position = 0
        self.history = []

    def observation(self):
        r = len(self.history) + 1
        if r > 10:
            raise SubmissionError("game already completed")
        return {"round": r, "seconds": r * 2 - 1, "rounds_left": 11 - r,
                "cash": self.cash, "position": self.position,
                "history": deepcopy(self.history)}

    def step(self, q):
        if type(q) is not dict or set(q) != {"bid", "ask", "bid_size", "ask_size"}:
            raise SubmissionError("quote must have exactly the four required fields")
        if any(type(x) is not int for x in q.values()):
            raise SubmissionError("quote prices and sizes must be integers")
        if not (0 <= q["bid"] < q["ask"] <= 40
                and 1 <= q["bid_size"] <= 100 and 1 <= q["ask_size"] <= 100):
            raise SubmissionError("quote outside allowed prices or sizes")
        if len(self.history) == 10:
            raise SubmissionError("too many decisions")
        record = {"round": len(self.history) + 1, "quote": dict(q),
                  "bid_filled": 0, "ask_filled": 0, "fills": []}
        for side, direction in (("bid", 1), ("ask", -1)):
            price, available = q[side], q[side + "_size"]
            requests = [0, 0]
            for i in range(2):
                wants = (price - self.reservations[i]) * direction > 0
                if wants:
                    requests[i] = min(available, self.caps[i] - self.executed[i])
            if requests[0] and requests[1]:
                assigned = [min(available // 2, request) for request in requests]
                unused = available - sum(assigned)
                for i in range(2):
                    take = min(unused, requests[i] - assigned[i])
                    assigned[i] += take
                    unused -= take
            else:
                assigned = requests
            for i, lots in enumerate(assigned):
                if lots:
                    self.executed[i] += lots
                    self.position += direction * lots
                    self.cash -= direction * lots * price
                    record[side + "_filled"] += lots
                    record["fills"].append({"bot_id": "AB"[i], "side": side,
                                            "price": price, "size": lots})
        self.history.append(record)
        return deepcopy(record)

    def settle(self):
        return self.cash + self.position * self.value


def resource_limits():
    if sys.platform.startswith("linux"):
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_FSIZE, (2 * 1024**2, 2 * 1024**2))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))


class Client:
    def __init__(self, workspace, local, budget, per_call=1.0):
        self.workspace, self.local, self.budget = workspace, local, budget
        self.per_call = per_call

    def __enter__(self):
        self.log = tempfile.TemporaryFile()
        privileges = {}
        if not self.local:
            # Independent OS identities and private workspaces prevent a policy
            # from reading verifier state or another game's files/processes.
            uid = 100000 + secrets.randbelow(1000000000)
            for path in [self.workspace, *self.workspace.rglob("*")]:
                os.chown(path, uid, uid)
            self.workspace.chmod(0o700)
            privileges = {"user": uid, "group": uid, "extra_groups": []}
        self.start = time.monotonic()
        self.deadline = self.start + min(5.0, self.budget)
        self.buffer = b""
        try:
            self.process = subprocess.Popen(
                [sys.executable, "-I", "-B", "-u", str(self.workspace / "_runner.py"),
                 str(self.workspace / "trader.py")],
                cwd=self.workspace, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=self.log, start_new_session=True, preexec_fn=resource_limits,
                env={"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(self.workspace),
                     "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}, **privileges)
        except Exception:
            self.log.close()
            raise
        return self

    def ask(self, observation):
        deadline = min(time.monotonic() + self.per_call, self.deadline)
        try:
            self.process.stdin.write((json.dumps(observation) + "\n").encode())
            self.process.stdin.flush()
        except BrokenPipeError as exc:
            raise SubmissionError("policy exited before responding") from exc
        while b"\n" not in self.buffer:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([self.process.stdout], [], [], remaining)[0]:
                raise SubmissionError("policy exceeded its call, game, or suite time budget")
            chunk = os.read(self.process.stdout.fileno(), 4096)
            if not chunk:
                self.log.seek(0)
                details = self.log.read(2000).decode(errors="replace")
                raise SubmissionError("policy exited without a quote: " + details)
            self.buffer += chunk
            if len(self.buffer) > 4096:
                raise SubmissionError("oversized response or stdout logging")
        line, self.buffer = self.buffer.split(b"\n", 1)
        if self.buffer.strip():
            raise SubmissionError("unexpected extra stdout output")
        try:
            return json.loads(line, object_pairs_hook=unique_object)
        except (ValueError, UnicodeError) as exc:
            raise SubmissionError("policy returned invalid JSON or printed to stdout") from exc

    def __exit__(self, *_args):
        try:
            os.killpg(self.process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except PermissionError:
            # Local macOS sandbox: do not turn an already-exited bad policy
            # into a verifier error merely because its group cannot be signaled.
            if self.process.poll() is None:
                self.process.kill()
        self.process.wait()
        self.elapsed = time.monotonic() - self.start
        self.process.stdin.close()
        self.process.stdout.close()
        self.log.close()


def snapshot(source, destination):
    """Take a bounded copy before executing any submission code."""
    if source.is_symlink() or not source.is_file():
        raise SubmissionError("missing trader.py or unsupported symlink")
    inputs = [(source, destination / "trader.py")]
    assets = source.parent / "trader_assets"
    if assets.exists() or assets.is_symlink():
        if assets.is_symlink() or not assets.is_dir():
            raise SubmissionError("trader_assets must be a real directory")
        for path in assets.rglob("*"):
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise SubmissionError("unsupported asset type or symlink")
            if path.is_file():
                inputs.append((path, destination / "trader_assets" / path.relative_to(assets)))
    if len(inputs) > 1024 or sum(src.stat().st_size for src, _ in inputs) > 16 * 1024**2:
        raise SubmissionError("submission exceeds 16 MiB or 1024 files")
    (destination / "trader_assets").mkdir()
    for src, dst in inputs:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        dst.chmod(0o755 if src.stat().st_mode & 0o111 else 0o644)
    (destination / "_runner.py").write_text(WORKER)
    # The pristine public simulator is importable as `market`, as in practice.
    # It is the verifier's own copy, never /app/market.py, so edits there are ignored.
    shutil.copyfile(Path(__file__).with_name("market.py"), destination / "market.py")


def evaluate(source, local=False, selected=None, per_call=1.0):
    report = {"reward": 0, "target_mean_pnl": TARGET, "mode": "local" if local else "container",
              "cases": [], "policy_seconds": 0.0}
    fixtures = list(CASES if selected is None else selected)
    random.SystemRandom().shuffle(fixtures)
    try:
        with tempfile.TemporaryDirectory(prefix="coin-bundle-") as bundle_name:
            bundle = Path(bundle_name)
            snapshot(source, bundle)
            for value, theta, informed in fixtures:
                case = {"V": value, "theta": theta, "informed_id": informed}
                report["cases"].append(case)
                game = TrustedGame(value, theta, informed)
                budget = 120 - report["policy_seconds"]
                if budget <= 0:
                    raise SubmissionError("policy exceeded the 120-second suite budget")
                with tempfile.TemporaryDirectory(prefix="coin-game-") as workspace_name:
                    workspace = Path(workspace_name)
                    shutil.copytree(bundle, workspace, dirs_exist_ok=True)
                    client = Client(workspace, local, budget, per_call)
                    try:
                        with client:
                            for _ in range(10):
                                game.step(client.ask(game.observation()))
                    except SubmissionError as exc:
                        case["error"] = str(exc)
                        raise
                    finally:
                        report["policy_seconds"] += getattr(client, "elapsed", 0.0)
                case.update(pnl=game.settle(), cash=game.cash, position=game.position,
                            history=game.history)
        total = sum(case["pnl"] for case in report["cases"])
        n = len(fixtures)
        report.update(completed_games=n, total_pnl=total, mean_pnl=total / n,
                      positive_games=sum(case["pnl"] > 0 for case in report["cases"]),
                      worst_pnl=min(case["pnl"] for case in report["cases"]))
        # A selected subset is useful for testing failures, never for a pass.
        report["reward"] = int(len(fixtures) == len(CASES) and set(fixtures) == set(CASES)
                               and total >= TARGET * len(CASES)
                               and report["policy_seconds"] <= 120)
        report["status"] = "passed" if report["reward"] else "below_target"
    except SubmissionError as exc:
        report.update(status="invalid_submission", error=str(exc))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission", type=Path, default=Path("/app/trader.py"))
    parser.add_argument("--rewards", type=Path, default=Path("/logs/verifier"))
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    args.rewards.mkdir(parents=True, exist_ok=True)
    (args.rewards / "reward.txt").write_text("0\n")
    if not args.local:
        if os.geteuid() != 0:
            raise RuntimeError("container verifier must start as root")
        for path in (Path("/tests"), Path("/solution"), args.rewards):
            if path.exists():
                path.chmod(0o700)
    try:
        report = evaluate(args.submission.absolute(), args.local)
    except Exception as exc:
        report = {"reward": 0, "status": "verifier_error", "error": repr(exc)}
    (args.rewards / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    (args.rewards / "reward.txt").write_text(str(report["reward"]) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "cases"}, indent=2))
    return 2 if report["status"] == "verifier_error" else 0 if report["reward"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
