from pathlib import Path
import re


static_eval = Path("/tmp/static_eval.py").read_text(encoding="utf-8")
static_agent = Path("/tmp/static_agent.py").read_text(encoding="utf-8")
static_agent = static_agent.replace(
    "from __future__ import annotations\n\n", "", 1
)
static_agent = re.sub(
    r"from static_eval import \(\n(?:    .*\n)+\)\n",
    "",
    static_agent,
    count=1,
)
Path("/tmp/trt_agent_embedded.py").write_text(
    static_eval + "\n\n" + static_agent,
    encoding="utf-8",
)
