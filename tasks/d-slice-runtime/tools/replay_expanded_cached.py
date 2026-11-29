"""Run the unchanged pilot, real LDC oracle, or empty stub through one verifier."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--oracle',action='store_true',help='Run the official LDC oracle')
parser.add_argument('--nop',action='store_true',help='Run the unchanged starter stub')
args=parser.parse_args()
assert not (args.oracle and args.nop)
label='ldc-oracle' if args.oracle else 'nop' if args.nop else 'previous-agent'
base=ROOT/'artifacts/ldc-oracle-validation';base.mkdir(parents=True,exist_ok=True)
output=Path(tempfile.mkdtemp(prefix=label+'-',dir=base))
command='sh /solution/solve.sh && sh /tests/test.sh' if args.oracle else 'sh /tests/test.sh'
container=subprocess.check_output(['docker','create','--platform','linux/arm64','--network','none',
    '--entrypoint','sh','cs329z-d-slice-runtime:local','-c',
    command],text=True).strip()
agent=ROOT/'artifacts/d-slice-runtime-pilot-01/d-slice-runtime__H5QCbM9/artifacts/submission'
def hashes():
    return {str(p.relative_to(agent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in agent.rglob('*.py')}
before=hashes()
try:
    with tempfile.TemporaryDirectory(prefix='d-replay-') as tmp:
        submission=Path(tmp)/'submission';submission.mkdir(mode=0o755)
        if args.oracle or args.nop:
            shutil.copytree(ROOT/'environment/submission',submission,dirs_exist_ok=True)
        else:
            shutil.copytree(agent,submission,dirs_exist_ok=True)
        subprocess.run(['docker','cp',str(submission)+'/.',container+':/app/submission'],check=True)
    if args.oracle:
        subprocess.run(['docker','cp',str(ROOT/'solution'),container+':/solution'],check=True)
        archive=Path('/tmp/cs329z-ldc-oracle/ldc2-1.43.0-linux-aarch64.tar.xz')
        subprocess.run(['docker','cp',str(archive),container+':/tmp/'+archive.name],check=True)
    subprocess.run(['docker','cp',str(ROOT/'tests'),container+':/tests'],check=True)
    p=subprocess.run(['docker','start','-a',container],capture_output=True,text=True)
    (output/'console.txt').write_text(p.stdout+p.stderr)
    if p.returncode:raise SystemExit(p.stdout+p.stderr)
    subprocess.run(['docker','cp',container+':/logs/verifier/.',str(output)],check=True)
    summary=json.loads((output/'test-results.json').read_text())
    assert hashes()==before,'Previous agent files were modified'
    (output/'manifest.json').write_text(json.dumps({'candidate':label,'frozen_agent_sha256':before,
        'verifier_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'tests').glob('*') if p.is_file()}},indent=2)+'\n')
    print(label,summary['passed'],'/',summary['total'],'reward', (output/'reward.txt').read_text().strip())
    print('Saved:',output)
finally:subprocess.run(['docker','rm','-f',container],stdout=subprocess.DEVNULL)
