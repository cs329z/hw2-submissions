"""Public scoring diagnostic: exit 0 means valid geometry, including partial credit."""
import json,sys
from pathlib import Path
from variant_check import score
try:result=score(json.loads((Path(__file__).parent/'problem.json').read_text()),json.loads(Path(sys.argv[1]).read_text()))
except Exception as exc:result={'valid':False,'reward':0.,'full_credit':False,'reason':type(exc).__name__+': '+str(exc)}
print(json.dumps(result,indent=2));sys.exit(0 if result['valid'] else 1)
