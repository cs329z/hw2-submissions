import json
from pathlib import Path

def get_improved_layout():
    # Load plan.json if exists and valid
    here = Path(__file__).resolve().parent.parent
    plan_path = here / 'plan.json'
    if plan_path.exists():
        try:
            plan = json.loads(plan_path.read_text())
            if isinstance(plan, dict) and 'placements' in plan and len(plan['placements']) == 12:
                return plan
        except Exception:
            pass
    return None
