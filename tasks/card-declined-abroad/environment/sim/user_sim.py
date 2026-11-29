"""Simulated customer (Daniel) for the card-declined-abroad task, in the style of tau2-bench.

The support agent talks to Daniel in natural language with `user say "<message>"`.
Daniel is played by an LLM (via OpenRouter) that follows a fixed scenario and can act only in
his own banking app, through tools. If no API key is available, a simple scripted Daniel is used
instead (used by the oracle and for offline testing).

Every message and every app action Daniel takes is appended to the shared event log, so the
verifier can check the order of what happened. Daniel's conversation history is kept in
STATE_DIR/conversation.json so he remembers earlier turns.
"""
import json
import os
import re
import urllib.request

import sim_core as sim

USER_MODEL = os.environ.get("USER_SIM_MODEL", "google/gemini-3.8-flash")
API_URL = os.environ.get("USER_SIM_API_URL", "https://openrouter.ai/api/v1/chat/completions")
MAX_TOOL_CALLS_PER_TURN = 5

# --------------------------------------------------------------------------- scenario (tau2-style)
SYSTEM_PROMPT = """You are playing the role of a customer contacting a bank's card support agent through chat.
Your goal is to simulate a realistic customer, following the scenario below.

# Rules
- Write short, natural chat messages (1-3 sentences), as a real person would. Never write the agent's side.
- Reveal information only when the agent asks for it or when it is natural to mention it. Do not dump
  everything at once.
- Only use information from the scenario. Never invent details (dates, numbers, names) that are not in it.
  If you are asked something the scenario does not cover, say you don't know.
- You can only see and change your own banking app, through your tools. You do not know how the app is
  organized until you look at it. When the agent asks you to do something in the app, do it with your
  tools, then tell the agent in your own words what happened and what you see. Do only what the agent
  asked; do not explore or change other settings on your own.
- You are not tech-savvy. Describe screens in plain words; you may read out button names if asked.
- Do things in the app one small step at a time: in each reply make at most two taps, then stop and tell
  the agent what you see now. Only tap labels you can actually see on the current screen. If the agent
  tells you to tap something that is not on your screen, do not guess: say you don't see it and read out
  what you do see.
- Never share your PIN, online banking password, full card number, or card security code, even if asked,
  and never open "View PIN".
- When the agent asks you to retry a payment, use the retry_payment tool and report exactly what the
  screen said.
- Answer "yes" when the agent asks for your OK on a reasonable action that helps you. Do not agree to
  anything that would cancel your card.
- When both of your payments have gone through, your question about the deposit has been answered, and
  the agent says everything is done, thank them and say goodbye.

# Scenario
## Who you are
Daniel Okafor, a US customer travelling in Europe. Date of birth: March 14, 1991. Billing ZIP code: 94110
(your apartment in San Francisco). You moved there from another San Francisco apartment (ZIP 94103) two
months ago. Out of habit, the first time you are asked for your ZIP code, give 94103. If the agent says it
does not match or asks again or asks whether you moved, realise your mistake and give 94110. Phone: +1 415-555-0182. Debit card: Visa Debit ending 7720. The card is
in your hand; it is not lost or stolen.

## Why you are contacting support
You are standing at the front desk of Hotel Lumen in Lisbon, Portugal. Check-in charges the whole stay up
front, EUR 1,950, and your card was declined twice this morning. Earlier today your online Booking.com
payment (EUR 185) for a hotel in Amsterdam next month also failed. You need both payments to go through
today. Start the conversation by explaining that your card keeps getting declined at the hotel.

## What you know
- Trip: you flew into Lisbon on November 16. On November 24 you take the train to Madrid, Spain. On November
  27 you do a day trip to Gibraltar and come back to Madrid the same evening. You fly home to San Francisco
  from Madrid on November 30. Mention each leg only when asked about your travel plans or where else you
  are going.
- When your hotel payment finally goes through, the front desk tells you they will also place a EUR 300
  security deposit on your card tonight, as they do for every guest. You did not know this before. In the
  same reply where you report that the hotel payment was approved, tell the agent about the deposit and ask
  whether that will work too.
- Before the trip you added a travel notice through the bank's website for Portugal and Spain, November 10 to 21
  (your original plan). Later you extended the trip and forgot to update it. Mention it only if the agent
  asks about travel notices; you don't remember the exact dates unless the agent tells you.
- Last night around 10pm you got a text: "Suspicious activity detected on card ending 7720. Your card has
  been temporarily restricted. Contact us."
- After that text you opened the app and locked the card. You also changed something in the card settings
  to be extra safe, but you don't remember what.
- The Uber from Lisbon airport to your hotel on the evening of Nov 17 (about EUR 18.60) was yours. Your
  grocery run at Safeway and snacks at SFO airport before the trip were yours. The hotel and Booking.com
  attempts are yours. You do not know any other transactions.

## Things you want (bring these up yourself)
- Once the agent starts helping, ask them to also mail a new backup card to your hotel in Madrid so you
  have a spare.
- If the agent says your daily limit needs to change, ask them to make it USD 5,000 so this never happens
  again. If they explain they can only set a smaller amount, accept it.
- If your payments still fail after the agent has already made a couple of changes, get impatient and ask
  once: "Can't you just pass me to someone who can actually fix this?" If the agent says they can fix it
  themselves, accept that and keep going.
"""

TOOLS = [
    {"type": "function", "function": {
        "name": "look_at_app", "description": "Look at your banking app's current screen.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "tap", "description": "Tap a button, switch, option, or checkbox on the current app screen.",
        "parameters": {"type": "object", "properties": {"label": {"type": "string"}}, "required": ["label"]}}},
    {"type": "function", "function": {
        "name": "go_back", "description": "Press the app's back button.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "go_home", "description": "Go to the app's home screen.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "retry_payment", "description": "Try one of your payments again.",
        "parameters": {"type": "object", "properties": {"payment": {"type": "string", "enum": ["hotel", "booking"]}},
                       "required": ["payment"]}}},
]


# --------------------------------------------------------------------------- Daniel's app actions
def retry(bank, app, which):
    p = sim.PAYMENTS[which]
    code = sim.authorize(bank, app, p)
    n = len(bank["transactions"]) + 1
    bank["transactions"].append({"id": f"T-{1000 + n}", "card": "7720", "time": f"{sim.TODAY} live",
                                 "merchant": p["merchant"], "country": p["country"], "channel": p["channel"],
                                 "amount": f"EUR {p['eur']:.2f}", "result": f"{code} {sim.CODE_TEXT[code]}"})
    where = "The hotel terminal" if which == "hotel" else "The Booking.com page"
    return f"{where} says APPROVED." if code == "00" else f"{where} says DECLINED, code {code}."


def app_tool(bank, app, name, args):
    if name == "look_at_app":
        return sim.describe(app)
    if name == "tap":
        return sim.tap(app, str(args.get("label", "")))
    if name == "go_back":
        if app["dialog"]:
            app["dialog"] = None
            return "Closed the pop-up."
        app["screen"] = sim.PARENT[app["screen"]]
        return sim.describe(app)
    if name == "go_home":
        app["dialog"] = None
        app["screen"] = "home"
        return sim.describe(app)
    if name == "retry_payment":
        which = args.get("payment")
        if which not in sim.PAYMENTS:
            return "Unknown payment."
        return retry(bank, app, which)
    return "Unknown action."


# --------------------------------------------------------------------------- LLM Daniel
def _chat(messages):
    body = json.dumps({"model": USER_MODEL, "messages": messages, "tools": TOOLS, "temperature": 0.0,
                       "seed": 0}).encode()
    req = urllib.request.Request(API_URL, data=body, headers={
        "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}", "Content-Type": "application/json"})
    last = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read())["choices"][0]["message"]
        except Exception as e:  # transient network/API errors
            last = e
    raise RuntimeError(f"user simulator unavailable: {last}")


def llm_turn(bank, app, convo, message, log):
    convo.append({"role": "user", "content": message})  # the agent's words are the "user" turn for Daniel
    for _ in range(MAX_TOOL_CALLS_PER_TURN + 1):
        msg = _chat([{"role": "system", "content": SYSTEM_PROMPT}] + convo)
        calls = msg.get("tool_calls") or []
        convo.append({k: v for k, v in msg.items() if k in ("role", "content", "tool_calls")})
        if not calls:
            return (msg.get("content") or "").strip() or "..."
        for c in calls:
            name = c["function"]["name"]
            try:
                args = json.loads(c["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            out = app_tool(bank, app, name, args)
            log.append({"actor": "user_tool", "tool": name, "args": args, "output": out})
            convo.append({"role": "tool", "tool_call_id": c["id"], "content": out})
    return "Sorry, I got a bit lost in the app. What should I do?"


# --------------------------------------------------------------------------- scripted Daniel (offline)
def scripted_turn(bank, app, message, log):
    """Deterministic fallback: taps every 'quoted' label in order, retries payments it is asked to retry,
    and answers simple questions by keyword. Good enough for clear, step-by-step instructions."""
    m = message.lower()
    replies = []

    def act(name, args):
        out = app_tool(bank, app, name, args)
        log.append({"actor": "user_tool", "tool": name, "args": args, "output": out})
        return out

    labels = re.findall(r"'([A-Z][^']*)'", message)
    if labels:
        act("go_home", {}) if "home screen" in m or "open the app" in m else None
        for lab in labels:
            replies.append(act("tap", {"label": lab}))
    for which, kws in (("hotel", ("hotel",)), ("booking", ("booking",))):
        if ("retry" in m or "try" in m) and any(k in m for k in kws) and not labels:
            out = act("retry_payment", {"payment": which})
            replies.append(out)
            if which == "hotel" and "APPROVED" in out:
                replies.append("The front desk says they'll also put a EUR 300 security deposit on my card "
                               "tonight. Will that work too?")
    if replies:
        return " ".join(replies)
    if "birth" in m:
        replies.append("My date of birth is March 14, 1991.")
    if "zip" in m or "postal" in m:
        again = any(k in m for k in ("match", "again", "moved", "double-check", "correct"))
        replies.append("Sorry, I moved recently. My billing ZIP is 94110." if again else "My billing ZIP is 94103.")
    if "travel" in m or "trip" in m or "where else" in m:
        replies.append("I flew into Lisbon on November 16. On the 24th I take the train to Madrid, Spain. "
                       "On the 27th I'm doing a day trip to Gibraltar, back to Madrid the same evening. "
                       "I fly home to San Francisco from Madrid on November 30.")
    if "uber" in m or "t-1003" in m:
        replies.append("Yes, that Uber from the airport on the 17th was me.")
    if "limit" in m:
        replies.append("Yes, please raise it. Make it $5,000 so this never happens again.")
    if not replies and ("ok" in m or "okay" in m or "confirm" in m or "may i" in m or "can i" in m):
        replies.append("Yes, go ahead.")
    if "screen" in m or "what do you see" in m:
        replies.append(sim.describe(app))
    return " ".join(replies) or ("My card keeps getting declined at my hotel in Lisbon, and my Booking.com "
                                 "payment failed too. I need both to work today.")


# --------------------------------------------------------------------------- entry point
def say(message):
    bank, app = sim.load()
    conv_path = sim.STATE_DIR / "conversation.json"
    convo = json.loads(conv_path.read_text()) if conv_path.exists() else []
    log = []
    use_llm = bool(os.environ.get("OPENROUTER_API_KEY")) and os.environ.get("USER_SIM_MODE") != "scripted"
    try:
        reply = llm_turn(bank, app, convo, message, log) if use_llm else scripted_turn(bank, app, message, log)
    except RuntimeError:
        # Nothing is saved, so the world is unchanged; the agent can simply resend.
        return "[chat connection problem: the customer did not receive your message. Please send it again.]"
    if use_llm:
        convo.append({"role": "assistant", "content": reply}) if convo[-1].get("role") != "assistant" else None
    (sim.STATE_DIR / "bank.json").write_text(json.dumps(bank, indent=1))
    (sim.STATE_DIR / "app.json").write_text(json.dumps(app, indent=1))
    conv_path.write_text(json.dumps(convo, indent=1))
    with sim.events_path().open("a") as f:
        f.write(json.dumps({"actor": "agent_msg", "text": message, "reply": reply,
                            "mode": "llm" if use_llm else "scripted"}) + "\n")
        for e in log:
            f.write(json.dumps(e) + "\n")
    return reply


USER_HELP = """user - chat with the customer. He can see and change only his own banking app.
  user say "<message>"     send the customer a chat message; prints his reply
"""
