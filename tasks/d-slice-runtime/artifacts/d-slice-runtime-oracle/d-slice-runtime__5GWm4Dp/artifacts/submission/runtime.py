"""Reference adapter: LDC implements all D semantics; Python only handles I/O."""
from functools import lru_cache
from pathlib import Path
import subprocess
import tempfile

_COMPILER = Path(__file__).resolve().parent / '.ldc/bin/ldc2'
_WORK = tempfile.TemporaryDirectory(prefix='ldc-reference-')
_MAIN = '''
import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
'''


@lru_cache(maxsize=32)
def _compile(source):
    directory = Path(tempfile.mkdtemp(dir=_WORK.name))
    program = directory / 'program.d'
    executable = directory / 'program'
    program.write_text(source + '\n' + _MAIN, encoding='utf-8')
    result = subprocess.run(
        [str(_COMPILER), '--boundscheck=on', '-of=' + str(executable), str(program)],
        cwd=directory, capture_output=True, text=True, timeout=30,
    )
    if result.returncode:
        raise ValueError('LDC rejected source: ' + result.stderr[-2000:])
    return executable


def evaluate(source: str, n: int) -> int:
    # A fresh native process also gives each call fresh program globals.
    result = subprocess.run(
        [str(_compile(source)), str(n)],
        capture_output=True, text=True, timeout=5,
    )
    if result.returncode:
        raise RuntimeError('D program failed: ' + result.stderr[-2000:])
    return int(result.stdout.strip())
