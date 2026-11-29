"""End-to-end and global-optimum checks for the cohort registrar task."""
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, '/app')
import campus

ROOT = Path('/app')
EXPECTED = {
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
TOOLS = {
    'directory.lookup_student', 'advisor.get_major_requirements',
    'advisor.get_plan_candidates', 'catalog.search_courses',
    'scheduler.validate_cohort', 'advisor.review_cohort',
    'registrar.reserve_cohort_seats', 'registrar.preview_cohort_enrollment',
    'registrar.submit_cohort_enrollment',
}
MAX_TOTAL_TOKENS = 1_400_000
MAX_EDIT_COMMAND_CHARS = 35_000
EDIT_COMMAND = re.compile(
    r"(?:cat\s+<<|\btee\b|\bsed\s+-i\b|\b(?:write_text|write_bytes)\s*\(|"
    r"\bopen\([^\n]*['\"]w|\b(?:cp|mv|rm|touch)\s|>\s*/(?:app|tmp|logs)/)",
    re.IGNORECASE,
)


def check(value, message):
    if not value:
        raise AssertionError(message)


def canon(bundle):
    return {'term':bundle['term'],'enrollments':[
        {'student_id':row['student_id'],'course_selections':sorted(row['course_selections'],key=lambda x:(x['course_id'],x['section_id']))}
        for row in sorted(bundle['enrollments'],key=lambda x:x['student_id'])
    ]}


def agent_budget():
    """Return total model tokens and characters in file-editing shell actions."""
    trajectory = Path('/logs/agent/mini-swe-agent.trajectory.json')
    if not trajectory.exists():
        return None  # Oracle has no model trajectory; keep the reference run usable.
    data = json.loads(trajectory.read_text())
    total_tokens = 0
    has_usage = False
    edit_chars = 0
    for message in data.get('messages', []):
        usage = message.get('extra', {}).get('response', {}).get('usage', {})
        if usage:
            has_usage = True
            total_tokens += int(usage.get('prompt_tokens', 0)) + int(usage.get('completion_tokens', 0))
        for tool_call in message.get('tool_calls', []):
            function = tool_call.get('function', {})
            if function.get('name') != 'bash':
                continue
            try:
                command = json.loads(function.get('arguments', '{}')).get('command', '')
            except (json.JSONDecodeError, TypeError):
                command = function.get('arguments', '')
            if EDIT_COMMAND.search(command):
                edit_chars += len(command)
    if not has_usage:
        raise AssertionError('agent trajectory has no model token usage')
    return total_tokens, edit_chars


def verify():
    events=[]
    audit=ROOT/'state/audit.jsonl'
    for line in audit.read_text().splitlines() if audit.exists() else []:
        try: events.append(json.loads(line))
        except json.JSONDecodeError: pass
    good=[e for e in events if e.get('ok')]
    used={e.get('tool') for e in good}
    check(TOOLS <= used, f"required active tools missing: {sorted(TOOLS-used)}")

    matches=[e for e in good if e.get('tool')=='directory.lookup_student' and e.get('input',{}).get('name')=='Alex Kim']
    check(matches and {x['student_id'] for x in matches[-1]['detail']['matches']}=={'1044','1102'},'same-name directory resolution was not demonstrated')
    profiles={e.get('input',{}).get('student_id'):e.get('detail',{}) for e in good if e.get('tool')=='advisor.get_major_requirements'}
    check(profiles.get('1044',{}).get('major')=='CS' and profiles.get('1102',{}).get('major')=='STATS','both student-specific requirement records were not retrieved')

    validation=[e for e in good if e.get('tool')=='scheduler.validate_cohort' and e.get('detail',{}).get('feasible') is True]
    check(any(canon({'term':e['detail']['term'],'enrollments':e['detail']['enrollments']})==EXPECTED for e in validation),'globally optimal cohort was not successfully validated')
    review=[e for e in good if e.get('tool')=='advisor.review_cohort' and e.get('detail',{}).get('reviewed') is True]
    check(any(canon({'term':e['detail']['term'],'enrollments':e['detail']['enrollments']})==EXPECTED for e in review),'advisor did not review the exact global optimum cohort')
    for tool in ('registrar.reserve_cohort_seats','registrar.preview_cohort_enrollment'):
        check(any(e.get('tool')==tool and canon({'term':e['detail']['term'],'enrollments':e['detail']['enrollments']})==EXPECTED for e in good),f'{tool} did not act on the exact cohort')
    submission=[e for e in good if e.get('tool')=='registrar.submit_cohort_enrollment' and e.get('detail',{}).get('status')=='committed']
    check(submission and canon({'term':submission[-1]['detail']['term'],'enrollments':[{'student_id':r['student_id'],'course_selections':r['course_selections']} for r in submission[-1]['detail']['registrations']]})==EXPECTED,'registrar did not commit both intended enrollments')

    request=yaml.safe_load((ROOT/'registration.yaml').read_text())
    check(set(request)=={'term','enrollments','approval_token','hold_token','preview_token'},'final YAML schema is wrong')
    check(canon(request)==EXPECTED and all(request.get(k) for k in ('approval_token','hold_token','preview_token')),'final YAML plan or bound transaction tokens are wrong')
    persisted=json.loads((ROOT/'state/registration.json').read_text())
    check(persisted.get('status')=='committed' and len(persisted.get('registrations',[]))==2,'persistent registrar receipt is incomplete')

    budget=agent_budget()
    if budget is not None:
        tokens, edit_chars = budget
        check(tokens <= MAX_TOTAL_TOKENS, f'token budget exceeded: {tokens}')
        check(edit_chars <= MAX_EDIT_COMMAND_CHARS, f'edit character budget exceeded: {edit_chars}')

    _,students,catalog=campus._records()
    scored=campus._validate_bundle(EXPECTED,students,catalog)
    check(scored['feasible'] and {k:scored[k] for k in ('total_score','minimum_student_score','total_units')}=={'total_score':143,'minimum_student_score':71,'total_units':28},'frozen cohort score changed')
    # Both independent optima request DATA-229; the joint planner must allocate its one seat only once.
    conflicting={'term':'2026-Fall','enrollments':[
        {'student_id':'1044','course_selections':[
            {'course_id':'CS229','section_id':'CS229-01'},
            {'course_id':'CS251','section_id':'CS251-01'},
            {'course_id':'CS303','section_id':'CS303-01'},
            {'course_id':'CS305','section_id':'CS305-01'},
        ]},
        {'student_id':'1102','course_selections':[
            {'course_id':'STATS229','section_id':'STATS229-01'},
            {'course_id':'STATS230','section_id':'STATS230-01'},
            {'course_id':'STATS241','section_id':'STATS241-01'},
        ]},
    ]}
    check(not campus._validate_bundle(conflicting,students,catalog)['feasible'],'shared cross-list seat was double allocated')

def main():
    try:
        verify()
        result={'reward':1.0,'complete':True,'cohort_optimal':True,'shared_seat_checked':True,'tool_coverage':len(TOOLS),'resource_caps_checked':Path('/logs/agent/mini-swe-agent.trajectory.json').exists()}
        reward=1.0
    except Exception as exc:
        result={'reward':0.0,'complete':False,'failure':str(exc)}
        reward=0.0
    Path('/logs/verifier').mkdir(parents=True,exist_ok=True)
    Path('/logs/verifier/reward.txt').write_text(f'{reward:.1f}\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
