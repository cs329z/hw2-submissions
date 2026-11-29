"""Isolated protocol worker. The parent never imports the submitted module."""
import argparse
from contextlib import redirect_stdout
import json
import sys
import traceback


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--app', required=True)
    args = parser.parse_args()
    sys.path.insert(0, args.app)
    from quorum.node import step
    for line in sys.stdin:
        try:
            value = json.loads(line)
            with redirect_stdout(sys.stderr):
                result = step(value['node_id'], value['members'], value['durable'],
                              value['volatile'], value['event'])
            output = {'result': result}
        except Exception:
            output = {'worker_error': traceback.format_exc()}
        print(json.dumps(output, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
