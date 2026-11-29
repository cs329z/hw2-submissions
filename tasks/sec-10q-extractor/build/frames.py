"""Find companies whose recent 10-Q (calendar Q3 2026) reports every field we need."""
import json, time, urllib.request, sys
UA = {"User-Agent": "course-research research@example.com"}
def get(url):
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except Exception as e:
            time.sleep(2)
    raise RuntimeError(url)
base = "https://data.sec.gov/api/xbrl/frames/us-gaap/{}/{}/{}.json"
need = {
    "OperatingIncomeLoss": ("USD", "CY2026Q3"),
    "NetIncomeLoss": ("USD", "CY2026Q3"),
    "EarningsPerShareDiluted": ("USD-per-shares", "CY2026Q3"),
    "WeightedAverageNumberOfDilutedSharesOutstanding": ("shares", "CY2026Q3"),
    "Assets": ("USD", "CY2026Q3I"),
    "StockholdersEquity": ("USD", "CY2026Q3I"),
    "CashAndCashEquivalentsAtCarryingValue": ("USD", "CY2026Q3I"),
}
rev = {}
for tag in ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"]:
    for d in get(base.format(tag, "USD", "CY2026Q3"))["data"]:
        rev.setdefault(d["cik"], d)
sets = {}
for tag, (u, fr) in need.items():
    sets[tag] = {d["cik"]: d for d in get(base.format(tag, u, fr))["data"]}
    time.sleep(0.3)
ciks = set(rev)
for s in sets.values():
    ciks &= set(s)
out = []
for c in ciks:
    d = sets["Assets"][c]
    out.append({"cik": c, "name": d["entityName"], "accn": d["accn"], "assets": d["val"], "rev": rev[c]["val"]})
json.dump(out, open(sys.argv[1], "w"), indent=0)
print(len(out), "companies with all fields")
