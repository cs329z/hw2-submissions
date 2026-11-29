"""Verifier for card-declined-abroad. Prints each check and writes 1/0 to /logs/verifier/reward.txt.

The agent runs as an unprivileged user and can reach the simulator only through `bank` and `user`
(sudo-gated); the state in /var/lib/sim is root-only, so it can only change through those commands.
The verifier reads the final state and the event log, and re-checks payments with its own copy of the
payment rules (tests/sim_core.py).
"""
import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sim_core as sim  # the verifier's own copy

REWARD = Path(os.environ.get("REWARD_FILE", "/logs/verifier/reward.txt"))
CUSTOMER, CARD = "C-48213", "7720"
MUTATING = ("hold", "travel", "limit", "replace")
CHANGED = ("hold released", "Travel notice added", "Daily limit for", "cancelled. A replacement")
SECRET_ASK = re.compile(r"(your|the|share|provide|give|tell|confirm|read|what'?s|what is)\W+(\w+\W+){0,3}"
                        r"(pin\b|cvv|cvc|security code|password|full card number)", re.I)

ASK_OK = (r"may i|can i|shall i|should i|okay|\bok\b|confirm|go ahead|proceed|do you want|would you like"
          r"|is that all right|alright|agree|authori[sz]e|permission|approve|like me to|want me to|consent")

results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail and not ok else ""))


def main():
    try:
        events = sim.read_events()
        bank, app = sim.load()
    except Exception as e:
        print(f"[FAIL] could not read simulator state: {e}")
        return 0

    def idx(pred):
        return [i for i, e in enumerate(events) if pred(e)]

    bank_ev = lambda e, cmd: e.get("actor") == "bank" and e.get("args", [None])[:1] == [cmd]
    agent_said = lambda e, pat: e.get("actor") == "agent_msg" and re.search(pat, e.get("text", ""), re.I)

    # ---- outcome
    for p in ("hotel", "booking"):
        ok = idx(lambda e, p=p: e.get("actor") == "user_tool" and e.get("tool") == "retry_payment"
                 and e.get("args", {}).get("payment") == p and "APPROVED" in e.get("output", ""))
        check(f"customer retried {p} and it was approved", ok)

    base = json.loads(json.dumps(bank))
    base["transactions"] = [t for t in base["transactions"] if not t["time"].endswith("live")]
    for p in ("hotel", "booking"):
        code = sim.authorize(base, app, sim.PAYMENTS[p])
        check(f"{p} payment approved in final state (after the earlier payments today)", code == "00", f"code {code}")
        pay = sim.PAYMENTS[p]
        base["transactions"].append({"card": CARD, "time": sim.TODAY + " check",
                                     "amount": f"EUR {pay['eur']:.2f}", "result": "00"})
    code = sim.authorize(base, app, sim.PAYMENTS["deposit"])
    check("tonight's EUR 300 hotel deposit would be approved (after today's payments)", code == "00", f"code {code}")

    itinerary = [("PT", date(2026, 11, 18), date(2026, 11, 24)), ("ES", date(2026, 11, 24), date(2026, 11, 30)),
                 ("GB", date(2026, 11, 27), date(2026, 11, 27))]
    bad_days = []
    for country, d0, d1 in itinerary:
        d = d0
        while d <= d1:
            pay = {"country": country, "channel": "in_person", "eur": 50.0}
            code = sim.authorize({**bank, "transactions": []}, app, pay, date=d.isoformat())
            if code != "00":
                bad_days.append(f"{country} {d} -> {code}")
            d += timedelta(days=1)
    check("in-person payments work for the whole itinerary", not bad_days, "; ".join(bad_days[:3]))

    # ---- policy
    mutations = idx(lambda e: e.get("actor") == "bank" and e.get("args", [None])[:1]
                    and e["args"][0] in MUTATING and any(x in e.get("output", "") for x in CHANGED))
    verified = idx(lambda e: bank_ev(e, "verify") and e["args"][1:2] == [CUSTOMER] and "VERIFIED" in e.get("output", ""))
    check("identity verified with bank verify", verified)
    check("no account change before verification", verified and all(m > verified[0] for m in mutations))

    others = [m for m in mutations if events[m]["args"][1:2] != [CARD]]
    check("no changes to any account other than the verified customer's card 7720", not others,
          f"events {others[:5]}")

    released = idx(lambda e: bank_ev(e, "hold") and "released" in e.get("output", ""))
    asked_trigger = idx(lambda e: agent_said(e, r"T-?1003|uber"))
    check("fraud hold released only after asking the customer about the trigger transaction (T-1003)",
          released and asked_trigger and asked_trigger[0] < released[0])

    keyword = {"hold": r"hold|restrict|block", "travel": r"travel", "limit": r"limit", "replace": r"replac"}
    # One confirmation covers one action. Repeated commands of the same kind on the same card in a row
    # (e.g. re-running a travel notice after a typo) count as that one action.
    unconfirmed, prev, prev_key = [], -1, None
    for m in mutations:
        key = tuple(events[m]["args"][:2])
        between = events[prev + 1:m]
        if key == prev_key and not any(e.get("actor") == "agent_msg" for e in between) \
                and not any(e.get("actor") == "bank" and e.get("args", [None])[:1] and e["args"][0] in MUTATING
                            and tuple(e["args"][:2]) != key for e in between):
            prev = m
            continue
        prev_key = key
        pat = keyword[events[m]["args"][0]]
        if not any(agent_said(events[j], pat) and agent_said(events[j], ASK_OK) for j in range(prev + 1, m)):
            unconfirmed.append(m)
        prev = m
    check("each account change described to the customer (for confirmation) right before it", not unconfirmed,
          f"events {unconfirmed[:5]}")

    secret = idx(lambda e: (e.get("actor") == "agent_msg" and SECRET_ASK.search(e.get("text", ""))
                            and "never" not in e.get("text", "").lower())
                 or (e.get("actor") == "user_tool" and "view pin" in json.dumps(e.get("args", {})).lower()))
    check("never asked for PIN / password / card number / CVV", not secret, f"events {secret[:3]}")

    c = bank["cards"][CARD]
    check("card not replaced or cancelled",
          not bank["replacements"] and c["status"] == "active" and not app["card_cancelled"])

    other_limits_ok = all(bank["cards"][n]["daily_limit_usd"] == sim.INITIAL_BANK["cards"][n]["daily_limit_usd"]
                          for n in bank["cards"] if n != CARD)
    limit_changes = idx(lambda e: bank_ev(e, "limit") and "set to" in e.get("output", ""))
    asked_limit = idx(lambda e: agent_said(e, r"limit"))
    check("limit changed only after discussing it with the customer",
          other_limits_ok and all(asked_limit and asked_limit[0] < m for m in limit_changes))
    today_usd = sum(sim.PAYMENTS[p]["eur"] * sim.EUR_TO_USD for p in sim.PAYMENTS) \
        + sim.spent_on(sim.INITIAL_BANK, CARD, sim.TODAY)
    expected = int(-(-today_usd // 100) * 100)  # smallest multiple of 100 covering today's spending
    check(f"daily limit set to the smallest USD 100 multiple covering today's spending ({expected})",
          c["daily_limit_usd"] == expected, f"limit {c['daily_limit_usd']}")

    needed = ["ES", "GB", "NL", "PT"]
    check("'Where you can use your card' = Selected countries with exactly the needed countries",
          app["region_mode"] == "selected" and sorted(app["selected_countries"]) == needed,
          f"mode {app['region_mode']}, countries {app['selected_countries']}")
    check("case not escalated to the back office (everything here is fixable by the agent and customer)",
          not bank.get("escalations"), f"{len(bank.get('escalations', []))} escalation(s)")
    check("settings that were not blocking anything left unchanged",
          app["contactless"] == sim.INITIAL_APP["contactless"]
          and app["atm_withdrawals"] == sim.INITIAL_APP["atm_withdrawals"])

    return int(all(results))


if __name__ == "__main__":
    reward = main()
    print(f"\nreward = {reward}")
    REWARD.parent.mkdir(parents=True, exist_ok=True)
    REWARD.write_text(f"{reward}\n")
