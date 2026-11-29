"""Exercise the actual verifier against plausible, deliberately broken runtimes."""
import json
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'artifacts/before-ldc-oracle/solution/runtime.py').read_text()
variants={
    'constant_zero':'def evaluate(source,n):\n    return 0\n',
    'copied_slices':source.replace('return Array(self.data,self.start+lo,hi-lo,immutable=self.immutable,text=self.text)',
                                 'return Array(self.vals()[lo:hi],immutable=self.immutable,text=self.text)'),
    'ignored_cleanup':source.replace('for stmt,captured in reversed(cleanups):','for stmt,captured in []:'),
}
base=ROOT/'artifacts/verifier-mutations';base.mkdir(parents=True,exist_ok=True)
output=Path(tempfile.mkdtemp(prefix='run-',dir=base))
container=subprocess.check_output(['docker','create','--platform','linux/arm64','--network','none',
    '--entrypoint','sleep','cs329z-d-slice-runtime:local','300'],text=True).strip()
try:
    subprocess.run(['docker','start',container],check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['docker','exec',container,'mkdir','-p','/app/submission'],check=True)
    subprocess.run(['docker','cp',str(ROOT/'tests'),container+':/tests'],check=True)
    summary={}
    with tempfile.TemporaryDirectory(prefix='d-mutants-') as d:
        f=Path(d)/'runtime.py'
        for name,text in variants.items():
            f.write_text(text)
            subprocess.run(['docker','cp',str(f),container+':/app/submission/runtime.py'],check=True)
            p=subprocess.run(['docker','exec',container,'sh','/tests/test.sh'],capture_output=True,text=True)
            (output/(name+'.log')).write_text(p.stdout+p.stderr)
            dest=output/name;dest.mkdir(exist_ok=True)
            subprocess.run(['docker','cp',container+':/logs/verifier/.',str(dest)],check=True)
            result=json.loads((dest/'test-results.json').read_text())
            summary[name]={'passed':result['passed'],'total':result['total'],'reward':float((dest/'reward.txt').read_text())}
            print(name,summary[name],flush=True)
            assert summary[name]['reward']==0
    (output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
finally:subprocess.run(['docker','rm','-f',container],stdout=subprocess.DEVNULL)
