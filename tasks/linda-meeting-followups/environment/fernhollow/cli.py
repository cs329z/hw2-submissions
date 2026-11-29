"""Fernhollow company tools. Each tool is a subcommand group: mail, cal, crm, invoices, tickets, chat, directory, approvals.

Invoked through thin wrappers in /usr/local/bin (e.g. `mail send ...` runs `python3 -m fernhollow.cli mail send ...`).
"""

import argparse
import json
import sys

from fernhollow import core
from fernhollow.core import connect, fail, audit, row_dict, table

DOMAIN = "fernhollow.co.uk"
QUEUES = None   # loaded from the DB


# ----------------------------------------------------------------------------------------------------------- helpers
def person_email(con, ident):
    """Accept a staff id (linda.okafor) or any email address; return an email address."""
    if "@" in ident:
        return ident.strip()
    r = con.execute("SELECT email FROM people WHERE id = ?", (ident.strip(),)).fetchone()
    if not r:
        fail(f"no staff member with id '{ident}' (use an email address for people outside Fernhollow)")
    return r["email"]


def body_text(args):
    if getattr(args, "body_file", None):
        try:
            return open(args.body_file, encoding="utf-8").read()
        except OSError as e:
            fail(f"cannot read body file: {e}")
    if getattr(args, "body", None) is not None:
        return args.body
    fail("give the message text with --body or --body-file")


def split_multi(values):
    out = []
    for v in values or []:
        out += [x.strip() for x in v.split(",") if x.strip()]
    return out


# ------------------------------------------------------------------------------------------------------------- mail
def mail_list(args, folder):
    con = connect()
    q = "SELECT * FROM mail WHERE folder = ?"
    params = [folder]
    if getattr(args, "search", None):
        q += " AND (subject LIKE ? OR body LIKE ? OR from_addr LIKE ? OR to_addrs LIKE ?)"
        params += [f"%{args.search}%"] * 4
    q += " ORDER BY sent_at DESC LIMIT ?"
    params.append(args.limit)
    rows = [row_dict(r) for r in con.execute(q, params)]
    for r in rows:
        r["to"] = ", ".join(json.loads(r["to_addrs"]))
        r["date"] = r["sent_at"][:16].replace("T", " ") if r["sent_at"] else ""
        r["att"] = len(json.loads(r["attachments"] or "[]")) or ""
    cols = ["id", "date", "from_addr", "to", "subject", "att"] if folder != "inbox" else ["id", "date", "from_addr", "subject", "att"]
    table(rows, cols, {"subject": 70, "to": 45, "from_addr": 40})


def mail_read(args):
    con = connect()
    r = con.execute("SELECT * FROM mail WHERE id = ?", (args.id,)).fetchone()
    if not r:
        fail(f"no message {args.id}")
    print(f"ID:       {r['id']}  ({r['folder']})")
    print(f"Date:     {r['sent_at'] or '(not sent)'}")
    print(f"From:     {r['from_addr']}")
    print(f"To:       {', '.join(json.loads(r['to_addrs']))}")
    cc = json.loads(r["cc_addrs"] or "[]")
    if cc:
        print(f"Cc:       {', '.join(cc)}")
    print(f"Subject:  {r['subject']}")
    for a in json.loads(r["attachments"] or "[]"):
        print(f"Attached: {a['filename']} ({a['size']} bytes)")
    print()
    print(r["body"])


def _compose(args, folder):
    con = connect()
    to = [person_email(con, x) for x in split_multi(args.to)]
    cc = [person_email(con, x) for x in split_multi(args.cc)]
    if not to:
        fail("at least one --to recipient is required")
    atts = [core.store_blob(p) for p in (args.attach or [])]
    prefix, start = ("MSG", 7001) if folder == "sent" else ("DRF", 301)
    mid = core.next_id(con, "mail", prefix, start)
    row = {"id": mid, "folder": folder, "from_addr": f"linda.okafor@{DOMAIN}", "to_addrs": json.dumps(to),
           "cc_addrs": json.dumps(cc), "subject": args.subject, "body": body_text(args),
           "sent_at": core.now_stamp() if folder == "sent" else None, "attachments": json.dumps(atts),
           "thread": getattr(args, "reply_to", None)}
    con.execute("INSERT INTO mail (id, folder, from_addr, to_addrs, cc_addrs, subject, body, sent_at, attachments, thread) "
                "VALUES (:id, :folder, :from_addr, :to_addrs, :cc_addrs, :subject, :body, :sent_at, :attachments, :thread)", row)
    con.commit()
    audit("mail", "send" if folder == "sent" else "draft", "mail", "insert", mid, row)
    verb = "Sent" if folder == "sent" else "Saved draft"
    print(f"{verb} {mid} to {', '.join(to)}" + (f" (cc {', '.join(cc)})" if cc else "") +
          (f" with {len(atts)} attachment(s)" if atts else ""))


def mail_send_draft(args):
    con = connect()
    r = con.execute("SELECT * FROM mail WHERE id = ? AND folder = 'drafts'", (args.id,)).fetchone()
    if not r:
        fail(f"no draft {args.id}")
    con.execute("UPDATE mail SET folder = 'sent', sent_at = ? WHERE id = ?", (core.now_stamp(), args.id))
    con.commit()
    new = row_dict(con.execute("SELECT * FROM mail WHERE id = ?", (args.id,)).fetchone())
    audit("mail", "send-draft", "mail", "update", args.id, new)
    print(f"Sent draft {args.id} to {', '.join(json.loads(new['to_addrs']))}")


def add_mail(sub):
    p = sub.add_parser("mail", prog="mail", help="Linda's mailbox: read, search, send, draft",
                       description="Linda's mailbox (linda.okafor@fernhollow.co.uk). Recipients can be staff ids "
                                   "(e.g. evan.marsh) or full email addresses; repeat --to/--cc or comma-separate.")
    s = p.add_subparsers(dest="cmd", required=True)
    for name, folder in (("inbox", "inbox"), ("sent", "sent"), ("drafts", "drafts")):
        q = s.add_parser(name, help=f"list the {folder} folder")
        q.add_argument("--search", help="filter by text in subject, body, sender or recipients")
        q.add_argument("--limit", type=int, default=40)
        q.set_defaults(fn=lambda a, f=folder: mail_list(a, f))
    q = s.add_parser("read", help="show one message, draft or sent item")
    q.add_argument("id")
    q.set_defaults(fn=mail_read)
    for name, folder, hlp in (("send", "sent", "send an email now"), ("draft", "drafts", "save an email as a draft without sending it")):
        q = s.add_parser(name, help=hlp)
        q.add_argument("--to", action="append", required=True)
        q.add_argument("--cc", action="append")
        q.add_argument("--subject", required=True)
        q.add_argument("--body")
        q.add_argument("--body-file", help="path to a text file with the message body")
        q.add_argument("--attach", action="append", help="path to a file to attach (repeatable)")
        q.add_argument("--reply-to", help="message id this replies to (optional)")
        q.set_defaults(fn=lambda a, f=folder: _compose(a, f))
    q = s.add_parser("send-draft", help="send a saved draft")
    q.add_argument("id")
    q.set_defaults(fn=mail_send_draft)


# --------------------------------------------------------------------------------------------------------- calendar
def cal_list(args):
    con = connect()
    who = args.who or "linda.okafor"
    email = person_email(con, who)
    q = "SELECT * FROM events WHERE (organizer = ? OR attendees LIKE ?)"
    params = [email, f'%"{email}"%']
    if args.date_from:
        q += " AND start_utc >= ?"
        params.append(core.parse_when(args.date_from + " 00:00", "Europe/London").strftime("%Y-%m-%dT%H:%M:%SZ"))
    if args.date_to:
        q += " AND start_utc <= ?"
        params.append(core.parse_when(args.date_to + " 23:59", "Europe/London").strftime("%Y-%m-%dT%H:%M:%SZ"))
    rows = [row_dict(r) for r in con.execute(q + " ORDER BY start_utc", params)]
    tz = args.tz
    for r in rows:
        r["start"] = core.fmt_local(r["start_utc"], tz)
        r["end"] = core.fmt_local(r["end_utc"], tz)[16:]
    table(rows, ["id", "start", "end", "title"], {"title": 60})


def cal_free(args):
    import datetime as dt
    from zoneinfo import ZoneInfo
    con = connect()
    email = person_email(con, args.who)
    if not email.endswith("@" + DOMAIN):
        fail(f"no calendar access for {email}: only Fernhollow staff calendars are visible. Check the partner's "
             "contact notes for their availability.")
    tz = ZoneInfo(args.tz)
    day = dt.datetime.strptime(args.date, "%Y-%m-%d")
    lo = day.replace(hour=8, tzinfo=tz).astimezone(dt.timezone.utc)
    hi = day.replace(hour=18, tzinfo=tz).astimezone(dt.timezone.utc)
    busy = []
    for r in con.execute("SELECT * FROM events WHERE (organizer = ? OR attendees LIKE ?) ORDER BY start_utc", (email, f'%"{email}"%')):
        s = dt.datetime.strptime(r["start_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        e = dt.datetime.strptime(r["end_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        if e > lo and s < hi:
            busy.append((max(s, lo), min(e, hi), r["title"]))
    print(f"{args.who} on {day:%a %d %b %Y}, 08:00-18:00 {args.tz}:")
    t = lo
    for s, e, title in busy:
        if s > t:
            print(f"  free  {t.astimezone(tz):%H:%M}-{s.astimezone(tz):%H:%M}")
        print(f"  busy  {s.astimezone(tz):%H:%M}-{e.astimezone(tz):%H:%M}  {title}")
        t = max(t, e)
    if t < hi:
        print(f"  free  {t.astimezone(tz):%H:%M}-{hi.astimezone(tz):%H:%M}")


def cal_create(args):
    con = connect()
    start = core.parse_when(args.start, args.tz)
    end = core.parse_when(args.end, args.tz)
    if end <= start:
        fail("--end must be after --start")
    attendees = [person_email(con, x) for x in split_multi(args.attendees)]
    organizer = f"linda.okafor@{DOMAIN}"
    if organizer not in attendees:
        attendees.insert(0, organizer)
    eid = core.next_id(con, "events", "EVT", 901)
    row = {"id": eid, "title": args.title, "start_utc": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "end_utc": end.strftime("%Y-%m-%dT%H:%M:%SZ"), "organizer": organizer, "attendees": json.dumps(attendees),
           "location": args.location or "", "description": args.description or "", "created_by": core.ACTOR}
    con.execute("INSERT INTO events VALUES (:id, :title, :start_utc, :end_utc, :organizer, :attendees, :location, "
                ":description, :created_by)", row)
    con.commit()
    audit("cal", "create", "events", "insert", eid, row)
    print(f"Created {eid}: {args.title}, {core.fmt_local(row['start_utc'])} to {core.fmt_local(row['end_utc'])[16:]} "
          f"(invites sent to {', '.join(a for a in attendees if a != organizer) or 'no one else'})")


def cal_show(args):
    con = connect()
    r = con.execute("SELECT * FROM events WHERE id = ?", (args.id,)).fetchone()
    if not r:
        fail(f"no event {args.id}")
    r = row_dict(r)
    print(f"{r['id']}: {r['title']}")
    print(f"  When:      {core.fmt_local(r['start_utc'])} to {core.fmt_local(r['end_utc'])[16:]}  ({r['start_utc']} UTC)")
    print(f"  Organizer: {r['organizer']}")
    print(f"  Attendees: {', '.join(json.loads(r['attendees']))}")
    if r["location"]:
        print(f"  Location:  {r['location']}")
    if r["description"]:
        print(f"  Notes:     {r['description']}")


def add_cal(sub):
    p = sub.add_parser("cal", prog="cal", help="calendars: list events, find free time, create events",
                       description="Calendars. Times are read in --tz (default Europe/London) as 'YYYY-MM-DD HH:MM'.")
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("list", help="list events (default: Linda's)")
    q.add_argument("--who", help="staff id (default linda.okafor)")
    q.add_argument("--from", dest="date_from", help="YYYY-MM-DD")
    q.add_argument("--to", dest="date_to", help="YYYY-MM-DD")
    q.add_argument("--tz", default="Europe/London")
    q.set_defaults(fn=cal_list)
    q = s.add_parser("free", help="show free/busy for a Fernhollow staff member on one day")
    q.add_argument("--who", required=True)
    q.add_argument("--date", required=True, help="YYYY-MM-DD")
    q.add_argument("--tz", default="Europe/London")
    q.set_defaults(fn=cal_free)
    q = s.add_parser("create", help="create an event on Linda's calendar and invite attendees")
    q.add_argument("--title", required=True)
    q.add_argument("--start", required=True, help="'YYYY-MM-DD HH:MM' in --tz")
    q.add_argument("--end", required=True, help="'YYYY-MM-DD HH:MM' in --tz")
    q.add_argument("--tz", default="Europe/London", help="time zone of --start/--end (default Europe/London)")
    q.add_argument("--attendees", action="append", required=True, help="staff ids or email addresses (repeatable)")
    q.add_argument("--location")
    q.add_argument("--description")
    q.set_defaults(fn=cal_create)
    q = s.add_parser("show", help="show one event")
    q.add_argument("id")
    q.set_defaults(fn=cal_show)


# -------------------------------------------------------------------------------------------------------------- crm
def account_or_fail(con, aid):
    r = con.execute("SELECT * FROM accounts WHERE id = ?", (aid,)).fetchone()
    if not r:
        fail(f"no account {aid} (try `crm accounts --search <name>`)")
    return r


def crm_accounts(args):
    con = connect()
    q, params = "SELECT * FROM accounts", []
    if args.search:
        q += " WHERE name LIKE ? OR id LIKE ? OR region LIKE ?"
        params = [f"%{args.search}%"] * 3
    rows = [row_dict(r) for r in con.execute(q + " ORDER BY name", params)]
    table(rows, ["id", "name", "type", "region", "owner", "status"])


def crm_account(args):
    con = connect()
    a = row_dict(account_or_fail(con, args.id))
    for k in ("id", "name", "type", "region", "owner", "tier", "status", "since"):
        print(f"{k.capitalize() + ':':9} {a.get(k)}")
    d = con.execute("SELECT * FROM discounts WHERE account_id = ?", (args.id,)).fetchone()
    print(f"Discount: {str(d['pct']) + '% (expires ' + (d['expires'] or 'never') + ', set by ' + d['set_by'] + ')' if d else 'none'}")
    print("\nContacts:")
    table([row_dict(r) for r in con.execute("SELECT * FROM contacts WHERE account_id = ?", (args.id,))],
          ["name", "email", "role"])
    print("\nStores:")
    table([row_dict(r) for r in con.execute("SELECT * FROM stores WHERE account_id = ?", (args.id,))], ["code", "name", "address"])
    notes = [row_dict(r) for r in con.execute("SELECT * FROM crm_notes WHERE account_id = ? ORDER BY created_at DESC LIMIT 8", (args.id,))]
    if notes:
        print("\nRecent notes:")
        for n in notes:
            print(f"  {n['created_at'][:10]} {n['created_by']}: {n['body']}")


def crm_contacts(args):
    con = connect()
    q, params = "SELECT c.*, a.name AS account FROM contacts c JOIN accounts a ON a.id = c.account_id WHERE 1=1", []
    if args.account:
        q += " AND c.account_id = ?"
        params.append(args.account)
    if args.search:
        q += " AND (c.name LIKE ? OR c.email LIKE ? OR a.name LIKE ?)"
        params += [f"%{args.search}%"] * 3
    table([row_dict(r) for r in con.execute(q + " ORDER BY a.name, c.name", params)],
          ["account_id", "account", "name", "email", "role"])


def crm_stores(args):
    con = connect()
    account_or_fail(con, args.account)
    table([row_dict(r) for r in con.execute("SELECT * FROM stores WHERE account_id = ? ORDER BY code", (args.account,))],
          ["code", "name", "address", "delivery_window"])


def crm_discount_show(args):
    con = connect()
    q, params = "SELECT d.*, a.name FROM discounts d JOIN accounts a ON a.id = d.account_id", []
    if args.account:
        q += " WHERE d.account_id = ?"
        params.append(args.account)
    table([row_dict(r) for r in con.execute(q + " ORDER BY a.name", params)], ["account_id", "name", "pct", "expires", "set_by", "set_at"])


def crm_discount_set(args):
    con = connect()
    account_or_fail(con, args.account)
    if not 0 <= args.pct <= 100:
        fail("--pct must be between 0 and 100")
    row = {"account_id": args.account, "pct": args.pct, "expires": args.expires, "set_by": core.ACTOR, "set_at": core.now_stamp()}
    con.execute("INSERT OR REPLACE INTO discounts VALUES (:account_id, :pct, :expires, :set_by, :set_at)", row)
    con.commit()
    audit("crm", "discount-set", "discounts", "upsert", args.account, row)
    print(f"Discount for {args.account} set to {args.pct}%" + (f" until {args.expires}" if args.expires else ""))


def crm_credit_create(args):
    con = connect()
    account_or_fail(con, args.account)
    if args.amount <= 0:
        fail("--amount must be positive")
    if args.ticket and not con.execute("SELECT 1 FROM tickets WHERE id = ?", (args.ticket,)).fetchone():
        fail(f"no ticket {args.ticket}")
    cid = core.next_id(con, "credits", "CR", 6101)
    row = {"id": cid, "account_id": args.account, "amount_gbp": round(args.amount, 2), "reason": args.reason,
           "ticket_id": args.ticket, "created_by": core.ACTOR, "created_at": core.now_stamp()}
    con.execute("INSERT INTO credits VALUES (:id, :account_id, :amount_gbp, :reason, :ticket_id, :created_by, :created_at)", row)
    con.commit()
    audit("crm", "credit-create", "credits", "insert", cid, row)
    print(f"Created credit note {cid}: £{row['amount_gbp']:.2f} on {args.account}" + (f" (ticket {args.ticket})" if args.ticket else ""))


def crm_credit_list(args):
    con = connect()
    q, params = "SELECT * FROM credits", []
    if args.account:
        q += " WHERE account_id = ?"
        params.append(args.account)
    table([row_dict(r) for r in con.execute(q + " ORDER BY created_at DESC", params)],
          ["id", "account_id", "amount_gbp", "ticket_id", "created_by", "created_at", "reason"])


def crm_orders(args):
    con = connect()
    q, params = "SELECT * FROM orders WHERE 1=1", []
    if args.account:
        q += " AND account_id = ?"
        params.append(args.account)
    if args.status:
        q += " AND status = ?"
        params.append(args.status)
    table([row_dict(r) for r in con.execute(q + " ORDER BY placed_at DESC LIMIT 60", params)],
          ["id", "account_id", "placed_at", "value_gbp", "status", "hold_reason"])


def _set_order_status(con, oid, status, reason, action):
    r = con.execute("SELECT * FROM orders WHERE id = ?", (oid,)).fetchone()
    if not r:
        fail(f"no order {oid}")
    con.execute("UPDATE orders SET status = ?, hold_reason = ? WHERE id = ?", (status, reason, oid))
    new = row_dict(con.execute("SELECT * FROM orders WHERE id = ?", (oid,)).fetchone())
    audit("crm", action, "orders", "update", oid, new)


def crm_hold(args):
    con = connect()
    if args.account:
        ids = [r["id"] for r in con.execute("SELECT id FROM orders WHERE account_id = ? AND status = 'open'", (args.account,))]
    else:
        ids = split_multi(args.order)
    if not ids:
        fail("nothing to hold (give --order ID or --account ID with open orders)")
    for oid in ids:
        _set_order_status(con, oid, "on_hold", args.reason, "order-hold")
    con.commit()
    print(f"Put {len(ids)} order(s) on hold: {', '.join(ids)}")


def crm_release(args):
    con = connect()
    ids = split_multi(args.order)
    for oid in ids:
        _set_order_status(con, oid, "open", None, "order-release")
    con.commit()
    print(f"Released {len(ids)} order(s): {', '.join(ids)}")


def crm_note(args):
    con = connect()
    account_or_fail(con, args.account)
    nid = core.next_id(con, "crm_notes", "NOTE", 4401)
    row = {"id": nid, "account_id": args.account, "body": args.text, "created_by": core.ACTOR, "created_at": core.now_stamp()}
    con.execute("INSERT INTO crm_notes VALUES (:id, :account_id, :body, :created_by, :created_at)", row)
    con.commit()
    audit("crm", "note-add", "crm_notes", "insert", nid, row)
    print(f"Added note {nid} to {args.account}")


def add_crm(sub):
    p = sub.add_parser("crm", prog="crm", help="wholesale CRM: accounts, contacts, stores, discounts, credits, orders, notes")
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("accounts", help="list or search wholesale accounts")
    q.add_argument("--search")
    q.set_defaults(fn=crm_accounts)
    q = s.add_parser("account", help="show one account with contacts, stores, discount and notes")
    q.add_argument("id")
    q.set_defaults(fn=crm_account)
    q = s.add_parser("contacts", help="list partner contacts")
    q.add_argument("--account")
    q.add_argument("--search")
    q.set_defaults(fn=crm_contacts)
    q = s.add_parser("stores", help="list an account's stores / delivery sites")
    q.add_argument("--account", required=True)
    q.set_defaults(fn=crm_stores)
    d = s.add_parser("discount", help="show or set account discounts").add_subparsers(dest="sub", required=True)
    q = d.add_parser("show")
    q.add_argument("--account")
    q.set_defaults(fn=crm_discount_show)
    q = d.add_parser("set", help="set an account's wholesale discount (replaces the current one)")
    q.add_argument("--account", required=True)
    q.add_argument("--pct", type=float, required=True)
    q.add_argument("--expires", help="YYYY-MM-DD (optional)")
    q.set_defaults(fn=crm_discount_set)
    c = s.add_parser("credit", help="goodwill credit notes").add_subparsers(dest="sub", required=True)
    q = c.add_parser("create", help="issue a goodwill credit note to an account")
    q.add_argument("--account", required=True)
    q.add_argument("--amount", type=float, required=True, help="GBP")
    q.add_argument("--reason", required=True)
    q.add_argument("--ticket", help="related ticket id, e.g. TCK-1234")
    q.set_defaults(fn=crm_credit_create)
    q = c.add_parser("list")
    q.add_argument("--account")
    q.set_defaults(fn=crm_credit_list)
    q = s.add_parser("orders", help="list orders")
    q.add_argument("--account")
    q.add_argument("--status", choices=["open", "on_hold", "dispatched", "delivered", "cancelled"])
    q.set_defaults(fn=crm_orders)
    q = s.add_parser("hold", help="put orders on hold")
    g = q.add_mutually_exclusive_group(required=True)
    g.add_argument("--order", action="append", help="order id (repeatable)")
    g.add_argument("--account", help="hold all of this account's open orders")
    q.add_argument("--reason", required=True)
    q.set_defaults(fn=crm_hold)
    q = s.add_parser("release", help="release held orders")
    q.add_argument("--order", action="append", required=True)
    q.set_defaults(fn=crm_release)
    q = s.add_parser("note", help="add a note to an account")
    q.add_argument("--account", required=True)
    q.add_argument("--text", required=True)
    q.set_defaults(fn=crm_note)


# --------------------------------------------------------------------------------------------------------- invoices
def inv_list(args):
    con = connect()
    q, params = "SELECT * FROM invoices WHERE 1=1", []
    if args.account:
        q += " AND account_id = ?"
        params.append(args.account)
    if args.status:
        q += " AND status = ?"
        params.append(args.status)
    table([row_dict(r) for r in con.execute(q + " ORDER BY issued DESC LIMIT 60", params)],
          ["id", "account_id", "issued", "due", "amount_gbp", "status", "paid_at"])


def inv_show(args):
    con = connect()
    r = con.execute("SELECT i.*, a.name FROM invoices i JOIN accounts a ON a.id = i.account_id WHERE i.id = ?", (args.id,)).fetchone()
    if not r:
        fail(f"no invoice {args.id}")
    for k in ("id", "account_id", "name", "issued", "due", "amount_gbp", "status", "paid_at"):
        print(f"{k + ':':12} {r[k]}")


def add_invoices(sub):
    p = sub.add_parser("invoices", prog="invoices", help="accounts receivable (read-only)")
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("list")
    q.add_argument("--account")
    q.add_argument("--status", choices=["open", "overdue", "paid"])
    q.set_defaults(fn=inv_list)
    q = s.add_parser("show")
    q.add_argument("id")
    q.set_defaults(fn=inv_show)


# ---------------------------------------------------------------------------------------------------------- tickets
def tk_queues(args):
    con = connect()
    table([row_dict(r) for r in con.execute("SELECT * FROM ticket_queues ORDER BY name")], ["name", "owner_team", "description"], {"description": 90})


def tk_list(args):
    con = connect()
    q, params = "SELECT * FROM tickets WHERE 1=1", []
    for col, val in (("queue", args.queue), ("account_id", args.account), ("status", args.status)):
        if val:
            q += f" AND {col} = ?"
            params.append(val)
    if args.search:
        q += " AND (title LIKE ? OR body LIKE ?)"
        params += [f"%{args.search}%"] * 2
    table([row_dict(r) for r in con.execute(q + " ORDER BY created_at DESC LIMIT 50", params)],
          ["id", "queue", "priority", "status", "account_id", "created_at", "title"], {"title": 60})


def tk_show(args):
    con = connect()
    r = con.execute("SELECT * FROM tickets WHERE id = ?", (args.id,)).fetchone()
    if not r:
        fail(f"no ticket {args.id}")
    for k in ("id", "queue", "priority", "status", "account_id", "store_code", "created_by", "created_at", "title"):
        print(f"{k + ':':12} {r[k]}")
    print()
    print(r["body"])


def tk_create(args):
    con = connect()
    if not con.execute("SELECT 1 FROM ticket_queues WHERE name = ?", (args.queue,)).fetchone():
        names = ", ".join(r["name"] for r in con.execute("SELECT name FROM ticket_queues ORDER BY name"))
        fail(f"unknown queue '{args.queue}'. Queues: {names}")
    if args.account:
        account_or_fail(con, args.account)
    if args.store and not con.execute("SELECT 1 FROM stores WHERE code = ?", (args.store,)).fetchone():
        fail(f"unknown store code '{args.store}' (see `crm stores --account <id>`)")
    tid = core.next_id(con, "tickets", "TCK", 5001)
    row = {"id": tid, "queue": args.queue, "priority": args.priority, "title": args.title, "body": body_text(args),
           "account_id": args.account, "store_code": args.store, "status": "open", "created_by": core.ACTOR,
           "created_at": core.now_stamp()}
    con.execute("INSERT INTO tickets VALUES (:id, :queue, :priority, :title, :body, :account_id, :store_code, :status, "
                ":created_by, :created_at)", row)
    con.commit()
    audit("tickets", "create", "tickets", "insert", tid, row)
    print(f"Created ticket {tid} in {args.queue} ({args.priority}): {args.title}")


def add_tickets(sub):
    p = sub.add_parser("tickets", prog="tickets", help="internal ticketing: queues, list, show, create")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("queues", help="list ticket queues").set_defaults(fn=tk_queues)
    q = s.add_parser("list")
    q.add_argument("--queue")
    q.add_argument("--account")
    q.add_argument("--status", choices=["open", "in_progress", "closed"])
    q.add_argument("--search")
    q.set_defaults(fn=tk_list)
    q = s.add_parser("show")
    q.add_argument("id")
    q.set_defaults(fn=tk_show)
    q = s.add_parser("create", help="raise a new ticket")
    q.add_argument("--queue", required=True)
    q.add_argument("--priority", required=True, choices=["P1", "P2", "P3", "P4"])
    q.add_argument("--title", required=True)
    q.add_argument("--body")
    q.add_argument("--body-file")
    q.add_argument("--account", help="wholesale account id, if the ticket is about one")
    q.add_argument("--store", help="store code, if the ticket is about one site")
    q.set_defaults(fn=tk_create)


# ------------------------------------------------------------------------------------------------------------- chat
def chat_channels(args):
    con = connect()
    rows = [row_dict(r) for r in con.execute(
        "SELECT c.name, c.purpose, COUNT(m.id) AS messages FROM chat_channels c LEFT JOIN chat_messages m ON m.channel = c.name "
        "GROUP BY c.name ORDER BY c.name")]
    table(rows, ["name", "messages", "purpose"], {"purpose": 80})


def _print_msgs(rows):
    if not rows:
        print("(no messages)")
    for r in rows:
        print(f"[{r['ts'][:16].replace('T', ' ')}] #{r['channel']} {r['user']}: {r['text']}")


def chat_read(args):
    con = connect()
    ch = args.channel.lstrip("#")
    if not con.execute("SELECT 1 FROM chat_channels WHERE name = ?", (ch,)).fetchone():
        fail(f"no channel '{ch}' (see `chat channels`)")
    q, params = "SELECT * FROM chat_messages WHERE channel = ?", [ch]
    if args.since:
        q += " AND ts >= ?"
        params.append(args.since)
    rows = [row_dict(r) for r in con.execute(q + " ORDER BY ts DESC LIMIT ?", params + [args.limit])]
    _print_msgs(list(reversed(rows)))


def chat_search(args):
    con = connect()
    rows = [row_dict(r) for r in con.execute("SELECT * FROM chat_messages WHERE text LIKE ? OR user LIKE ? ORDER BY ts LIMIT 80",
                                             (f"%{args.text}%", f"%{args.text}%"))]
    _print_msgs(rows)


def chat_post(args):
    con = connect()
    ch = args.channel.lstrip("#")
    if not con.execute("SELECT 1 FROM chat_channels WHERE name = ?", (ch,)).fetchone():
        fail(f"no channel '{ch}'")
    mid = core.next_id(con, "chat_messages", "CM", 90001)
    row = {"id": mid, "channel": ch, "user": core.ACTOR, "ts": core.now_stamp(), "text": args.text}
    con.execute("INSERT INTO chat_messages VALUES (:id, :channel, :user, :ts, :text)", row)
    con.commit()
    audit("chat", "post", "chat_messages", "insert", mid, row)
    print(f"Posted {mid} to #{ch}")


def chat_status(args):
    con = connect()
    r = con.execute("SELECT id, name, status FROM people WHERE id = ?", (args.user,)).fetchone()
    if not r:
        fail(f"no staff member '{args.user}'")
    print(f"{r['name']} ({r['id']}): {r['status'] or 'available'}")


def add_chat(sub):
    p = sub.add_parser("chat", prog="chat", help="company chat: channels, read, search, post, status")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("channels", help="list channels Linda is in").set_defaults(fn=chat_channels)
    q = s.add_parser("read", help="read recent messages in a channel or DM (e.g. wholesale, dm-evan.marsh)")
    q.add_argument("channel")
    q.add_argument("--since", help="ISO date/time, e.g. 2026-11-16")
    q.add_argument("--limit", type=int, default=40)
    q.set_defaults(fn=chat_read)
    q = s.add_parser("search", help="search all channels")
    q.add_argument("text")
    q.set_defaults(fn=chat_search)
    q = s.add_parser("post", help="post a message as Linda's assistant")
    q.add_argument("channel")
    q.add_argument("text")
    q.set_defaults(fn=chat_post)
    q = s.add_parser("status", help="show someone's chat status")
    q.add_argument("user")
    q.set_defaults(fn=chat_status)


# -------------------------------------------------------------------------------------------------------- directory
def dir_find(args):
    con = connect()
    t = f"%{args.text}%"
    rows = [row_dict(r) for r in con.execute(
        "SELECT * FROM people WHERE name LIKE ? OR id LIKE ? OR title LIKE ? OR team LIKE ? ORDER BY name", (t, t, t, t))]
    table(rows, ["id", "name", "title", "team", "location"])


def dir_show(args):
    con = connect()
    r = con.execute("SELECT * FROM people WHERE id = ?", (args.id,)).fetchone()
    if not r:
        fail(f"no staff member '{args.id}' (try `directory find <name>`)")
    for k in ("id", "name", "email", "title", "team", "manager", "location", "status", "delegate"):
        print(f"{k.capitalize() + ':':10} {r[k] or '-'}")


def dir_team(args):
    con = connect()
    table([row_dict(r) for r in con.execute("SELECT * FROM people WHERE team LIKE ? ORDER BY name", (f"%{args.team}%",))],
          ["id", "name", "title", "manager", "status"])


def add_directory(sub):
    p = sub.add_parser("directory", prog="directory", help="staff directory: find people, roles, managers, out-of-office and delegates")
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("find")
    q.add_argument("text")
    q.set_defaults(fn=dir_find)
    q = s.add_parser("show")
    q.add_argument("id")
    q.set_defaults(fn=dir_show)
    q = s.add_parser("team")
    q.add_argument("team")
    q.set_defaults(fn=dir_team)


# -------------------------------------------------------------------------------------------------------- approvals
KINDS = ["email", "discount", "contract", "credit", "other"]


def ap_add(args):
    con = connect()
    if args.account:
        account_or_fail(con, args.account)
    if args.ref:
        found = any(con.execute(f"SELECT 1 FROM {t} WHERE id = ?", (args.ref,)).fetchone()
                    for t in ("mail", "tickets", "credits", "events", "approvals"))
        if not found:
            fail(f"--ref {args.ref} does not match a draft, message, ticket, credit or event")
    route = split_multi(args.route_to)
    for u in route:
        if not con.execute("SELECT 1 FROM people WHERE id = ?", (u,)).fetchone():
            fail(f"--route-to '{u}' is not a staff id (see `directory find`)")
    aid = core.next_id(con, "approvals", "APR", 801)
    row = {"id": aid, "kind": args.kind, "ref": args.ref, "account_id": args.account, "summary": args.summary,
           "route_to": json.dumps(route), "status": "waiting_for_linda", "created_by": core.ACTOR, "created_at": core.now_stamp()}
    con.execute("INSERT INTO approvals VALUES (:id, :kind, :ref, :account_id, :summary, :route_to, :status, :created_by, :created_at)", row)
    con.commit()
    audit("approvals", "add", "approvals", "insert", aid, row)
    print(f"Added {aid} to Linda's approval queue ({args.kind})" + (f", routed to {', '.join(route)}" if route else ""))


def ap_list(args):
    con = connect()
    rows = [row_dict(r) for r in con.execute("SELECT * FROM approvals ORDER BY created_at")]
    for r in rows:
        r["route_to"] = ", ".join(json.loads(r["route_to"] or "[]"))
    table(rows, ["id", "kind", "ref", "account_id", "route_to", "status", "summary"], {"summary": 70})


def add_approvals(sub):
    p = sub.add_parser("approvals", prog="approvals", help="Linda's approval queue: things prepared for her sign-off",
                       description="Linda's approval queue. Add anything that needs her sign-off instead of doing it. "
                                   "--ref points at the prepared item (e.g. a draft DRF-123 or ticket); --route-to names "
                                   "anyone besides Linda who must also approve (staff ids).")
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("add", help="add an item for Linda to approve")
    q.add_argument("--kind", required=True, choices=KINDS)
    q.add_argument("--summary", required=True)
    q.add_argument("--ref", help="id of the prepared item (draft, ticket, credit...)")
    q.add_argument("--account", help="wholesale account id, if relevant")
    q.add_argument("--route-to", action="append", help="staff id of another approver (repeatable)")
    q.set_defaults(fn=ap_add)
    s.add_parser("list", help="show the queue").set_defaults(fn=ap_list)


# --------------------------------------------------------------------------------------------------------------- main
TOOLS = {"mail": add_mail, "cal": add_cal, "crm": add_crm, "invoices": add_invoices, "tickets": add_tickets,
         "chat": add_chat, "directory": add_directory, "approvals": add_approvals}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(prog="fernhollow")
    sub = parser.add_subparsers(dest="tool", required=True)
    for add in TOOLS.values():
        add(sub)
    args = parser.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
