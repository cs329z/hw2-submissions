"""Use an owned offline Docker container; preserve every validation run."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
archive=Path('/tmp/cs329z-ldc-oracle/ldc2-1.43.0-linux-aarch64.tar.xz')
if not archive.is_file():raise SystemExit('Download and verify the pinned LDC archive recorded in oracle_checks first.')
container=subprocess.check_output(['docker','create','--platform','linux/arm64','--network','none','--entrypoint','python3','cs329z-d-slice-runtime:local','/work/ldc_check_inside.py'],text=True).strip()
try:
    with tempfile.TemporaryDirectory(prefix='d-reference-') as tmp:
        staging=Path(tmp)/'work';staging.mkdir()
        shutil.copytree(ROOT/'tests',staging/'tests')
        shutil.copytree(ROOT/'artifacts/before-ldc-oracle/solution',staging/'solution')
        shutil.copy2(ROOT/'tools/ldc_check_inside.py',staging/'ldc_check_inside.py')
        subprocess.run(['docker','cp',str(staging),container+':/work'],check=True)
    subprocess.run(['docker','cp',str(archive),container+':/tmp/ldc.tar.xz'],check=True)
    p=subprocess.run(['docker','start','-a',container])
    folder=ROOT/'artifacts'/'ldc-validation';folder.mkdir(parents=True,exist_ok=True)
    dest=Path(tempfile.mkdtemp(prefix='run-',dir=folder))
    subprocess.run(['docker','cp',container+':/work/results/.',str(dest)],check=True)
    print('Preserved LDC results:',dest,flush=True)
    if p.returncode:raise SystemExit(p.returncode)
    shutil.copy2(dest/'expected.json',ROOT/'tests/expected.json')
finally:subprocess.run(['docker','rm','-f',container],stdout=subprocess.DEVNULL)
