"""Differential conformance replay, never launches or changes a model agent."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile

ROOT=Path('/expanded');OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
tarfile.open('/tmp/ldc.tar.xz').extractall('/opt')
LDC='/opt/ldc2-1.43.0-linux-aarch64/bin/ldc2'
cases=json.loads((ROOT/'cases.json').read_text())
cache={}
reuse_oracle=True
if (ROOT/'cache.json').is_file():
    previous=json.loads((ROOT/'cache.json').read_text())
    reuse_oracle=previous.get('reuse_oracle',True)
    cache={r['case_hash']:r for r in previous.get('results',[]) if not r.get('validation_error')}

def drop():
    os.setgroups([]);os.setgid(65534);os.setuid(65534)

def compact(out):
    if out.get('error'):return {'error':True}
    return {'value':out.get('value')}

def evaluate(case):
    key=hashlib.sha256(json.dumps(case,sort_keys=True).encode()).hexdigest()
    if key in cache and reuse_oracle:return {**cache[key],'cached':True}
    directory=OUT/case['name'];directory.mkdir(mode=0o755)
    src=directory/'program.d';exe=directory/'program'
    src.write_text(case['source']+'\nimport std.stdio : writeln; import std.conv : to;\nvoid main(string[] args) { writeln(entry(to!int(args[1]))); }\n')
    row={**case,'case_hash':key,'cached':False}
    if key in cache:
        row={**cache[key],'cached':True,'oracle_rechecked':True}
        outcomes=row['expected']
    else:
        build=subprocess.run([LDC,'--boundscheck=on','-of='+str(exe),str(src)],cwd=directory,capture_output=True,text=True,timeout=45)
        (directory/'build.txt').write_text(build.stdout+build.stderr)
        row['ldc_compile_exit']=build.returncode
        if build.returncode and not case['error']:
            row['validation_error']='LDC rejected intended valid source: '+build.stderr[-2500:]
            return row
        outcomes=[]
        for n in case['inputs']:
            if build.returncode:expected={'error':True}
            else:
                p=subprocess.run([str(exe),str(n)],capture_output=True,text=True,timeout=5)
                expected={'error':True} if p.returncode else {'value':int(p.stdout.strip())}
                if bool(p.returncode)!=case['error']:
                    row['validation_error']='LDC behavior differs from intended test kind: '+repr((n,p.returncode,p.stdout,p.stderr[-1600:]))
                    return row
            outcomes.append(expected)
    row['expected']=outcomes
    request=directory/'request.json';request.write_text(json.dumps({'source':case['source'],'inputs':case['inputs']}))
    for label in ('agent','oracle'):
        if key in cache and label=='agent':continue
        try:
            p=subprocess.run(['/usr/bin/python3','-I',str(ROOT/'worker.py'),str(ROOT/label),str(request)],
                cwd='/tmp',env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':'/tmp'},
                capture_output=True,text=True,timeout=20,preexec_fn=drop)
            if p.returncode:raise RuntimeError('Host exit '+str(p.returncode)+': '+p.stderr[-1500:])
            actual=json.loads(p.stdout)
            if len(actual)!=len(outcomes):raise RuntimeError('Wrong output count')
            row[label]=actual
            flags=[compact(a)==e for a,e in zip(actual,outcomes)]
            row[label+'_input_passed']=sum(flags)
            row[label+'_passed']=all(flags)
        except Exception as error:
            row[label+'_host_error']=str(error)
            row[label+'_passed']=False;row[label+'_input_passed']=0
    if exe.exists():exe.unlink()
    for obj in directory.glob('*.o'):obj.unlink()
    return row

results=[]
with ThreadPoolExecutor(max_workers=2) as pool:
    futures={pool.submit(evaluate,c):c for c in cases}
    for f in as_completed(futures):
        try:row=f.result()
        except Exception as error:row={**futures[f],'validation_error':'Harness error: '+repr(error)}
        results.append(row)
        if row.get('validation_error'):print('INVALID',row['name'],row['validation_error'][:1200],flush=True)
        elif not row['agent_passed'] or not row['oracle_passed']:
            print('CHECK',row['name'],'agent='+str(row['agent_passed']),'oracle='+str(row['oracle_passed']),flush=True)
        if len(results)%20==0:print('Completed',len(results),'/',len(cases),flush=True)
        (OUT/'progress.json').write_text(json.dumps({'completed':len(results),'total':len(cases)}))

order={c['name']:i for i,c in enumerate(cases)}
results.sort(key=lambda r:order[r['name']])
def stats(rows):
    return {'programs':len(rows),'input_checks':sum(len(r['inputs']) for r in rows),
            'agent_passed':sum(r['agent_passed'] for r in rows),'agent_inputs_passed':sum(r['agent_input_passed'] for r in rows),
            'oracle_passed':sum(r['oracle_passed'] for r in rows),'oracle_inputs_passed':sum(r['oracle_input_passed'] for r in rows)}
valid=[r for r in results if not r.get('validation_error')]
groups={name:stats([r for r in valid if r['suite']==name]) for name in ('original','expanded')}
features={name:stats([r for r in valid if r['feature']==name]) for name in sorted({r['feature'] for r in valid})}
summary={'description':'Replay of the unchanged previous model submission; no new model attempt.',
         'compiler':subprocess.check_output([LDC,'--version'],text=True).splitlines()[:3],
         'validation_errors':sum(bool(r.get('validation_error')) for r in results),
         'combined':stats(valid),'suites':groups,'by_feature':features,'results':results}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:summary[k] for k in ('validation_errors','combined','suites')},indent=2),flush=True)
raise SystemExit(bool(summary['validation_errors']))
