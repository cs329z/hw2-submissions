"""Publish selected small examples after independent LDC validation."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from cases import CASES
expected={r['name']:r for r in json.loads((ROOT/'tests/expected.json').read_text())['programs']}
dest=ROOT/'environment/public';dest.mkdir(exist_ok=True)
public=[]
for c in CASES:
    if not c['public']:continue
    name='slices.d' if c['name']=='dynamic_alias_write' else c['name']+'.d'
    (dest/name).write_text(c['source'])
    public.append({'file':name,'name':c['name'],'outcomes':expected[c['name']]['outcomes']})
(dest/'examples.json').write_text(json.dumps(public,indent=2)+'\n')
(dest/'smoke.py').write_text('''"""Small visible examples; not the complete acceptance suite."""
import json
from pathlib import Path
import sys
sys.path.insert(0,'/app/submission')
from runtime import evaluate
root=Path(__file__).resolve().parent
failed=0
for case in json.loads((root/'examples.json').read_text()):
    try:
        for check in case['outcomes']:
            got=evaluate((root/case['file']).read_text(),check['input'])
            assert got==check['value'], (check['input'],check['value'],got)
        print('PASS',case['name'])
    except Exception as error:
        failed+=1;print('FAIL',case['name'],type(error).__name__,str(error))
raise SystemExit(bool(failed))
''')
print('Created',len(public),'public programs.')
