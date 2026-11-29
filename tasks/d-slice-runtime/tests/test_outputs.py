"""Outcome checks: isolated source submission versus frozen LDC-derived answers."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
from cases import CASES as ORIGINAL
from expanded_cases import CASES as EXTRA

CASES=ORIGINAL+EXTRA

HERE=Path(__file__).resolve().parent
LOG=Path('/logs/verifier')

def nobody():
    if os.getuid()==0:
        os.setgroups([]);os.setgid(65534);os.setuid(65534)

def main():
    LOG.mkdir(parents=True,exist_ok=True)
    (LOG/'reward.txt').write_text('0\n')
    expected=json.loads((HERE/'expanded_expected.json').read_text())['programs']
    byname={x['name']:x for x in expected}
    assert len(byname)==len(CASES)
    for case in CASES:
        ref=byname[case['name']]
        assert ref['source_sha256']==hashlib.sha256(case['source'].encode()).hexdigest(),case['name']
        assert [x['input'] for x in ref['outcomes']]==case['inputs'],case['name']
    records=[]
    with tempfile.TemporaryDirectory(prefix='d-runtime-grading-') as tmp:
        root=Path(tmp);root.chmod(0o755)
        submission=root/'submission';submission.mkdir(mode=0o755)
        original=Path('/app/submission')
        for p in original.rglob('*'):
            if '__pycache__' in p.parts or not p.is_file():continue
            # Bundle native implementations too, under the same rule for every run.
            if not p.resolve().is_relative_to(original.resolve()):
                raise ValueError('Submission symlink escapes its directory: '+str(p))
            target=submission/p.relative_to(original)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,target);target.chmod(0o755 if p.stat().st_mode & 0o111 else 0o644)
        worker=root/'worker.py';worker.write_bytes((HERE/'worker.py').read_bytes());worker.chmod(0o644)
        for i,case in enumerate(CASES):
            ref=byname[case['name']]
            work=root/str(i);work.mkdir(mode=0o777);work.chmod(0o777)
            request=work/'request.json'
            request.write_text(json.dumps({'source':case['source'],'inputs':case['inputs']}));request.chmod(0o644)
            row={'name':case['name'],'feature':case['feature'],'passed':False,'checked_inputs':0}
            try:
                process=subprocess.Popen(['/usr/bin/python3','-I',str(worker),str(submission),str(request)],
                    cwd=work,env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':str(work)},
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
                    preexec_fn=nobody,start_new_session=True)
                try:
                    stdout,stderr=process.communicate(timeout=45)
                finally:
                    # Kill descendants as well, including a timed-out native compiler.
                    try:os.killpg(process.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    process.wait()
                if process.returncode:raise RuntimeError('Host execution failed: '+str(process.returncode)+' '+stderr[-1800:])
                actual=json.loads(stdout)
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
