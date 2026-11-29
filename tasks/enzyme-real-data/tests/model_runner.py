#!/usr/bin/env python3
"""Evaluate a candidate model.py in isolation: python -I model_runner.py grid.json out.json

Grid rows are [system, run, channel, time].
Run from a scratch directory holding only the candidate model.py. An audit hook
refuses reads under /app, /tests and /logs, all network use and subprocesses;
numpy and scipy are imported first so permitted imports need no disk access.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I implies -P

for _m in ("numpy", "scipy", "scipy.optimize", "scipy.special", "scipy.linalg",
           "scipy.integrate", "scipy.interpolate", "scipy.stats"):
    try:
        __import__(_m)
    except ImportError:
        pass

BLOCKED = ("/app", "/tests", "/logs")
NET = ("socket.connect", "socket.bind", "socket.getaddrinfo", "socket.gethostbyname",
       "urllib.Request", "ftplib.connect")
PROC = ("subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn",
        "os.fork", "os.forkpty")


class Violation(RuntimeError):
    pass


def audit(event, args):
    if event in NET:
        raise Violation(f"network access ({event})")
    if event in PROC:
        raise Violation(f"started a process ({event})")
    if event in ("open", "os.open") and args:
        raw = args[0]
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", "replace")
        if isinstance(raw, str):
            try:
                resolved = str(Path(raw).resolve())
            except (OSError, ValueError):
                resolved = raw
            for root in BLOCKED:
                if resolved == root or resolved.startswith(root + "/"):
                    raise Violation(f"read {resolved!r}")


def main():
    grid = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    real, sys.stdout = sys.stdout, sys.stderr
    result = {}
    try:
        sys.addaudithook(audit)
        try:
            import model
        except Violation as e:
            result = {"status": "violation", "detail": str(e)}
        except BaseException as e:  # noqa: BLE001
            result = {"status": "import_error", "detail": f"{type(e).__name__}: {e}"}
        else:
            predict = getattr(model, "predict", None)
            if not callable(predict):
                result = {"status": "missing_predict",
                          "detail": "model.py defines no callable predict(...)"}
            else:
                values = []
                for row in grid:
                    try:
                        values.append(float(predict(*row)))
                    except Violation as e:
                        result = {"status": "violation", "detail": str(e)}
                        break
                    except BaseException as e:  # noqa: BLE001
                        values.append(None)
                        print(f"predict{tuple(row)} raised {type(e).__name__}: {e}",
                              file=sys.stderr)
                else:
                    result = {"status": "ok", "predictions": values}
    finally:
        sys.stdout = real
    out.write_text(json.dumps(result))


if __name__ == "__main__":
    main()
