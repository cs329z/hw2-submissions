"""Record resource usage for this two-trial pilot without exposing container env."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

JOB = Path(__file__).resolve().parent / (sys.argv[1] if len(sys.argv)>1 else 'd-slice-runtime-parallel-pilot-02')
OUTPUT = JOB.parent / (JOB.name + '.resources.jsonl')


def command(args):
    return subprocess.check_output(args, text=True, timeout=15)


for _ in range(420):
    sample = {'time': datetime.now(timezone.utc).isoformat()}
    try:
        names = [p.name.lower() + '__' for p in JOB.iterdir()
                 if p.is_dir() and '__' in p.name]
        containers = []
        for line in command(['docker', 'ps', '--format', '{{json .}}']).splitlines():
            row = json.loads(line)
            if any(row['Names'].startswith(n) for n in names):
                containers.append(row)
        ids = [row['ID'] for row in containers]
        sample['containers'] = containers
        if ids:
            sample['stats'] = [json.loads(line) for line in command(
                ['docker', 'stats', '--no-stream', '--format', '{{json .}}', *ids]
            ).splitlines()]
            sample['states'] = [json.loads(line) for line in command(
                ['docker', 'inspect', '--format',
                 '{"name":{{json .Name}},"state":{{json .State}}}', *ids]
            ).splitlines()]
            meminfo = command(['docker', 'exec', ids[0], 'cat', '/proc/meminfo'])
            sample['vm_memory_kib'] = {
                line.split(':')[0]: int(line.split()[1])
                for line in meminfo.splitlines()
                if line.startswith(('MemTotal:', 'MemAvailable:', 'SwapTotal:', 'SwapFree:'))
            }
    except Exception as error:
        sample['monitor_error'] = str(error)
    try:
        result = json.loads((JOB / 'result.json').read_text())
        sample['finished_at'] = result.get('finished_at')
    except (OSError, ValueError):
        pass
    with OUTPUT.open('a') as stream:
        stream.write(json.dumps(sample) + '\n')
    if sample.get('finished_at'):
        print('Resource log:', OUTPUT, flush=True)
        break
    time.sleep(10)
