"""Run isolated practice games. Hidden parameters stay in this parent process.

Each game copies trader.py, trader_assets/, and the public market.py into a
fresh workspace, matching what the grader runs. Other files beside trader.py
are not importable.
"""
import argparse
import json
import os
from pathlib import Path
import random
import resource
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from market import Game, cases


def limits():
    if sys.platform.startswith("linux"):
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_FSIZE, (2 * 1024**2, 2 * 1024**2))


def snapshot(trader, destination):
    """Copy only the graded files: trader.py and trader_assets/.

    Like the grader, practice games run from a fresh workspace. The public
    simulator is importable as `market`; other files next to /app/trader.py
    (play.py, worker.py, scratch files) are not.
    """
    trader = Path(trader)
    if trader.is_symlink() or not trader.is_file():
        raise ValueError(f"missing trader file or unsupported symlink: {trader}")
    files = [(trader, destination / "trader.py")]
    assets = trader.parent / "trader_assets"
    if assets.is_symlink() or (assets.exists() and not assets.is_dir()):
        raise ValueError("trader_assets must be a real directory")
    if assets.is_dir():
        for path in assets.rglob("*"):
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise ValueError(f"unsupported asset type or symlink: {path}")
            if path.is_file():
                files.append((path, destination / "trader_assets" / path.relative_to(assets)))
    if len(files) > 1024 or sum(src.stat().st_size for src, _ in files) > 16 * 1024**2:
        raise ValueError("submission exceeds 16 MiB or 1024 files")
    (destination / "trader_assets").mkdir(parents=True, exist_ok=True)
    for src, dst in files:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        dst.chmod(0o755 if src.stat().st_mode & 0o111 else 0o644)
    # The public simulator is importable as `market`, exactly as in grading.
    shutil.copyfile(Path(__file__).with_name("market.py"), destination / "market.py")


class PolicyProcess:
    """One game's policy process, started in a fresh copy of the submission."""
    def __init__(self, bundle, worker=None):
        self.bundle = Path(bundle)
        self.worker = Path(worker or Path(__file__).with_name("worker.py")).resolve()

    def __enter__(self):
        self.workspace = tempfile.TemporaryDirectory(prefix="coin-practice-")
        workspace = Path(self.workspace.name)
        shutil.copytree(self.bundle, workspace, dirs_exist_ok=True)
        self.source = workspace / "trader.py"
        self.log = tempfile.TemporaryFile()
        self.started = time.monotonic()
        self.buffer = b""
        self.process = subprocess.Popen(
            [sys.executable, "-I", "-B", "-u", str(self.worker), str(self.source)],
            cwd=self.source.parent, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=self.log, start_new_session=True, preexec_fn=limits,
            env={"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
                 "HOME": str(self.source.parent), "PYTHONDONTWRITEBYTECODE": "1"})
        return self

    def ask(self, observation):
        deadline = min(time.monotonic() + 1, self.started + 5)
        self.process.stdin.write((json.dumps(observation) + "\n").encode())
        self.process.stdin.flush()
        while b"\n" not in self.buffer:
            left = deadline - time.monotonic()
            if left <= 0 or not select.select([self.process.stdout], [], [], left)[0]:
                raise TimeoutError("policy exceeded 1 second per call or 5 seconds per game")
            chunk = os.read(self.process.stdout.fileno(), 4096)
            if not chunk:
                self.log.seek(0)
                raise RuntimeError("policy exited: " + self.log.read(2000).decode(errors="replace"))
            self.buffer += chunk
            if len(self.buffer) > 4096:
                raise ValueError("oversized response or output printed to stdout")
        line, self.buffer = self.buffer.split(b"\n", 1)
        if self.buffer.strip():
            raise ValueError("extra stdout output")
        return json.loads(line)

    def __exit__(self, *_args):
        try:
            os.killpg(self.process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except PermissionError:
            # Some macOS host sandboxes reject signals to an already-exited
            # process group. A still-running direct child can be killed alone.
            if self.process.poll() is None:
                self.process.kill()
        self.process.wait()
        self.process.stdin.close()
        self.process.stdout.close()
        self.log.close()
        self.workspace.cleanup()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trader", type=Path, default=Path("/app/trader.py"))
    parser.add_argument("--exhaustive", action="store_true")
    parser.add_argument("--games", type=int, default=100)
    parser.add_argument("--seed", type=int, default=329)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.games < 1:
        parser.error("--games must be positive")
    rng = random.Random(args.seed)
    fixtures = cases() if args.exhaustive else [rng.choice(cases()) for _ in range(args.games)]
    rng.shuffle(fixtures)
    results = []
    with tempfile.TemporaryDirectory(prefix="coin-practice-bundle-") as bundle:
        snapshot(args.trader, Path(bundle))
        for value, theta, informed in fixtures:
            game = Game(value, theta, informed)
            with PolicyProcess(bundle) as process:
                for _ in range(10):
                    game.step(process.ask(game.observation()))
            results.append({"V": value, "theta": theta, "informed_id": informed,
                            "pnl": game.settle(), "history": game.history})
    mean = sum(r["pnl"] for r in results) / len(results)
    summary = {"games": len(results), "mean_pnl": mean,
               "positive_games": sum(r["pnl"] > 0 for r in results),
               "worst_pnl": min(r["pnl"] for r in results)}
    print(json.dumps(summary, indent=2))
    if args.output:
        args.output.write_text(json.dumps({"summary": summary, "games": results}, indent=2) + "\n")


if __name__ == "__main__":
    main()
