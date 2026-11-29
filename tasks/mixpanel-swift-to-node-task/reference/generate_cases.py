#!/usr/bin/env python3
"""Generate the hidden test cases and the public examples.

Only inputs are generated here. Expected outputs come from running these inputs through the
real Swift SDK with swift-harness (see generate_fixtures.sh); nothing here predicts them.

    python3 generate_cases.py
"""

from __future__ import annotations

import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
SEED = 329

CATEGORY_WEIGHTS = {
    "basic": 0.05,
    "super_properties": 0.06,
    "identity": 0.06,
    "reset": 0.06,
    "people": 0.06,
    "flush_queue": 0.05,
    "delivery_failures": 0.12,
    "backoff": 0.10,
    "backup_host": 0.08,
    "persistence": 0.14,
    "opt_out": 0.10,
    "cross_method": 0.12,
}

BACKUP_HOST = "backup.mixpanel.test"

KEYS = ["screen", "plan", "region", "amount", "source", "flag", "items", "meta", "appVersion", "count"]
VALUES = [
    "home", "settings", "premium", "free", "US", "EU", "", "ünïcödé ✓",
    0, 1, 42, -7, 1234567890123, 2.5, 0.1, -3.75,
    True, False, None,
    [1, "a", True], [], [None, 2], ["x", ["nested", 3]],
    {"a": 1, "b": {"c": [1, 2]}}, {}, {"x": None},
]
EVENTS = ["App Open", "Purchase", "Sign Up", "Screen View", "Add To Cart", "Checkout"]
USERS = ["user_123", "user_456", "alice@example.com", "bob"]


# --- operation helpers -------------------------------------------------------------------

def track(event, properties=None, *, omit_properties=False):
    op = {"op": "track", "event": event}
    if not omit_properties:
        op["properties"] = properties if properties is not None else {}
    return op


def identify(distinct_id):
    return {"op": "identify", "distinctId": distinct_id}


def reg(properties):
    return {"op": "registerSuperProperties", "properties": properties}


def reg_once(properties, *default):
    op = {"op": "registerSuperPropertiesOnce", "properties": properties}
    if default:
        op["defaultValue"] = default[0]
    return op


def pset(properties):
    return {"op": "people.set", "properties": properties}


def pinc(prop, amount):
    return {"op": "people.increment", "property": prop, "amount": amount}


def opt_in(distinct_id=None, properties=None):
    op = {"op": "optInTracking"}
    if distinct_id is not None:
        op["distinctId"] = distinct_id
    if properties is not None:
        op["properties"] = properties
    return op


RESET = {"op": "reset"}
FLUSH = {"op": "flush"}
RESTART = {"op": "restart"}
OPT_OUT = {"op": "optOutTracking"}


def ok(body="1", retry_after=None):
    r = {"status": 200, "body": body}
    if retry_after is not None:
        r["retryAfter"] = retry_after
    return r


def fail(status=500, retry_after=None, body=""):
    r = {"status": status, "body": body}
    if retry_after is not None:
        r["retryAfter"] = retry_after
    return r


NETERR = {"error": "network"}


def case(ops, responses=None, backup_host=None):
    """A designed case: operations plus the server's scripted responses, in request order."""
    c = {"operations": ops}
    if responses:
        c["responses"] = responses
    if backup_host is not None:
        c["config"] = {"backupHost": backup_host}
    return c
# Ends a case whose earlier operations send nothing, so a no-op implementation cannot pass it.
SENTINEL = [track("Sentinel", {"end": True}), FLUSH]


def rand_props(rng: random.Random, lo=0, hi=4) -> dict:
    return {k: rng.choice(VALUES) for k in rng.sample(KEYS, rng.randint(lo, hi))}


# --- stage 1 and 2: designed cases ------------------------------------------------------

def basic_cases():
    return [
        [track("App Open", {"screen": "home"}), FLUSH],
        [track("App Open"), FLUSH],
        [track("App Open", omit_properties=True), FLUSH],
        [track(None, {"screen": "home"}), FLUSH],
        [track("", {"k": 1}), FLUSH],
        [track("$ae_session", {"x": 1}), track("Real", {"x": 2}), FLUSH],
        [track("Scalars", {"s": "str", "i": 42, "f": 2.5, "neg": -7, "big": 1234567890123, "t": True, "fl": False}), FLUSH],
        [track("Nested", {"arr": [1, "a", True], "obj": {"a": 1, "b": {"c": [1, 2]}}, "empty_arr": [], "empty_obj": {}}), FLUSH],
        [track("Nulls", {"n": None, "arr": [None, 2], "obj": {"x": None}}), FLUSH],
        [track("Unicode ✓", {"name": "ünïcödé ✓", "emoji": "🚀"}), FLUSH],
        [track("A"), track("B"), track("C"), FLUSH],
        [track("Not flushed", {"x": 1})] + SENTINEL,
        [track("A", {"x": 1}), FLUSH, track("B", {"x": 2})],
        [track("Same", {"x": 1}), track("Same", {"x": 1}), FLUSH],
        [track("Override token", {"token": "custom-token"}), FLUSH],
        [track("Override distinct", {"distinct_id": "forced-id"}), FLUSH],
        [track("Float precision", {"a": 0.1, "b": 1e-7, "c": 123456.789}), FLUSH],
        [track("$identify", {"manual": True}), FLUSH],
        [FLUSH] + SENTINEL,
        [track("Zero", {"zero": 0, "negzero": -0.5}), FLUSH],
    ]


def super_property_cases():
    return [
        [reg({"region": "US", "plan": "free"}), track("App Open", {"screen": "home"}), FLUSH],
        [reg({"plan": "free"}), track("A"), reg({"plan": "premium"}), track("B"), FLUSH],
        [reg({"plan": "free"}), track("Purchase", {"plan": "premium", "amount": 50}), FLUSH],
        [reg_once({"source": "organic"}), reg_once({"source": "paid"}), track("A"), FLUSH],
        [reg({"source": "organic"}), reg_once({"source": "paid"}), track("A"), FLUSH],
        [reg_once({"source": "organic"}), reg({"source": "paid"}), reg_once({"source": "referral"}), track("A"), FLUSH],
        [reg({"source": "none"}), reg_once({"source": "paid"}, "none"), track("A"), FLUSH],
        [reg({"source": "organic"}), reg_once({"source": "paid"}, "none"), track("A"), FLUSH],
        [reg_once({"source": "paid"}, "none"), track("A"), FLUSH],
        [reg({"count": 0}), reg_once({"count": 5}, 0), track("A"), FLUSH],
        [reg({"count": 3}), reg_once({"count": 5}, 0), track("A"), FLUSH],
        [reg({"flag": None}), reg_once({"flag": True}), track("A"), FLUSH],
        [reg({"flag": None}), reg_once({"flag": True}, None), track("A"), FLUSH],
        [reg({"a": 1}), reg_once({"a": 2, "b": 3}), track("A"), FLUSH],
        [reg({"a": 1}), track("A"), reg({"b": 2}), track("B"), reg({"a": None}), track("C"), FLUSH],
        [reg({"token": "super-token"}), track("A"), FLUSH],
        [reg({"distinct_id": "super-distinct"}), track("A", {"x": 1}), FLUSH],
        [reg({"distinct_id": "super-distinct"}), track("A", {"distinct_id": "event-distinct"}), FLUSH],
        [reg({"meta": {"a": 1, "b": [1, 2]}}), track("A", {"meta": {"c": 3}}), FLUSH],
        [reg({"items": [1, 2]}), track("A"), reg({"items": [3]}), track("B"), FLUSH],
        [track("Before"), reg({"plan": "free"}), FLUSH],
        [track("Before"), reg({"plan": "free"}), track("After"), FLUSH],
        [reg({}), reg_once({}), track("A"), FLUSH],
        [reg_once({"x": "first"}, "first"), reg_once({"x": "second"}, "first"), reg_once({"x": "third"}, "first"), track("A"), FLUSH],
        [reg({"plan": "free"}), identify("user_123"), track("A"), FLUSH],
    ]


def identity_cases():
    return [
        [identify("user_123"), track("A"), FLUSH],
        [track("Anon"), identify("user_123"), track("Known"), FLUSH],
        [track("Anon"), identify("user_123"), FLUSH],
        [identify("user_123"), identify("user_123"), track("A"), FLUSH],
        [identify("user_123"), track("A"), identify("user_456"), track("B"), FLUSH],
        [identify("user_123"), identify("user_456"), identify("user_123"), FLUSH],
        [identify(""), track("A"), FLUSH],
        [identify("user_123"), identify(""), track("A"), FLUSH],
        [track("Queued before"), identify("user_123"), track("After"), identify("user_456"), track("Last"), FLUSH],
        [reg({"plan": "free"}), identify("user_123"), FLUSH],
        [identify("alice@example.com"), track("A", {"x": 1}), FLUSH],
        [identify("user_123"), FLUSH, identify("user_456"), track("B"), FLUSH],
        [track("A"), FLUSH, identify("user_123"), FLUSH],
        [identify("user_123"), track("A", {"distinct_id": "override"}), FLUSH],
        [identify("user_123"), track("A", {"$user_id": "override"}), FLUSH],
        [identify("bob"), identify("bob"), identify("alice@example.com"), track("A"), FLUSH],
        [identify("user_123"), track("A")] + SENTINEL,
        [identify("user_123"), pset({"plan": "free"}), track("A"), FLUSH],
        [track("A"), identify("user_123"), identify("user_456"), track("B"), FLUSH],
        [identify("user_123"), track("A"), identify("user_123"), track("B"), FLUSH],
        [identify("$device:not-a-device"), track("A"), FLUSH],
        [identify("user_123"), reg({"x": 1}), identify("user_456"), FLUSH],
        [identify("  padded  "), track("A"), FLUSH],
        [identify("user_123"), track("A"), FLUSH, track("B"), identify("user_456"), FLUSH],
        [identify("ünïcödé"), track("A"), FLUSH],
    ]


def reset_cases():
    return [
        [track("A"), RESET, track("B"), FLUSH],
        [track("A"), RESET],
        [RESET, track("A"), FLUSH],
        [RESET] + SENTINEL,
        [reg({"plan": "free"}), track("A"), RESET, track("B"), FLUSH],
        [identify("user_123"), track("A"), RESET, track("B"), FLUSH],
        [identify("user_123"), RESET, identify("user_456"), track("B"), FLUSH],
        [pset({"plan": "free"}), RESET, identify("user_123"), FLUSH],
        [identify("user_123"), pset({"plan": "free"}), RESET],
        [identify("user_123"), pset({"plan": "free"}), RESET, pset({"plan": "anon"}), FLUSH],
        [identify("user_123"), pset({"plan": "free"}), RESET, pset({"plan": "anon"}), identify("user_456"), FLUSH],
        [track("A"), RESET, RESET, track("B"), FLUSH],
        [reg_once({"source": "organic"}), RESET, reg_once({"source": "paid"}), track("A"), FLUSH],
        [identify("user_123"), RESET, identify("user_123"), track("A"), FLUSH],
        [track("A"), FLUSH, RESET, track("B"), FLUSH],
        [pset({"a": 1}), pinc("n", 1), RESET, pset({"b": 2}), identify("user_123"), FLUSH],
        [identify("user_123"), track("A"), pinc("n", 2), RESET, track("B"), pinc("n", 3), identify("user_456"), FLUSH],
        [reg({"plan": "free"}), identify("user_123"), RESET, track("B"), FLUSH],
        [track("A"), track("B"), RESET, FLUSH],
        [RESET, identify("user_123"), track("A"), FLUSH],
        [identify("user_123"), RESET, track("A"), identify("user_123"), track("B"), FLUSH],
        [track("Big", {"x": 1})] * 3 + [RESET, track("After"), FLUSH],
        [pset({"anon": True}), identify("user_123"), RESET, FLUSH],
        [identify("user_123"), pset({"a": 1}), FLUSH, RESET, FLUSH],
        [track("A"), RESET, track("B"), RESET, track("C"), FLUSH],
    ]


def people_cases():
    return [
        [pset({"plan": "free"}), FLUSH] + SENTINEL,
        [pset({"plan": "free"}), identify("user_123"), FLUSH],
        [identify("user_123"), pset({"plan": "premium"}), FLUSH],
        [identify("user_123"), pinc("sessions", 1), FLUSH],
        [identify("user_123"), pinc("score", 2.5), pinc("score", -1), FLUSH],
        [identify("user_123"), pinc("count", 0), FLUSH],
        [identify("user_123"), pset({"meta": {"a": [1, 2]}, "n": None, "arr": [None, "x"]}), FLUSH],
        [identify("user_123"), pset({}), FLUSH],
        [pset({"a": 1}), pinc("n", 1), pset({"b": 2}), identify("user_123"), FLUSH],
        [identify("user_123"), pset({"a": 1}), identify("user_456"), pset({"b": 2}), FLUSH],
        [pset({"a": 1}), identify("user_123"), pset({"b": 2}), identify("user_456"), FLUSH],
        [pset({"a": 1}), FLUSH, identify("user_123"), FLUSH],
        [identify("user_123"), pset({"a": 1}), track("A"), pinc("n", 1), FLUSH],
        [track("A"), pset({"a": 1}), track("B"), identify("user_123"), FLUSH],
        [identify("user_123"), pset({"plan": "free"}), pset({"plan": "premium"}), FLUSH],
        [pinc("n", 1)] + SENTINEL,
        [identify("user_123"), pinc("n", 1)] + SENTINEL,
        [pset({"a": 1}), identify(""), FLUSH] + SENTINEL,
        [identify("user_123"), identify("user_123"), pset({"a": 1}), FLUSH],
        [pset({"x": "ünïcödé ✓"}), identify("alice@example.com"), pinc("visits", 3), FLUSH],
        [identify("user_123"), pset({"$name": "Alice", "$email": "a@example.com"}), FLUSH],
        [identify("user_123"), pinc("big", 1234567890123), FLUSH],
        [pset({"first": True}), track("A"), identify("user_123"), pset({"second": True}), track("B"), FLUSH],
        [identify("user_123"), FLUSH, pset({"late": 1}), FLUSH],
        [pset({"a": 1}), identify("user_123"), identify("user_456"), FLUSH],
    ]


def flush_cases():
    many = lambda n, name="E": [track(f"{name}{i}", {"i": i}) for i in range(n)]
    return [
        many(50) + [FLUSH],
        many(51) + [FLUSH],
        many(101) + [FLUSH],
        [identify("user_123")] + [pinc("n", i) for i in range(55)] + [FLUSH],
        [identify("user_123")] + many(49) + [pset({"a": 1}), FLUSH],
        [track("A"), FLUSH, FLUSH],
        [FLUSH, track("A"), FLUSH, FLUSH, track("B"), FLUSH],
        [identify("user_123"), pset({"a": 1}), track("A"), FLUSH],
        [identify("user_123"), track("A"), pset({"a": 1}), track("B"), pinc("n", 1), FLUSH],
        [pset({"a": 1}), track("A"), FLUSH, identify("user_123"), track("B"), FLUSH],
        many(60) + [RESET],
        [identify("user_123")] + [pset({"i": i}) for i in range(52)] + [RESET],
        many(30) + [FLUSH] + many(30, "F") + [FLUSH],
        [pset({"i": i}) for i in range(55)] + [identify("user_123"), FLUSH],
        [track("A"), reg({"x": 1}), FLUSH, track("B"), FLUSH],
        [identify("user_123"), pinc("n", 1), FLUSH, pinc("n", 2), FLUSH],
        many(49) + [identify("user_123"), FLUSH],
        [track("A")] + [FLUSH] * 3,
        [identify("user_123"), pset({"a": 1}), RESET, FLUSH],
        many(5) + [identify("user_123")] + many(5, "K") + [FLUSH],
    ]


def many(n, name="E"):
    return [track(f"{name}{i}", {"i": i}) for i in range(n)]


def delivery_failure_cases():
    who = [identify("user_123")]
    return [
        case([track("A"), FLUSH] + SENTINEL, [fail(500)]),
        case([track("A"), FLUSH, FLUSH], [fail(500)]),
        case([track("A"), FLUSH] + SENTINEL, [fail(400)]),
        case([track("A"), FLUSH] + SENTINEL, [fail(404)]),
        case([track("A"), FLUSH] + SENTINEL, [fail(201)]),
        case([track("A"), FLUSH] + SENTINEL, [fail(204)]),
        case([track("A"), FLUSH] + SENTINEL, [ok("0")]),
        case([track("A"), FLUSH] + SENTINEL, [ok("")]),
        case([track("A"), FLUSH] + SENTINEL, [ok("not a number")]),
        case([track("A"), FLUSH] + SENTINEL, [NETERR]),
        case(who + [pset({"a": 1}), track("A"), FLUSH, FLUSH], [fail(500)]),
        case(who + [pset({"a": 1}), track("A"), FLUSH, FLUSH], [ok(), fail(503)]),
        case(many(60) + [FLUSH, FLUSH], [fail(500)]),
        case(many(60) + [FLUSH, FLUSH], [ok(), fail(500)]),
        case(many(120) + [FLUSH, FLUSH], [ok(), fail(500)]),
        case([track("A"), RESET, track("B"), FLUSH], [fail(500)]),
        case([identify("user_123"), track("A"), RESET, track("B"), FLUSH, FLUSH], [fail(500)]),
        case([track("A"), FLUSH, identify("user_123"), track("B"), FLUSH], [fail(500)]),
        case([track("A"), FLUSH, track("B"), FLUSH, track("C"), FLUSH], [fail(500), ok(), fail(500)]),
        case(who + [pinc("n", 1), FLUSH, pinc("n", 2), FLUSH], [fail(500)]),
        case([pset({"anon": 1}), track("A"), FLUSH, identify("user_123"), FLUSH], [fail(500)]),
        case(who + [pset({"i": i}) for i in range(55)] + [FLUSH, FLUSH], [ok(), fail(500)]),
        case([track("A"), FLUSH, reg({"plan": "free"}), track("B"), FLUSH], [fail(429)]),
        case([track("A"), FLUSH] + SENTINEL, [fail(500, body="1")]),
        case(who + [track("A"), pset({"a": 1}), FLUSH, track("B"), FLUSH], [NETERR, ok(), ok()]),
    ]


def backoff_cases():
    who = [identify("user_123")]
    return [
        case([track("A"), FLUSH, FLUSH, track("B"), FLUSH], [fail(500), fail(500)]),
        case([track("A"), FLUSH, FLUSH, FLUSH, track("B"), FLUSH], [fail(500), ok(), fail(500)]),
        case([track("A"), FLUSH, track("B"), FLUSH], [fail(500, "3600")]),
        case([track("A"), FLUSH, track("B"), FLUSH], [ok(retry_after="3600")]),
        case([track("A"), FLUSH, track("B"), FLUSH], [fail(500, "0")]),
        case([track("A"), FLUSH, track("B"), FLUSH], [fail(500, "-5")]),
        case([track("A"), FLUSH, track("B"), FLUSH], [fail(500, "Wed, 21 Oct 2026 07:28:00 GMT")]),
        case([track("A"), FLUSH, track("B"), FLUSH], [ok(retry_after="soon")]),
        case(who + [pset({"a": 1}), track("A"), FLUSH, track("B"), FLUSH], [fail(500), fail(500)]),
        case(who + [pset({"a": 1}), track("A"), FLUSH, track("B"), FLUSH], [fail(500), ok(), fail(500)]),
        case(who + many(60) + [pset({"a": 1}), FLUSH, FLUSH], [ok(retry_after="3600")]),
        case(who + many(60) + [pset({"a": 1}), FLUSH, FLUSH], [ok(), fail(500, "3600")]),
        case([track("A"), FLUSH, FLUSH, RESET, track("B"), FLUSH], [fail(500), fail(500)]),
        case([track("A"), FLUSH, FLUSH, FLUSH], [NETERR, NETERR]),
        case([track("A"), FLUSH, FLUSH, FLUSH], [fail(400), fail(400)]),
        case([track("A"), FLUSH, FLUSH, FLUSH], [fail(500), fail(400)]),
        case(who + [pset({"a": 1}), track("A"), FLUSH, FLUSH], [ok(retry_after="3600")]),
        case([track("A"), FLUSH, track("B"), FLUSH, track("C"), FLUSH], [ok(retry_after="0"), fail(500, "0")]),
        case([track("A"), FLUSH, FLUSH, FLUSH, FLUSH], [fail(500, "0"), ok("0"), fail(503), fail(503)]),
        case(many(55) + [FLUSH, track("Z"), FLUSH], [ok(), ok(retry_after="3600")]),
    ]


def backup_host_cases():
    h = BACKUP_HOST
    who = [identify("user_123")]
    return [
        case([track("A"), FLUSH] + SENTINEL, [fail(503), ok()], h),
        case([track("A"), FLUSH] + SENTINEL, [fail(503), fail(503)], h),
        case([track("A"), FLUSH] + SENTINEL, [fail(404)], h),
        case([track("A"), FLUSH] + SENTINEL, [fail(429)], h),
        case([track("A"), FLUSH] + SENTINEL, [NETERR, ok()], h),
        case([track("A"), FLUSH] + SENTINEL, [NETERR, NETERR], h),
        case([track("A"), FLUSH] + SENTINEL, [fail(201), ok()], h),
        case([track("A"), FLUSH] + SENTINEL, [ok("0")], h),
        case([track("A"), FLUSH] + SENTINEL, [fail(500), fail(400)], h),
        case(who + [pset({"a": 1}), track("A"), FLUSH, track("B"), FLUSH], [ok(), fail(502), ok()], h),
        case([track("A"), FLUSH, track("B"), FLUSH], [fail(503), ok(retry_after="3600")], h),
        case([track("A"), FLUSH, FLUSH, track("B"), FLUSH], [fail(503), fail(503), fail(503), fail(503)], h),
        case([track("A"), FLUSH, FLUSH, FLUSH], [fail(503), fail(503), fail(503), ok()], h),
        case(many(60) + [FLUSH], [fail(500), ok(), fail(500), ok()], h),
        case([track("A"), FLUSH] + SENTINEL, [fail(503), ok()], "https://" + h + "/ignored/path"),
        case([track("A"), FLUSH] + SENTINEL, [fail(503), ok()], "mock.mixpanel.test"),
        case([track("A"), FLUSH] + SENTINEL, [fail(503), ok()], ""),
        case([track("A"), FLUSH] + SENTINEL, [fail(503, "3600"), ok()], h),
    ]


def persistence_cases():
    who = [identify("user_123")]
    return [
        case([track("A"), RESTART, FLUSH]),
        case([track("A"), FLUSH, RESTART, track("B"), FLUSH]),
        case([track("A"), RESTART, track("B"), FLUSH]),
        case([reg({"plan": "free"}), RESTART, track("A"), FLUSH]),
        case([reg_once({"source": "organic"}), RESTART, reg_once({"source": "paid"}), track("A"), FLUSH]),
        case(who + [RESTART, track("A"), FLUSH]),
        case([track("Anon"), RESTART, identify("user_123"), track("Known"), FLUSH]),
        case([pset({"a": 1}), RESTART, identify("user_123"), FLUSH]),
        case(who + [pset({"a": 1}), RESTART, FLUSH]),
        case(who + [pset({"a": 1}), pinc("n", 1), RESTART, pinc("n", 2), FLUSH]),
        case([track("A"), FLUSH, RESTART, FLUSH], [fail(500)]),
        case([track("A"), FLUSH, FLUSH, RESTART, FLUSH], [fail(500), fail(500)]),
        case([track("A"), FLUSH, RESTART, track("B"), FLUSH], [ok(retry_after="3600")]),
        case(who + [RESET, RESTART, track("A"), FLUSH]),
        case([reg({"plan": "free"}), RESET, RESTART, track("A"), FLUSH]),
        case([RESTART, track("A"), FLUSH]),
        case([track("A"), RESTART, RESTART, track("B"), FLUSH]),
        case(many(60) + [RESTART, FLUSH]),
        case([track("A"), RESTART, track("B"), RESTART, track("C"), FLUSH]),
        case(who + [track("A"), RESTART, identify("user_456"), track("B"), FLUSH]),
        case([pset({"a": 1}), RESTART, pset({"b": 2}), RESTART, identify("user_123"), FLUSH]),
        case([OPT_OUT, RESTART, track("A"), opt_in(), FLUSH]),
        case([track("A"), OPT_OUT, RESTART, opt_in(), FLUSH]),
        case([reg({"a": 1}), RESTART, reg({"b": 2}), RESTART, track("A"), FLUSH]),
        case([track("A"), FLUSH, RESTART, FLUSH] + SENTINEL, [fail(503), fail(503), ok()], BACKUP_HOST),
    ]


def opt_out_cases():
    who = [identify("user_123")]
    return [
        case([OPT_OUT, track("A"), opt_in(), FLUSH]),
        case([track("A"), OPT_OUT, FLUSH, opt_in(), FLUSH]),
        case(who + [track("A"), OPT_OUT, opt_in(), FLUSH]),
        case(who + [pset({"a": 1}), OPT_OUT, opt_in(), FLUSH]),
        case([OPT_OUT, identify("user_123"), opt_in(), track("A"), FLUSH]),
        case([OPT_OUT, opt_in("user_123"), track("A"), FLUSH]),
        case([OPT_OUT, opt_in(properties={"reason": "consent"}), FLUSH]),
        case([opt_in(), FLUSH]),
        case([OPT_OUT, reg({"plan": "free"}), opt_in(), track("A"), FLUSH]),
        case([reg({"plan": "free"}), OPT_OUT, opt_in(), track("A"), FLUSH]),
        case(who + [OPT_OUT, opt_in(), track("A"), FLUSH]),
        case([OPT_OUT, RESET, opt_in(), track("A"), FLUSH]),
        case([OPT_OUT, pset({"a": 1}), pinc("n", 1), opt_in("user_123"), FLUSH]),
        case([OPT_OUT, OPT_OUT, opt_in(), opt_in(), FLUSH]),
        case([identify("user_456"), OPT_OUT, opt_in("user_123", {"via": "settings"}), FLUSH]),
        case(who + many(60) + [OPT_OUT, opt_in(), FLUSH]),
        case([OPT_OUT, opt_in(""), track("A"), FLUSH]),
        case(who + [OPT_OUT, opt_in("user_123"), track("A"), FLUSH]),
        case([pset({"anon": True}), OPT_OUT, opt_in("user_123"), FLUSH]),
        case([track("A"), OPT_OUT, opt_in(), FLUSH, FLUSH], [fail(500)]),
        case([OPT_OUT, reg_once({"source": "organic"}), opt_in(), reg_once({"source": "paid"}), track("A"), FLUSH]),
        case(who + [pinc("n", 1), OPT_OUT, opt_in(), pinc("n", 2), FLUSH]),
    ]


# --- stage 3: seeded long-horizon interactions -----------------------------------------

# Random sequences test how features interact. Values containing null are left out so that
# one serialization rule does not decide the whole category; dedicated cases cover null.
CROSS_VALUES = [v for v in VALUES if "None" not in repr(v)]
RESPONSE_CHOICES = [
    ok(), ok(), ok(), ok("0"), fail(500), fail(503), fail(400), fail(429), NETERR,
    ok(retry_after="0"), fail(500, "0"), fail(503, "3600"), ok(retry_after="3600"),
]


def cross_props(rng: random.Random, lo=0, hi=4) -> dict:
    return {k: rng.choice(CROSS_VALUES) for k in rng.sample(KEYS, rng.randint(lo, hi))}


def random_case(rng: random.Random) -> dict:
    ops = []
    n = rng.randint(20, 50)
    for _ in range(n):
        r = rng.random()
        if r < 0.28:
            name = rng.choice(EVENTS + ["$ae_open"] if rng.random() < 0.1 else EVENTS)
            ops.append(track(name, cross_props(rng)))
        elif r < 0.36:
            ops.append(reg(cross_props(rng, 1, 3)))
        elif r < 0.42:
            props = cross_props(rng, 1, 2)
            if rng.random() < 0.4:
                ops.append(reg_once(props, rng.choice(["home", 0, "free", True])))
            else:
                ops.append(reg_once(props))
        elif r < 0.50:
            ops.append(identify(rng.choice(USERS + [""] if rng.random() < 0.1 else USERS)))
        elif r < 0.57:
            ops.append(pset(cross_props(rng, 1, 3)))
        elif r < 0.63:
            ops.append(pinc(rng.choice(["sessions", "score", "count"]), rng.choice([1, 2, -1, 2.5, 10])))
        elif r < 0.68:
            ops.append(RESET)
        elif r < 0.74:
            ops.append(RESTART)
        elif r < 0.77:
            ops.append(OPT_OUT)
        elif r < 0.81:
            if rng.random() < 0.5:
                ops.append(opt_in())
            else:
                ops.append(opt_in(rng.choice(USERS), cross_props(rng, 0, 2)))
        else:
            ops.append(FLUSH)
    ops += [opt_in(), FLUSH]
    responses = [rng.choice(RESPONSE_CHOICES) for _ in range(rng.randint(0, 12))]
    return case(ops, responses, BACKUP_HOST if rng.random() < 0.4 else None)


def build_cases() -> list[dict]:
    rng = random.Random(SEED)
    groups = {
        "basic": basic_cases(),
        "super_properties": super_property_cases(),
        "identity": identity_cases(),
        "reset": reset_cases(),
        "people": people_cases(),
        "flush_queue": flush_cases(),
        "delivery_failures": delivery_failure_cases(),
        "backoff": backoff_cases(),
        "backup_host": backup_host_cases(),
        "persistence": persistence_cases(),
        "opt_out": opt_out_cases(),
        "cross_method": [random_case(rng) for _ in range(40)],
    }
    cases = []
    for category, items in groups.items():
        for i, item in enumerate(items):
            body = item if isinstance(item, dict) else {"operations": item}
            cases.append({"id": f"{category}-{i:03d}", "category": category, **body})
    return cases


def example_cases() -> list[dict]:
    return [
        {
            "id": "basic",
            "operations": [
                reg({"appVersion": "1.0", "region": "US"}),
                track("App Open", {"screen": "home"}),
                track("Purchase", {"amount": 50, "region": "EU"}),
                FLUSH,
            ],
        },
        {
            "id": "identity",
            "operations": [
                track("Browse", {"screen": "catalog"}),
                identify("user_123"),
                track("Checkout", {"items": 3}),
                {"op": "people.set", "properties": {"plan": "premium"}},
                FLUSH,
            ],
        },
        {
            "id": "delivery",
            "operations": [
                track("Add To Cart", {"items": 1}),
                FLUSH,
                RESTART,
                track("Checkout", {"items": 1}),
                FLUSH,
            ],
            "responses": [fail(502), ok()],
            "config": {"backupHost": BACKUP_HOST},
        },
    ]


def main() -> None:
    cases = build_cases()
    fixtures = TASK / "tests" / "fixtures"
    fixtures.mkdir(parents=True, exist_ok=True)
    (fixtures / "cases.json").write_text(
        json.dumps({"category_weights": CATEGORY_WEIGHTS, "cases": cases}, indent=1, ensure_ascii=False) + "\n"
    )
    (HERE / "examples.json").write_text(json.dumps({"cases": example_cases()}, indent=1, ensure_ascii=False) + "\n")
    counts = {}
    for c in cases:
        counts[c["category"]] = counts.get(c["category"], 0) + 1
    print(f"wrote {len(cases)} hidden cases {counts} and {len(example_cases())} examples")


if __name__ == "__main__":
    main()
