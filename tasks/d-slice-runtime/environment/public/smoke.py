"""Small visible examples; not the complete acceptance suite."""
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
