"""Legacy reporting semantics. This file is supplied only to the Harbor oracle."""
import json
import sys
from collections import defaultdict


WINDOW = {"search": (24, 6), "social": (18, 4), "partner": (12, 3),
          "email": (8, 2), "direct": (6, 1)}
WEIGHTS = {False: {1: [1], 2: [2, 3], 3: [4, 1, 5], 4: [4, 1, 1, 4]},
           True:  {1: [1], 2: [1, 3], 3: [2, 1, 5], 4: [1, 1, 2, 6]}}
MUTATIONS = (
    "use_arrival_time", "include_late_editions", "ignore_void", "ignore_revision",
    "select_oldest_post", "include_future_touch", "deny_same_hour", "ignore_privacy",
    "allow_device_stitch", "ignore_link_end", "ignore_touch_link", "ignore_order_link",
    "omit_code_filter", "code_before_direct", "allow_direct", "allow_views",
    "drop_discovery", "reverse_tie", "keep_last_new", "keep_first_repeat",
    "new_cap_tail", "repeat_cap_head", "repeat_boundary", "count_zero_order",
    "ignore_same_hour_order", "uniform_weights", "reverse_leftover",
    "refund_by_path", "count_pending_refund", "allow_preorder_refund",
    "include_future_refund", "allow_future_order"
) + tuple("short_" + c + "_" + k for c in WINDOW for k in ("click", "view"))


def split_cents(total, weights, reverse=False):
    denominator = sum(weights)
    if denominator == 0:
        return [0] * len(weights)
    shares = [total * w // denominator for w in weights]
    by_remainder = sorted(range(len(weights)),
                          key=lambda i: (-(total * weights[i] % denominator), -i if reverse else i))
    for i in by_remainder[:total - sum(shares)]:
        shares[i] += 1
    return shares


def editions(run, variant):
    latest = {}
    for t in run["touches"]:
        if t["posted"] > run["cutoff"] and variant != "include_late_editions":
            continue
        rank = (t["rev"], t["posted"])
        if variant == "ignore_revision":
            rank = (t["posted"], t["rev"])
        elif variant == "select_oldest_post":
            rank = (t["rev"], -t["posted"])
        if t["id"] not in latest or rank > latest[t["id"]][0]:
            latest[t["id"]] = rank, t
    return [t for _, t in latest.values() if t["state"] == "live" or variant == "ignore_void"]


def choose(order, repeat, active, links, catalog, variant):
    pool = []
    for t in active:
        c = catalog[t["campaign"]]
        ch, kind = c["channel"], t["kind"]
        at = t["posted"] if variant == "use_arrival_time" else t["at"]
        age = order["at"] - at
        window = WINDOW[ch][kind == "view"] - (variant == f"short_{ch}_{kind}")
        if age > window or (age < 0 and variant != "include_future_touch") or (age == 0 and variant == "deny_same_hour"):
            continue
        privacy = order["privacy"]
        if privacy == "off" and variant != "ignore_privacy":
            continue
        if t["device"] != order["device"]:
            if privacy != "graph" and variant != "allow_device_stitch":
                continue
            intervals = links[(order["account"], t["device"])]
            def inside(stamp, interval):
                return interval["start"] <= stamp and (stamp < interval["end"] or variant == "ignore_link_end")
            if not any((inside(at, link) or variant == "ignore_touch_link") and
                       (inside(order["at"], link) or variant == "ignore_order_link") for link in intervals):
                continue
        pool.append(t)
    def match_code(items):
        matched = [t for t in items if order["code"] and catalog[t["campaign"]]["code"] == order["code"]]
        return matched or items
    if variant == "code_before_direct":
        pool = match_code(pool)
    if any(catalog[t["campaign"]]["channel"] != "direct" for t in pool) and variant != "allow_direct":
        pool = [t for t in pool if catalog[t["campaign"]]["channel"] != "direct"]
    if variant != "omit_code_filter":
        pool = match_code(pool)
    if any(t["kind"] == "click" for t in pool) and variant != "allow_views":
        pool = [t for t in pool if t["kind"] == "click" or
                (not repeat and catalog[t["campaign"]]["channel"] == "social" and variant != "drop_discovery")]
    # Tie order is by event ID. Reversing the stable primary group mutates only ties.
    pool.sort(key=lambda t: t["id"], reverse=(variant == "reverse_tie"))
    pool.sort(key=lambda t: t["at"])
    keep_last = repeat
    if variant == "keep_last_new":
        keep_last = True
    if variant == "keep_first_repeat":
        keep_last = False
    sequence = [t["campaign"] for t in pool]
    if keep_last:
        sequence = list(reversed(list(dict.fromkeys(reversed(sequence)))))
    else:
        sequence = list(dict.fromkeys(sequence))
    if len(sequence) > 4:
        keep_head = (not repeat and variant != "new_cap_tail") or (repeat and variant == "repeat_cap_head")
        sequence = ([sequence[0]] + sequence[-3:]) if keep_head else sequence[-4:]
    return sequence or ["HOUSE"]


def attribution(run, variant=""):
    catalog = {c["id"]: c for c in run["campaigns"]}
    active = editions(run, variant)
    links = defaultdict(list)
    for link in run["links"]:
        links[link["account"], link["device"]].append(link)
    refunds = defaultdict(list)
    for refund in run["refunds"]:
        if refund["state"] == "paid" or variant == "count_pending_refund":
            refunds[refund["order"]].append(refund)
    totals = defaultdict(lambda: [0, 0, 0])
    order_rows = []
    last = {}
    for order in sorted(run["orders"], key=lambda o: (o["at"], o["id"])):
        at, account, gross = order["at"], order["account"], order["cents"]
        if at > run["cutoff"] and variant != "allow_future_order":
            continue
        lag = at - last.get(account, -10**12)
        repeat = lag <= (35 if variant == "repeat_boundary" else 36)
        if lag == 0 and variant == "ignore_same_hour_order":
            repeat = False
        seq = choose(order, repeat, active, links, catalog, variant)
        weights = WEIGHTS[repeat][len(seq)] if variant != "uniform_weights" else [1] * len(seq)
        gross_split = split_cents(gross, weights, variant == "reverse_leftover")
        returned = min(gross, sum(r["cents"] for r in refunds[order["id"]]
            if (at <= r["at"] or variant == "allow_preorder_refund") and
               (r["at"] <= run["cutoff"] or variant == "include_future_refund")))
        refund_split = split_cents(returned, weights if variant == "refund_by_path" else gross_split,
                                   variant == "reverse_leftover")
        credits = []
        for campaign, earned, refunded in zip(seq, gross_split, refund_split):
            credits.append([campaign, earned, refunded])
            tr = totals[campaign]
            tr[0] += 1
            tr[1] += earned
            tr[2] += refunded
        order_rows.append({"order": order["id"], "class": "repeat" if repeat else "new", "credits": credits})
        if gross > 0 or variant == "count_zero_order":
            last[account] = at
    campaign_rows = [[cid, n, g, r, g-r] for cid, (n, g, r) in sorted(totals.items())]
    return {"orders": order_rows, "campaigns": campaign_rows}

STATEMENT_MUTATIONS = (
    "no_carry", "unlimited_carry", "carry_through_gap", "opening_bonus", "late_boundary",
    "refunds_first", "newest_charge_first", "reverse_path_priority", "ignore_limit",
    "first_refund_hour", "refund_billed_first", "release_old_refund", "never_release",
)


def statements(run, credit_report, variant=""):
    book = run["billing"]
    terms = {t["pool"]: t for t in book["terms"]}
    pool_for = {c["id"]: c["pool"] for c in run["campaigns"]}
    orders = {o["id"]: o for o in run["orders"]}
    refund_hours = defaultdict(list)
    for r in run["refunds"]:
        if (r["state"] == "paid" and r["cents"] > 0
                and orders[r["order"]]["at"] <= r["at"] <= run["cutoff"]):
            refund_hours[r["order"]].append(r["at"])
    queue = []
    for row in credit_report["orders"]:
        oid = row["order"]
        at = orders[oid]["at"]
        parts = [(cid,g,r) for cid,g,r in row["credits"] if cid != "HOUSE" and g>0]
        if parts:
            queue.append((at, "charge", oid, parts))
            if any(r for _,_,r in parts) and refund_hours[oid]:
                hour = (min if variant=="first_refund_hour" else max)(refund_hours[oid])
                queue.append((hour, "refund", oid, parts))
    # Stable tie groups: all purchases before refunds at a given hour.
    queue.sort(key=lambda x:x[2],reverse=variant=="newest_charge_first")
    queue.sort(key=lambda x:(x[0], x[1]=="charge" if variant=="refunds_first" else x[1]=="refund"))
    state = {}
    original = {}
    ledger = defaultdict(lambda: [0,0])
    for hour,kind,oid,parts in queue:
        period = (hour-book["origin"]-(1 if variant=="late_boundary" else 0))//book["period_hours"]
        for cid,g,r in (reversed(parts) if variant=="reverse_path_priority" else parts):
            if kind=="refund" and r==0:
                continue
            pool=pool_for[cid]
            limit, max_carry=terms[pool]["limit"],terms[pool]["carry_max"]
            last, left = state.get(pool,(-1,0))
            if period != last:
                prior = left if period==last+1 or variant=="carry_through_gap" else limit
                carry = prior if variant=="unlimited_carry" else min(max_carry,prior)
                if variant=="no_carry" or (period==0 and variant!="opening_bonus"):
                    carry=0
                elif period==0:
                    carry=max_carry
                left = limit+carry
            row = ledger[period,pool]
            if kind=="charge":
                billed = g if variant=="ignore_limit" else min(left,g)
                extra = g-billed
                original[oid,cid]=(period,billed,extra)
                left-=billed
                row[0]+=billed
                row[1]+=extra
            else:
                # Refunds are final batch adjustments against the original postings.
                bought,billed,extra=original.get((oid,cid),(period,0,0))
                back=min(billed,r) if variant=="refund_billed_first" else max(0,r-extra)
                row[0]-=back
                row[1]-=r-back
                if (bought==period or variant=="release_old_refund") and variant!="never_release":
                    left+=back
            state[pool]=period,left
    return {"statements":[[period,pool,billed,over] for (period,pool),(billed,over) in sorted(ledger.items())]}


def report(run, variant=""):
    return statements(run,attribution(run,variant),variant)


if __name__=="__main__":
    print(json.dumps(report(json.load(sys.stdin)),separators=(",",":")))



