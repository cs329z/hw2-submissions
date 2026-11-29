"""Summarize the preserved pilot and verify that its frozen task stayed unchanged."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
JOB=ROOT/'artifacts/d-slice-runtime-pilot-01'
trials=[p for p in JOB.iterdir() if p.is_dir() and '__' in p.name]
if len(trials)!=1:raise SystemExit('Expected one trial')
trial=trials[0]
result=json.loads((trial/'result.json').read_text())
tests=json.loads((trial/'verifier/test-results.json').read_text())
trajectory=json.loads((trial/'agent/trajectory.json').read_text())
frozen=json.loads((ROOT/'artifacts/d-slice-runtime-pilot-01.snapshot.json').read_text())['files']
changed=[p for p,h in frozen.items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
families=defaultdict(lambda:{'passed':0,'total':0})
for row in tests['results']:
    families[row['feature']]['total']+=1
    families[row['feature']]['passed']+=int(row['passed'])
steps=[s for s in trajectory['steps'] if s['source']=='agent']
commands=[t.get('arguments',{}).get('command','') for s in steps for t in s.get('tool_calls',[])]
summary={
    'trial':trial.name,'reward':result.get('verifier_result',{}).get('rewards'),
    'exception_info':result.get('exception_info'),
    'passed':tests['passed'],'total':tests['total'],'input_checks':tests['input_checks'],
    'by_feature':dict(families),'failures':[x for x in tests['results'] if not x['passed']],
    'agent_steps':len(steps),'tool_actions':len(commands),
    'max_prompt_tokens':max((s.get('metrics') or {}).get('prompt_tokens') or 0 for s in steps),
    'submitted_voluntarily':any('echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT' in c for c in commands),
    'documentation_actions':sum('/app/docs' in c for c in commands),
    'frozen_task_files':len(frozen),'changed_task_files':changed,
    'final_metrics':trajectory.get('final_metrics'),
}
(JOB/'analysis.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
