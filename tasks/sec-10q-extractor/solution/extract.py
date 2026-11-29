#!/usr/bin/env python3
"""Extract headline figures from a 10-Q HTML filing (no XBRL tags).

Usage: python3 extract.py FILING.htm   -> prints one JSON object to stdout.
"""
import datetime as dt
import json
import re
import sys

from lxml import html as lhtml

EQUITY = [r"^total [^|]*(stockholders|shareholders|shareowners)'? ?(equity|deficit|\(deficit\))[^|]*excluding non-?controlling",
          r"^total equity attributable to (?!non-?controlling)",
          r"^(total )?equity attributable to (the )?(stockholders|shareholders|shareowners|owners) of",
          r"^total (?!stockholders|shareholders|shareowners)[^|]*(stockholders|shareholders|shareowners)'? ?(equity|deficit|\(deficit\))",
          r"^total (stockholders|shareholders|shareowners)'? ?(equity|deficit|\(deficit\))"]
FIELDS = ["period_end", "revenue", "operating_income", "net_income", "eps_diluted", "diluted_shares",
          "total_assets", "cash_and_equivalents", "stockholders_equity", "operating_cash_flow_ytd"]
MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                          "august", "september", "october", "november", "december"])}
NUM_RE = re.compile(r"^\(?-?\$?\s*\(?\d[\d,]*(\.\d+)?\)?%?$")


def clean(s):
    s = s.replace("\xa0", " ").replace("​", "").replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", s).strip()


def parse_num(cells):
    """Join cell fragments like ['$', '(1,234', ')'] into one float, or None."""
    s = "".join(cells).replace("$", "").replace(" ", "")
    if s in ("—", "-", "–", "——", "−"):
        return 0.0
    neg = s.startswith("(") or s.startswith("-") or s.startswith("−")
    s = s.strip("()-−%")
    if not re.fullmatch(r"\d[\d,]*(\.\d+)?|\.\d+", s):
        return None
    v = float(s.replace(",", ""))
    return -v if neg else v


def table_rows(tbl):
    """Return [(label, [values...], [raw value strings])] for each row of a table."""
    rows = []
    for tr in tbl.iter("tr"):
        cells = [clean(td.text_content()) for td in tr if td.tag in ("td", "th")]
        cells = [c for c in cells if c]
        if not cells:
            continue
        label, vals, raws, buf = None, [], [], []
        for c in cells:
            if label is None and not re.fullmatch(r"[\$\(\)\-—–−\d,.\s%]+", c):
                label = c
                continue
            if label is None and re.fullmatch(r"[\$\(\)\s]*", c):
                continue
            if c in ("$", "(", ""):
                buf.append(c)
                continue
            if c in (")", "%", ")%") and raws:
                if c.startswith(")") and not raws[-1].startswith("("):
                    pass
                if c.startswith(")") and vals and vals[-1] > 0 and not raws[-1].startswith("("):
                    vals[-1] = -vals[-1]
                continue
            v = parse_num(buf + [c])
            buf = []
            if v is not None:
                vals.append(v)
                raws.append(c)
        if label is None and vals and rows and not rows[-1][1] and rows[-1][0]:
            label = rows.pop()[0]
        rows.append((label or "", vals, raws))
    return rows


def year_order(tbl):
    """Years in the column headers, left to right (e.g. [2026, 2025, 2026, 2025])."""
    for tr in list(tbl.iter("tr"))[:8]:
        txt = " ".join(clean(td.text_content()) for td in tr if td.tag in ("td", "th"))
        ys = [int(y) for y in re.findall(r"(?<!\d)(20\d\d)(?!\d)", txt)]
        if len(ys) >= 2:
            return ys
    return []


def low(s):
    return s.lower()


def find_row(rows, patterns, exclude=(), need_vals=True):
    for pat in patterns:
        for label, vals, raws in rows:
            l = low(label)
            if re.search(pat, l) and not any(re.search(e, l) for e in exclude) and (vals or not need_vals):
                return label, vals, raws
    return None


UNIT_RE = re.compile(r"(?:in|\$) ?(thousands|millions|billions)|(thousands|millions|billions) of (?:u\.s\. )?dollars|"
                     r"\((thousands|millions|billions)\b|in (000)'?s|\((000)'?s\)|\$000'?s", re.I)
UNIT = {"thousands": 1e3, "millions": 1e6, "billions": 1e9, "000": 1e3}


def scale_of(before, header):
    """Pick the units note closest to the table: the last one before it, else the first in its header."""
    def ok(m):
        src = m.string
        open_ = src.rfind("(", 0, m.start())
        return open_ == -1 or "except" not in src[open_:m.start()].lower() or src.rfind(")", 0, m.start()) > open_
    cands = [(len(before) - m.end(), m) for m in UNIT_RE.finditer(before) if ok(m)]
    cands += [(m.start(), m) for m in UNIT_RE.finditer(header) if ok(m)]
    if not cands:
        return 1.0, 1.0
    m = min(cands, key=lambda x: x[0])[1]
    word = next(g for g in m.groups() if g).lower()
    money = shares = UNIT[word]
    # Text of the note itself, e.g. "(In thousands, except share and per share data)".
    src = m.string
    note = src[m.start(): src.find(")", m.end()) + 1 if src.find(")", m.end()) != -1 else m.end() + 80][:160].lower()
    if "except" in note:
        rest = re.sub(r"per[- ]share", "", note.split("except", 1)[1])
        if re.search(r"\bshares?\b", rest):
            shares = 1.0
    m2 = re.search(r"shares (?:are )?in (thousands|millions)|(thousands|millions) of shares", note)
    if m2:
        shares = UNIT[next(g for g in m2.groups() if g)]
    return money, shares


def period_end(text):
    m = re.search(r"quarterly period ended:?\s*([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", text, re.I)
    if not m:
        return None
    return dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))).isoformat()


SHARES_HDR = re.compile(r"weighted|shares outstanding|number of (common |ordinary )?shares|shares used|average (common )?shares|"
                        r"shares of common stock|denominator")
EPS_HDR = re.compile(r"per (basic |diluted |basic and diluted )?(common |ordinary )?share|\) per |earnings \(loss\) per|(loss|income|earnings) per|\beps\b")


def diluted_rows(rows, shares_scale):
    """Return (diluted EPS, diluted weighted-average shares) from the rows of one table."""
    eps = sh = None
    section = None
    sec_scale = shares_scale
    for l, v, raw in rows:
        ll = low(l)
        kind = "shares" if SHARES_HDR.search(ll) else "eps" if EPS_HDR.search(ll) else None
        is_dil = "diluted" in ll and v
        if is_dil and re.search(r"net (income|loss|earnings)|attributable|adjust|effect of|dilutive (securities|shares)", ll) and not kind:
            continue
        if is_dil and re.search(r"^(effect|add|dilutive effect|plus)", ll):
            continue
        if not is_dil:
            if kind:
                section = kind
                sec_scale = row_scale(ll, shares_scale)
            continue
        k = kind or section
        if k is None:
            k = "eps" if "." in raw[0] and abs(v[0]) < 1000 else "shares"
        if k == "eps" and eps is None:
            eps = v[0]
        elif k == "shares" and sh is None:
            sh = v[0] * row_scale(ll, sec_scale)
    if sh is None:
        w = [(l, v) for l, v, raw in rows if v and SHARES_HDR.search(low(l)) and "basic" not in low(l).replace("basic and diluted", "")]
        if len(w) == 1:
            sh = w[0][1][0] * row_scale(low(w[0][0]), shares_scale)
    return eps, sh


def row_scale(label, default):
    m = re.search(r"\(?(?:in )?(thousands|millions|000'?s)\)?", label)
    if m and re.search(r"\((in )?(thousands|millions|000'?s)\)|in (thousands|millions)", label):
        return UNIT["000" if m.group(1).startswith("000") else m.group(1)]
    return default


NI = r"^net (income|loss|earnings|\(loss\)|\(income\)|\(loss\) income|income \(loss\))"


def net_income(rows, money):
    """Net income attributable to the company: after non-controlling interests, before preferred items."""
    labels = [low(l) for l, v, _ in rows]
    nci = next((i for i, l in enumerate(labels) if re.search(r"non-?controlling|minority", l) and rows[i][1]), None)
    if nci is not None:
        for l, v, _ in rows[nci + 1:]:
            ll = low(l)
            if v and re.search(NI, ll) and "attributable" in ll and not re.search(r"non-?controlling|per share|preferred", ll):
                return v[0] * money
    r = find_row(rows, [NI + r"( \((loss|income)\))?(:)?$", NI + r"[^|]*attributable to (?!non-?controlling|common|ordinary|class)", NI],
                 exclude=[r"per (common )?share", r"non-?controlling", r"comprehensive", r"before", r"continuing",
                          r"discontinued", r"redeemable", r"margin", r"common|ordinary|class [a-z]\b"])
    if r is None:
        r = find_row(rows, [NI + r"[^|]*and comprehensive (income|loss)"], exclude=[r"per (common )?share"])
    return r[1][0] * money if r else None


DOC_SHARE_SCALE = [1.0]


def triplet_shares(info, eps):
    """EPS notes often show (net income, shares, per-share amount) side by side: find shares from that identity."""
    for t, rows, labels, ctx in info:
        money, shares_scale = scale_of(*ctx)
        for l, v, raw in rows:
            if "diluted" not in low(l) or len(v) < 3:
                continue
            for i in range(len(v) - 2):
                a_, b_, c_ = v[i:i + 3]
                if b_ and abs(c_ - eps) < 0.006 and abs(a_ / b_ - c_) <= 0.006:
                    return b_ * shares_scale
    for t, rows, labels, ctx in info:
        if "diluted" not in clean(t.text_content()).lower():
            continue
        shares_scale = scale_of(*ctx)[1]
        if shares_scale == 1.0:
            shares_scale = DOC_SHARE_SCALE[0]
        for l, v, raw in rows:
            if SHARES_HDR.search(low(l)) and len(v) >= 3 and v[1] < v[0] and abs(v[0] + v[1] - v[2]) <= 0.0011 * v[2]:
                return v[2] * row_scale(low(l), shares_scale)
    return None


def main(path):
    doc = lhtml.fromstring(open(path, "rb").read())
    for bad in doc.xpath("//script|//style"):
        bad.drop_tree()
    full = clean(doc.text_content())
    out = {f: None for f in FIELDS}
    out["period_end"] = period_end(full)
    m = re.search(r"shares (?:are )?in (thousands|millions)|and shares in (thousands|millions)", full, re.I)
    if m:
        DOC_SHARE_SCALE[0] = UNIT[next(g for g in m.groups() if g).lower()]

    tables = [t for t in doc.xpath("//table") if not t.xpath("ancestor::table")]
    for i, t in enumerate(tables):
        mk = lhtml.Element("span")
        mk.text = f" @@T{i}@@ "
        t.addprevious(mk)
    stream = clean(doc.text_content())
    info = []
    for i, t in enumerate(tables):
        rows = table_rows(t)
        labels = " | ".join(low(r[0]) for r in rows if r[1])
        if not labels:
            continue
        pos = stream.find(f"@@T{i}@@")
        before = re.sub(r"@@T\d+@@", " ", stream[max(0, pos - 700):pos])
        header = re.sub(r"@@T\d+@@", " ", stream[pos:pos + 400])
        all_labels = " | ".join(low(r[0]) for r in rows)
        info.append((t, rows, all_labels, (before, header)))

    year = int(out["period_end"][:4]) if out["period_end"] else None

    def col_rows(t, rows):
        ys = year_order(t)
        col = ys.index(year) if year in ys else 0
        return [(l, v[col:] if len(v) > col else v, raw[col:] if len(raw) > col else raw) for l, v, raw in rows]

    def first_table(pred, with_index=False):
        for k, (t, rows, labels, ctx) in enumerate(info):
            if pred(labels):
                return (col_rows(t, rows), ctx, k) if with_index else (col_rows(t, rows), ctx)
        return (None, None, None) if with_index else (None, None)

    # Income statement
    inc, ictx = first_table(lambda l: re.search(r"diluted", l) and re.search(r"net (income|loss|earnings)|net \(loss\)", l)
                            and re.search(r"revenue|sales", l))
    if inc:
        money, shares = scale_of(*ictx)
        r = find_row(inc, [r"^total (net )?(operating )?revenues?\b", r"^total net sales", r"^total revenues?,? net",
                           r"^(net )?revenues?(, net)?:?$", r"^net sales$", r"^net revenues?$", r"^total sales",
                           r"^sales$", r"^revenues?$", r"^(total )?operating revenues?", r"^net sales and revenues?",
                           r"revenue"], exclude=[r"cost of", r"deferred", r"per share"])
        if r:
            out["revenue"] = r[1][0] * money
        r = find_row(inc, [r"^(total )?operating (income|loss|profit|\(loss\)|\(income\))",
                           r"^(\(loss\) )?(income|loss|profit)( \(loss\))? from operations",
                           r"^(\(loss\) |\(income\) )?(income|loss)( \((loss|income)\))? from operations",
                           r"^operating (income|loss)"], exclude=[r"other", r"non-?operating", r"before", r"per share", r"discontinued", r"margin"])
        if r:
            out["operating_income"] = r[1][0] * money
        out["net_income"] = net_income(inc, money)
        out["eps_diluted"], out["diluted_shares"] = diluted_rows(inc, shares)
    if out["diluted_shares"] is None:
        # Some filers show diluted shares only in the EPS note; take the first table that has them.
        for t, rows, labels, ctx in info:
            if "diluted" in labels and re.search(r"weighted|shares", labels):
                _, sh = diluted_rows(rows, scale_of(*ctx)[1])
                if sh is not None:
                    out["diluted_shares"] = sh
                    break
    if out["diluted_shares"] is None and out["eps_diluted"]:
        out["diluted_shares"] = triplet_shares(info, out["eps_diluted"])

    # Balance sheet
    bal, bctx, bidx = first_table(lambda l: re.search(r"(^|\| )total assets", l) and re.search(r"cash|current assets", l), True)
    if bal:
        money, _ = scale_of(*bctx)
        r = find_row(bal, [r"^total assets"])
        if r:
            out["total_assets"] = r[1][0] * money
        r = find_row(bal, [r"^cash and cash equivalents$", r"^cash and cash equivalents", r"^cash and equivalents", r"^cash$"],
                     exclude=[r"restricted"])
        if r:
            out["cash_and_equivalents"] = r[1][0] * money
        # Equity may sit in the next table when the balance sheet breaks across pages.
        for k in range(bidx, min(bidx + 3, len(info))):
            rows_k = bal if k == bidx else col_rows(info[k][0], info[k][1])
            r = find_row(rows_k, EQUITY, exclude=[r"liabilities", r"including non-?controlling", r"^total equity$"]) or \
                find_row(rows_k, [r"^total (stockholders'?|shareholders'?|shareowners'?) ?(equity|deficit)", r"^total (equity|deficit)( \(deficit\))?$"],
                         exclude=[r"liabilities"])
            if r:
                out["stockholders_equity"] = r[1][0] * money
                break

    cf, cctx = first_table(lambda l: re.search(r"operating activities", l) and re.search(r"investing activities", l))
    if cf:
        money, _ = scale_of(*cctx)
        r = find_row(cf, [r"^net cash (provided by|used in|from|\(used in\)|provided|generated)[^|]*operating activities",
                          r"^net cash (provided by|used in|from|\(used in\)|provided|generated)[^|]*operations",
                          r"operating activities"], exclude=[r"adjustments", r"discontinued", r"^cash flows? (from|used)"])
        if r:
            out["operating_cash_flow_ytd"] = r[1][0] * money
    return out


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1])))
