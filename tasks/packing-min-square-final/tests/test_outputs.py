import json,shutil
from pathlib import Path
from variant_check import score
from capture_sources import capture
logs=Path('/logs/verifier');logs.mkdir(exist_ok=True)
(logs/'reward.txt').write_text('0')
# Load the frozen job before inspecting any agent-authored files.
problem=json.loads((Path(__file__).parent/'problem.json').read_text())
try:capture(Path('/app'),logs/'source_code',Path('/tmp'))
except Exception as exc:(logs/'source_capture_error.txt').write_text(type(exc).__name__+': '+str(exc))
for name in ['solve.py','plan.json']:
    path=Path('/app')/name
    if path.is_file() and not path.is_symlink() and path.stat().st_size<=2*1024*1024:
        shutil.copyfile(path,logs/('submitted-'+name))
try:
    path=Path('/app/plan.json')
    if not path.is_file() or path.stat().st_size>1000000:raise ValueError('Missing or oversized plan.json')
    result=score(problem,json.loads(path.read_text()))
    if not Path('/app/solve.py').is_file():result={'valid':False,'reward':0.,'full_credit':False,'reason':'Missing solve.py'}
except Exception as exc:result={'valid':False,'reward':0.,'full_credit':False,'reason':type(exc).__name__+': '+str(exc)}
(logs/'metrics.json').write_text(json.dumps(result,indent=2));(logs/'reward.txt').write_text(str(result['reward']));print(json.dumps(result,indent=2))
