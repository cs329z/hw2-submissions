"""Sample candidates, keep recent non-financial 10-Qs, record primary document URLs."""
import json, random, time, urllib.request, sys
UA = {"User-Agent": "course-research research@example.com"}
def get(url):
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except Exception:
            time.sleep(2)
    return None
cands = json.load(open(sys.argv[1]))
random.seed(329)
random.shuffle(cands)
keep = []
for c in cands[:260]:
    s = get(f"https://data.sec.gov/submissions/CIK{c['cik']:010d}.json")
    time.sleep(0.15)
    if not s:
        continue
    sic = int(s.get("sic") or 0)
    if 6000 <= sic < 7000 or sic == 0:
        continue
    r = s["filings"]["recent"]
    for i, a in enumerate(r["accessionNumber"]):
        if a == c["accn"]:
            if r["form"][i] == "10-Q" and r["filingDate"][i] >= "2026-10-15" and r["isInlineXBRL"][i]:
                keep.append({**c, "sic": sic, "sicDesc": s.get("sicDescription"), "ticker": (s.get("tickers") or [""])[0],
                             "filed": r["filingDate"][i], "period": r["reportDate"][i],
                             "url": f"https://www.sec.gov/Archives/edgar/data/{c['cik']}/{a.replace('-', '')}/{r['primaryDocument'][i]}"})
            break
json.dump(keep, open(sys.argv[2], "w"), indent=0)
print(len(keep), "kept")
