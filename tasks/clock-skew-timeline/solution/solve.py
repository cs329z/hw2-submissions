import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

LOGS = Path(sys.argv[1] if len(sys.argv) > 1 else "/app/logs")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/app/timeline.csv")
CHICAGO = ZoneInfo("America/Chicago")


def parse_gateway(line):
    stamp, text = line.split(" INFO gateway ", 1)
    return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc).timestamp(), text


def parse_orders(line):
    record = json.loads(line)
    return float(record["ts"]), record["msg"]


def parse_payments(line):
    stamp, text = line.split(" pay-host-3 payments[2231]: ", 1)
    moment = datetime.strptime("2026 " + stamp, "%Y %b %d %H:%M:%S.%f").replace(tzinfo=CHICAGO)
    return moment.timestamp(), text


def parse_inventory(line):
    match = re.match(r'\S+ - - \[(.+?)\] "(.*)" \d+ -$', line)
    moment = datetime.strptime(match.group(1), "%d/%b/%Y:%H:%M:%S.%f %z")
    return moment.timestamp(), match.group(2)


FILES = {
    "gateway": ("gateway.log", parse_gateway),
    "orders": ("orders.jsonl", parse_orders),
    "payments": ("payments.log", parse_payments),
    "inventory": ("inventory.log", parse_inventory),
}


def load():
    logs = {}
    for service, (name, parser) in FILES.items():
        logs[service] = [parser(line) for line in (LOGS / name).read_text().splitlines() if line.strip()]
    return logs


def index(entries, pattern):
    found = {}
    for number, (stamp, text) in enumerate(entries):
        match = re.search(pattern, text)
        if match:
            found[match.group(1)] = (number, stamp)
    return found


def fit(forward, backward, origin):
    def margin(slope):
        upper = min(y - slope * (x - origin) for x, y in forward)
        lower = max(y - slope * (x - origin) for x, y in backward)
        return (upper - lower) / 2, (upper + lower) / 2

    low, high = 1 - 5e-4, 1 + 5e-4
    ratio = (5 ** 0.5 - 1) / 2
    a = high - ratio * (high - low)
    b = low + ratio * (high - low)
    fa, fb = margin(a)[0], margin(b)[0]
    for _ in range(200):
        if fa < fb:
            low, a, fa = a, b, fb
            b = low + ratio * (high - low)
            fb = margin(b)[0]
        else:
            high, b, fb = b, a, fa
            a = high - ratio * (high - low)
            fa = margin(a)[0]
    slope = (low + high) / 2
    width, intercept = margin(slope)
    return slope, intercept, width


def main():
    logs = load()
    gateway = logs["gateway"]
    origin = gateway[0][0]
    results = {"gateway": [stamp for stamp, _ in gateway]}
    for service in ("orders", "payments", "inventory"):
        entries = logs[service]
        sent = index(gateway, rf"rpc send id=(\S+) to={service}$")
        got = index(gateway, rf"rpc reply id=(\S+) from={service}$")
        recv = index(entries, r"rpc recv id=(\S+) from=gateway$")
        reply = index(entries, r"rpc reply id=(\S+) to=gateway$")
        cuts = [n for n, (_, text) in enumerate(entries) if "step time by" in text]
        bounds = [0] + cuts + [len(entries)]
        mapped = [None] * len(entries)
        for start, end in zip(bounds, bounds[1:]):
            forward = [(sent[r][1], recv[r][1]) for r in recv if r in sent and start <= recv[r][0] < end]
            backward = [(got[r][1], reply[r][1]) for r in reply if r in got and start <= reply[r][0] < end]
            slope, intercept, width = fit(forward, backward, origin)
            print(service, start, end, f"slope-1={slope - 1:.3e}", f"band={2 * width * 1e3:.3f}ms", file=sys.stderr)
            for n in range(start, end):
                mapped[n] = origin + (entries[n][0] - intercept) / slope
        results[service] = mapped
    with OUT.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["service", "line", "timestamp"])
        for service, stamps in results.items():
            for n, stamp in enumerate(stamps, start=1):
                moment = datetime.fromtimestamp(round(stamp * 1e6) / 1e6, tz=timezone.utc)
                writer.writerow([service, n, moment.strftime("%Y-%m-%dT%H:%M:%S.%fZ")])


if __name__ == "__main__":
    main()
