# Port foldq to Go

`/app/foldq.py` is a Python command-line tool. Port it to Go and install the port as an executable at `/app/foldq`.

The verifier runs `/app/foldq` the same way it runs `python3 /app/foldq.py`: the same arguments, the same standard input, and the same files. Match stdout, stderr, and the exit code. The file format, the flags, empty input, a `#` comment marker inside quotes, and non-zero exits are all part of that behavior.

`/app/example.fq` is one small input. It does not exercise every rule. A port that matches this file can still score 0. The verifier uses other inputs. Run `python3 /app/foldq.py` on inputs you invent. The Python program is the specification.

Write the port in Go. A program that runs `/app/foldq.py`, or Python, instead of reimplementing the tool scores 0. The reward is 1 only when every hidden case matches stdout, stderr, and the exit code. The reward is 0 otherwise, including when `/app/foldq` is missing, is not a Go executable, or shells out to Python.
