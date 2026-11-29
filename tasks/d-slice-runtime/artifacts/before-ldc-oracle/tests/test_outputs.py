"""Outcome checks: isolated source submission versus frozen LDC-derived answers."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from cases import CASES

HERE=Path(__file__).resolve().parent
LOG=Path('/logs/verifier')

def nobody():
    if os.getuid()==0:
        os.setgroups([]);os.setgid(65534);os.setuid(65534)

def main():
    LOG.mkdir(parents=True,exist_ok=True)
    (LOG/'reward.txt').write_text('0\n')
    expected=json.loads((HERE/'expected.json').read_text())['programs']
    byname={x['name']:x for x in expected}
    records=[]
    with tempfile.TemporaryDirectory(prefix='d-runtime-grading-') as tmp:
        root=Path(tmp);root.chmod(0o755)
        submission=root/'submission';submission.mkdir(mode=0o755)
        original=Path('/app/submission')
        for p in original.rglob('*.py'):
            if p.is_symlink() or '__pycache__' in p.parts:continue
            target=submission/p.relative_to(original)
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(p.read_bytes());target.chmod(0o644)
        worker=root/'worker.py';worker.write_bytes((HERE/'worker.py').read_bytes());worker.chmod(0o644)
        for i,case in enumerate(CASES):
            ref=byname[case['name']]
            work=root/str(i);work.mkdir(mode=0o777);work.chmod(0o777)
            request=work/'request.json'
            request.write_text(json.dumps({'source':case['source'],'inputs':case['inputs']}));request.chmod(0o644)
            row={'name':case['name'],'feature':case['feature'],'passed':False,'checked_inputs':0}
            try:
                p=subprocess.run(['/usr/bin/python3','-I',str(worker),str(submission),str(request)],
                    cwd=work,env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':str(work)},
                    capture_output=True,text=True,timeout=15,preexec_fn=nobody)
                if p.returncode:raise RuntimeError('Host execution failed: '+str(p.returncode)+' '+p.stderr[-1800:])
                actual=json.loads(p.stdout)
                if len(actual)!=len(ref['outcomes']):raise RuntimeError('Incorrect number of results')
                for n,got,want in zip(case['inputs'],actual,ref['outcomes']):
                    good=got.get('error') is True if want.get('error') else got.get('value')==want['value'] and not got.get('error')
                    if not good:raise AssertionError(f'input={n}; expected={want}; received={got}')
                    row['checked_inputs']+=1
                row['passed']=True
            except Exception as error:row['error']=str(error)
            records.append(row)
            print(('PASS ' if row['passed'] else 'FAIL ')+row['name'],flush=True)
            if not row['passed']:print(row['error'][:1400],flush=True)
    passed=sum(x['passed'] for x in records)
    summary={'passed':passed,'total':len(records),'input_checks':sum(len(x['inputs']) for x in CASES),
             'reference':'LDC 1.43.0','results':records}
    (LOG/'test-results.json').write_text(json.dumps(summary,indent=2)+'\n')
    reward=int(passed==len(records));(LOG/'reward.txt').write_text(str(reward)+'\n')
    print(f'{passed}/{len(records)} programs passed; reward={reward}',flush=True)

if __name__=='__main__':main()
