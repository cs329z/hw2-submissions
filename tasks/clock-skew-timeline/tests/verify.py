import csv
import gzip
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTPUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/app/timeline.csv")
TOLERANCE_US = 1000


def micros(text):
    text = text.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        raise ValueError(f"timestamp without a timezone: {text}")
    delta = moment.astimezone(timezone.utc) - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds


def load(handle):
    rows = {}
    for row in csv.DictReader(handle):
        rows[(row["service"].strip(), int(row["line"]))] = row["timestamp"]
    return rows


def main():
    with gzip.open(HERE / "truth.csv.gz", "rt", newline="") as handle:
        truth = {key: micros(value) for key, value in load(handle).items()}
    if not OUTPUT.is_file():
        print(f"FAIL {OUTPUT} does not exist")
        return 0.0
    try:
        with OUTPUT.open(newline="") as handle:
            got = load(handle)
    except Exception as error:
        print(f"FAIL could not read {OUTPUT}: {type(error).__name__}: {error}")
        return 0.0

    missing = [key for key in truth if key not in got]
    if missing:
        print(f"FAIL {len(missing)} log lines are missing from the output, for example {missing[:3]}")
        return 0.0

    services = sorted({service for service, _ in truth})
    passed = True
    for service in services:
        errors = []
        bad = 0
        for key, want in truth.items():
            if key[0] != service:
                continue
            try:
                error = abs(micros(got[key]) - want)
            except Exception:
                error = float("inf")
            errors.append(error)
            if error > TOLERANCE_US:
                bad += 1
        errors.sort()
        worst = errors[-1]
        median = errors[len(errors) // 2]
        status = "PASS" if bad == 0 else "FAIL"
        passed = passed and bad == 0
        print(
            f"{status} {service}: {len(errors)} lines, {bad} off by more than 1 ms, "
            f"median error {median / 1000:.3f} ms, worst {worst / 1000:.3f} ms"
        )
    return 1.0 if passed else 0.0


if __name__ == "__main__":
    reward = main()
    Path("/logs/verifier").mkdir(parents=True, exist_ok=True)
    Path("/logs/verifier/reward.txt").write_text(f"{reward:g}\n")
    print(f"reward {reward:g}")
