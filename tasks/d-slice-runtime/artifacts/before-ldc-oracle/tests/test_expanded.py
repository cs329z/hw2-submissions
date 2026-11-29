"""Run the expanded suite with the original verifier and cached LDC answers.

No D compiler or network is needed at verification time. The original test.sh
entry point and its historical 53-program suite remain unchanged.
"""
import hashlib
import json
from pathlib import Path
import tempfile
import test_outputs as verifier
from cases import CASES as ORIGINAL
from expanded_cases import CASES as EXTRA

HERE=Path(__file__).resolve().parent

def main():
    cases=ORIGINAL+EXTRA
    expected=json.loads((HERE/'expanded_expected.json').read_text())
    byname={p['name']:p for p in expected['programs']}
    for case in cases:
        row=byname[case['name']]
        assert row['source_sha256']==hashlib.sha256(case['source'].encode()).hexdigest(),case['name']
        assert [o['input'] for o in row['outcomes']]==case['inputs'],case['name']
    assert len(byname)==len(cases)
    with tempfile.TemporaryDirectory(prefix='d-expanded-verifier-') as tmp:
        config=Path(tmp)
        (config/'expected.json').write_text(json.dumps(expected))
        (config/'worker.py').write_bytes((HERE/'worker.py').read_bytes())
        verifier.HERE=config
        verifier.CASES=cases
        verifier.main()

if __name__=='__main__':main()
