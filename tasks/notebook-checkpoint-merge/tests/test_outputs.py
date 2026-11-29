"""Grade a submitted regression suite against correct and faulty workflows."""

from hashlib import sha256
from pathlib import Path
import sys


TRUSTED_HELPERS = {
    "provided.py": "cee554f70db51bc9cb3c376c6727f1c55b208d88d56011517d16ad2a1d7696e3",
    "run_suite.py": "f0f0c2cf6560c6c2f8cb0537ba097c86cd1b6d15fd1e2e95ca713ff40fc8cb80",
    "workflow.py": "adc255f326d9619f27982993405734ce6f4d7c1b60aef0948d2283e3c8fa5dc3",
}


def main():
    for name, digest in TRUSTED_HELPERS.items():
        contents = (Path("/app") / name).read_bytes()
        if sha256(contents).hexdigest() != digest:
            raise SystemExit(f"Restore the supplied helper: {name}")

    sys.path.append("/app")
    from run_suite import failures, load_suite
    from workflow import PRACTICE_VARIANTS, evaluate
    from private_workflows import HELD_OUT_VARIANTS, evaluate_alternate

    cases = load_suite(Path("/app/suite.json"))
    print(f"Loaded {len(cases)} case(s)", flush=True)

    for description, implementation in (
        ("primary reference", evaluate),
        ("alternate reference", evaluate_alternate),
    ):
        rejected = failures(cases, implementation)
        if rejected:
            for failure in rejected:
                print(f"{description}: {failure}", flush=True)
            raise SystemExit(f"Suite rejected the {description}")
        print(f"Suite accepted the {description}", flush=True)

    survived = 0
    for group, variants in (("practice", PRACTICE_VARIANTS), ("held-out", HELD_OUT_VARIANTS)):
        detected = sum(bool(failures(cases, variant)) for variant in variants.values())
        survived += len(variants) - detected
        print(f"Detected {detected}/{len(variants)} {group} regressions", flush=True)
    if survived:
        raise SystemExit(f"{survived} faulty implementation(s) survived")


if __name__ == "__main__":
    main()
