"""Replay the saved agent against the original and expanded test programs."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--cache',type=Path,help='Prior expanded summary for unchanged cases and implementations')
parser.add_argument('--oracle',type=Path,default=ROOT/'artifacts/before-ldc-oracle/solution/runtime.py',help='Historical interpreter to cross-check, not the current oracle; LDC always defines expected outputs')
args=parser.parse_args()
AGENT=ROOT/'artifacts/d-slice-runtime-pilot-01/d-slice-runtime__H5QCbM9/artifacts/submission'
ARCHIVE=Path('/tmp/cs329z-ldc-oracle/ldc2-1.43.0-linux-aarch64.tar.xz')
assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()=='f2b24edc254d4b9944234f641de3c4b3a36d5752639ec30cb2bbe122931b2283'
cases=[]
for suite,name in [('original','cases.py'),('expanded','expanded_cases.py')]:
    spec=importlib.util.spec_from_file_location(suite,ROOT/'tests'/name)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    cases.extend({**c,'suite':suite} for c in module.CASES)
assert len({c['name'] for c in cases})==len(cases)
hashes={'agent':{str(p.relative_to(AGENT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in AGENT.rglob('*.py')},
        'oracle':hashlib.sha256(args.oracle.read_bytes()).hexdigest(),
        'worker':hashlib.sha256((ROOT/'tests/worker.py').read_bytes()).hexdigest()}
if args.cache:
    prior=json.loads((args.cache.parent.parent/'manifest.json').read_text())
    for k in ('agent','worker'):
        assert prior['implementation_hashes'][k]==hashes[k],'Cannot reuse candidate results with different implementation/worker'
output=ROOT/'artifacts/expanded-validation';output.mkdir(exist_ok=True)
destination=Path(tempfile.mkdtemp(prefix='run-',dir=output))
(destination/'manifest.json').write_text(json.dumps({'implementation_hashes':hashes,'programs':len(cases),
    'cases_sha256':hashlib.sha256(json.dumps(cases,sort_keys=True).encode()).hexdigest()},indent=2)+'\n')
container=subprocess.check_output(['docker','create','--platform','linux/arm64','--network','none','--ulimit','core=0',
    '--entrypoint','python3','cs329z-d-slice-runtime:local','/expanded/inside.py'],text=True).strip()
print('Saving results to',destination,flush=True)
try:
    with tempfile.TemporaryDirectory(prefix='d-expanded-') as tmp:
        stage=Path(tmp)/'expanded';stage.mkdir(mode=0o755)
        shutil.copy2(ROOT/'tools/expanded_inside.py',stage/'inside.py')
        shutil.copy2(ROOT/'tests/worker.py',stage/'worker.py')
        shutil.copytree(AGENT,stage/'agent')
        (stage/'oracle').mkdir();shutil.copy2(args.oracle,stage/'oracle/runtime.py')
        (stage/'cases.json').write_text(json.dumps(cases))
        if args.cache:
            cached=json.loads(args.cache.read_text())
            cached['reuse_oracle']=prior['implementation_hashes']['oracle']==hashes['oracle']
            (stage/'cache.json').write_text(json.dumps(cached))
        subprocess.run(['docker','cp',str(stage),container+':/expanded'],check=True)
    subprocess.run(['docker','cp',str(ARCHIVE),container+':/tmp/ldc.tar.xz'],check=True)
    p=subprocess.run(['docker','start','-a',container])
    subprocess.run(['docker','cp',container+':/expanded/results',str(destination/'results')],check=True)
    (destination/'cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    print('Result:',destination/'results/summary.json',flush=True)
    raise SystemExit(p.returncode)
finally:subprocess.run(['docker','rm','-f',container],stdout=subprocess.DEVNULL)
