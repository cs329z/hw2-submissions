#!/usr/bin/env python3
"""Print the real pinned Helm render; no emulated chart behavior."""
import subprocess
import sys

def render(candidate='/app/candidate/values.yaml'):
    result = subprocess.run([
        '/usr/local/bin/helm', 'template', 'corp-dns',
        '/app/vendor/coredns-1.48.2.tgz', '--namespace', 'platform-dns',
        '-f', '/app/reference/base-values.yaml', '-f', str(candidate),
    ], text=True, capture_output=True, timeout=20)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout

if __name__ == '__main__':
    print(render(sys.argv[1] if len(sys.argv) > 1 else '/app/candidate/values.yaml'), end='')
