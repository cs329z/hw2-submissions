"""Build the answer key for one inline-XBRL 10-Q from the company's own tags.

Returns None (with a reason) when any field is missing, hidden, or ambiguous."""
import json, sys, os, datetime as dt
from bs4 import BeautifulSoup

FIELDS = ["period_end", "revenue", "operating_income", "net_income", "eps_diluted", "diluted_shares",
          "total_assets", "cash_and_equivalents", "stockholders_equity", "operating_cash_flow_ytd"]
DUR_Q = {"revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"],
         "operating_income": ["OperatingIncomeLoss"], "net_income": ["NetIncomeLoss"],
         "eps_diluted": ["EarningsPerShareDiluted"],
         "diluted_shares": ["WeightedAverageNumberOfDilutedSharesOutstanding"]}
INST = {"total_assets": ["Assets"], "cash_and_equivalents": ["CashAndCashEquivalentsAtCarryingValue"],
        "stockholders_equity": ["StockholdersEquity"]}
YTD = {"operating_cash_flow_ytd": ["NetCashProvidedByUsedInOperatingActivities"]}

def d(s): return dt.date.fromisoformat(s.strip())

def truth(path):
    soup = BeautifulSoup(open(path, encoding="utf-8", errors="replace").read(), "lxml-xml")
    ctx = {}
    for c in soup.find_all("context"):
        p = c.find("period")
        per = ("I", d(p.find("instant").text)) if p.find("instant") else ("D", d(p.find("startDate").text), d(p.find("endDate").text))
        ctx[c["id"]] = (per, c.find("segment") is not None)
    pe_fact = soup.find("nonNumeric", attrs={"name": "dei:DocumentPeriodEndDate"})
    if pe_fact is None:
        return None, "no DocumentPeriodEndDate"
    per = ctx[pe_fact["contextRef"]][0]
    pend = per[-1]
    facts = {}
    for f in soup.find_all("nonFraction"):
        per, dims = ctx[f["contextRef"]]
        if dims:
            continue
        name = f["name"].split(":", 1)[1] if f["name"].startswith("us-gaap:") else None
        if not name:
            continue
        hidden = f.find_parent("hidden") is not None
        txt = f.get_text().strip().replace(",", "")
        if f.get("format", "").endswith(("fixed-zero", "zerodash")) or txt in ("-", "—", "–", ""):
            v = 0.0
        else:
            try:
                v = float(txt) * 10 ** int(f.get("scale", "0"))
            except ValueError:
                continue
        if f.get("sign") == "-":
            v = -v
        dec = f.get("decimals", "INF")
        dec = 99 if dec == "INF" else int(dec)
        facts.setdefault(name, []).append((per, v, dec, hidden))
    out = {"period_end": pend.isoformat()}
    tol = {}
    def pick(field, names, test):
        for n in names:
            cands = [(v, dec, h) for per, v, dec, h in facts.get(n, []) if test(per)]
            if cands:
                if field == "operating_cash_flow_ytd":
                    pass
                best = max(dec for _, dec, _ in cands)
                vals = {round(v, 6) for v, dec, _ in cands if dec == best}
                if len(vals) != 1:
                    return f"{field}: conflicting {n} values {vals}"
                if all(h for _, dec, h in cands if dec == best):
                    return f"{field}: only in hidden facts"
                out[field] = vals.pop()
                tol[field] = 0.5 * 10 ** (-best) if best < 99 else 0.0
                return None
        return f"{field}: missing"
    qd = lambda per: per[0] == "D" and per[2] == pend and 80 <= (per[2] - per[1]).days <= 100
    for f, names in DUR_Q.items():
        if f == "revenue":
            a = {round(v) for per, v, dec, h in facts.get("Revenues", []) if qd(per)}
            b = {round(v) for per, v, dec, h in facts.get(names[1], []) if qd(per)}
            if a and b and not (a & b):
                return None, f"revenue: Revenues {a} vs RFC {b}"
        err = pick(f, names, qd)
        if err:
            return None, err
    for f, names in INST.items():
        err = pick(f, names, lambda per: per[0] == "I" and per[1] == pend)
        if err:
            return None, err
    ytd_durs = sorted({(per[2] - per[1]).days for per, *_ in facts.get(YTD["operating_cash_flow_ytd"][0], [])
                       if per[0] == "D" and per[2] == pend})
    if not ytd_durs:
        return None, "ocf missing"
    longest = ytd_durs[-1]
    err = pick("operating_cash_flow_ytd", YTD["operating_cash_flow_ytd"],
               lambda per: per[0] == "D" and per[2] == pend and (per[2] - per[1]).days == longest)
    if err:
        return None, err
    return {"values": out, "tolerance": tol}, None

if __name__ == "__main__":
    res = {}
    for fn in sorted(os.listdir(sys.argv[1])):
        t, err = truth(os.path.join(sys.argv[1], fn))
        if err:
            print(fn, "REJECT", err)
        else:
            res[fn] = t
    json.dump(res, open(sys.argv[2], "w"), indent=1)
    print(len(res), "accepted")
