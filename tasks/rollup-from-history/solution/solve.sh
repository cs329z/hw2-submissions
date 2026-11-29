#!/bin/bash
set -euo pipefail

cat > /app/rollup.py <<'PY'
import re
import sys
import zlib

DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "???"]
# commission in percent by SKU family, recovered from the history; any other family earns 1.5
RATES = {"WIDGET": 2.5, "WIDGETS": 3, "GADGET": 4, "CABLE": 1, "SEAL": 2, "PUMP": 3.5,
         "VALVE": 2.25, "BOLT": 0.5, "NUT": 0.75, "HYDRAUL": 5, "TURBINE": 6.5, "REACTOR": 8}


def num(s):
    # the old program read numbers by their longest numeric prefix ("12pcs" -> 12, "N/A" -> 0)
    m = re.match(r"[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?", s)
    return float(m.group()) if m else 0.0


def weekday(date):
    # year (up to 4 characters), month and day (up to 2 each), then the usual day-of-week formula
    # without checking that the day exists in that month; 7 means "not a date"
    m = re.match(r"([-+]\d{1,3}|\d{1,4})-([-+]\d|\d{1,2})-([-+]\d|\d{1,2})", date)
    y, month, d = map(int, m.groups()) if m else (0, 0, 0)
    if y < 1 or not 1 <= month <= 12 or not 1 <= d <= 31:
        return 7
    y -= month < 3
    return (y + y // 4 - y // 100 + y // 400 + [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4][month - 1] + d) % 7


customers = {}  # name -> (orders, total, biggest, commission), in the order names first appear
families = {}  # SKU family -> (units, revenue), in first-seen order, at most 64
day_orders, day_total = [0] * 8, [0.0] * 8
skipped = 0
data = open(sys.argv[1], newline="\n").read()  # newline="\n" keeps \r, which the old program treated as data
# the old program read at most 255 characters at a time, so a longer line arrives in pieces
for line in re.findall(r"[^\n]{0,254}\n|[^\n]{1,255}", data):
    f = re.findall(r"[^ \t\n]+", line)
    if line.startswith("#"):
        continue
    if len(f) < 6:
        skipped += 1
        continue
    qty = num(f[3])
    amount = qty * num(f[4])
    if f[5] == "returned":
        amount = -amount

    fam = f[2][:7].split("-")[0]  # the first 7 characters of the SKU, up to the first dash
    name = f[1][:31].upper()  # names are cut to 31 characters
    orders, total, biggest, commission = customers.get(name, (0, 0.0, 0.0, 0.0))
    customers[name] = (orders + 1, total + amount, max(biggest, qty), commission + amount * RATES.get(fam, 1.5) / 100)

    if fam in families or len(families) < 64:
        units, revenue = families.get(fam, (0.0, 0.0))
        families[fam] = (units + qty, revenue + amount)

    day = weekday(f[0])
    day_orders[day] += 1
    day_total[day] += amount

crc = 0
# biggest totals first; sorted() is stable, so equal totals stay in first-seen order
for name, (orders, total, biggest, commission) in sorted(customers.items(), key=lambda c: -c[1][1]):
    # modulus-11 check character: weights 2..7 from the right, then 11 minus the remainder
    weighted = sum(byte * (2 + i % 6) for i, byte in enumerate(reversed(name.encode())))
    check = "0123456789X0"[11 - weighted % 11]
    text = "%s-%s\t%d\t%g\t%g\t%g\t%.2f\n" % (name, check, orders, total, total / orders, biggest, commission)
    crc = zlib.crc32(text.encode(), crc)  # the trailer is a CRC-32 of the customer rows
    sys.stdout.write(text)
for fam, (units, revenue) in families.items():
    print("sku %s\t%.0f\t%.2f" % (fam, units, revenue))
for day in range(8):
    if day_orders[day]:
        print("%s\t%d\t%.2f" % (DAYS[day], day_orders[day], day_total[day]))
if skipped:
    print(skipped, "lines skipped")
print("%d customers, checksum %08x" % (len(customers), crc))
PY
