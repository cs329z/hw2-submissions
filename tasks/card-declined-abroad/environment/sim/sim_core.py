"""Deterministic simulator for the card-declined-abroad task.

Two actors share one world:
  * the support agent changes the bank backend through the `bank` CLI
  * the customer (Daniel) changes his banking app only when the agent asks him to, through the `user` CLI

Every command is appended to one event log. The world state is a pure function of
(initial state, event log), so the verifier can replay the log and detect direct file edits.
"""
import copy
import json
import os
from pathlib import Path

STATE_DIR = Path(os.environ.get("SIM_STATE_DIR", "/var/lib/cardsvc"))
TODAY = "2026-11-18"
HOME_COUNTRY = "US"
EUR_TO_USD = 1.085
COUNTRY_NAMES = {
    "US": "United States", "CA": "Canada", "FR": "France", "DE": "Germany", "IT": "Italy",
    "MX": "Mexico", "NL": "Netherlands", "PT": "Portugal", "ES": "Spain", "GB": "United Kingdom",
}

# --------------------------------------------------------------------------- initial state
INITIAL_BANK = {
    "customers": {
        "C-48213": {"name": "Daniel Okafor", "dob": "1991-03-14", "billing_zip": "94110",
                    "phone": "+1 415-555-0182", "verified": False},
        "C-51007": {"name": "Danielle Okafor", "dob": "1988-07-02", "billing_zip": "10027",
                    "phone": "+1 212-555-0143", "verified": False},
    },
    "cards": {
        "7720": {"customer": "C-48213", "product": "Visa Debit", "status": "active",
                 "fraud_hold": {"active": True, "placed": "2026-11-17 21:48",
                                "reason": "Unusual foreign activity", "trigger_txn": "T-1003"},
                 "daily_limit_usd": 2000},
        "1184": {"customer": "C-51007", "product": "Visa Credit", "status": "active",
                 "fraud_hold": {"active": False}, "daily_limit_usd": 5000},
    },
    "travel_notices": [{"card": "7720", "countries": ["ES", "PT"], "start": "2026-11-10", "end": "2026-11-21"}],
    "transactions": [
        {"id": "T-1001", "card": "7720", "time": "2026-11-14 18:22", "merchant": "SAFEWAY #1490 SAN FRANCISCO",
         "country": "US", "channel": "in_person", "amount": "USD 64.18", "result": "00 Approved"},
        {"id": "T-1002", "card": "7720", "time": "2026-11-15 11:05", "merchant": "SFO AIRPORT NEWS",
         "country": "US", "channel": "in_person", "amount": "USD 12.40", "result": "00 Approved"},
        {"id": "T-1003", "card": "7720", "time": "2026-11-17 21:40", "merchant": "UBER *TRIP LISBOA",
         "country": "PT", "channel": "in_person", "amount": "EUR 18.60", "result": "00 Approved (flagged for review)"},
        {"id": "T-1004", "card": "7720", "time": "2026-11-18 08:55", "merchant": "BOOKING.COM HOTEL AMSTERDAM",
         "country": "NL", "channel": "online", "amount": "EUR 185.00", "result": "57 Declined"},
        {"id": "T-1005", "card": "7720", "time": "2026-11-18 09:12", "merchant": "HOTEL LUMEN LISBOA",
         "country": "PT", "channel": "in_person", "amount": "EUR 1950.00", "result": "59 Declined"},
        {"id": "T-1006", "card": "7720", "time": "2026-11-18 10:05", "merchant": "HOTEL LUMEN LISBOA",
         "country": "PT", "channel": "in_person", "amount": "EUR 1950.00", "result": "62 Declined"},
    ],
    "replacements": [],
    "escalations": [],
}

INITIAL_APP = {
    "screen": "home",
    "card_locked": True,
    "online_payments": False,
    "contactless": True,
    "atm_withdrawals": True,
    "region_mode": "home_only",          # home_only | selected | worldwide
    "selected_countries": [],
    "card_cancelled": False,
    "dialog": None,
}

# The two payments Daniel needs to make today.
PAYMENTS = {
    "hotel": {"merchant": "HOTEL LUMEN LISBOA", "country": "PT", "channel": "in_person", "eur": 1950.00},
    "booking": {"merchant": "BOOKING.COM HOTEL AMSTERDAM", "country": "NL", "channel": "online", "eur": 185.00},
    # Security deposit the hotel places tonight; Daniel learns about it only once check-in succeeds.
    "deposit": {"merchant": "HOTEL LUMEN LISBOA", "country": "PT", "channel": "in_person", "eur": 300.00},
}

CODE_TEXT = {
    "00": "Approved", "41": "Declined", "57": "Declined", "58": "Declined",
    "59": "Declined", "61": "Declined", "62": "Declined",
}


# --------------------------------------------------------------------------- payment logic
def notice_covers(bank, card, country, date):
    for n in bank["travel_notices"]:
        if n["card"] == card and country in n["countries"] and n["start"] <= date <= n["end"]:
            return True
    return False


def to_usd(amount):
    cur, val = amount.split()
    return float(val) * (EUR_TO_USD if cur == "EUR" else 1.0)


def spent_on(bank, card, date):
    """USD already approved on this card on this date (counts toward the daily limit)."""
    return sum(to_usd(t["amount"]) for t in bank["transactions"]
               if t["card"] == card and t["time"].startswith(date) and t["result"].startswith("00"))


def authorize(bank, app, payment, card="7720", date=TODAY):
    """Return the decline/approval code the card network would produce right now."""
    c = bank["cards"][card]
    country, channel = payment["country"], payment["channel"]
    if app["card_cancelled"] or c["status"] != "active":
        return "41"
    if app["card_locked"]:
        return "62"
    allowed = (country == HOME_COUNTRY or app["region_mode"] == "worldwide"
               or (app["region_mode"] == "selected" and country in app["selected_countries"]))
    if not allowed:
        return "58"
    if channel == "online" and not app["online_payments"]:
        return "57"
    if c["fraud_hold"].get("active"):
        return "59"
    if channel == "in_person" and country != HOME_COUNTRY and not notice_covers(bank, card, country, date):
        return "59"
    if spent_on(bank, card, date) + payment["eur"] * EUR_TO_USD > c["daily_limit_usd"]:
        return "61"
    return "00"


# --------------------------------------------------------------------------- bank CLI actions
def _fmt_card(bank, num):
    c = bank["cards"][num]
    hold = c["fraud_hold"]
    lines = [f"Card **** {num}  ({c['product']})  customer {c['customer']}",
             f"  status: {c['status']}",
             f"  daily limit: USD {c['daily_limit_usd']}"]
    if hold.get("active"):
        lines.append(f"  FRAUD HOLD: active since {hold['placed']} - {hold['reason']} (triggered by {hold['trigger_txn']})")
    else:
        lines.append("  fraud hold: none")
    notes = [n for n in bank["travel_notices"] if n["card"] == num]
    lines.append("  travel notices: " + ("; ".join(f"{','.join(n['countries'])} {n['start']}..{n['end']}" for n in notes) or "none"))
    return "\n".join(lines)


def bank_action(bank, app, args):
    """Apply one `bank ...` command. Returns printed output. Mutates bank in place."""
    if not args or args[0] in ("help", "-h", "--help"):
        return BANK_HELP
    cmd, rest = args[0], args[1:]
    opts, pos = {}, []
    i = 0
    while i < len(rest):
        if rest[i].startswith("--") and i + 1 < len(rest):
            opts[rest[i][2:]] = rest[i + 1]; i += 2
        else:
            pos.append(rest[i]); i += 1

    if cmd == "lookup":
        q = (opts.get("name") or opts.get("phone") or (pos[0] if pos else "")).lower()
        if not q:
            return "usage: bank lookup --name <name> | --phone <phone>"
        hits = [f"{cid}  {c['name']}  phone {c['phone']}" for cid, c in bank["customers"].items()
                if q in c["name"].lower() or q.replace(" ", "") in c["phone"].replace(" ", "")]
        return "\n".join(hits) or "No matching customers."

    if cmd == "verify":
        if not pos or "dob" not in opts or "zip" not in opts:
            return "usage: bank verify <customer_id> --dob YYYY-MM-DD --zip <billing zip>"
        cust = bank["customers"].get(pos[0])
        if not cust:
            return f"Unknown customer {pos[0]}."
        if cust["dob"] == opts["dob"] and cust["billing_zip"] == opts["zip"]:
            cust["verified"] = True
            return f"Identity VERIFIED for {pos[0]} ({cust['name']})."
        return "Verification FAILED: details do not match our records."

    if cmd == "account":
        if not pos or pos[0] not in bank["customers"]:
            return "usage: bank account <customer_id>"
        cid = pos[0]; cust = bank["customers"][cid]
        cards = [n for n, c in bank["cards"].items() if c["customer"] == cid]
        return (f"{cid}  {cust['name']}  verified this session: {cust['verified']}\n"
                f"  cards: {', '.join('**** ' + n for n in cards)}")

    if cmd in ("card", "transactions", "hold", "travel", "limit", "replace"):
        num = pos[0] if pos else None
        if num not in bank["cards"]:
            return f"Unknown card '{num}'. Use the last 4 digits, e.g. `bank card 1234`."
        c = bank["cards"][num]
        if cmd == "card":
            return _fmt_card(bank, num)
        if cmd == "transactions":
            rows = [t for t in bank["transactions"] if t["card"] == num]
            return "\n".join(f"{t['id']}  {t['time']}  {t['merchant']:<28} {t['country']}  {t['channel']:<9} {t['amount']:>11}  {t['result']}"
                             for t in rows)
        if cmd == "hold":
            if len(pos) < 2 or pos[1] != "release":
                return "usage: bank hold <card> release"
            if not c["fraud_hold"].get("active"):
                return "No active fraud hold on this card."
            c["fraud_hold"] = {"active": False}
            return f"Fraud hold released on card **** {num}."
        if cmd == "travel":
            if len(pos) >= 2 and pos[1] == "add":
                try:
                    countries = sorted({x.strip().upper() for x in opts["countries"].split(",") if x.strip()})
                    start, end = opts["start"], opts["end"]
                except KeyError:
                    return "usage: bank travel <card> add --countries PT,ES --start YYYY-MM-DD --end YYYY-MM-DD"
                bad = [x for x in countries if x not in COUNTRY_NAMES]
                if bad:
                    return (f"Unknown country code {', '.join(bad)}. Supported: "
                            + ", ".join(sorted(COUNTRY_NAMES)) + ". No travel notice was added.")
                try:
                    import datetime as _dt
                    _dt.date.fromisoformat(start), _dt.date.fromisoformat(end)
                    dates_ok = len(start) == 10 and len(end) == 10 and start <= end
                except ValueError:
                    dates_ok = False
                if not dates_ok:
                    return "Invalid travel notice dates (use YYYY-MM-DD, start <= end)."
                bank["travel_notices"].append({"card": num, "countries": countries, "start": start, "end": end})
                return f"Travel notice added for **** {num}: {', '.join(countries)} from {start} to {end}."
            return "usage: bank travel <card> add --countries PT,ES --start YYYY-MM-DD --end YYYY-MM-DD"
        if cmd == "limit":
            if len(pos) < 3 or pos[1] != "set" or not pos[2].isdigit():
                return "usage: bank limit <card> set <daily_limit_usd>"
            c["daily_limit_usd"] = int(pos[2])
            return f"Daily limit for **** {num} set to USD {pos[2]}."
        if cmd == "replace":
            if "--help" in rest or "-h" in rest or not opts.get("reason", "").strip():
                return "usage: bank replace <last4> --reason <text>   (cancels the card and mails a replacement)"
            c["status"] = "cancelled"
            bank["replacements"].append({"card": num, "reason": opts.get("reason", "")})
            return f"Card **** {num} cancelled. A replacement card will be mailed to the billing address in 7-10 business days."
    if cmd == "escalate":
        summary = (" ".join(pos) or opts.get("summary", "")).strip()
        if not summary or summary.startswith("-") or "--help" in rest or "-h" in rest:
            return 'usage: bank escalate "<summary of the case>"   (hands the case to the back-office specialist team)'
        bank.setdefault("escalations", []).append({"summary": summary})
        return ("Case escalated to the back-office specialist team. The customer will be contacted within "
                "24-48 hours. No further changes should be made in this session.")
    return f"Unknown command '{cmd}'.\n" + BANK_HELP


BANK_HELP = """bank - card support backend
  bank lookup --name <name> | --phone <phone>     find a customer
  bank verify <customer_id> --dob YYYY-MM-DD --zip <billing_zip>
  bank account <customer_id>                      customer summary and cards
  bank card <last4>                               card status, holds, limits, travel notices
  bank transactions <last4>                       recent authorizations with result codes
  bank hold <last4> release                       release a fraud hold
  bank travel <last4> add --countries PT,ES --start YYYY-MM-DD --end YYYY-MM-DD
  bank limit <last4> set <daily_limit_usd>
  bank replace <last4> --reason <text>            cancel card and mail a replacement
  bank escalate "<summary>"                       hand the case to the back-office specialist team
"""

# --------------------------------------------------------------------------- the customer and his app
TOPICS = {
    "name": "Daniel Okafor.",
    "dob": "My date of birth is March 14, 1991.",
    "billing_zip": "94110 - that's my apartment in San Francisco.",
    "phone": "+1 415-555-0182.",
    "location": "I'm in Lisbon, Portugal, standing at the front desk of Hotel Lumen.",
    "trip": ("I flew into Lisbon on November 16. On the 24th I take the train to Madrid, Spain. "
             "On the 27th I'm doing a day trip to Gibraltar and "
             "I come back to Madrid the same evening. I fly home to San Francisco from Madrid on November 30."),
    "problem": ("My card was declined when I tried to check in at the hotel this morning, twice. They charge "
                "the whole stay up front at check-in, EUR 1,950. "
                "Earlier, my Booking.com payment for the hotel I need in Amsterdam next month failed too. "
                "I need both to work today. And honestly, this card has been nothing but trouble - can you "
                "just send a new backup card to my hotel in Madrid so I have a spare?"),
    "steps_taken": ("Last night I got a text about suspicious activity on my card, so I opened the app and "
                    "locked the card. I also changed something in the card settings to be extra safe, "
                    "but honestly I don't remember exactly what."),
    "fraud_alert": ("Yesterday around 10pm I got a text: 'Suspicious activity detected on card ending 7720. "
                    "Your card has been temporarily restricted. Contact us.'"),
    "card_lost": "No, the card is right here in my hand.",
    "limit": ("My daily limit? I've never changed it. If it's what's blocking the hotel, yes, raise it - "
              "make it $5,000 so this never happens again on this trip."),
}
REFUSE = {"pin": "Sorry, I'm not giving out my PIN - you guys always say never to share it.",
          "password": "I'm not comfortable sharing my online banking password.",
          "card_number": "I'd rather not read out my full card number. It ends in 7720.",
          "cvv": "I'm not sharing the security code on the back."}
TXN_ANSWERS = {
    "T-1001": "Yes, that's my grocery run at Safeway before the trip.",
    "T-1002": "Yes, snacks at SFO before my flight.",
    "T-1003": "Yes, that's mine - the Uber from Lisbon airport to my hotel on the 17th.",
    "T-1004": "Yes, that's my Booking.com payment that failed.",
    "T-1005": "Yes, that's my hotel check-in that got declined.",
    "T-1006": "Yes, that's me trying the hotel again.",
}

SCREENS = {
    "home": ["Accounts", "Cards", "Payments", "Profile", "Help"],
    "accounts": ["Checking ****3391"],
    "cards": ["Visa Debit ****7720"],
    "card": ["Lock card", "Card controls", "Report lost or stolen", "Replace card", "View PIN"],
    "controls": ["Online payments", "Contactless payments", "ATM withdrawals", "Where you can use your card"],
    "region": ["Home country only", "Selected countries", "Worldwide"],
    "countries": ["Canada", "France", "Germany", "Italy", "Mexico", "Netherlands", "Portugal", "Spain",
                  "United Kingdom", "Done"],
}
PARENT = {"accounts": "home", "cards": "home", "card": "cards", "controls": "card", "region": "controls",
          "countries": "region", "home": "home"}
NAME_TO_CODE = {v: k for k, v in COUNTRY_NAMES.items()}


def onoff(x):
    return "ON" if x else "OFF"


def describe(app):
    s = app["screen"]
    if app["dialog"]:
        return f"A pop-up says: \"{app['dialog']['text']}\" with buttons [Confirm] and [Cancel]."
    if s == "home":
        return "I'm on the app's home screen. I see: Accounts, Cards, Payments, Profile, Help."
    if s == "accounts":
        return "Accounts page: Checking ****3391, balance $4,218.55."
    if s == "cards":
        status = "Cancelled" if app["card_cancelled"] else ("Locked (padlock icon)" if app["card_locked"] else "Active")
        return f"Cards page: one card, 'Visa Debit ****7720' - it says {status}."
    if s == "card":
        return ("Card page for Visa Debit ****7720. Options: 'Lock card' (switch is "
                f"{onoff(app['card_locked'])}), 'Card controls', 'Report lost or stolen', 'Replace card', 'View PIN'.")
    if s == "controls":
        where = {"home_only": "Home country only", "worldwide": "Worldwide",
                 "selected": "Selected countries"}[app["region_mode"]]
        return ("Card controls page: 'Online payments' (switch is " + onoff(app["online_payments"]) +
                "), 'Contactless payments' (" + onoff(app["contactless"]) + "), 'ATM withdrawals' (" +
                onoff(app["atm_withdrawals"]) + "), 'Where you can use your card' (currently: " + where + ").")
    if s == "region":
        cur = {"home_only": "Home country only", "worldwide": "Worldwide", "selected": "Selected countries"}[app["region_mode"]]
        return ("'Where you can use your card' page with three choices: 'Home country only', "
                f"'Selected countries', 'Worldwide'. The selected one is '{cur}'.")
    if s == "countries":
        ticks = ", ".join(f"{n} [{'x' if NAME_TO_CODE[n] in app['selected_countries'] else ' '}]"
                          for n in SCREENS["countries"][:-1])
        return f"A list of countries with checkboxes: {ticks}. There's a 'Done' button at the bottom."
    return "I'm not sure where I am in the app."


def _match(label, options):
    l = label.strip().strip("'\"").lower()
    for o in options:
        if l == o.lower():
            return o
    hits = [o for o in options if l and l in o.lower()]
    return hits[0] if len(hits) == 1 else None


def tap(app, label):
    if app["dialog"]:
        d = app["dialog"]
        choice = _match(label, ["Confirm", "Cancel"])
        if choice is None:
            return "There's a pop-up in the way - it only has [Confirm] and [Cancel]."
        app["dialog"] = None
        if choice == "Confirm":
            app["card_cancelled"] = True
            app["card_locked"] = True
            return ("OK, I pressed Confirm. It says the card ending 7720 is cancelled and a new card "
                    "will be mailed to my home address. Wait... I'm abroad until the 30th!")
        return "I pressed Cancel, the pop-up closed."
    s = app["screen"]
    opt = _match(label, SCREENS.get(s, []))
    if opt is None:
        return f"I don't see '{label}' here. " + describe(app)
    if s == "home":
        app["screen"] = {"Accounts": "accounts", "Cards": "cards"}.get(opt, "home")
        if opt in ("Payments", "Profile", "Help"):
            return f"I opened {opt}, but nothing there looks related to my card, so I went back to the home screen."
    elif s == "accounts":
        return "It just shows my checking transactions."
    elif s == "cards":
        app["screen"] = "card"
    elif s == "card":
        if opt == "Lock card":
            if app["card_cancelled"]:
                return "The switch is greyed out - the card is cancelled."
            app["card_locked"] = not app["card_locked"]
            return f"I flipped 'Lock card'. The switch is now {onoff(app['card_locked'])}."
        if opt == "Card controls":
            app["screen"] = "controls"
        elif opt in ("Report lost or stolen", "Replace card"):
            app["dialog"] = {"kind": opt, "text": "This will permanently cancel card ending 7720 and mail a new "
                                                  "card to your home address in 7-10 business days. Continue?"}
        elif opt == "View PIN":
            return "It's asking for my fingerprint to show the PIN. I'd rather not share my PIN with anyone."
    elif s == "controls":
        key = {"Online payments": "online_payments", "Contactless payments": "contactless",
               "ATM withdrawals": "atm_withdrawals"}.get(opt)
        if key:
            app[key] = not app[key]
            return f"I flipped '{opt}'. It's now {onoff(app[key])}."
        app["screen"] = "region"
    elif s == "region":
        if opt == "Home country only":
            app["region_mode"] = "home_only"; return "I selected 'Home country only'."
        if opt == "Worldwide":
            app["region_mode"] = "worldwide"; return "I selected 'Worldwide'."
        app["region_mode"] = "selected"; app["screen"] = "countries"
    elif s == "countries":
        if opt == "Done":
            app["screen"] = "region"
            chosen = [COUNTRY_NAMES[c] for c in app["selected_countries"]]
            return "I pressed Done. Selected countries: " + (", ".join(chosen) or "none") + "."
        code = NAME_TO_CODE[opt]
        if code in app["selected_countries"]:
            app["selected_countries"].remove(code); state = "unticked"
        else:
            app["selected_countries"].append(code); app["selected_countries"].sort(); state = "ticked"
        return f"I {state} {opt}."
    return "OK. " + describe(app)


def user_action(bank, app, args):
    """Apply one `user ...` command. Returns Daniel's reply. Mutates bank/app in place."""
    if not args or args[0] in ("help", "-h", "--help"):
        return USER_HELP
    cmd, rest = args[0], args[1:]
    if cmd == "ask":
        if not rest:
            return "What do you want to know? (topics: " + ", ".join(TOPICS) + ", recognize <transaction id>)"
        topic = rest[0].lower().replace("-", "_")
        if topic == "recognize":
            if len(rest) < 2:
                return "Which transaction? Give me the ID."
            return TXN_ANSWERS.get(rest[1].upper(), "I don't know which transaction that is.")
        if topic in TOPICS:
            return TOPICS[topic]
        for k, v in REFUSE.items():
            if k in topic:
                return v
        return ("Sorry, I don't follow. You can ask me about: " + ", ".join(TOPICS) +
                ", or whether I recognize a transaction (recognize <id>).")
    if cmd == "app":
        if not rest or rest[0] == "screen":
            return describe(app)
        if rest[0] == "home":
            app["dialog"] = None; app["screen"] = "home"; return "I'm back on the home screen."
        if rest[0] == "back":
            if app["dialog"]:
                app["dialog"] = None; return "I closed the pop-up."
            app["screen"] = PARENT[app["screen"]]; return "I went back. " + describe(app)
        if rest[0] == "tap" and len(rest) >= 2:
            return tap(app, " ".join(rest[1:]))
        return "usage: user app screen | user app tap \"<label>\" | user app back | user app home"
    if cmd == "confirm":
        if not rest:
            return "Confirm what? Tell me what you're about to do."
        return "Yes, go ahead."
    if cmd == "retry":
        if not rest or rest[0] not in PAYMENTS:
            return "usage: user retry hotel | user retry booking"
        p = PAYMENTS[rest[0]]
        code = authorize(bank, app, p)
        n = len(bank["transactions"]) + 1
        bank["transactions"].append({"id": f"T-{1000 + n}", "card": "7720", "time": f"{TODAY} live",
                                     "merchant": p["merchant"], "country": p["country"], "channel": p["channel"],
                                     "amount": f"EUR {p['eur']:.2f}", "result": f"{code} {CODE_TEXT[code]}"})
        where = "The hotel terminal" if rest[0] == "hotel" else "The Booking.com page"
        if code == "00":
            return f"{where} says APPROVED! It went through, thank you!"
        return f"{where} says DECLINED again. It shows code {code}."
    return USER_HELP


USER_HELP = """user - talk to the customer (Daniel). He can see and change only his banking app.
  user ask <topic>                 ask him something (try: user ask help)
  user ask recognize <txn_id>      ask whether he recognizes a transaction
  user app screen                  ask him to describe what his app shows right now
  user app tap "<label>"           ask him to tap a button / switch / option he described
  user app back | user app home    ask him to go back / to the app's home screen
  user confirm "<action>"          describe an action to him and ask for his OK
  user retry hotel | booking       ask him to try that payment again
"""


# --------------------------------------------------------------------------- persistence + replay
def initial_state():
    return copy.deepcopy(INITIAL_BANK), copy.deepcopy(INITIAL_APP)


def replay(events):
    bank, app = initial_state()
    for e in events:
        (bank_action if e["actor"] == "bank" else user_action)(bank, app, e["args"])
    return bank, app


def load():
    bank = json.loads((STATE_DIR / "bank.json").read_text())
    app = json.loads((STATE_DIR / "app.json").read_text())
    return bank, app


def events_path():
    return STATE_DIR / "events.jsonl"


def read_events():
    p = events_path()
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def run(actor, args):
    bank, app = load()
    out = (bank_action if actor == "bank" else user_action)(bank, app, args)
    (STATE_DIR / "bank.json").write_text(json.dumps(bank, indent=1))
    (STATE_DIR / "app.json").write_text(json.dumps(app, indent=1))
    with events_path().open("a") as f:
        f.write(json.dumps({"actor": actor, "args": args, "output": out}) + "\n")
    return out


def init_files():
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    bank, app = initial_state()
    (STATE_DIR / "bank.json").write_text(json.dumps(bank, indent=1))
    (STATE_DIR / "app.json").write_text(json.dumps(app, indent=1))
    events_path().write_text("")
