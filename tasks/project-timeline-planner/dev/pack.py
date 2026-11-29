#!/usr/bin/env python3
"""Pack dev/messages.json into environment/sim/data.bin and reset the clock state.

The "dev" notes on each message are dropped, so the image never says which
messages matter. Run from anywhere: python3 tasks/project-timeline-planner/dev/pack.py
"""
import base64
import json
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent / "environment" / "sim"

src = json.loads((HERE / "messages.json").read_text())
data = {
    "checkpoints": src["checkpoints"],
    "messages": [{k: v for k, v in m.items() if k != "dev"} for m in src["messages"]],
}
SIM.mkdir(parents=True, exist_ok=True)
(SIM / "data.bin").write_bytes(base64.b64encode(zlib.compress(json.dumps(data).encode())))
(SIM / "state.json").write_text(json.dumps({"index": 0}) + "\n")
print(f"packed {len(data['messages'])} messages and {len(data['checkpoints'])} checkpoints into {SIM}")
