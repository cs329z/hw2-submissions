"""Replay a deterministic MiniEngine incident using local CPU tensors."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

import torch

from miniengine.cpu_replay import Replay


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('workload', type=Path)
    parser.add_argument('--expect', type=Path, help='compare per-request token streams with a known-good capture')
    args = parser.parse_args()
    torch.set_num_threads(1)
    replay = Replay(json.loads(args.workload.read_text()))
    expected = json.loads(args.expect.read_text()) if args.expect else None
    streamed = defaultdict(list)
    for tick in range(400):
        for event in replay.step(tick):
            print(json.dumps(event), flush=True)
            if event['kind'] == 'token':
                request_id = event['id']
                index = len(streamed[request_id])
                streamed[request_id].append(event['token'])
                if expected is not None:
                    correct = expected[request_id]
                    if index >= len(correct) or correct[index] != event['token']:
                        want = correct[index] if index < len(correct) else None
                        raise SystemExit(f'{request_id} token {index}: expected {want}, got {event["token"]}')
        if replay.done(tick):
            if expected is not None and dict(streamed) != expected:
                raise SystemExit('A stream ended before producing its full expected output.')
            return
    raise SystemExit('Replay stalled before all requests finished.')


if __name__ == '__main__':
    main()
