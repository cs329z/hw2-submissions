"""Extract iXBRL facts (non-dimensional) with their periods from an inline XBRL filing."""
import json, sys
from bs4 import BeautifulSoup

def facts(path):
    soup = BeautifulSoup(open(path, encoding="utf-8", errors="replace").read(), "lxml-xml")
    ctx = {}
    for c in soup.find_all("context"):
        dims = c.find("segment") is not None
        p = c.find("period")
        if p.find("instant"):
            per = ("I", p.find("instant").text.strip())
        else:
            per = ("D", p.find("startDate").text.strip(), p.find("endDate").text.strip())
        ctx[c["id"]] = (per, dims)
    out = []
    for f in soup.find_all("nonFraction"):
        per, dims = ctx[f["contextRef"]]
        txt = f.get_text().strip().replace(",", "")
        if f.get("format", "").endswith("fixed-zero") or txt in ("-", "—", ""):
            v = 0.0
        else:
            try:
                float(txt)
            except ValueError:
                continue  # numbers written as words ("two"); skip
            v = float(txt) * 10 ** int(f.get("scale", "0"))
        if f.get("sign") == "-":
            v = -v
        out.append({"name": f["name"], "period": per, "dims": dims, "value": v, "text": f.get_text().strip()})
    return out

if __name__ == "__main__":
    fs = facts(sys.argv[1])
    json.dump(fs, open(sys.argv[2], "w"), indent=0)
    nd = [f for f in fs if not f["dims"]]
    print(len(fs), "facts;", len(nd), "non-dimensional;", len({f['name'] for f in nd}), "distinct concepts")
