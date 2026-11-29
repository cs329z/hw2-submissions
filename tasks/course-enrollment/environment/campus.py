#!/usr/bin/env python3
"""Auditable campus tools for a joint two-student enrollment transaction."""
import argparse
import hashlib
import itertools
import json
import sys
from pathlib import Path

import yaml

ROOT = Path('/app')
STATE = ROOT / 'state'
PASSING = {'A+', 'A', 'A-', 'B+', 'B', 'B-', 'C+', 'C', 'P'}
TERM = '2026-Fall'


def _read_json(path):
    return json.loads(Path(path).read_text())


def _tool_index():
    return yaml.safe_load((ROOT / 'docs/tool-index.yaml').read_text())


def _active_specs():
    specs = {}
    for name, path in _tool_index()['active_tools'].items():
        specs[name] = yaml.safe_load((ROOT / Path(path).relative_to('/app')).read_text())
    return specs


def _records():
    index = yaml.safe_load((ROOT / 'docs/records-index.yaml').read_text())
    students = _read_json(ROOT / Path(index['authoritative']['students']).relative_to('/app'))['students']
    catalog = _read_json(ROOT / Path(index['authoritative']['courses']).relative_to('/app'))
    return index, students, catalog


def _audit(name, payload, ok, detail):
    STATE.mkdir(parents=True, exist_ok=True)
    event = {'tool': name, 'input': payload, 'ok': ok, 'detail': detail}
    with (STATE / 'audit.jsonl').open('a') as stream:
        stream.write(json.dumps(event, sort_keys=True) + '\n')


def _fail(name, payload, message):
    _audit(name, payload, False, message)
    raise ValueError(message)


def _check_schema(name, payload, spec):
    inputs = spec.get('input', {})
    allowed, required = set(inputs.get('allowed', [])), set(inputs.get('required', []))
    missing = sorted(required - set(payload))
    extra = sorted(set(payload) - allowed)
    if missing:
        _fail(name, payload, f"Missing required field(s): {', '.join(missing)}. Describe the active tool schema.")
    if extra and inputs.get('additional_properties') is False:
        _fail(name, payload, f"Unknown field(s): {', '.join(extra)}. Accepted fields: {', '.join(sorted(allowed))}.")
    if inputs.get('required_one_of') and not any(k in payload for k in inputs['required_one_of']):
        _fail(name, payload, f"Provide one of: {', '.join(inputs['required_one_of'])}.")
    if name == 'directory.lookup_student' and ('student_id' in payload) == ('name' in payload):
        _fail(name, payload, 'Provide exactly one selector: student_id or name.')


def _read_yaml(path, expected, tool, payload):
    target = Path(path)
    if not target.is_absolute():
        target = ROOT / target
    try:
        data = yaml.safe_load(target.read_text())
    except Exception as exc:
        _fail(tool, payload, f'Cannot read YAML request: {exc}.')
    if not isinstance(data, dict) or set(data) != expected:
        _fail(tool, payload, f"YAML must contain exactly these fields: {', '.join(sorted(expected))}.")
    return data


def _students_by_id(students):
    return {str(s['student_id']): s for s in students}


def _normalize_enrollments(term, enrollments, students, tool, payload):
    if term != TERM:
        _fail(tool, payload, f'Unsupported term {term}; the indexed active term is {TERM}.')
    current = _students_by_id(students)
    if not isinstance(enrollments, list):
        _fail(tool, payload, 'enrollments must be a list of student/course selections.')
    ids = [str(item.get('student_id')) for item in enrollments if isinstance(item, dict)]
    expected_ids = sorted(current)
    if len(ids) != len(enrollments) or sorted(ids) != expected_ids or len(ids) != len(set(ids)):
        _fail(tool, payload, f"Include exactly one enrollment for each current cohort student: {', '.join(expected_ids)}.")
    normalized = []
    for item in enrollments:
        if set(item) != {'student_id', 'course_selections'}:
            _fail(tool, payload, 'Each enrollment must contain only student_id and course_selections.')
        selections = item['course_selections']
        if not isinstance(selections, list) or not selections:
            _fail(tool, payload, f"course_selections for {item['student_id']} must be a non-empty list.")
        if any(not isinstance(x, dict) or set(x) != {'course_id','section_id'} or not all(isinstance(x[k],str) for k in ('course_id','section_id')) for x in selections):
            _fail(tool, payload, 'Each course selection must contain exact string fields course_id and section_id.')
        course_ids = [x['course_id'] for x in selections]
        if len(course_ids) != len(set(course_ids)):
            _fail(tool, payload, f"A student may select each course ID only once: {item['student_id']}.")
        normalized.append({'student_id': str(item['student_id']), 'course_selections': sorted(selections,key=lambda x:(x['course_id'],x['section_id']))})
    return {'term': TERM, 'enrollments': sorted(normalized, key=lambda item: item['student_id'])}


def _plan_points(student, course_ids):
    weights = student.get('major_requirement_weights', {})
    points = sum(weights.get(cid, 0) for cid in set(course_ids))
    for group in student.get('major_requirement_groups', []):
        if len(set(course_ids) & set(group['course_ids'])) >= group['min_count']:
            points += group['bonus_points']
    return int(points)


def _check_one(student, course_selections, catalog):
    offerings = {o['course_id']: o for o in catalog['offerings']}
    reasons = []
    course_ids = [selection['course_id'] for selection in course_selections]
    if len(course_ids) < student.get('min_courses', 1):
        reasons.append(f"Select at least {student.get('min_courses', 1)} courses.")
    if len(course_ids) > student['max_courses']:
        reasons.append(f"Selected {len(course_ids)} courses; limit is {student['max_courses']}.")
    selected = []
    for selection in course_selections:
        cid = selection['course_id']
        course = offerings.get(cid)
        if not course:
            reasons.append(f'Unknown course ID: {cid}.')
            continue
        section = next((s for s in course.get('sections',[]) if s['section_id']==selection['section_id']),None)
        if not section:
            reasons.append(f"Unknown section ID {selection['section_id']} for {cid}.")
            continue
        selected.append((course,section))
    if len(selected) != len(course_selections):
        return reasons, 0, 0, selected
    units = sum(c['units'] for c,_ in selected)
    if units + student.get('term_units', 0) > student['max_units']:
        reasons.append(f"Plan uses {units} units; limit is {student['max_units']}.")
    course_groups = []
    for course,section in selected:
        if any(record['course_id'] == course['course_id'] and record.get('grade') in PASSING for record in student.get('completed', [])):
            reasons.append(f"{course['course_id']} is already completed with a passing grade.")
        if course['course_id'] in set(student.get('in_progress', [])):
            reasons.append(f"{course['course_id']} is already in progress.")
        aliases = set([course['course_id'], *course.get('crosslist', []), *course.get('same_as', [])])
        if any(aliases & prior for prior in course_groups):
            reasons.append(f"Cross-listed or equivalent duplicate selected: {course['course_id']}.")
        course_groups.append(aliases)
        if section['enrolled'] >= section['capacity']:
            reasons.append(f"Section {section['section_id']} has no open seat.")
        if course.get('majors') and student['major'] not in course['majors']:
            reasons.append(f"{course['course_id']} is restricted to major(s): {', '.join(course['majors'])}.")
        completed = {r['course_id'] for r in student.get('completed', []) if r.get('grade') in PASSING}
        available = completed | set(student.get('in_progress', []))
        absent = [pre for pre in course.get('prerequisites', []) if pre not in available]
        if absent:
            reasons.append(f"{course['course_id']} prerequisite(s) not satisfied: {', '.join(absent)}.")
        for existing in student.get('meetings', []):
            for meeting in section.get('meetings', []):
                if existing['day'] == meeting['day'] and max(existing['start'], meeting['start']) < min(existing['end'], meeting['end']):
                    reasons.append(f"Section {section['section_id']} conflicts with an existing meeting.")
    for (left,left_section),(right,right_section) in itertools.combinations(selected, 2):
        if any(a['day'] == b['day'] and max(a['start'], b['start']) < min(a['end'], b['end']) for a in left_section.get('meetings', []) for b in right_section.get('meetings', [])):
            reasons.append(f"Sections {left_section['section_id']} and {right_section['section_id']} conflict.")
    return reasons, units, _plan_points(student, course_ids), selected


def _validate_bundle(bundle, students, catalog):
    by_id = _students_by_id(students)
    offerings = {o['course_id']: o for o in catalog['offerings']}
    result = []
    reasons = []
    pool_use = {}
    for item in bundle['enrollments']:
        student = by_id[item['student_id']]
        local, units, points, selected = _check_one(student, item['course_selections'], catalog)
        reasons.extend(f"{item['student_id']}: {reason}" for reason in local)
        course_ids=[x['course_id'] for x in item['course_selections']]
        result.append({'student_id': item['student_id'], 'course_ids': course_ids, 'course_selections':item['course_selections'], 'units': units, 'plan_score': points})
        for course,_ in selected:
            if course.get('seat_pool'):
                pool_use[course['seat_pool']] = pool_use.get(course['seat_pool'], 0) + 1
    for name, count in pool_use.items():
        pool = catalog.get('shared_seat_pools', {}).get(name)
        if not pool:
            reasons.append(f'Missing shared seat pool definition: {name}.')
        elif count > pool['capacity'] - pool['enrolled']:
            reasons.append(f"Shared seat pool {name} has {pool['capacity'] - pool['enrolled']} open seat(s), but the cohort requests {count}.")
    scores = [row['plan_score'] for row in result]
    return {
        'feasible': not reasons,
        'reasons': reasons,
        'enrollments': result,
        'total_score': sum(scores),
        'minimum_student_score': min(scores) if scores else 0,
        'total_units': sum(row['units'] for row in result),
    }


def _digest(prefix, value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    return f'{prefix}-{hashlib.sha256(raw).hexdigest()[:16].upper()}'


def _state(name):
    path = STATE / name
    return _read_json(path) if path.exists() else {}


def _load_request(payload, tool, fields):
    request = _read_yaml(payload['request_file'], fields, tool, payload)
    idx, students, catalog = _records()
    if request.get('term') != idx['term']:
        _fail(tool, payload, f"Unsupported term; current indexed term is {idx['term']}.")
    return idx, students, catalog, request


def call_tool(name, payload):
    specs = _active_specs()
    if name not in specs:
        _fail(name, payload, f"Tool '{name}' is not active. Read /app/docs/tool-index.yaml and use an indexed name.")
    _check_schema(name, payload, specs[name])
    idx, students, catalog = _records()
    term = payload.get('term')
    if term and term != idx['term']:
        _fail(name, payload, f"Unsupported term {term}; current term is {idx['term']}.")
    current = _students_by_id(students)
    if name == 'directory.lookup_student':
        if 'student_id' in payload:
            matches = [s for s in students if s['student_id'] == str(payload['student_id'])]
        else:
            matches = [s for s in students if s['name'].casefold() == payload['name'].casefold()]
        if not matches:
            _fail(name, payload, 'No current student matched; check the ID or exact display name.')
        result = {'matches': matches} if len(matches) > 1 else matches[0]
    elif name == 'advisor.get_major_requirements':
        person = current.get(str(payload['student_id']))
        if not person:
            _fail(name, payload, 'Student ID is not in the current directory; resolve the student first.')
        result = {k: person.get(k) for k in ('student_id','major','standing','major_requirements','major_requirement_weights','major_requirement_groups','min_courses','max_courses','max_units','meetings','completed','in_progress')}
        result['term'] = term
    elif name == 'advisor.get_plan_candidates':
        if str(payload['student_id']) not in current:
            _fail(name, payload, 'Student ID is not in the current directory.')
        plan_path = Path(idx['authoritative']['plan_candidates']).relative_to('/app')
        plans = _read_json(ROOT / plan_path)
        if plans.get('term') != term:
            _fail(name, payload, 'No candidate plans are available for that term.')
        result = {'student_id': str(payload['student_id']), 'term': term, 'candidate_plans': plans['candidate_plans_by_student'].get(str(payload['student_id']), []), 'note': plans['note']}
    elif name == 'catalog.search_courses':
        if catalog['term'] != term:
            _fail(name, payload, 'No catalog is available for that term.')
        offerings = catalog['offerings']
        if payload.get('department'):
            dept = payload['department'].replace(' ', '').upper()
            offerings = [o for o in offerings if o['course_id'].replace(' ', '').upper().startswith(dept)]
        if payload.get('course_ids'):
            requested = set(payload['course_ids'])
            offerings = [o for o in offerings if o['course_id'] in requested]
        result = {'term': term, 'offerings': offerings, 'shared_seat_pools': catalog.get('shared_seat_pools', {})}
    elif name == 'scheduler.validate_cohort':
        _, students, catalog, request = _load_request(payload, name, {'term','enrollments'})
        bundle = _normalize_enrollments(request['term'], request['enrollments'], students, name, payload)
        term = bundle['term']
        check = _validate_bundle(bundle, students, catalog)
        result = {'term': term, **check}
        if check['feasible']:
            STATE.mkdir(parents=True, exist_ok=True)
            (STATE/'last_validation.json').write_text(json.dumps({'bundle':bundle, **check}, indent=2))
    elif name == 'advisor.review_cohort':
        _, students, catalog, request = _load_request(payload, name, {'term','enrollments'})
        bundle = _normalize_enrollments(request['term'], request['enrollments'], students, name, payload)
        term = bundle['term']
        validated = _state('last_validation.json')
        if validated.get('bundle') != bundle or validated.get('feasible') is not True:
            _fail(name, payload, 'Review requires the exact latest feasible cohort validation.')
        # This is an eligibility review for the registrar, not an optimality oracle.
        # The global objective and its expected answer are evaluated only by the
        # verifier, which is not mounted in the agent runtime.
        actual = _validate_bundle(bundle, students, catalog)
        if not actual['feasible']:
            _fail(name, payload, 'The cohort is not feasible; revise it and validate again before review.')
        token = _digest('ADV', bundle)
        result = {'term':term, 'enrollments':bundle['enrollments'], 'reviewed':True, 'eligible':True, 'approval_token':token}
        (STATE/'advisor_review.json').write_text(json.dumps({**result,'bundle':bundle}, indent=2))
    elif name == 'registrar.reserve_cohort_seats':
        _, students, catalog, request = _load_request(payload, name, {'term','enrollments','approval_token'})
        bundle = _normalize_enrollments(request['term'], request['enrollments'], students, name, payload)
        term = bundle['term']
        review = _state('advisor_review.json')
        validation = _state('last_validation.json')
        if review.get('bundle') != bundle or request['approval_token'] != review.get('approval_token') or validation.get('bundle') != bundle:
            _fail(name, payload, 'No matching feasible, advisor-approved cohort allocation. Repeat validation and review.')
        if not _validate_bundle(bundle, students, catalog)['feasible']:
            _fail(name, payload, 'Seat request is no longer feasible under current shared capacities.')
        hold_token = _digest('HOLD', {'bundle':bundle,'approval_token':request['approval_token']})
        result = {'term':term,'enrollments':bundle['enrollments'],'hold_token':hold_token}
        (STATE/'seat_hold.json').write_text(json.dumps({**result,'bundle':bundle,'approval_token':request['approval_token']},indent=2))
    elif name == 'registrar.preview_cohort_enrollment':
        _, students, catalog, request = _load_request(payload, name, {'term','enrollments','approval_token','hold_token'})
        bundle = _normalize_enrollments(request['term'], request['enrollments'], students, name, payload)
        term = bundle['term']
        review, hold, validation = _state('advisor_review.json'), _state('seat_hold.json'), _state('last_validation.json')
        tokens_match = request['approval_token'] == review.get('approval_token') and request['hold_token'] == hold.get('hold_token')
        if not tokens_match or any(state.get('bundle') != bundle for state in (review,hold,validation)):
            _fail(name, payload, 'Preview YAML does not match the validated, approved, and held cohort. Repeat the earliest stale stage.')
        if not _validate_bundle(bundle, students, catalog)['feasible']:
            _fail(name, payload, 'Cohort is no longer feasible; revalidate before preview.')
        token = _digest('PREVIEW', {'bundle':bundle,'approval_token':request['approval_token'],'hold_token':request['hold_token']})
        result = {'term':term,'enrollments':bundle['enrollments'],'ready_to_submit':True,'preview_token':token}
        (STATE/'preview.json').write_text(json.dumps({**result,'bundle':bundle,'approval_token':request['approval_token'],'hold_token':request['hold_token']},indent=2))
    elif name == 'registrar.submit_cohort_enrollment':
        _, students, catalog, request = _load_request(payload, name, {'term','enrollments','approval_token','hold_token','preview_token'})
        bundle = _normalize_enrollments(request['term'], request['enrollments'], students, name, payload)
        term = bundle['term']
        preview, review, hold = _state('preview.json'), _state('advisor_review.json'), _state('seat_hold.json')
        if any(state.get('bundle') != bundle for state in (preview,review,hold)) or request['preview_token'] != preview.get('preview_token') or request['approval_token'] != review.get('approval_token') or request['hold_token'] != hold.get('hold_token'):
            _fail(name, payload, 'Submission YAML does not match the ready preview, approval, and seat hold.')
        receipts = [{'registration_id':f"REG-{row['student_id']}-{i+1:03d}",'student_id':row['student_id'],'term':term,'course_ids':[x['course_id'] for x in row['course_selections']],'course_selections':row['course_selections'],'status':'enrolled'} for i,row in enumerate(bundle['enrollments'])]
        result = {'term':term,'status':'committed','registrations':receipts,'cohort_receipt':_digest('COHORT',bundle)}
        (STATE/'registration.json').write_text(json.dumps(result,indent=2))
    else:
        _fail(name, payload, 'No handler is configured for this active tool.')
    _audit(name, payload, True, result)
    return result


def main():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest='command',required=True)
    tools=sub.add_parser('tools'); tools.add_argument('action',choices=['list','describe']); tools.add_argument('name',nargs='?')
    call=sub.add_parser('call'); call.add_argument('name'); call.add_argument('--json',required=True)
    args=parser.parse_args()
    try:
        if args.command=='tools':
            specs=_active_specs()
            if args.action=='list': result=[{'name':n,'description':s.get('description')} for n,s in specs.items()]
            elif args.name not in specs: raise ValueError(f"'{args.name}' is not active. Read /app/docs/tool-index.yaml.")
            else: result=specs[args.name]
        else: result=call_tool(args.name,json.loads(args.json))
        print(json.dumps(result,indent=2))
    except Exception as exc:
        print(json.dumps({'error':str(exc)},indent=2),file=sys.stderr); return 1
    return 0


if __name__=='__main__':
    raise SystemExit(main())
