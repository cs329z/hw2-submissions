"""Diagnostic only: compare frozen agent and reference with independent LDC."""
import json
import os
from pathlib import Path
import subprocess
import tarfile

ROOT=Path('/audit');OUT=ROOT/'results';OUT.mkdir()
tarfile.open('/tmp/ldc.tar.xz').extractall('/opt')
LDC='/opt/ldc2-1.43.0-linux-aarch64/bin/ldc2'
INPUTS=[0,2,7]

def nobody():
    os.setgroups([]);os.setgid(65534);os.setuid(65534)

records=[]
for case in json.loads((ROOT/'cases.json').read_text()):
    d=OUT/case['name'];d.mkdir(mode=0o755)
    src=d/'program.d';exe=d/'program'
    src.write_text(case['source']+'\nimport std.stdio : writeln; import std.conv : to;\nvoid main(string[] args) { writeln(entry(to!int(args[1]))); }\n')
    p=subprocess.run([LDC,'--boundscheck=on','-of='+str(exe),str(src)],capture_output=True,text=True,timeout=40)
    (d/'build.txt').write_text(p.stdout+p.stderr)
    if p.returncode:raise RuntimeError(case['name']+' is not valid D: '+p.stderr)
    expected=[]
    for n in INPUTS:
        p=subprocess.run([str(exe),str(n)],capture_output=True,text=True,timeout=5)
        if p.returncode:raise RuntimeError('Reference execution failed: '+p.stderr)
        expected.append({'value':int(p.stdout.strip())})
    request=d/'request.json';request.write_text(json.dumps({'source':case['source'],'inputs':INPUTS}))
    row={**case,'inputs':INPUTS,'ldc':expected}
    for label in ('agent','oracle'):
        p=subprocess.run(['/usr/bin/python3','-I',str(ROOT/'worker.py'),str(ROOT/label),str(request)],
            cwd='/tmp',env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':'/tmp'},
            capture_output=True,text=True,timeout=15,preexec_fn=nobody)
        if p.returncode:raise RuntimeError(label+' host failure: '+p.stderr)
        values=json.loads(p.stdout)
        row[label]=values;row[label+'_matches']=values==expected
    records.append(row)
    print(case['name'],'LDC',expected[0],'agent',row['agent'][0],'oracle',row['oracle'][0],flush=True)
summary={'purpose':'targeted diagnostic, not a revised score or a new model attempt',
         'compiler':subprocess.check_output([LDC,'--version'],text=True).splitlines()[:3],
         'programs':len(records),'agent_passed':sum(r['agent_matches'] for r in records),
         'oracle_passed':sum(r['oracle_matches'] for r in records),'results':records}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print('Agent:',summary['agent_passed'],'/',len(records),'Oracle:',summary['oracle_passed'],'/',len(records),flush=True)
