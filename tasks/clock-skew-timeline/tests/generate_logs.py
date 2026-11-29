import csv
import gzip
import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

START = datetime(2026, 11, 20, 14, 0, 0, tzinfo=timezone.utc)
DURATION = 3 * 3600
CHICAGO = ZoneInfo("America/Chicago")

CLOCKS = {
    "gateway": [(0.0, 0.0, 0.0)],
    "orders": [(0.0, 1.734218, 37e-6)],
    "payments": [(0.0, -0.841907, -22e-6), (5412.318, -0.841907 - 0.412734, -22e-6)],
    "inventory": [(0.0, 0.012377, 61e-6)],
}
STEP_AT = 5412.318
FLOORS = {
    ("gateway", "orders"): 0.000071,
    ("orders", "gateway"): 0.000104,
    ("gateway", "payments"): 0.000133,
    ("payments", "gateway"): 0.000088,
    ("gateway", "inventory"): 0.000097,
    ("inventory", "gateway"): 0.000142,
    ("orders", "inventory"): 0.000064,
    ("inventory", "orders"): 0.000119,
}


def local(service, t):
    segments = CLOCKS[service]
    start, offset, drift = segments[0]
    for seg in segments:
        if t >= seg[0]:
            start, offset, drift = seg
    return t + offset + drift * t


def fmt_gateway(t):
    moment = START + timedelta(microseconds=round(local("gateway", t) * 1e6))
    return moment.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def fmt_orders(t):
    micros = round((START.timestamp() + local("orders", t)) * 1e6)
    return f"{micros // 1_000_000}.{micros % 1_000_000:06d}"


def fmt_payments(t):
    moment = START + timedelta(microseconds=round(local("payments", t) * 1e6))
    return moment.astimezone(CHICAGO).strftime("%b %d %H:%M:%S.%f")


def fmt_inventory(t):
    moment = START + timedelta(microseconds=round(local("inventory", t) * 1e6))
    return moment.strftime("%d/%b/%Y:%H:%M:%S.%f +0000")


def delay(rng, src, dst):
    floor = FLOORS[(src, dst)]
    if src == "gateway" or (src, dst) == ("orders", "inventory"):
        extra = rng.expovariate(1 / 0.0008)
    else:
        extra = rng.expovariate(1 / 0.0042)
        if rng.random() < 0.03:
            extra += rng.uniform(0.02, 0.2)
    if rng.random() < 0.004:
        extra += rng.uniform(0.05, 0.5)
    return floor + extra


def generate(seed=20261120):
    rng = random.Random(seed)
    events = []

    def log(service, t, kind, text):
        events.append((t, len(events), service, kind, text))

    t = 0.5
    n = 0
    while t < DURATION - 5:
        t += rng.expovariate(2.2)
        n += 1
        rid = f"r{n:06d}"
        user = f"u{rng.randint(1000, 9999)}"
        log("gateway", t, "in", f"request id={rid} path=/checkout user={user}")
        targets = ["orders"]
        if rng.random() < 0.45:
            targets.append("payments")
        if rng.random() < 0.35:
            targets.append("inventory")
        clock = t + rng.uniform(0.0002, 0.002)
        for target in targets:
            log("gateway", clock, "send", f"rpc send id={rid} to={target}")
            arrive = clock + delay(rng, "gateway", target)
            log(target, arrive, "recv", f"rpc recv id={rid} from=gateway")
            work = arrive + rng.uniform(0.0005, 0.03)
            if target == "orders" and rng.random() < 0.3:
                log("orders", work, "send", f"rpc send id={rid}-inv to=inventory")
                inv_arrive = work + delay(rng, "orders", "inventory")
                log("inventory", inv_arrive, "recv", f"rpc recv id={rid}-inv from=orders")
                inv_done = inv_arrive + rng.uniform(0.0003, 0.01)
                log("inventory", inv_done, "send", f"rpc reply id={rid}-inv to=orders")
                work = inv_done + delay(rng, "inventory", "orders")
                log("orders", work, "recv", f"rpc reply id={rid}-inv from=inventory")
                work += rng.uniform(0.0002, 0.003)
            if rng.random() < 0.2:
                note = rng.choice(["cache miss", "retrying db query", "slow query", "lock wait"])
                log(target, work - rng.uniform(0, 0.0004), "note", f"{note} id={rid}")
            log(target, work, "send", f"rpc reply id={rid} to=gateway")
            back = work + delay(rng, target, "gateway")
            log("gateway", back, "recv", f"rpc reply id={rid} from={target}")
            clock = back + rng.uniform(0.0001, 0.001)
        log("gateway", clock, "out", f"response id={rid} status=200")
    log("payments", STEP_AT + 0.000004, "ntp", "ntpd[812]: step time by -0.412734 s")
    for service in ("orders", "inventory", "payments"):
        for _ in range(40):
            moment = rng.uniform(1, DURATION - 1)
            log(service, moment, "note", rng.choice(["gc pause 41ms", "config reloaded", "health check ok"]))

    events.sort()
    return events


def render(service, t, text):
    if service == "gateway":
        return f"{fmt_gateway(t)} INFO gateway {text}"
    if service == "orders":
        return json.dumps({"ts": float(fmt_orders(t)), "svc": "orders", "level": "info", "msg": text})
    if service == "payments":
        return f"{fmt_payments(t)} pay-host-3 payments[2231]: {text}"
    return f'10.2.0.7 - - [{fmt_inventory(t)}] "{text}" 200 -'


def main(out_logs, out_truth):
    out_logs = Path(out_logs)
    out_logs.mkdir(parents=True, exist_ok=True)
    events = generate()
    files = {name: [] for name in CLOCKS}
    truth = []
    for t, _, service, _, text in events:
        files[service].append(render(service, t, text))
        moment = START + timedelta(microseconds=round(t * 1e6))
        truth.append((service, len(files[service]), moment.strftime("%Y-%m-%dT%H:%M:%S.%fZ")))
    names = {"gateway": "gateway.log", "orders": "orders.jsonl", "payments": "payments.log", "inventory": "inventory.log"}
    for service, lines in files.items():
        (out_logs / names[service]).write_text("\n".join(lines) + "\n")
    with gzip.open(out_truth, "wt", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["service", "line", "timestamp"])
        writer.writerows(truth)
    print({service: len(lines) for service, lines in files.items()})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
