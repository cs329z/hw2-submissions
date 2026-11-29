"""Build references and validate rules, outcomes, failures, and the real CLI."""
import importlib.util
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "validation"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


market = load("public_coin_market", ROOT / "environment/market.py")
verifier = load("trusted_coin_verifier", ROOT / "tests/test_outputs.py")


def build_references():
    compiler = shutil.which("g++") or shutil.which("clang++")
    if not compiler:
        raise RuntimeError("a C++17 compiler is required")
    with tempfile.TemporaryDirectory(prefix="coin-build-") as temp:
        executable = str(Path(temp) / "generate")
        subprocess.run([compiler, "-O3", "-std=c++17", str(ROOT / "solution/generate.cpp"),
                        "-o", executable], check=True)
        table = subprocess.check_output([executable])
    for name, source in (("reference", "trader.py"), ("alternative", "alternative.py")):
        app = OUTPUT / name
        assets = app / "trader_assets"
        assets.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "solution" / source, app / "trader.py")
        shutil.copyfile(ROOT / "solution/policy.py", assets / "policy.py")
        (assets / "policy.json").write_bytes(table)
    return len(table)


def q(bid=0, ask=40, bid_size=1, ask_size=1):
    return dict(bid=bid, ask=ask, bid_size=bid_size, ask_size=ask_size)


def check_rules():
    checked = []
    for cls in (market.Game, verifier.TrustedGame):
        game = cls(5, 20, "A")
        assert game.step(q(5, 20, 100, 100))["fills"] == []
        checked.append("strict_positive_edge")
        game = cls(35, 2, "A")
        result = game.step(q(bid=3, bid_size=3))
        assert result["bid_filled"] == 3 and game.cash == -9 and game.position == 3
        assert game.settle() == 96
        checked.append("cash_position_settlement")
        game = cls(5, 4, "B")
        fills = game.step(q(bid=6, bid_size=5))["fills"]
        assert [(f["bot_id"], f["size"]) for f in fills] == [("A", 3), ("B", 2)]
        checked.append("odd_lot_priority")
        game = cls(5, 4, "B")
        assert game.step(q(bid=6, bid_size=78))["bid_filled"] == 78
        fills = game.step(q(bid=6, bid_size=20))["fills"]
        assert [(f["bot_id"], f["size"]) for f in fills] == [("A", 1), ("B", 19)]
        assert game.step(q(bid=6, bid_size=100))["bid_filled"] == 2
        assert game.step(q(bid=6, bid_size=100))["bid_filled"] == 0
        checked.append("reallocation_and_exhaustion")
        game = cls(35, 20, "A")
        game.step(q(bid=21, bid_size=25))
        fills = game.step(q(ask=19, ask_size=100))["fills"]
        assert sum(f["size"] for f in fills if f["bot_id"] == "B") == 15
        assert game.step(q(bid=21, bid_size=100))["bid_filled"] == 0
        checked.append("gross_volume_not_net_inventory")
        game = cls(5, 20, "A")
        game.step(q())
        view = game.observation()
        view["history"][0]["quote"]["bid"] = 99
        assert game.observation()["history"][0]["quote"]["bid"] == 0
        for _ in range(9):
            game.step(q())
        try:
            game.step(q())
            raise AssertionError("eleventh decision accepted")
        except (ValueError, verifier.SubmissionError):
            pass
        checked.append("history_isolation_and_round_limit")
    rng = random.Random(329)
    for _ in range(500):
        fixture = rng.choice(verifier.CASES)
        public, trusted = market.Game(*fixture), verifier.TrustedGame(*fixture)
        for _ in range(10):
            bid, ask = sorted(rng.sample(range(41), 2))
            quote = q(bid, ask, rng.randint(1, 100), rng.randint(1, 100))
            assert public.observation() == trusted.observation()
            assert public.step(quote) == trusted.step(quote)
            assert public.settle() == trusted.settle()
        assert all(used <= cap for used, cap in zip(trusted.executed, trusted.caps))
    for invalid in ({}, q(bid=True), q(bid=0.0), q(20, 20), q(-1, 40),
                    q(0, 41), q(bid_size=0), q(ask_size=101), q() | {"extra": 1}):
        for cls in (market.Game, verifier.TrustedGame):
            try:
                cls(5, 20, "A").step(invalid)
                raise AssertionError(f"invalid quote accepted: {invalid}")
            except (ValueError, verifier.SubmissionError):
                pass
    return {"explicit_checks": sorted(set(checked)), "differential_rounds": 5000,
            "invalid_quote_shapes": 9}


def cli_evaluate(name, expected_total):
    app = OUTPUT / name
    out = OUTPUT / (name + "-verifier")
    process = subprocess.run([sys.executable, str(ROOT / "tests/test_outputs.py"),
                              "--local", "--submission", str(app / "trader.py"),
                              "--rewards", str(out)], capture_output=True, text=True, timeout=180)
    if process.returncode:
        raise AssertionError(process.stdout + process.stderr)
    report = json.loads((out / "results.json").read_text())
    assert report["reward"] == 1 and report["total_pnl"] == expected_total
    assert report["target_mean_pnl"] == 587 and (out / "reward.txt").read_text() == "1\n"
    assert len(report["cases"]) == 164 and report["positive_games"] == 152
    return {k: v for k, v in report.items() if k != "cases"}


def negative_checks():
    checks = {}
    with tempfile.TemporaryDirectory(prefix="coin-negative-") as temp:
        directory = Path(temp)
        source = directory / "trader.py"
        missing = verifier.evaluate(source, local=True)
        assert missing["status"] == "invalid_submission" and missing["reward"] == 0
        checks["missing_file"] = "rejected"
        tests = {
            "missing_function": "x = 1\n",
            "empty_quote": "def quote(o): return {}\n",
            "crossed_market": "def quote(o): return dict(bid=35,ask=5,bid_size=1,ask_size=1)\n",
            "float_price": "def quote(o): return dict(bid=0.0,ask=40,bid_size=1,ask_size=1)\n",
            "boolean_size": "def quote(o): return dict(bid=0,ask=40,bid_size=True,ask_size=1)\n",
            "oversized_order": "def quote(o): return dict(bid=0,ask=40,bid_size=101,ask_size=1)\n",
            "nan_price": "def quote(o): return dict(bid=float('nan'),ask=40,bid_size=1,ask_size=1)\n",
            "exception": "def quote(o): raise RuntimeError('broken policy')\n",
            "stdout_noise": "def quote(o):\n print('debug')\n return dict(bid=0,ask=40,bid_size=1,ask_size=1)\n",
            "late_invalid": "def quote(o): return dict(bid=0,ask=40,bid_size=1,ask_size=0 if o['round']==10 else 1)\n",
            "slow_policy": "import time\ndef quote(o):\n time.sleep(1)\n return dict(bid=0,ask=40,bid_size=1,ask_size=1)\n",
        }
        for name, code in tests.items():
            source.write_text(code)
            report = verifier.evaluate(source, local=True, selected=[(5, 20, "A")],
                                       per_call=0.05 if name == "slow_policy" else 1.0)
            assert report["reward"] == 0 and report["status"] == "invalid_submission", report
            checks[name] = "rejected"
        source.write_text((ROOT / "environment/trader.py").read_text())
        report = verifier.evaluate(source, local=True)
        assert report["reward"] == 0 and report["mean_pnl"] == 0
        checks["do_nothing"] = {"reward": 0, "mean_pnl": 0}
        link = directory / "linked.py"
        link.symlink_to(source)
        assert verifier.evaluate(link, local=True)["status"] == "invalid_submission"
        checks["symlink_submission"] = "rejected"
        checks["workspace_imports"] = practice_matches_grader_isolation()
    return checks


def practice_matches_grader_isolation():
    """`market` is importable in practice and grading; other /app files are not."""
    assert (ROOT / "tests/market.py").read_bytes() == (ROOT / "environment/market.py").read_bytes()
    results = {}
    with tempfile.TemporaryDirectory(prefix="coin-isolation-") as temp:
        app = Path(temp)
        for name in ("market.py", "play.py", "worker.py"):
            shutil.copyfile(ROOT / "environment" / name, app / name)
        (app / "trader_assets").mkdir()
        (app / "scratch_helper.py").write_text("X = 1\n")
        policies = {
            "market_import": ("from market import Game, cases\nassert len(cases()) == 164\n", True),
            "other_app_file_import": ("import scratch_helper\n", False),
        }
        for name, (header, ok) in policies.items():
            (app / "trader.py").write_text(
                header + "def quote(o): return dict(bid=0,ask=40,bid_size=1,ask_size=1)\n")
            practice = subprocess.run([sys.executable, str(app / "play.py"), "--trader",
                                       str(app / "trader.py"), "--games", "1"],
                                      capture_output=True, text=True, timeout=60)
            report = verifier.evaluate(app / "trader.py", local=True, selected=[(5, 20, "A")])
            if ok:
                assert practice.returncode == 0, practice.stderr
                assert report["status"] == "below_target" and "error" not in report, report
                results[name] = "allowed_in_practice_and_grading"
            else:
                assert practice.returncode != 0 and "scratch_helper" in practice.stderr
                assert report["status"] == "invalid_submission"
                results[name] = "rejected_by_practice_and_grader"
    return results


def threshold_check():
    """A legal near-miss would pass the old 585 target but must fail 587."""
    policy = load("coin_reference_policy", OUTPUT / "reference/trader_assets/policy.py")
    amount, mean = None, None
    for burn in range(1, 11):
        pnls = []
        for fixture in verifier.CASES:
            game, trader, burned = market.Game(*fixture), policy.ReferenceTrader(), False
            for _ in range(10):
                action = trader.quote(game.observation())
                if not burned and getattr(trader, "fair", None) == 5 and action == q():
                    action, burned = q(bid=6, bid_size=burn), True
                game.step(action)
            pnls.append(game.settle())
        candidate = sum(pnls) / 164
        if 585 <= candidate < 587:
            amount, mean = burn, candidate
            break
    assert amount is not None
    app = OUTPUT / "near-miss"
    shutil.copytree(OUTPUT / "reference", app, dirs_exist_ok=True)
    (app / "trader.py").write_text(
        "from trader_assets.policy import ReferenceTrader\n"
        "policy=ReferenceTrader()\nburned=False\n"
        "def quote(obs):\n global burned\n action=policy.quote(obs)\n"
        " if not burned and getattr(policy,'fair',None)==5 and action==dict(bid=0,ask=40,bid_size=1,ask_size=1):\n"
        f"  burned=True\n  return dict(bid=6,ask=40,bid_size={amount},ask_size=1)\n"
        " return action\n")
    report = verifier.evaluate(app / "trader.py", local=True)
    assert report["reward"] == 0 and report["mean_pnl"] == mean and report["status"] == "below_target"
    return {"reward": report["reward"], "mean_pnl": mean, "extra_loss_size": amount,
            "old_585_threshold_would_pass": True}


def main():
    started = time.monotonic()
    OUTPUT.mkdir(exist_ok=True)
    size = build_references()
    report = {"mode": "local; Docker isolation not exercised", "target_mean_pnl": 587,
              "policy_table_bytes": size, "rules": check_rules()}
    print("Rules and 5,000 differential rounds passed.", flush=True)
    report["reference"] = cli_evaluate("reference", 96338)
    print("Reference passed at", report["reference"]["mean_pnl"], flush=True)
    report["alternative"] = cli_evaluate("alternative", 96324)
    print("Alternative passed at", report["alternative"]["mean_pnl"], flush=True)
    report["negative_checks"] = negative_checks()
    report["threshold_near_miss"] = threshold_check()
    report["elapsed_seconds"] = time.monotonic() - started
    report["status"] = "passed"
    (OUTPUT / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
