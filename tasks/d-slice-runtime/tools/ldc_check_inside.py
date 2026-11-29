"""Generate independent expected outcomes with the pinned native LDC binary."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tarfile

tarfile.open('/tmp/ldc.tar.xz').extractall('/opt')
LDC='/opt/ldc2-1.43.0-linux-aarch64/bin/ldc2'
ROOT=Path('/work');sys.path.insert(0,str(ROOT/'tests'))
from cases import CASES
OUT=ROOT/'results';OUT.mkdir()
GEN=OUT/'generated';GEN.mkdir()
version=subprocess.check_output([LDC,'--version'],text=True)
(OUT/'version.txt').write_text(version)
spec=importlib.util.spec_from_file_location('reference',ROOT/'solution/runtime.py')
ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
results=[]
for i,case in enumerate(CASES):
    source=GEN/(case['name']+'.d');exe=GEN/case['name']
    source.write_text(case['source']+'\nimport std.stdio : writeln;\nimport std.conv : to;\nvoid main(string[] args) { writeln(entry(to!int(args[1]))); }\n')
    build=subprocess.run([LDC,'--boundscheck=on','-of='+str(exe),str(source)],capture_output=True,text=True,timeout=40)
    row={k:v for k,v in case.items() if k!='source'};row['outcomes']=[];row['compiler_exit']=build.returncode
    (GEN/(case['name']+'.build.txt')).write_text(build.stdout+build.stderr)
    if build.returncode and not case['error']:
        row['validation_error']='LDC rejected a valid test: '+build.stderr
    elif build.returncode and case['name']!='missing_expression':
        row['validation_error']='Expected runtime error, but LDC rejected test: '+build.stderr
    for n in case['inputs']:
        if build.returncode:expected={'error':True}
        else:
            p=subprocess.run([str(exe),str(n)],capture_output=True,text=True,timeout=5)
            expected={'error':True} if p.returncode else {'value':int(p.stdout.strip())}
            if bool(p.returncode)!=case['error']:
                row['validation_error']='Unexpected LDC outcome: '+str((n,p.returncode,p.stdout,p.stderr))
        try:actual={'value':ref.evaluate(case['source'],n)}
        except Exception:actual={'error':True}
        row['outcomes'].append({'input':n,**expected})
        if actual!=expected:row['validation_error']='Reference disagrees with LDC: '+repr((n,expected,actual))
    results.append(row)
    print(('FAIL ' if row.get('validation_error') else 'PASS ')+case['name'],flush=True)
    if row.get('validation_error'):print(row['validation_error'][:2000],flush=True)
    (OUT/'expected.json').write_text(json.dumps({'compiler':version.splitlines()[:3],'programs':results},indent=2)+'\n')
errors=[r for r in results if r.get('validation_error')]
print('LDC agreement:',len(results)-len(errors),'/',len(results),flush=True)
raise SystemExit(bool(errors))
