import subprocess
from pathlib import Path
import tempfile
import shutil
HERE=Path(__file__).resolve().parent
TASK=HERE.parents[1]
AGENT=TASK/'artifacts/d-slice-runtime-pilot-01/d-slice-runtime__H5QCbM9/artifacts/submission'
ARCHIVE=Path('/tmp/cs329z-ldc-oracle/ldc2-1.43.0-linux-aarch64.tar.xz')
container=subprocess.check_output(['docker','create','--platform','linux/arm64','--network','none',
    '--entrypoint','python3','cs329z-c-control-flow:local','/audit/inside.py'],text=True).strip()
try:
    with tempfile.TemporaryDirectory(prefix='d-scope-audit-') as tmp:
        stage=Path(tmp)/'audit';stage.mkdir(mode=0o755)
        for name in ('cases.json','inside.py'):shutil.copy2(HERE/name,stage/name)
        shutil.copy2(TASK/'tests/worker.py',stage/'worker.py')
        shutil.copytree(AGENT,stage/'agent')
        (stage/'oracle').mkdir();shutil.copy2(TASK/'solution/runtime.py',stage/'oracle/runtime.py')
        subprocess.run(['docker','cp',str(stage),container+':/audit'],check=True)
    subprocess.run(['docker','cp',str(ARCHIVE),container+':/tmp/ldc.tar.xz'],check=True)
    p=subprocess.run(['docker','start','-a',container])
    subprocess.run(['docker','cp',container+':/audit/results',str(HERE/'results')],check=True)
    raise SystemExit(p.returncode)
finally:subprocess.run(['docker','rm','-f',container],stdout=subprocess.DEVNULL)
