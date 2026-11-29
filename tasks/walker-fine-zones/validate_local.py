"""Local check: the oracle passes every hidden walker; weaker but plausible programs do not."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'tests'))
import verify  # noqa: E402
from verify import grade  # noqa: E402

verify.TIME_LIMIT = 25  # the oracle needs a few seconds per walker; keeps slow wrong variants short

oracle = (root / 'solution/recover.py').read_text()
variants = {
    'oracle': oracle,
    'coarse_survey_no_residual_search': oracle.replace('GRID = 80', 'GRID = 30').replace('math.radians(0.05)', 'math.radians(1e9)'),
    'assumes_inverse_square': oracle.replace('np.linspace(0.8, 3.2, 49)', '[2.0]').replace(
        'free = [i for i in range(len(theta)) if i != 2 * K', 'free = [i for i in range(len(theta) - 1) if i != 2 * K'),
    'drops_weak_goals': oracle.replace('for g, d in zip(pos, w)])', 'for g, d in zip(pos, w) if d > 0.01])'),
    'writes_example_answer': "import json\njson.dump(%r, open('/app/recovered.json','w'))" % json.loads((root / 'environment/walker_params.json').read_text()),
}
summary = []
for name, code in variants.items():
    assert name == 'oracle' or code != oracle, name
    with tempfile.TemporaryDirectory() as temp:
        code = code.replace("'/app/recovered.json'", "'recovered.json'")
        (Path(temp) / 'recover.py').write_text(code)
        results = grade(temp)
    passed = sum(r['ok'] for r in results)
    summary.append(dict(program=name, walkers_passed=passed, accepted=passed == len(results)))
    print(f'{name:24s} {passed}/{len(results)}', [r.get('reason', '') for r in results if not r['ok']][:2])
    assert (passed == len(results)) == (name == 'oracle'), name
(root / 'local_validation.json').write_text(json.dumps(summary, indent=1))
