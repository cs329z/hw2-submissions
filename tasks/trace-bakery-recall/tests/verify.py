"""Black-box grading for the bakery recall task."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time
from isolation import lock_verifier_sources, run_program


HERE = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_text())


def source_hashes(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob('*')) if p.is_file() and not p.is_symlink()}


def quantity_rows(rows, identity_fields):
    if not isinstance(rows,list):
        raise ValueError('notice output must be a list of rows')
    result = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {*identity_fields, 'boxes'}:
            raise ValueError(f'expected quantity fields {identity_fields} and boxes')
        if type(row['boxes']) is not int or row['boxes'] <= 0:
            raise ValueError('boxes must be a positive integer')
        key = tuple(row[k] for k in identity_fields)
        if not all(isinstance(item,str) for item in key) or key in result:
            raise ValueError(f'invalid or duplicated key {key!r}')
        result[key] = row['boxes']
    return result


def lot_rows(rows):
    return quantity_rows(rows, ('store', 'sku', 'lot'))


def dispatch_rows(rows):
    return quantity_rows(rows, ('store', 'tag'))


def store_bounds(rows):
    if not isinstance(rows, list):
        raise ValueError("stores must be a list of per-store bounds")
    bounds = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"store", "min_boxes", "max_boxes"}:
            raise ValueError("invalid fields in a store bound")
        store = row["store"]
        lower, upper = row["min_boxes"], row["max_boxes"]
        if not isinstance(store, str) or store in bounds:
            raise ValueError("store name must occur exactly once among reported bounds")
        if type(lower) is not int or type(upper) is not int or not (0 <= lower <= upper and upper > 0):
            raise ValueError("store bounds require integers with 0 <= minimum <= maximum and a positive maximum")
        bounds[store] = (lower, upper)
    return bounds


def check_plan(plan, policy):
    if not isinstance(plan, dict) or set(plan) != {"worst_boxes", "first", "if_affected", "if_clear"}:
        return "inspection plan requires worst_boxes, first, if_affected and if_clear"
    if type(plan["worst_boxes"]) is not int or plan["worst_boxes"] != policy["worst_boxes"]:
        return f"reported worst case {plan['worst_boxes']!r}, optimum {policy['worst_boxes']}"
    first = plan["first"]
    if not isinstance(first, str) or first not in policy["first_options"]:
        return f"first inspection {first!r} cannot attain the stated optimum"
    for outcome, allowed in policy["first_options"][first].items():
        second = plan[outcome]
        if allowed is None:
            if second is not None:
                return f"{outcome} is impossible for first tote {first!r}; expected null"
        elif not isinstance(second, str) or second not in allowed:
            return f"second inspection {second!r} on {outcome} cannot attain the optimum for first tote {first!r}"
    return None


def compare(actual, expected, policies):
    if not isinstance(actual, dict) or set(actual) != set(expected):
        raise ValueError("returned notice IDs differ from the request set")
    totals = {"lots": 0, "stores": 0, "dispatch": 0}
    examples = {}
    plan_errors = {}
    for notice, truth in expected.items():
        report = actual[notice]
        required_fields = {"lots", "stores", "dispatch"}
        if not isinstance(report, dict) or not required_fields <= report.keys():
            raise ValueError(f"{notice}: requires lots, stores and dispatch")
        if notice in policies:
            required_fields.add("inspection")
        if set(report) != required_fields:
            plan_errors[notice] = f"expected report fields {sorted(required_fields)}"
        elif notice in policies:
            reason = check_plan(report["inspection"], policies[notice])
            if reason:
                plan_errors[notice] = reason
        for kind, normalize in (("lots", lot_rows), ("stores", store_bounds), ("dispatch", dispatch_rows)):
            counts, reference = normalize(report[kind]), normalize(truth[kind])
            for key in sorted(set(counts) | set(reference)):
                if counts.get(key) != reference.get(key):
                    totals[kind] += 1
                    examples.setdefault(kind, (notice, key, reference.get(key), counts.get(key)))
    if any(totals.values()) or plan_errors:
        details = [f"{kind}: {notice} {key!r}, expected {correct!r}, got {found!r}"
                   for kind, (notice, key, correct, found) in examples.items()]
        if plan_errors:
            notice, reason = next(iter(plan_errors.items()))
            details.append(f"inspection: {notice} {reason}")
        raise ValueError(f"{totals['lots']} lot rows, {totals['stores']} store ranges, "
                         f"{totals['dispatch']} dispatch tag rows and "
                         f"{len(plan_errors)} inspection plans differ. "
                         + " | ".join(details))


def grade(app, receipt):
    lock_verifier_sources(HERE)
    checks={}
    deadline=time.monotonic()+54
    def check(name,fn):
        try:
            fn()
            checks[name]={'passed':True}
        except Exception as error:
            checks[name]={'passed':False,'reason':str(error)}
    def integrity():
        if source_hashes(app/'incident') != load(HERE/'expected/public-files.json'):
            raise ValueError('original public incident files differ from the published bytes')
    def compare_case(actual, case):
        expected = HERE / 'expected'
        compare(actual, load(expected / f'{case}.expected.json'), load(expected / f'{case}.policies.json'))
    def submitted():
        target=app/'pull-list.json'
        descriptor=os.open(target,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor,encoding='utf-8') as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError('public pull list must be a regular JSON file')
            compare_case(json.load(stream), 'public')
    check('original public records',integrity)
    check('saved public pull list',submitted)
    for case in ('north','west','south'):
        def hidden(case=case):
            budget=deadline-time.monotonic()
            if budget<=0:
                raise TimeoutError('total verifier execution time exhausted')
            actual=run_program(app,HERE/'fixtures'/case,budget)
            compare_case(actual, case)
        check('unseen incident '+case,hidden)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text(json.dumps(checks,indent=2)+'\n')
    for label,outcome in checks.items():
        print(('PASS' if outcome['passed'] else 'FAIL'),label,outcome.get('reason',''))
    return all(v['passed'] for v in checks.values())


if __name__=='__main__':
    app=Path(os.environ.get('BAKERY_APP_DIR','/app')).resolve()
    receipt=Path(os.environ.get('BAKERY_CHECKS_LOG','/logs/verifier/bakery-checks.json'))
    sys.exit(0 if grade(app,receipt) else 1)
