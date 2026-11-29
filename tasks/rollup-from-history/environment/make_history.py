# Writes order logs for N nights:  make_history.py SEED NIGHTS OUTDIR [later]
# The image build runs "1 60" for the nights the agent sees. "2 12 later" made the held-out nights in tests/:
# later nights add customers, products and typos that the first 60 never had, of the same kinds.
import random
import sys

seed, nights, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
rng = random.Random(seed)
pick = rng.choice

CUSTOMERS = ["acme", "globex", "initech", "umbrella", "hooli", "wonka", "stark", "wayne", "cyberdyne", "tyrell", "soylent",
             "oscorp", "aperture", "black-mesa", "vandelay", "dunder-mifflin", "pied-piper", "bluth", "sterling-cooper",
             "oceanic", "weyland", "nakatomi", "gringotts", "duff", "planet-express", "momcorp", "virtucon", "abstergo",
             "monarch", "encom", "international-business-machines-corporation", "international-business-machines-of-europe",
             "consolidated-amalgamated-holdings-ltd", "consolidated-amalgamated-holdings-gmbh"]
SKUS = ["WIDGET-A", "WIDGET-B", "WIDGETS-XL", "GADGET-X", "GADGET-Y", "CABLE-2M", "CABLE-5M", "SEAL-KIT", "PUMP", "PUMP-HD-2",
        "VALVE-9", "BOLT-M8", "NUT-M8", "HYDRAULIC-PRESS", "HYDRAULICS", "TURBINE", "REACTOR-7"]
PRICES = [0.08, 0.12, 2.5, 3.1, 4.25, 9.99, 12.4, 57.3, 99.5, 149.5, 418.75, 1299.0, 4999.99]
ODD_SKUS = ["widget-a", "-X", "A-B-C", "12345678", "AB-", "#17"]
ODD_QTY = ["12pcs", "1,200", "N/A", "2e3", "+5", ".5", "8.", "-", "4x", "1_000", "-3", "-12", "0", "2.5", "0.5", "100000", "3000000", "007"]
ODD_PRICES = ["$19.99", "19.99USD", "1.5.2", "N/A", "-2.5", "0.000012", "411522.5", "2147483647", "33333.335", "12345.67", ".25", "1e3"]
ODD_DATES = ["2026-1-5", "2026-01-05T08:30", "11/05/2026", "20261105", "2026-13-01", "2026-02-30", "2026-00-10", "N/A",
             "+026-07-04", "2100-03-01", "1999-12-31", "2024-02-29", "2026-05-00", "2026-03-45"]
STATUS = ["shipped"] * 7 + ["returned"] * 2 + ["Returned", "returned.", "pending"]
WORDS = ["expedite", "call", "customer", "before", "delivery", "dock", "7", "fragile", "po-4471", "see", "ticket", "12",
         "gift-wrap", "2", "pallets", "returned", "left", "at", "gate", "3.5"]
if len(sys.argv) > 4:
    CUSTOMERS += ["zorg", "octan", "buynlarge", "yoyodyne", "massive-dynamic", "intergalactic-banking-clan-of-the-outer-rim",
                  "intergalactic-banking-clan-of-the-inner-core"]
    SKUS += ["SENSOR-3", "MOTOR", "GASKET-KIT", "THERMOSTAT-2"]
    ODD_SKUS += ["sensor-x", "-Y", "X-Y-Z", "87654321", "CD-"]
    ODD_QTY += ["15pcs", "3,500", "2_500", "1e2", "+7", ".25", "6.", "n/a", "--", "-7", "0.25", "250000", "9x"]
    ODD_PRICES += ["$5.00", "5.00EUR", "2.5.1", "-1.25", "0.000034", "77777.775", ".75", "2e2"]
    ODD_DATES += ["2026-3-9", "2026-06-15T23:59", "06/15/2026", "20260615", "2026-14-01", "2026-04-31", "2026-00-20", "n/a",
                  "+026-08-09", "2099-12-31", "1987-06-05", "2028-02-29", "2026-09-00", "2026-10-45"]
    STATUS += ["RETURNED", "returned,"]
    WORDS += ["urgent", "backorder", "5"]
KINDS = ["crlf", "many-products", "empty", "mostly-junk", "no-final-newline"]  # the first nights are one of each

for night in range(1, nights + 1):
    kind = KINDS[night - 1] if night <= len(KINDS) else pick(["plain"] * 8 + ["crlf", "crlf", "many-products", "no-final-newline"])
    day = "2026-%02d-%02d" % (rng.randint(1, 12), rng.randint(1, 28))
    lines = ["# date customer sku qty unit_price status"] if kind != "empty" and rng.random() < 0.5 else []
    for _ in range({"empty": 0, "many-products": rng.randint(140, 180)}.get(kind, rng.randint(25, 70))):
        if rng.random() < (0.7 if kind == "mostly-junk" else 0.06):  # a line that is not an order
            lines.append(pick(["", "   ", "\t", "# " + " ".join(rng.sample(WORDS, 4)), "# " + " ".join(pick(WORDS) for _ in range(55)),
                               " # corrected by ops, see ticket %d for the details" % rng.randint(1000, 9999),
                               "void " + day, "%s %s %s 5 9.99" % (day, pick(CUSTOMERS), pick(SKUS))]))
            continue
        name = pick(CUSTOMERS)
        if kind == "many-products":
            sku = "P%02d-%s" % (rng.randint(1, 80), pick("ABC"))
        else:
            sku = pick(ODD_SKUS) if rng.random() < 0.06 else pick(SKUS)
        f = [pick(ODD_DATES) if rng.random() < 0.06 else day,
             pick([name, name, name.upper(), name.capitalize()]),
             sku,
             pick(ODD_QTY) if rng.random() < 0.08 else str(rng.randint(1, 40)),
             pick(ODD_PRICES) if rng.random() < 0.08 else "%.2f" % pick(PRICES),
             pick(STATUS)]
        r = rng.random()
        if r < 0.05:
            f += rng.sample(WORDS, rng.randint(1, 3))  # a short note
        elif r < 0.08:
            f += [pick(WORDS) for _ in range(rng.randint(40, 60))]  # a note that makes the line very long
        lines.append(pick([" ", " ", " ", "  ", "\t", "   "]).join(f) if rng.random() < 0.9 else "  " + " ".join(f) + "  ")
    eol = "\r\n" if kind == "crlf" else "\n"
    text = eol.join(lines) + (eol if lines and kind != "no-final-newline" else "")
    open("%s/night-%02d.txt" % (out, night), "w", newline="").write(text)
