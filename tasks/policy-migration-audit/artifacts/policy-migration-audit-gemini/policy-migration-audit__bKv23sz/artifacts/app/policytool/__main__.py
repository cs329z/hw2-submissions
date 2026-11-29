import json
from pathlib import Path
import sys
from .flow import evaluate
from .compiler import compile_policy


def main():
    command,source,destination=sys.argv[1:]
    policy=json.loads(Path(source).read_text())
    if command=='evaluate':
        packets=json.loads(Path(destination).read_text())
        print(json.dumps({'actions':[evaluate(policy,p) for p in packets]}))
    elif command=='migrate':
        flat=compile_policy(policy)
        Path(destination).write_text(json.dumps(flat)+'\n')
        print(json.dumps({'version':2,'rules':len(flat['rules'])}))
    else:raise ValueError('Expected evaluate or migrate')


if __name__=='__main__':main()
