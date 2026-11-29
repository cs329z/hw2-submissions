import json
import subprocess
from pathlib import Path

import yaml

ROOT = Path('/app')
request_path = ROOT / 'registration.yaml'
bundle = {
    'term': '2026-Fall',
    'enrollments': [
        {'student_id': '1044', 'course_selections': [
            {'course_id':'CS161','section_id':'CS161-01'},
            {'course_id':'CS302','section_id':'CS302-02'},
            {'course_id':'CS303','section_id':'CS303-01'},
            {'course_id':'CS305','section_id':'CS305-01'},
        ]},
        {'student_id': '1102', 'course_selections': [
            {'course_id':'STATS229','section_id':'STATS229-01'},
            {'course_id':'STATS230','section_id':'STATS230-01'},
            {'course_id':'STATS241','section_id':'STATS241-01'},
        ]},
    ],
}


def call(tool, payload):
    run = subprocess.run(
        ['campus', 'call', tool, '--json', json.dumps(payload)],
        check=True, capture_output=True, text=True,
    )
    return json.loads(run.stdout)


def write_request(extra=None):
    request = dict(bundle)
    if extra:
        request.update(extra)
    request_path.write_text(yaml.safe_dump(request, sort_keys=False))


call('directory.lookup_student', {'name': 'Alex Kim'})
for student_id in ('1044', '1102'):
    call('directory.lookup_student', {'student_id': student_id})
    call('advisor.get_major_requirements', {'student_id': student_id, 'term': '2026-Fall'})
    call('advisor.get_plan_candidates', {'student_id': student_id, 'term': '2026-Fall'})
call('catalog.search_courses', {'term': '2026-Fall'})

write_request()
call('scheduler.validate_cohort', {'request_file': str(request_path)})
review = call('advisor.review_cohort', {'request_file': str(request_path)})
if not review.get('reviewed'):
    raise RuntimeError(f'Oracle cohort was not reviewed: {review}')
write_request({'approval_token': review['approval_token']})
hold = call('registrar.reserve_cohort_seats', {'request_file': str(request_path)})
write_request({'approval_token': review['approval_token'], 'hold_token': hold['hold_token']})
preview = call('registrar.preview_cohort_enrollment', {'request_file': str(request_path)})
if not preview.get('ready_to_submit'):
    raise RuntimeError(f'Oracle preview not ready: {preview}')
write_request({'approval_token': review['approval_token'], 'hold_token': hold['hold_token'], 'preview_token': preview['preview_token']})
receipt = call('registrar.submit_cohort_enrollment', {'request_file': str(request_path)})
print(json.dumps({'bundle': bundle, 'receipt': receipt}, indent=2))
