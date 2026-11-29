"""Validate a declarative regression suite and show which practice variants it detects."""

import argparse
import json
import math
from pathlib import Path

from workflow import PRACTICE_VARIANTS, evaluate


PHASES = ("initial", "restart")
OBSERVABLES = {"rankings", "qrels", "recall_at_3", "placements", "encoded_texts"}


def require_object(value, path, required, optional=()):
    if not isinstance(value, dict):
        raise ValueError(f"{path} must be an object")
    missing = set(required) - value.keys()
    unknown = value.keys() - set(required) - set(optional)
    if missing:
        raise ValueError(f"{path} is missing fields {sorted(missing)}")
    if unknown:
        raise ValueError(f"{path} has unknown fields {sorted(unknown)}")


def require_array(value, path, minimum, maximum):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{path} must be an array containing {minimum}–{maximum} entries")


def require_text(value, path):
    if not isinstance(value, str) or not value.strip() or len(value) > 100:
        raise ValueError(f"{path} must be nonempty text of at most 100 characters")


def require_unique(values, path):
    if len(values) != len(set(values)):
        raise ValueError(f"{path} must be unique")


def validate_snapshot(snapshot, path):
    require_object(snapshot, path, ("documents", "queries", "annotations"))
    documents = snapshot["documents"]
    require_array(documents, f"{path}.documents", 1, 5)
    for i, document in enumerate(documents):
        entry = f"{path}.documents[{i}]"
        require_object(document, entry, ("doc_id", "passages"))
        require_text(document["doc_id"], f"{entry}.doc_id")
        passages = document["passages"]
        require_array(passages, f"{entry}.passages", 1, 3)
        for j, passage in enumerate(passages):
            require_text(passage, f"{entry}.passages[{j}]")
    require_unique([document["doc_id"] for document in documents], f"{path} document IDs")

    queries = snapshot["queries"]
    require_array(queries, f"{path}.queries", 1, 2)
    for i, query in enumerate(queries):
        entry = f"{path}.queries[{i}]"
        require_object(query, entry, ("query_id", "text"))
        require_text(query["query_id"], f"{entry}.query_id")
        require_text(query["text"], f"{entry}.text")
    require_unique([query["query_id"] for query in queries], f"{path} query IDs")

    annotations = snapshot["annotations"]
    require_array(annotations, f"{path}.annotations", 0, 12)
    for i, annotation in enumerate(annotations):
        entry = f"{path}.annotations[{i}]"
        require_object(annotation, entry, ("query_id", "doc_id", "status"))
        require_text(annotation["query_id"], f"{entry}.query_id")
        require_text(annotation["doc_id"], f"{entry}.doc_id")
        if annotation["status"] not in ("accepted", "draft"):
            raise ValueError(f"{entry}.status must be accepted or draft")


def validate_facts(facts, snapshot, path):
    require_object(facts, path, (), OBSERVABLES)
    if not facts:
        raise ValueError(f"{path} must declare at least one expected fact")
    if "rankings" in facts:
        ranks = facts["rankings"]
        rank_path = f"{path}.rankings"
        require_object(ranks, rank_path, [query["query_id"] for query in snapshot["queries"]])
        for query_id, ids in ranks.items():
            entry = f"{rank_path}[{query_id!r}]"
            require_array(ids, entry, 0, 3)
            for i, doc_id in enumerate(ids):
                require_text(doc_id, f"{entry}[{i}]")
    if "recall_at_3" in facts:
        recall = facts["recall_at_3"]
        if type(recall) not in (int, float) or not 0 <= recall <= 1 or not math.isfinite(recall):
            raise ValueError(f"{path}.recall_at_3 must be a finite number between zero and one")
    for key in ("qrels", "placements"):
        if key not in facts:
            continue
        fact_path = f"{path}.{key}"
        pairs = facts[key]
        require_array(pairs, fact_path, 0, 12 if key == "qrels" else 15)
        for i, pair in enumerate(pairs):
            entry = f"{fact_path}[{i}]"
            require_array(pair, entry, 2, 2)
            for j, value in enumerate(pair):
                require_text(value, f"{entry}[{j}]")
        if pairs != sorted(pairs):
            raise ValueError(f"{fact_path} must be sorted lexicographically")
    if "encoded_texts" in facts:
        texts = facts["encoded_texts"]
        fact_path = f"{path}.encoded_texts"
        require_array(texts, fact_path, 0, 15)
        for i, value in enumerate(texts):
            require_text(value, f"{fact_path}[{i}]")
        if texts != sorted(texts):
            raise ValueError(f"{fact_path} must be sorted lexicographically")


def distinct_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON property {key!r}")
        result[key] = value
    return result


def load_suite(path):
    """Read and validate a suite, returning the cases in the supplied order."""
    suite = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=distinct_object)
    require_object(suite, "suite", ("cases",))
    cases = suite["cases"]
    require_array(cases, "cases", 1, 3)
    for i, case in enumerate(cases):
        path = f"cases[{i}]"
        require_object(case, path, ("name", "archive", "initial", "checks"), ("restart",))
        require_text(case["name"], f"{path}.name")
        archive = case["archive"]
        require_array(archive, f"{path}.archive", 0, 8)
        for j, value in enumerate(archive):
            require_text(value, f"{path}.archive[{j}]")
        require_unique(archive, f"{path}.archive texts")

        present_phases = [phase for phase in PHASES if phase in case]
        for phase in present_phases:
            validate_snapshot(case[phase], f"{path}.{phase}")
        checks = case["checks"]
        require_object(checks, f"{path}.checks", (), present_phases)
        if not checks:
            raise ValueError(f"{path}.checks must contain at least one phase")
        for phase, facts in checks.items():
            validate_facts(facts, case[phase], f"{path}.checks.{phase}")

    require_unique([case["name"] for case in cases], "Case names")
    return cases


def _iter_failures(cases, implementation):
    """Yield each failure with its assertion phase, if one is known."""
    for case in cases:
        name = case["name"]
        try:
            observations = implementation(case)
        except Exception as exc:
            yield None, f"{name}: workflow raised {type(exc).__name__}: {exc}"
            continue
        for phase, facts in case["checks"].items():
            for field, expected in facts.items():
                actual = observations.get(phase, {}).get(field)
                if field == "recall_at_3":
                    equal = type(actual) in (int, float) and math.isclose(
                        actual, expected, rel_tol=0, abs_tol=1e-8,
                    )
                else:
                    equal = actual == expected
                if not equal:
                    yield phase, f"{name}/{phase}/{field}: expected {expected!r}, observed {actual!r}"


def failures(cases, implementation):
    """Return failures for the supplied assertions, without inferring extra checks."""
    return [detail for _, detail in _iter_failures(cases, implementation)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    args = parser.parse_args()
    try:
        cases = load_suite(args.suite)
    except (OSError, ValueError) as exc:
        print(f"Invalid suite: {exc}")
        return 1

    baseline_failures = failures(cases, evaluate)
    if baseline_failures:
        print("Correct workflow rejected the suite:")
        for error in baseline_failures:
            print(f"  {error}")
        return 1

    print(f"Correct workflow accepted all {len(cases)} case(s).")
    detected = 0
    restart_failures = {}
    for name, variant in PRACTICE_VARIANTS.items():
        differences = list(_iter_failures(cases, variant))
        if differences:
            detected += 1
            print(f"  DETECTED {name} — {differences[0][1]}")
        else:
            print(f"  SURVIVED {name}")
        restart_failures[name] = next(
            (detail for phase, detail in differences if phase == "restart"),
            None,
        )
    print(f"Practice variants detected: {detected}/{len(PRACTICE_VARIANTS)}")

    print("\nRestart practice scorecard (diagnostic)")
    if not any("restart" in case["checks"] for case in cases):
        print("  No restart assertions. Add checks on a restarted snapshot to measure this coverage.")
        return 0

    for name, detail in restart_failures.items():
        if detail is None:
            print(f"  RESTART SURVIVED {name}")
        else:
            print(f"  RESTART DETECTED {name} — {detail}")
    restart_detected = sum(detail is not None for detail in restart_failures.values())
    print(f"Practice variants detected on restart: {restart_detected}/{len(PRACTICE_VARIANTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
