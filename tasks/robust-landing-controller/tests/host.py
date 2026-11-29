"""Run the agent's controller in its own process, one flight per process.

The verifier starts this script as an unprivileged user, so the controller
cannot read the hidden scenarios or touch the simulator. It only sees
observations.

Protocol: one JSON object per line.
  verifier -> host  {"reset": true}     host -> {"ok": true}          or {"error": "..."}
  verifier -> host  {"obs": {...}}      host -> {"action": {...}}     or {"error": "..."}
"""

import json
import math
import os
import sys


def to_jsonable(action):
    if not isinstance(action, dict):
        return {}
    out = {}
    for key in ("throttle", "gimbal", "rcs"):
        if key in action:
            try:
                value = float(action[key])
            except (TypeError, ValueError):
                continue
            out[key] = value if math.isfinite(value) else 0.0
    return out


def main() -> None:
    protocol = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(2, 1)  # anything the controller prints goes to stderr
    sys.stdout = sys.stderr
    os.chdir("/app")
    sys.path.insert(0, "/app")

    controller_class, import_error = None, ""
    try:
        import controller as module

        controller_class = module.Controller
    except BaseException as exc:  # noqa: BLE001
        import_error = f"cannot import Controller from /app/controller.py: {type(exc).__name__}: {exc}"

    ctrl = None
    for line in sys.stdin:
        msg = json.loads(line)
        if "reset" in msg:
            if controller_class is None:
                reply = {"error": import_error}
            else:
                try:
                    ctrl = controller_class()
                    reply = {"ok": True}
                except BaseException as exc:  # noqa: BLE001
                    reply = {"error": f"Controller() raised {type(exc).__name__}: {exc}"}
        elif ctrl is None:
            reply = {"error": "controller was not created"}
        else:
            try:
                reply = {"action": to_jsonable(ctrl.act(msg["obs"]))}
            except BaseException as exc:  # noqa: BLE001
                reply = {"error": f"act() raised {type(exc).__name__}: {exc}"}
        protocol.write(json.dumps(reply) + "\n")


if __name__ == "__main__":
    main()
