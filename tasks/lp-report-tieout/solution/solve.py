"""Reference solver. Reads only the input pack and the rules; never the answer key.

1. Applies tie-out-rules.md to get every correct figure: committee messages in
   the data room (code names via the register, adoption of a cited document,
   quoted lines ignored, snapshot and cutoff dates, withdrawals), restatements,
   pro forma, both bridges, the comparables cutoff.
2. Parses every figure in the deck and flags each one that does not round to
   the correct value.
3. Finds the source by recomputing the figure under each kind of mistake the
   rules' source list names, in the rules' order, and taking the first that
   reproduces the deck figure; otherwise the source follows the metric.
"""

from __future__ import annotations

import csv
import json
import os
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from openpyxl import load_workbook
from pptx import Presentation

PACK = Path(os.environ.get("PACK_DIR", "/app/lp_pack"))
OUT = Path(os.environ.get("OUTPUT_PATH", "/app/output/discrepancies.json"))
VAL_DATE, PRIOR_DATE = date(2026, 9, 30), date(2026, 6, 30)
COMMITTEE = "valuation.committee@alderridge.example"
METRIC_SOURCE = {
    **{m: "Investments" for m in ("cost", "realized", "fair_value", "moic", "pct_of_fv", "total_cost", "total_realized",
                                  "total_fair_value", "tvpi", "fv_share_usd", "fv_share_eur", "fv_share_gbp")},
    **{m: "Quarterly" for m in ("ltm_revenue", "ltm_ebitda_margin", "yoy_revenue_growth", "total_ltm_revenue",
                                "rb_start", "rb_segment", "rb_end")},
    "rb_fx": "FX", "vc_fx": "FX", "gross_irr": "FundCashFlows", "net_irr": "LPFlows", "vc_realized": "Realizations",
    "prior_fair_value": "Q2_2026_LP_Report.pptx", "prior_ltm_revenue": "Q2_2026_LP_Report.pptx",
    "prior_footnote": "Restatements",
}


def dp(metric):
    return {"comp_footnote": 0, "prior_footnote": 0, "moic": 2, "tvpi": 2}.get(metric, 1)


def rnd(x, d):
    return float(Decimal(repr(round(x, 9))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


def num(text):
    m = re.search(r"-?\d[\d,]*\.?\d*", text)
    return float(m.group().replace(",", "")) if m else None


def xirr(flows):
    flows = sorted(flows)
    t0 = flows[0][0]
    f = lambda r: sum(a / (1 + r) ** ((d - t0).days / 365.0) for d, a in flows)  # noqa: E731
    lo, hi = -0.9, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if f(lo) * f(mid) <= 0 else (mid, hi)
    return (lo + hi) / 2


# ------------------------------------------------------------------ inputs

def load():
    D = {}
    rules = (PACK / "tie-out-rules.md").read_text()
    D["cutoff"] = date.fromisoformat(re.search(r"Deck data cutoff: (\d{4}-\d\d-\d\d)", rules).group(1))
    wb = load_workbook(PACK / "Alder_Ridge_Fund_II_Model.xlsx", data_only=True)
    D["snapshot"] = date.fromisoformat(re.search(r"\d{4}-\d\d-\d\d", wb["Summary"]["A2"].value).group())
    D["fx"] = {r[0]: {"USD": 1.0, "EUR": r[1], "GBP": r[2]} for r in wb["FX"].iter_rows(min_row=2, values_only=True)}
    D["qs"] = list(D["fx"])
    D["inv"] = {r[0]: r for r in wb["Investments"].iter_rows(min_row=2, values_only=True)}
    D["names"] = list(D["inv"])
    D["ccy"] = {n: r[1] for n, r in D["inv"].items()}
    D["seg"] = {n: r[7] for n, r in D["inv"].items()}
    D["raw"] = {}
    for name, _c, q, rev, ebitda in wb["Quarterly"].iter_rows(min_row=2, values_only=True):
        D["raw"].setdefault(name, {})[q] = (rev, ebitda)
    D["restate"] = list(wb["Restatements"].iter_rows(min_row=2, values_only=True))
    D["proforma"] = list(wb["ProForma"].iter_rows(min_row=2, values_only=True))
    D["fx_end"] = {r[0]: {"USD": 1.0, "EUR": r[3], "GBP": r[4]} for r in wb["FX"].iter_rows(min_row=2, values_only=True)}
    D["vc"] = list(wb["ValueCreation"].iter_rows(min_row=2, values_only=True))
    D["real"] = list(wb["Realizations"].iter_rows(min_row=2, values_only=True))
    q2 = list(Presentation(PACK / "Q2_2026_LP_Report.pptx").slides)
    tab = lambda sl: [[cl.text for cl in r.cells] for r in next(sh for sh in sl.shapes if sh.has_table).table.rows][1:]  # noqa: E731
    D["q2_fv"] = {r[0]: num(r[1]) for r in tab(q2[0])}
    D["q2_ltm"] = {r[0]: num(r[1]) for r in tab(q2[1])}
    rows = lambda sh: [(date.fromisoformat(d), a) for d, _t, a in wb[sh].iter_rows(min_row=2, values_only=True)]  # noqa: E731
    D["gross_flows"], D["lp_flows"] = rows("FundCashFlows"), rows("LPFlows")
    with open(PACK / "comps_quarterly.csv") as fh:
        D["comps"] = list(csv.DictReader(fh))
    D["docs"] = {}
    for p in sorted((PACK / "dataroom").glob("DR-*.txt")):
        head, _, body = p.read_text().partition("\n\n")
        h = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
        lines = [ln for ln in body.splitlines() if not ln.lstrip().startswith(">")]
        D["docs"][p.stem] = {"from": h.get("From", ""), "date": date.fromisoformat(h["Date"]), "body": "\n".join(lines)}
    D["code"] = {}
    for doc in D["docs"].values():
        for code, company in re.findall(r"^\| (Project \w+) \| ([^|(]+?) \| Portfolio company \|", doc["body"], re.M):
            D["code"][code] = company.strip()
    return D


def committee_values(D, after_cutoff=False, non_committee=False, withdrawn_out=None):
    """{company: (fair value, DR id of the committee message in force)} after applying the rules."""
    msgs = sorted((d["date"], did, d["body"]) for did, d in D["docs"].items()
                  if d["from"] == COMMITTEE and d["date"] > D["snapshot"] and (after_cutoff or d["date"] <= D["cutoff"]))
    hist = {}
    for _d, did, body in msgs:
        ref = re.search(r"Reference: (VC-\d+)", body).group(1)
        for code, company in D["code"].items():
            for m in re.finditer(rf"withdraw the {code} revision in (VC-\d+)", body, re.I):
                if withdrawn_out is not None:
                    withdrawn_out.extend((company, e[1]) for e in hist.get(company, []) if e[0] == m.group(1))
                hist[company] = [e for e in hist.get(company, []) if e[0] != m.group(1)]
            for m in re.finditer(rf"{code}: fair value at 30-Sep-2026 (?:set at|revised to) "
                                 rf"(?:([\d.]+)|the amount approved by the board in (DR-\d+))", body):
                if m.group(1):
                    val = float(m.group(1))
                else:
                    cited = D["docs"][m.group(2)]["body"]
                    val = float(re.search(rf"{code} be carried at ([\d.]+)", cited).group(1))
                hist.setdefault(company, []).append((ref, val, did))
    out = {c: (h[-1][1], h[-1][2]) for c, h in hist.items() if h}
    if non_committee:
        for did, d in D["docs"].items():
            if d["from"] != COMMITTEE:
                for code, company in D["code"].items():
                    if m := re.search(rf"{code} should be closer to ([\d.]+)", d["body"]):
                        out[company] = (float(m.group(1)), did)
    return out


def fair_values(D, world):
    wb_fv = {n: r[5] for n, r in D["inv"].items()}
    if world == "workbook":
        return wb_fv
    if world == "prior":
        return {n: r[6] for n, r in D["inv"].items()}
    if world == "withdrawn":
        gone = []
        out = {**wb_fv, **{c: v for c, (v, _id) in committee_values(D, withdrawn_out=gone).items()}}
        out.update(dict(gone))
        return out
    kw = {"correct": {}, "after": {"after_cutoff": True}, "noncomm": {"non_committee": True}}[world]
    return {**wb_fv, **{c: v for c, (v, _id) in committee_values(D, **kw).items()}}


def compute(D, fv, restated=True, fx_one=False, nav_date=VAL_DATE, avg_for_spot=False):
    fx = {q: {k: (1.0 if fx_one else v) for k, v in r.items()} for q, r in D["fx"].items()}
    qs, names, inv, ccy = D["qs"], D["names"], D["inv"], D["ccy"]
    raw = {n: {q: list(v) for q, v in d.items()} for n, d in D["raw"].items()}
    if restated:
        for name, q, field, v in D["restate"]:
            raw[name][q][0 if field == "Revenue" else 1] = v
    usd = {n: {q: (v[0] * fx[q][ccy[n]], v[1] * fx[q][ccy[n]]) for q, v in d.items()} for n, d in raw.items()}
    c = {}
    tot_fv, tot_cost, tot_real = sum(fv.values()), sum(r[3] for r in inv.values()), sum(r[4] for r in inv.values())
    for n, r in inv.items():
        rev = sum(usd[n][q][0] for q in qs[1:])
        ebitda = sum(usd[n][q][1] for q in qs[1:])
        c[(n, "cost")], c[(n, "realized")], c[(n, "fair_value")] = r[3], r[4], fv[n]
        c[(n, "moic")] = (fv[n] + r[4]) / r[3]
        c[(n, "ltm_revenue")] = rev
        c[(n, "ltm_ebitda_margin")] = 100 * ebitda / rev
        c[(n, "yoy_revenue_growth")] = 100 * (usd[n][qs[4]][0] / usd[n][qs[0]][0] - 1)
        c[(n, "pct_of_fv")] = 100 * fv[n] / tot_fv
        c[(n, "_qoq")] = 100 * (usd[n][qs[4]][0] / usd[n][qs[3]][0] - 1)
        c[(n, "_q3_margin")] = 100 * usd[n][qs[4]][1] / usd[n][qs[4]][0]
    c[("Fund", "total_cost")], c[("Fund", "total_realized")], c[("Fund", "total_fair_value")] = tot_cost, tot_real, tot_fv
    c[("Fund", "total_ltm_revenue")] = sum(c[(n, "ltm_revenue")] for n in names)
    c[("Fund", "tvpi")] = (tot_fv + tot_real) / tot_cost
    for k in ("USD", "EUR", "GBP"):
        c[("Fund", f"fv_share_{k.lower()}")] = 100 * sum(fv[n] for n in names if ccy[n] == k) / tot_fv
    c[("Fund", "gross_irr")] = 100 * xirr(D["gross_flows"] + [(nav_date, tot_fv)])
    c[("Fund", "net_irr")] = 100 * xirr(D["lp_flows"] + [(VAL_DATE, 0.90 * tot_fv)])
    q2, q3 = qs[3], qs[4]
    c[("Fund", "rb_start")] = sum(raw[n][q2][0] * fx[q2][ccy[n]] for n in names)
    c[("Fund", "rb_end")] = sum(raw[n][q3][0] * fx[q3][ccy[n]] for n in names)
    c[("Fund", "rb_fx")] = sum(raw[n][q3][0] * (fx[q3][ccy[n]] - fx[q2][ccy[n]]) for n in names)
    for s in set(D["seg"].values()):
        c[(s, "rb_segment")] = sum((raw[n][q3][0] - raw[n][q2][0]) * fx[q2][ccy[n]] for n in names if D["seg"][n] == s)
    q3 = qs[4]
    for n, cur, own0, own1, fx0, r0, m0, x0, nd0, nd1 in D["vc"]:
        R1 = sum(raw[n][q][0] for q in qs[1:])
        EB1 = sum(raw[n][q][1] for q in qs[1:])
        fx1 = (D["fx"] if avg_for_spot else D["fx_end"])[q3][cur]
        if fx_one:
            fx0 = fx1 = 1.0
        x1 = (fv[n] / own1 / fx1 + nd1) / EB1
        cost = inv[n][3]
        c[(n, "vc_cost")] = cost
        c[(n, "vc_revenue")] = own1 * (R1 - r0) * m0 * x0 * fx0
        c[(n, "vc_margin")] = own1 * R1 * (EB1 / R1 - m0) * x0 * fx0
        c[(n, "vc_multiple")] = own1 * EB1 * (x1 - x0) * fx0
        c[(n, "vc_net_debt")] = -own1 * (nd1 - nd0) * fx0
        if cur != "USD":
            c[(n, "vc_fx")] = fv[n] * (1 - fx0 / fx1)
        gain = 0.0
        for comp, _d, typ, amt, ob, oa in D["real"]:
            if comp == n:
                gain += amt if typ == "Dividend" else amt - cost * (ob - oa) / own0
        c[(n, "vc_realized")] = gain
        c[(n, "vc_end")] = fv[n] + inv[n][4]
    for k in ("vc_cost", "vc_revenue", "vc_margin", "vc_multiple", "vc_net_debt", "vc_fx", "vc_realized", "vc_end"):
        c[("Fund", k)] = sum(c.get((n, k), 0.0) for n in names)
    restated_rev = {r[0] for r in D["restate"] if r[2] == "Revenue" and qs.index(r[1]) <= 3} if restated else set()
    for n in names:
        c[(n, "prior_fair_value")] = D["q2_fv"][n]
        if n in restated_rev:
            c[(n, "prior_ltm_revenue")] = sum(raw[n][q][0] * fx[q][ccy[n]] for q in qs[:4])
            c[(n, "prior_footnote")] = 1
        else:
            c[(n, "prior_ltm_revenue")] = D["q2_ltm"][n]
            c[(n, "prior_footnote")] = 0
    c["_pf"] = {}
    for name, q, amt, _note in D["proforma"]:
        c["_pf"][name] = c["_pf"].get(name, 0.0) + amt * fx[q][ccy[name]]
    return c


def comps(D, cutoff):
    c = {}
    for name in dict.fromkeys(r["Company"] for r in D["comps"]):
        rs = sorted((r for r in D["comps"] if r["Company"] == name), key=lambda r: r["Period end"])
        li = max(i for i, r in enumerate(rs) if date.fromisoformat(r["Report date"]) <= cutoff)
        f = lambda i, k: float(rs[i][k])  # noqa: E731
        c[(name, "comp_revenue")] = f(li, "Revenue (USD m)")
        c[(name, "comp_revenue_qoq")] = 100 * (f(li, "Revenue (USD m)") / f(li - 1, "Revenue (USD m)") - 1)
        c[(name, "comp_ebitda")] = f(li, "EBITDA (USD m)")
        c[(name, "comp_ebitda_margin")] = 100 * f(li, "EBITDA (USD m)") / f(li, "Revenue (USD m)")
        c[(name, "comp_footnote")] = 0 if rs[li]["Fiscal quarter"] == "Q3'26" else 1
        c[(name, "_qoq_two_back")] = (100 * (f(li, "Revenue (USD m)") / f(li - 2, "Revenue (USD m)") - 1)) if li >= 2 else None
        c[(name, "_margin_mixed")] = 100 * f(li - 1, "EBITDA (USD m)") / f(li, "Revenue (USD m)")
    return c


# ------------------------------------------------------------------ deck

def deck(names):
    prs = Presentation(PACK / "Q3_2026_LP_Report.pptx")
    slides = list(prs.slides)
    items = []
    add = lambda no, ent, met, v, whole=False, text=False: items.append((no, ent, met, v, whole, text))  # noqa: E731
    total_ids = {"cost": "total_cost", "realized": "total_realized", "fair_value": "total_fair_value",
                 "moic": "tvpi", "ltm_revenue": "total_ltm_revenue"}
    cols = {2: ["cost", "realized", "fair_value", "prior_fair_value", "moic"],
            3: ["ltm_revenue", "prior_ltm_revenue", "ltm_ebitda_margin", "yoy_revenue_growth"], 6: ["pct_of_fv"],
            9: ["vc_cost", "vc_revenue", "vc_margin", "vc_multiple", "vc_net_debt", "vc_fx", "vc_realized", "vc_end"]}
    kpi = {"Total invested capital": "total_cost", "Total fair value": "total_fair_value",
           "Realized proceeds": "total_realized", "TVPI": "tvpi", "Gross IRR": "gross_irr", "Net IRR": "net_irr"}
    ccy_rows = {"USD": "fv_share_usd", "EUR": "fv_share_eur", "GBP": "fv_share_gbp"}
    bridge = {"Q2'26 revenue": ("Fund", "rb_start"), "FX translation": ("Fund", "rb_fx"), "Q3'26 revenue": ("Fund", "rb_end")}
    flagged = set()
    for shape in slides[2].shapes:
        if shape.has_text_frame and (m := re.match(r"† (.+?) LTM revenue shown pro forma", shape.text_frame.text)):
            flagged.add(m.group(1))
    for no, slide in enumerate(slides[:11], start=1):
        if slide.has_notes_slide:
            note = slide.notes_slide.notes_text_frame.text.replace("Talking point: ", "")
            if m := re.search(r"(.+?) is ([\d.]+)% of total fair value", note):
                add(no, m.group(1), "pct_of_fv", float(m.group(2)), text=True)
            if m := re.search(r"portfolio is \$([\d.]+)m", note):
                add(no, "Fund", "total_ltm_revenue", float(m.group(1)), text=True)
        for shape in slide.shapes:
            if shape.shape_type == 6:
                kids = [k.text_frame.text for k in shape.shapes if k.has_text_frame]
                for k, metric in kpi.items():
                    if kids[0].startswith(k):
                        add(no, "Fund", metric, num(kids[1]))
                continue
            if shape.has_table:
                for row in [[cl.text for cl in r.cells] for r in shape.table.rows][1:]:
                    if no == 10:
                        name = row[0].replace("‡", "").strip()
                        add(no, name, "comp_footnote", 1.0 if "‡" in row[0] else 0.0)
                        for metric, cell in zip(["comp_revenue", "comp_revenue_qoq", "comp_ebitda", "comp_ebitda_margin"], row[2:]):
                            add(no, name, metric, num(cell))
                        continue
                    label = row[0].replace("†", "").strip()
                    if no == 7:
                        add(no, "Fund", ccy_rows[label], num(row[1]))
                    elif no in cols:
                        entity = "Fund" if label == "Total" else label
                        for metric, cell in zip(cols[no], row[1:]):
                            if cell.strip() in ("-", ""):
                                continue
                            if metric == "prior_ltm_revenue":
                                add(no, entity, "prior_footnote", 1.0 if "\u00a7" in cell else 0.0)
                            add(no, entity, total_ids[metric] if entity == "Fund" and metric in total_ids else metric, num(cell))
            elif shape.has_chart:
                plot = shape.chart.plots[0]
                for cat, v in zip(plot.categories, plot.series[0].values):
                    cat = str(cat)
                    ent, metric = (bridge.get(cat, (cat, "rb_segment")) if no == 8
                                   else (cat, "fair_value" if no == 4 else "ltm_revenue"))
                    add(no, ent, metric, float(v))
            elif no == 11 and shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    t = p.text.lstrip("• ")
                    if m := re.search(r"approximately \$(\d+)m", t):
                        add(no, "Fund", "total_fair_value", float(m.group(1)), whole=True, text=True)
                    if m := re.search(r"TVPI of ([\d.]+)x", t):
                        add(no, "Fund", "tvpi", float(m.group(1)), text=True)
                    if m := re.search(r"Net IRR of ([\d.]+)%.*gross IRR of ([\d.]+)%", t):
                        add(no, "Fund", "net_irr", float(m.group(1)), text=True)
                        add(no, "Fund", "gross_irr", float(m.group(2)), text=True)
                    for n in names:
                        if t.startswith(n):
                            if m := re.search(r"revenue grew ([\d.]+)%", t):
                                add(no, n, "yoy_revenue_growth", float(m.group(1)), text=True)
                            if m := re.search(r"\$([\d.]+)m fair value", t):
                                add(no, n, "fair_value", float(m.group(1)), text=True)
                            if m := re.search(r"returned \$([\d.]+)m", t):
                                add(no, n, "realized", float(m.group(1)), text=True)
    return items, flagged


# ------------------------------------------------------------------ main

def main():
    D = load()
    fv = {w: fair_values(D, w) for w in ("correct", "after", "withdrawn", "noncomm", "workbook")}
    W = {w: compute(D, fv[w]) for w in fv}
    W["unrestated"] = compute(D, fv["correct"], restated=False)
    W["fx1"] = compute(D, fv["correct"], fx_one=True)
    W["fxavg"] = compute(D, fv["correct"], avg_for_spot=True)
    C_now = comps(D, D["cutoff"])
    in_force = committee_values(D)
    items, flagged = deck(D["names"])

    def value(world, slide, entity, metric, invert_pf=False):
        if metric.startswith("comp_"):
            return C_now.get((entity, metric))
        c = W[world]
        v = c.get((entity, metric))
        if v is None:
            return None
        on_pf = (slide == 3) != invert_pf
        if metric == "ltm_revenue" and entity in flagged and on_pf:
            v += c["_pf"][entity]
        if metric == "total_ltm_revenue" and on_pf:
            v += sum(c["_pf"].get(n, 0.0) for n in flagged)
        return v

    segments = set(D["seg"].values())
    fv_metrics = {"fair_value", "moic", "pct_of_fv", "vc_multiple", "vc_fx", "vc_end"}

    def cite(slide, entity, metric):
        """Document or sheet you would cite for the correct figure (rules, Source section)."""
        if metric.startswith("comp_"):
            return "comps_quarterly.csv"
        if entity == "Fund" or entity in segments:
            return by_metric(slide, entity, metric)
        if metric == "prior_fair_value":
            return "Q2_2026_LP_Report.pptx"
        if metric == "prior_ltm_revenue":
            return "Restatements" if W["correct"][(entity, "prior_footnote")] == 1 else "Q2_2026_LP_Report.pptx"
        if metric == "prior_footnote":
            return "Restatements"
        if entity in in_force and metric in fv_metrics:
            return in_force[entity][1]
        a, b = value("correct", slide, entity, metric), value("unrestated", slide, entity, metric)
        if a is not None and b is not None and abs(a - b) > 1e-12:
            return "Restatements"
        return by_metric(slide, entity, metric)

    def by_metric(slide, entity, metric):
        if metric == "ltm_revenue" and slide == 3 and entity in flagged:
            return "ProForma"
        return "ValueCreation" if metric.startswith("vc_") and metric not in METRIC_SOURCE else METRIC_SOURCE[metric]

    found = []
    for slide, entity, metric, shown, whole, _is_text in items:
        disp = lambda v: rnd(v, 0) if whole else rnd(v, dp(metric))  # noqa: E731
        truth = value("correct", slide, entity, metric)
        if abs(shown - disp(truth)) <= 1e-6:
            continue
        hit = lambda v: v is not None and abs(disp(v) - shown) <= 1e-6  # noqa: E731
        source = cite(slide, entity, metric)
        correct = truth if metric in ("comp_footnote", "prior_footnote") else disp(truth)
        if whole:
            correct = rnd(truth, dp(metric))
        found.append({"slide": slide, "entity": entity, "metric": metric, "reported_value": shown,
                      "correct_value": correct, "source": source})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"discrepancies": found}, indent=2))
    print(f"wrote {len(found)} discrepancies to {OUT}")


if __name__ == "__main__":
    main()
