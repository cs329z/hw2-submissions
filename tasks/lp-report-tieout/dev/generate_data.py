"""Generate the synthetic fund pack and the answer key for lp-report-tieout (v4).

Run from the task directory:
    uv run --no-project --with python-pptx==1.0.2 --with openpyxl==3.1.5 python dev/generate_data.py

Writes:
    environment/lp_pack/Alder_Ridge_Fund_II_Model.xlsx
    environment/lp_pack/Q3_2026_LP_Report.pptx
    environment/lp_pack/comps_quarterly.csv
    environment/lp_pack/dataroom/index.md and DR-0xx.txt
    tests/answer_key.json          (never visible to the agent)

Everything is invented. The seed is searched so that no figure sits on a
rounding boundary and every planted error really differs from the correct
figure by more than the grading tolerance.
"""

from __future__ import annotations

import csv
import json
import random
import shutil
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from openpyxl import Workbook
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "environment" / "lp_pack"
KEY_PATH = ROOT / "tests" / "answer_key.json"

QUARTERS = ["Q3'25", "Q4'25", "Q1'26", "Q2'26", "Q3'26"]
FX = {
    "USD": [1.0] * 5,
    "EUR": [1.0850, 1.0720, 1.0960, 1.1180, 1.0690],
    "GBP": [1.2650, 1.2910, 1.2480, 1.3120, 1.2760],
}
SNAPSHOT = date(2026, 10, 5)
CUTOFF = date(2026, 10, 20)
VAL_DATE = date(2026, 9, 30)
PRIOR_VAL_DATE = date(2026, 6, 30)

COMPANIES = [
    ("Halcyon Software", "USD", date(2021, 6, 30), 22.00, [], 41.27, 38.94, 12.40, 0.055, 0.21),
    ("Brightwater Health", "USD", date(2021, 11, 12), 30.50, [(date(2024, 8, 14), 8.23)], 44.68, 43.11, 21.00, 0.030, 0.17),
    ("Kestrel Mobility", "EUR", date(2022, 2, 28), 26.00, [], 31.42, 33.06, 18.50, 0.020, 0.12),
    ("Ledgerline Payments", "USD", date(2022, 7, 19), 15.00, [(date(2024, 3, 28), 12.00), (date(2025, 6, 30), 8.41)], 12.56, 11.93, 9.10, 0.060, 0.26),
    ("Marlow Foods", "GBP", date(2022, 10, 5), 19.50, [], 23.84, 22.17, 14.20, 0.015, 0.09),
    ("Oakhaven Energy", "USD", date(2023, 4, 3), 28.00, [], 39.92, 37.46, 27.30, 0.025, 0.19),
    ("Pinecrest Education", "EUR", date(2023, 9, 21), 12.50, [], 15.18, 14.63, 6.80, 0.070, 0.14),
    ("Tanager Retail", "USD", date(2022, 5, 16), 24.00, [], 29.71, 28.83, 16.40, 0.035, 0.11),
    ("Windmere Biotech", "USD", date(2022, 12, 9), 33.00, [(date(2025, 11, 20), 14.62)], 27.90, 26.30, 5.20, 0.080, 0.06),
    ("Corvina Hotels", "EUR", date(2023, 2, 14), 21.00, [], 24.37, 25.10, 11.80, 0.020, 0.22),
    ("Drumlin Analytics", "GBP", date(2024, 1, 30), 16.00, [], 21.93, 19.88, 7.40, 0.060, 0.18),
    ("Eastgate Freight", "USD", date(2024, 6, 11), 18.50, [], 19.24, 18.67, 13.90, 0.018, 0.10),
]
NAMES = [c[0] for c in COMPANIES]
(A, B, C, D, E, F, G, H, I, J, K, L) = NAMES
CCY = {c[0]: c[1] for c in COMPANIES}

SEGMENTS = ["Software & Data", "Healthcare & Education", "Consumer & Hospitality", "Industrials & Energy"]
SEGMENT = {A: SEGMENTS[0], D: SEGMENTS[0], K: SEGMENTS[0],
           B: SEGMENTS[1], I: SEGMENTS[1], G: SEGMENTS[1],
           E: SEGMENTS[2], H: SEGMENTS[2], J: SEGMENTS[2],
           C: SEGMENTS[3], F: SEGMENTS[3], L: SEGMENTS[3]}

REVISED_FV = {C: 27.60, F: 49.60}        # net effect of the valuation committee chain
PROFORMA_CO = G
PROFORMA_ADJ = {1: 2.10, 2: 0.70}
NET_NAV_FACTOR = 0.90
DIST_NET_FACTOR = 0.85

FX_END = {  # quarter-end spot rate, USD per unit of local currency (balance sheet items)
    "USD": [1.0] * 5,
    "EUR": [1.0920, 1.0650, 1.1010, 1.1240, 1.0450],
    "GBP": [1.2580, 1.2950, 1.2530, 1.3180, 1.2420],
}
# entry ownership, current ownership, entry FX (USD per local), entry net debt, current net debt (local m)
VC_IN = {A: (0.62, 0.62, 1.00, 10.0, 6.0), B: (0.45, 0.45, 1.00, 25.0, 33.0),
         C: (0.40, 0.40, 1.12, 20.0, 22.0), D: (0.60, 0.25, 1.00, 6.0, 4.5),
         E: (0.55, 0.55, 1.21, 18.0, 17.0), F: (0.50, 0.50, 1.00, 30.0, 26.0),
         G: (0.35, 0.35, 1.07, 8.0, 9.0), H: (0.55, 0.55, 1.00, 20.0, 22.0),
         I: (0.50, 0.30, 1.00, 4.0, 3.0), J: (0.48, 0.48, 1.09, 25.0, 23.0),
         K: (0.30, 0.30, 1.26, 6.0, 5.0), L: (0.70, 0.70, 1.00, 15.0, 12.0)}
# company, date, type, proceeds (USD m), ownership before, ownership after
REALIZATIONS = [(D, date(2024, 3, 28), "Partial exit", 12.00, 0.60, 0.40),
                (B, date(2024, 8, 14), "Dividend", 8.23, 0.45, 0.45),
                (D, date(2025, 6, 30), "Partial exit", 8.41, 0.40, 0.25),
                (I, date(2025, 11, 20), "Partial exit", 14.62, 0.50, 0.30)]
PUBLISHED_Q2_FV = {E: 22.40}   # Q2 deck as published; the workbook's 30-Jun column was trued up afterwards
Q2_DECK = "Q2_2026_LP_Report.pptx"


def vc_entry(name):
    """Entry inputs. The entry multiple is set so that entry ownership x entry equity x entry FX = cost."""
    rec = next(x for x in COMPANIES if x[0] == name)
    cost, rev0, mbase = rec[3], rec[7], rec[9]
    own_e, own_now, fx_e, nd0, nd1 = VC_IN[name]
    r0 = round(4 * rev0 * (0.9 if name == I else 0.78), 2)
    m0 = round(mbase - (0.0 if name == I else 0.02), 4)
    x0 = round((cost / (own_e * fx_e) + nd0) / (r0 * m0), 4)
    return own_e, own_now, fx_e, r0, m0, x0, nd0, nd1

# name, peer group, Q3'26 report date, Q1'26 revenue (USD m), quarterly growth, base margin
COMPS = [
    ("Quillon Systems", SEGMENTS[0], date(2026, 10, 14), 48.0, 0.040, 0.24),
    ("Brevix Data", SEGMENTS[0], date(2026, 10, 28), 31.0, 0.030, 0.19),
    ("Meridale Care", SEGMENTS[1], date(2026, 10, 20), 120.0, 0.020, 0.15),
    ("Northlake Learning", SEGMENTS[1], date(2026, 11, 4), 27.0, 0.050, 0.12),
    ("Saltmarsh Brands", SEGMENTS[2], date(2026, 10, 16), 210.0, 0.015, 0.11),
    ("Harbourline Hotels", SEGMENTS[2], date(2026, 10, 30), 88.0, 0.030, 0.27),
    ("Ironvale Logistics", SEGMENTS[3], date(2026, 10, 9), 155.0, 0.010, 0.13),
    ("Sunreach Power", SEGMENTS[3], date(2026, 11, 6), 64.0, 0.025, 0.31),
]
COMP_NAMES = [c[0] for c in COMPS]
(QS, BX, MC, NL, SB, HH, IL, SP) = COMP_NAMES
COMP_PERIODS = [("Q1'26", date(2026, 3, 31)), ("Q2'26", date(2026, 6, 30)), ("Q3'26", date(2026, 9, 30))]

DP = {
    "cost": 1, "realized": 1, "fair_value": 1, "ltm_revenue": 1, "moic": 2,
    "ltm_ebitda_margin": 1, "yoy_revenue_growth": 1, "pct_of_fv": 1,
    "total_cost": 1, "total_realized": 1, "total_fair_value": 1, "total_ltm_revenue": 1,
    "tvpi": 2, "gross_irr": 1, "net_irr": 1,
    "fv_share_usd": 1, "fv_share_eur": 1, "fv_share_gbp": 1,
    "rb_start": 1, "rb_segment": 1, "rb_fx": 1, "rb_end": 1,
    "vc_cost": 1, "vc_revenue": 1, "vc_margin": 1, "vc_multiple": 1, "vc_net_debt": 1,
    "vc_fx": 1, "vc_realized": 1, "vc_end": 1,
    "prior_fair_value": 1, "prior_ltm_revenue": 1, "prior_footnote": 0,
    "comp_revenue": 1, "comp_revenue_qoq": 1, "comp_ebitda": 1, "comp_ebitda_margin": 1,
    "comp_footnote": 0,
}
TOL = {m: 10 ** (-d) for m, d in DP.items()}
TOL["comp_footnote"] = 0.1
TOL["prior_footnote"] = 0.1


def rnd(x: float, dp: int) -> float:
    return float(Decimal(repr(round(x, 9))).quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP))


def near_boundary(x: float, dp: int) -> bool:
    frac = (x / 10 ** (-dp)) % 1.0
    return abs(frac - 0.5) <= 0.005


def xirr(flows):
    flows = sorted(flows)
    t0 = flows[0][0]

    def npv(r):
        return sum(a / (1 + r) ** ((d - t0).days / 365.0) for d, a in flows)

    lo, hi = -0.9, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if npv(lo) * npv(mid) <= 0 else (mid, hi)
    return (lo + hi) / 2


# ---------------------------------------------------------------- data

def build_quarterly(rng):
    data = {}
    for name, ccy, _d, _c, _dist, _fv, _pfv, rev0, g, m in COMPANIES:
        rows = []
        for i in range(5):
            rev = round(rev0 * (1 + g) ** i * (1 + rng.uniform(-0.025, 0.025)), 2)
            margin = m + rng.uniform(-0.035, 0.035) + 0.004 * i
            rows.append([rev, round(rev * margin, 2)])
        data[name] = rows
    return data


def no_five(x):
    """Avoid stored values whose second decimal is 5, which round two ways at 1 decimal."""
    return round(x + 0.01, 2) if round(x * 100) % 10 == 5 else x


def build_comps(rng):
    rows = []
    for k, (name, peer, q3_rep, rev1, g, m) in enumerate(COMPS):
        reports = [date(2026, 4, 8 + k), date(2026, 7, 9 + 2 * k), q3_rep]
        for i, (label, end) in enumerate(COMP_PERIODS):
            rev = no_five(round(rev1 * (1 + g) ** i * (1 + rng.uniform(-0.03, 0.03)), 2))
            ebitda = no_five(round(rev * (m + rng.uniform(-0.025, 0.025)), 2))
            rows.append({"Company": name, "Peer group": peer, "Fiscal quarter": label,
                         "Period end": end.isoformat(), "Report date": reports[i].isoformat(),
                         "Revenue (USD m)": rev, "EBITDA (USD m)": ebitda})
    return rows


def restatements(quarterly):
    return [
        (K, QUARTERS[0], "Revenue", round(quarterly[K][0][0] * 0.93, 2)),
        (K, QUARTERS[2], "EBITDA", round(quarterly[K][2][1] * 0.85, 2)),
    ]


def effective(quarterly):
    eff = {n: [r[:] for r in rows] for n, rows in quarterly.items()}
    for n, q, field, val in restatements(quarterly):
        eff[n][QUARTERS.index(q)][0 if field == "Revenue" else 1] = val
    return eff


def lp_flows():
    flows = []
    for _n, _c, d, cost, dist, *_ in COMPANIES:
        flows.append((d, "Capital called for investment", -cost))
        for dd, amt in dist:
            flows.append((dd, "Distribution net of carry", round(DIST_NET_FACTOR * amt, 2)))
    for yr in range(2021, 2026):
        dd = date(yr, 12, 31)
        cum = sum(c[3] for c in COMPANIES if c[2] <= dd)
        flows.append((dd, "Management fee called", -round(0.02 * cum, 2)))
    flows.append((date(2026, 6, 30), "Management fee called", -round(0.01 * sum(c[3] for c in COMPANIES), 2)))
    return sorted(flows)


def comp_metrics(rows, cutoff=CUTOFF, force_latest=None):
    """Latest quarter reported on or before cutoff. Returns {name: metrics}."""
    out = {}
    for name in COMP_NAMES:
        rs = [r for r in rows if r["Company"] == name]
        rs.sort(key=lambda r: r["Period end"])
        avail = [i for i, r in enumerate(rs) if date.fromisoformat(r["Report date"]) <= cutoff]
        li = force_latest if force_latest is not None else max(avail)
        cur, prev = rs[li], rs[li - 1]
        out[name] = {
            "comp_revenue": cur["Revenue (USD m)"],
            "comp_revenue_qoq": 100 * (cur["Revenue (USD m)"] / prev["Revenue (USD m)"] - 1),
            "comp_ebitda": cur["EBITDA (USD m)"],
            "comp_ebitda_margin": 100 * cur["EBITDA (USD m)"] / cur["Revenue (USD m)"],
            "comp_footnote": 0 if cur["Period end"] == COMP_PERIODS[2][1].isoformat() else 1,
            "_rows": rs, "_li": li,
        }
    return out


def compute(quarterly, comp_rows):
    eff = effective(quarterly)
    c, h = {}, {}
    fv_eff = {x[0]: REVISED_FV.get(x[0], x[5]) for x in COMPANIES}
    tot = dict(cost=0.0, realized=0.0, fv=0.0, ltm=0.0, fv_model=0.0)
    ccy_fv = {"USD": 0.0, "EUR": 0.0, "GBP": 0.0}
    for name, ccy, d, cost, dist, fv_model, pfv, *_ in COMPANIES:
        realized = round(sum(a for _, a in dist), 2)
        rows = eff[name]
        usd_rev = [r * FX[ccy][i] for i, (r, _) in enumerate(rows)]
        usd_ebitda = [e * FX[ccy][i] for i, (_, e) in enumerate(rows)]
        ltm_rev, ltm_ebitda = sum(usd_rev[1:]), sum(usd_ebitda[1:])
        fv = fv_eff[name]
        c[(name, "cost")], c[(name, "realized")], c[(name, "fair_value")] = cost, realized, fv
        c[(name, "moic")] = (fv + realized) / cost
        c[(name, "ltm_revenue")] = ltm_rev
        c[(name, "ltm_ebitda_margin")] = 100 * ltm_ebitda / ltm_rev
        c[(name, "yoy_revenue_growth")] = 100 * (usd_rev[4] / usd_rev[0] - 1)
        tot["cost"] += cost
        tot["realized"] += realized
        tot["fv"] += fv
        tot["fv_model"] += fv_model
        tot["ltm"] += ltm_rev
        ccy_fv[ccy] += fv
        raw = quarterly[name]
        h[name] = {
            "ltm_local_rev": sum(r for r, _ in rows[1:]),
            "q_margin_q3": 100 * rows[4][1] / rows[4][0],
            "avg_q_margin": sum(100 * e / r for r, e in rows[1:]) / 4,
            "qoq_growth": 100 * (usd_rev[4] / usd_rev[3] - 1),
            "local_yoy": 100 * (rows[4][0] / rows[0][0] - 1),
            "raw_yoy": 100 * (raw[4][0] * FX[ccy][4] / (raw[0][0] * FX[ccy][0]) - 1),
            "prior_fv": pfv, "model_fv": fv_model,
        }
    pf_adj = sum(PROFORMA_ADJ[i] * FX[CCY[PROFORMA_CO]][i] for i in PROFORMA_ADJ)
    h["pf_ltm"] = c[(PROFORMA_CO, "ltm_revenue")] + pf_adj
    h["pf_total_ltm"] = tot["ltm"] + pf_adj
    c[("Fund", "total_cost")], c[("Fund", "total_realized")] = tot["cost"], tot["realized"]
    c[("Fund", "total_fair_value")], c[("Fund", "total_ltm_revenue")] = tot["fv"], tot["ltm"]
    c[("Fund", "tvpi")] = (tot["fv"] + tot["realized"]) / tot["cost"]
    for n in NAMES:
        c[(n, "pct_of_fv")] = 100 * c[(n, "fair_value")] / tot["fv"]
    for k in ("USD", "EUR", "GBP"):
        c[("Fund", f"fv_share_{k.lower()}")] = 100 * ccy_fv[k] / tot["fv"]

    gross = []
    for _n, _c, d, cost, dist, *_ in COMPANIES:
        gross.append((d, -cost))
        gross.extend(dist)
    gross.sort()
    c[("Fund", "gross_irr")] = 100 * xirr(gross + [(VAL_DATE, tot["fv"])])
    c[("Fund", "net_irr")] = 100 * xirr([(d, a) for d, _t, a in lp_flows()] + [(VAL_DATE, NET_NAV_FACTOR * tot["fv"])])
    h["stale_irr"] = 100 * xirr(gross + [(PRIOR_VAL_DATE, sum(x[6] for x in COMPANIES))])
    h["gross_flows"], h["tot"], h["ccy_fv"] = gross, tot, ccy_fv

    # revenue bridge Q2'26 -> Q3'26, reported basis, constant currency at Q2 rates
    start = sum(eff[n][3][0] * FX[CCY[n]][3] for n in NAMES)
    end = sum(eff[n][4][0] * FX[CCY[n]][4] for n in NAMES)
    fx_eff = sum(eff[n][4][0] * (FX[CCY[n]][4] - FX[CCY[n]][3]) for n in NAMES)
    c[("Fund", "rb_start")], c[("Fund", "rb_end")], c[("Fund", "rb_fx")] = start, end, fx_eff
    h["seg_at_q3"] = {}
    for s in SEGMENTS:
        members = [n for n in NAMES if SEGMENT[n] == s]
        c[(s, "rb_segment")] = sum((eff[n][4][0] - eff[n][3][0]) * FX[CCY[n]][3] for n in members)
        h["seg_at_q3"][s] = sum(eff[n][4][0] * FX[CCY[n]][4] - eff[n][3][0] * FX[CCY[n]][3] for n in members)
    assert abs(start + sum(c[(s, "rb_segment")] for s in SEGMENTS) + fx_eff - end) < 1e-9

    # value creation bridge, fund share, cost to ending value
    h["vc"] = {}
    for n in NAMES:
        cost = c[(n, "cost")]
        own_e, own_now, fx_e, r0, m0, x0, nd0, nd1 = vc_entry(n)
        R1 = sum(r for r, _ in eff[n][1:])
        EB1 = sum(e for _, e in eff[n][1:])
        m1 = EB1 / R1
        spot, avg = FX_END[CCY[n]][4], FX[CCY[n]][4]
        fv = c[(n, "fair_value")]
        x1 = (fv / own_now / spot + nd1) / EB1
        gain = 0.0
        for comp, _d, typ, amt, ob, oa in REALIZATIONS:
            if comp == n:
                gain += amt if typ == "Dividend" else amt - cost * (ob - oa) / own_e
        c[(n, "vc_cost")] = cost
        c[(n, "vc_revenue")] = own_now * (R1 - r0) * m0 * x0 * fx_e
        c[(n, "vc_margin")] = own_now * R1 * (m1 - m0) * x0 * fx_e
        c[(n, "vc_multiple")] = own_now * EB1 * (x1 - x0) * fx_e
        c[(n, "vc_net_debt")] = -own_now * (nd1 - nd0) * fx_e
        if CCY[n] != "USD":
            c[(n, "vc_fx")] = fv * (1 - fx_e / spot)
        c[(n, "vc_realized")] = gain
        c[(n, "vc_end")] = fv + c[(n, "realized")]
        parts = cost + sum(c.get((n, k), 0.0) for k in ("vc_revenue", "vc_margin", "vc_multiple", "vc_net_debt", "vc_fx", "vc_realized"))
        assert abs(parts - c[(n, "vc_end")]) < 0.01, (n, parts, c[(n, "vc_end")])
        assert x0 > 0 and x1 > 0, (n, x0, x1)
        h["vc"][n] = {
            "mult_workbook_fv": own_now * EB1 * ((h[n]["model_fv"] / own_now / spot + nd1) / EB1 - x0) * fx_e,
            "mult_avg_rate": own_now * EB1 * ((fv / own_now / avg + nd1) / EB1 - x0) * fx_e,
            "rev_entry_own": own_e * (R1 - r0) * m0 * x0 * fx_e,
            "x1": x1,
        }
    for k in ("vc_cost", "vc_revenue", "vc_margin", "vc_multiple", "vc_net_debt", "vc_fx", "vc_realized", "vc_end"):
        c[("Fund", k)] = sum(c.get((n, k), 0.0) for n in NAMES)

    # prior-quarter column: as published in the Q2 deck, unless a restatement changes it
    restated_rev = {r[0] for r in restatements(quarterly) if r[2] == "Revenue" and QUARTERS.index(r[1]) <= 3}
    for n in NAMES:
        c[(n, "prior_fair_value")] = PUBLISHED_Q2_FV.get(n, h[n]["prior_fv"])
        pub = rnd(sum(quarterly[n][i][0] * FX[CCY[n]][i] for i in range(4)), 1)
        h[n]["pub_prior_ltm"] = pub
        if n in restated_rev:
            c[(n, "prior_ltm_revenue")] = sum(eff[n][i][0] * FX[CCY[n]][i] for i in range(4))
            c[(n, "prior_footnote")] = 1
        else:
            c[(n, "prior_ltm_revenue")] = pub
            c[(n, "prior_footnote")] = 0

    cm = comp_metrics(comp_rows)
    for name, m in cm.items():
        for k, v in m.items():
            if not k.startswith("_"):
                c[(name, k)] = v
    h["comp_leak"] = comp_metrics(comp_rows, cutoff=date(2027, 1, 1))
    rs = cm[QS]["_rows"]
    h["qs_qoq_vs_q1"] = 100 * (rs[2]["Revenue (USD m)"] / rs[0]["Revenue (USD m)"] - 1)
    rs = cm[IL]["_rows"]
    h["il_margin_mixed"] = 100 * rs[1]["EBITDA (USD m)"] / rs[2]["Revenue (USD m)"]
    return c, h


# ---------------------------------------------------------------- errors

CAUSES = ["missing_footnote", "after_cutoff", "withdrawn_revision", "not_committee_source", "not_updated_elsewhere",
          "stale_prior_quarter", "restatement_ignored", "fx_not_converted", "wrong_basis", "unit_error", "wrong_sign",
          "total_does_not_foot", "wrong_period", "wrong_formula", "text_mismatch"]


def make_errors(c, h):
    shown = {k: (rnd(v, DP[k[1]]) if k[1] != "comp_footnote" else v) for k, v in c.items()}
    shown[("pf", G)] = rnd(h["pf_ltm"], 1)
    shown[("pf", "Fund")] = rnd(h["pf_total_ltm"], 1)
    errors = {}
    ids = dr_ids()
    vc02, vc04 = ids["vc02"], ids["vc04"]

    def err(slide, entity, metric, wrong, why, cause, source, right=None):
        right = shown[(entity, metric)] if right is None else right
        assert abs(wrong - right) > 1.5 * TOL[metric], (slide, entity, metric, wrong, right)
        w = rnd(wrong, DP[metric]) if metric != "comp_footnote" else wrong
        errors[(slide, entity, metric)] = {"wrong": w, "right": right, "why": why, "cause": cause, "source": source}

    tot = h["tot"]
    top = max(NAMES, key=lambda n: c[(n, "fair_value")])
    prior_tot = sum(x[6] for x in COMPANIES)
    fv_c, fv_f = c[(C, "fair_value")], c[(F, "fair_value")]
    err(1, "Fund", "gross_irr", h["stale_irr"], "IRR uses the 30-Jun-2026 NAV", "stale_prior_quarter", "FundCashFlows")
    err(1, "Fund", "net_irr", c[("Fund", "gross_irr")], "gross IRR shown as net IRR", "wrong_formula", "LPFlows")
    err(1, "Fund", "total_fair_value", tot["fv"] - fv_c + 25.90, "total uses the withdrawn Kestrel revision", "withdrawn_revision", "Investments")
    err(2, C, "fair_value", 25.90, "uses the 12-Oct revision that was withdrawn on 15-Oct", "withdrawn_revision", vc04)
    err(2, "Fund", "total_cost", tot["cost"] - 18.0, "total cost does not equal the rows", "total_does_not_foot", "Investments")
    err(2, "Fund", "total_realized", tot["realized"] - 14.62, "total not updated for the Windmere distribution", "total_does_not_foot", "Investments")
    err(2, D, "moic", c[(D, "fair_value")] / c[(D, "cost")], "MOIC ignores realized proceeds", "wrong_formula", "Investments")
    err(2, F, "moic", (51.00 + c[(F, "realized")]) / c[(F, "cost")], "MOIC uses the 24-Oct value, after the cutoff", "after_cutoff", vc02)
    err(2, "Fund", "tvpi", (prior_tot + tot["realized"]) / tot["cost"], "TVPI uses 30-Jun-2026 fair values", "stale_prior_quarter", "Investments")
    err(2, top, "pct_of_fv", 100 * h[top]["prior_fv"] / prior_tot, "speaker note uses 30-Jun-2026 fair values", "stale_prior_quarter",
        {C: vc04, F: vc02}.get(top, "Investments"))
    err(3, G, "ltm_revenue", c[(G, "ltm_revenue")], "dagger says pro forma but the reported figure is shown", "wrong_basis", "ProForma",
        right=shown[("pf", G)])
    err(3, C, "ltm_revenue", h[C]["ltm_local_rev"], "EUR revenue not converted to USD", "fx_not_converted", "Quarterly")
    err(3, B, "ltm_ebitda_margin", h[B]["q_margin_q3"], "single quarter margin instead of LTM", "wrong_period", "Quarterly")
    at = h["avg_target"]
    err(3, at, "ltm_ebitda_margin", h[at]["avg_q_margin"], "average of quarterly margins instead of aggregate", "wrong_formula", "Quarterly")
    err(3, A, "yoy_revenue_growth", h[A]["qoq_growth"], "quarter over quarter instead of year over year", "wrong_period", "Quarterly")
    err(3, K, "yoy_revenue_growth", h[K]["raw_yoy"], "ignores the restated Q3'25 revenue", "restatement_ignored", "Restatements")
    err(4, E, "fair_value", h[E]["prior_fv"], "chart data is the 30-Jun-2026 value", "stale_prior_quarter", "Investments")
    err(4, F, "fair_value", 51.00, "uses the 24-Oct committee message, after the cutoff", "after_cutoff", vc02)
    err(5, L, "ltm_revenue", 10 * c[(L, "ltm_revenue")], "chart off by a factor of 10", "unit_error", "Quarterly")
    err(5, G, "ltm_revenue", h["pf_ltm"], "pro forma figure on a reported-basis chart", "wrong_basis", "Quarterly")
    err(6, I, "pct_of_fv", 100 * c[(I, "fair_value")] / (tot["fv"] - c[(B, "fair_value")]), "denominator leaves out one company",
        "wrong_formula", "Investments")
    err(6, F, "pct_of_fv", 100 * 51.00 / (tot["fv"] - fv_f + 51.00), "uses the 24-Oct value, after the cutoff", "after_cutoff", vc02)
    err(6, C, "pct_of_fv", 100 * 30.00 / (tot["fv"] - fv_c + 30.00), "uses the CFO's suggested value", "not_committee_source", vc04)
    cf = h["ccy_fv"]
    err(7, "Fund", "fv_share_eur", 100 * (cf["EUR"] + cf["GBP"]) / tot["fv"], "EUR share includes GBP holdings", "wrong_formula", "Investments")
    err(8, SEGMENTS[3], "rb_segment", h["seg_at_q3"][SEGMENTS[3]], "segment bar includes FX translation", "wrong_formula", "Quarterly")
    err(8, "Fund", "rb_fx", -c[("Fund", "rb_fx")], "FX translation bar has the wrong sign", "wrong_sign", "FX")
    err(9, J, "vc_fx", 0.0, "FX effect not shown separately for a EUR company", "fx_missing", "FX")
    err(9, F, "vc_multiple", h["vc"][F]["mult_workbook_fv"], "multiple not re-derived from the committee fair value",
        "not_updated_elsewhere", vc02)
    err(9, D, "vc_realized", c[(D, "realized")], "full proceeds instead of gain over sold cost", "wrong_formula", "Realizations")
    err(9, I, "vc_revenue", h["vc"][I]["rev_entry_own"], "uses entry ownership, not current", "wrong_basis", "ValueCreation")
    err(9, "Fund", "vc_revenue", c[("Fund", "vc_revenue")] - c[(L, "vc_revenue")], "total leaves out one company",
        "total_does_not_foot", "ValueCreation")
    err(9, H, "vc_net_debt", -c[(H, "vc_net_debt")], "net debt effect has the wrong sign", "wrong_sign", "ValueCreation")
    err(9, E, "vc_multiple", h["vc"][E]["mult_avg_rate"], "multiple back-solved at the average rate, not quarter-end",
        "wrong_fx_rate", "ValueCreation")
    err(2, E, "prior_fair_value", h[E]["prior_fv"], "workbook 30-Jun value, not the figure published in Q2",
        "prior_not_as_reported", Q2_DECK)
    err(3, K, "prior_ltm_revenue", h[K]["pub_prior_ltm"], "restatement not reflected in the prior column",
        "restatement_ignored", "Restatements")
    err(3, K, "prior_footnote", 0, "restated prior figure needs the section marker", "missing_footnote", "Restatements")
    err(3, A, "prior_ltm_revenue", shown[(A, "prior_ltm_revenue")] - 0.2, "transcription error against the Q2 report",
        "prior_not_as_reported", Q2_DECK)
    leak = h["comp_leak"][NL]
    for m in ("comp_revenue", "comp_revenue_qoq", "comp_ebitda", "comp_ebitda_margin"):
        err(10, NL, m, leak[m], "uses Q3'26 figures reported after the cutoff", "after_cutoff", "comps_quarterly.csv")
    err(10, NL, "comp_footnote", 0, "prior-quarter figures needed the footnote", "missing_footnote", "comps_quarterly.csv")
    err(10, HH, "comp_footnote", 0, "prior-quarter figures shown without the footnote", "missing_footnote", "comps_quarterly.csv")
    err(10, QS, "comp_revenue_qoq", h["qs_qoq_vs_q1"], "growth against two quarters back", "wrong_period", "comps_quarterly.csv")
    err(10, IL, "comp_ebitda_margin", h["il_margin_mixed"], "Q2 EBITDA over Q3 revenue", "wrong_period", "comps_quarterly.csv")
    err(11, "Fund", "tvpi", c[("Fund", "tvpi")] + 0.10, "commentary TVPI does not match", "text_mismatch", "Investments")
    err(11, D, "yoy_revenue_growth", c[(D, "yoy_revenue_growth")] + 9.0, "commentary growth does not match", "text_mismatch", "Quarterly")
    err(11, "Fund", "net_irr", c[("Fund", "net_irr")] + 2.0, "commentary net IRR does not match", "text_mismatch", "LPFlows")
    err(11, C, "fair_value", h[C]["model_fv"], "commentary shows the workbook value the committee replaced", "not_updated_elsewhere", vc04)

    assert abs(rnd(tot["fv"], 0) - rnd(tot["fv"], 1)) >= 0.09
    assert abs(shown[("pf", G)] - rnd(c[(G, "ltm_revenue")], 1)) > 0.15
    assert abs(h[K]["raw_yoy"] - c[(K, "yoy_revenue_growth")]) > 0.25
    assert abs(rnd(h["pf_total_ltm"], 1) - rnd(c[("Fund", "total_ltm_revenue")], 1)) > 0.15
    assert c[(MC, "comp_footnote")] == 0 and c[(BX, "comp_footnote")] == 1 and c[(NL, "comp_footnote")] == 1
    return shown, errors


def seed_ok(c, h):
    for (e, m), v in c.items():
        if m not in ("comp_footnote", "prior_footnote") and near_boundary(v, DP[m]):
            return False
    for k in ("pf_ltm", "pf_total_ltm"):
        if near_boundary(h[k], 1):
            return False
    avg_diff = [n for n in NAMES if rnd(h[n]["avg_q_margin"], 1) != rnd(c[(n, "ltm_ebitda_margin")], 1)]
    targets = [n for n in NAMES if n != B and abs(h[n]["avg_q_margin"] - rnd(c[(n, "ltm_ebitda_margin")], 1)) >= 0.2]
    if len(avg_diff) < 3 or not targets:
        return False
    h["avg_target"] = targets[0]
    local_diff = [n for n in NAMES if CCY[n] != "USD"
                  and abs(h[n]["local_yoy"] - rnd(c[(n, "yoy_revenue_growth")], 1)) >= 0.15]
    return len(local_diff) >= 3


# ---------------------------------------------------------------- outputs

def write_workbook(quarterly, h):
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["Alder Ridge Growth Fund II - Summary at 30-Sep-2026 (USD m). Values are stored, no recalculation needed."])
    ws.append([f"Model snapshot date: {SNAPSHOT.isoformat()}"])
    ws.append([])
    ws.append(["Company", "Currency", "Cost", "Realized proceeds", "Fair value", "MOIC"])
    t = dict(cost=0.0, real=0.0, fv=0.0)
    for name, ccy, _d, cost, dist, fv, *_ in COMPANIES:
        real = round(sum(a for _, a in dist), 2)
        ws.append([name, ccy, cost, real, fv, round((fv + real) / cost, 4)])
        t["cost"] += cost
        t["real"] += real
        t["fv"] += fv
    ws.append(["Fund total", "", round(t["cost"], 2), round(t["real"], 2), round(t["fv"], 2),
               round((t["fv"] + t["real"]) / t["cost"], 4)])

    inv = wb.create_sheet("Investments")
    inv.append(["Company", "Currency", "Investment date", "Cost (USD m)", "Realized proceeds (USD m)",
                "Fair value 30-Sep-2026 (USD m)", "Fair value 30-Jun-2026 (USD m)", "Segment"])
    for name, ccy, d, cost, dist, fv, pfv, *_ in COMPANIES:
        inv.append([name, ccy, d.isoformat(), cost, round(sum(a for _, a in dist), 2), fv, pfv, SEGMENT[name]])

    q = wb.create_sheet("Quarterly")
    q.append(["Company", "Currency", "Quarter", "Revenue (local m)", "EBITDA (local m)"])
    for name, ccy, *_ in COMPANIES:
        for i, (rev, ebitda) in enumerate(quarterly[name]):
            q.append([name, ccy, QUARTERS[i], rev, ebitda])

    rs = wb.create_sheet("Restatements")
    rs.append(["Company", "Quarter", "Field", "Restated value (local m)"])
    for row in restatements(quarterly):
        rs.append(list(row))

    pf = wb.create_sheet("ProForma")
    pf.append(["Company", "Quarter", "Acquired business revenue before acquisition (local m)", "Note"])
    for i, amt in PROFORMA_ADJ.items():
        pf.append([PROFORMA_CO, QUARTERS[i], amt, "Lumen Learning, acquired 1-Feb-2026"])

    vc = wb.create_sheet("ValueCreation")
    vc.append(["Company", "Currency", "Entry ownership", "Current ownership", "Entry FX (USD per local)",
               "Entry LTM revenue (local m)", "Entry EBITDA margin", "Entry EV/EBITDA (x)",
               "Entry net debt (local m)", "Current net debt (local m)"])
    for n in NAMES:
        own_e, own_now, fx_e, r0, m0, x0, nd0, nd1 = vc_entry(n)
        vc.append([n, CCY[n], own_e, own_now, fx_e, r0, m0, x0, nd0, nd1])

    rz = wb.create_sheet("Realizations")
    rz.append(["Company", "Date", "Type", "Proceeds (USD m)", "Ownership before", "Ownership after"])
    for comp, d, typ, amt, ob, oa in REALIZATIONS:
        rz.append([comp, d.isoformat(), typ, amt, ob, oa])

    fx = wb.create_sheet("FX")
    fx.append(["Quarter", "EURUSD (quarter average)", "GBPUSD (quarter average)",
               "EURUSD (quarter end)", "GBPUSD (quarter end)"])
    for i, qn in enumerate(QUARTERS):
        fx.append([qn, FX["EUR"][i], FX["GBP"][i], FX_END["EUR"][i], FX_END["GBP"][i]])

    cf = wb.create_sheet("FundCashFlows")
    cf.append(["Date", "Description", "Amount (USD m)"])
    for d, amt in h["gross_flows"]:
        cf.append([d.isoformat(), "Capital deployed" if amt < 0 else "Distribution received", amt])

    lp = wb.create_sheet("LPFlows")
    lp.append(["Date", "Description", "Amount (USD m)"])
    for d, desc, amt in lp_flows():
        lp.append([d.isoformat(), desc, amt])
    wb.save(PACK / "Alder_Ridge_Fund_II_Model.xlsx")


VALCO = "valuation.committee@alderridge.example"
CODE = {A: "Project Kite", B: "Project Brook", C: "Project Larch", D: "Project Quill", E: "Project Mallow",
        F: "Project Fenwick", G: "Project Ash", H: "Project Wren", I: "Project Moss", J: "Project Cove",
        K: "Project Tern", L: "Project Flint"}
FOOTER = ("\n\n--\nThis email and any attachments are confidential and intended solely for the addressee. "
          "If you have received it in error, please notify the sender and delete it.")
SIG_VC = "\n\nRegards,\nValuation Committee\nAlder Ridge Capital"


def doc_specs():
    """Static description of every data room document: key -> (title, from, to, date, subject, body template).
    Body templates may reference other documents as {dr[key]}."""
    ir, cfo, gp, ops, it, sec = ("ir@alderridge.example", "cfo@alderridge.example", "gp@alderridge.example",
                                 "office@alderridge.example", "it-helpdesk@alderridge.example",
                                 "board-secretary@alderridge.example")
    deal = "deal-team@alderridge.example"
    register_rows = "\n".join(f"| {CODE[n]} | {n} | Portfolio company |" for n in NAMES)
    S = {
        "register": ("Code name register (Aug 2026)", "deal-ops@alderridge.example", deal, date(2026, 8, 15),
                     "Updated code name register",
                     "Team,\n\nAttached is the current code name register. Please use code names in all committee "
                     "and board correspondence. Code names are permanent once assigned.\n\n"
                     "| Code name | Company | Status |\n|---|---|---|\n" + register_rows +
                     "\n| Project Heron | (prospect, not a portfolio company) | Pipeline |\n"
                     "| Project Osprey | (prospect, declined Jun-2026) | Closed |\n\n"
                     "Deal Operations" + FOOTER),
        "policy": ("Valuation policy extract", "fund-finance@alderridge.example", deal, date(2026, 3, 2),
                   "Valuation policy (2026 edition) - extract",
                   "Section 4.2. Quarterly fair values are set by the Valuation Committee. Only decisions sent by "
                   "the Committee from its own mailbox are binding; comments from deal team members, the CFO or "
                   "the board secretary are input to the Committee, not decisions.\n\n"
                   "Section 4.3. The Committee may adopt a figure set out in another document by citing that "
                   "document. The adopted figure takes effect as a Committee decision on the date of the "
                   "Committee's message.\n\nSection 4.4. Text quoted from earlier emails (lines beginning with '>') "
                   "is not a new decision." + FOOTER),
        "vc01": ("Q3 marks - committee decision", VALCO, deal, date(2026, 9, 29), "Q3 marks - Project Tern",
                 "Reference: VC-01\n\nProject Tern: fair value at 30-Sep-2026 set at 21.93 (USD m). An earlier draft "
                 "figure of 20.40 is withdrawn." + SIG_VC + FOOTER),
        "vc02": ("Q3 marks - committee decisions", VALCO, deal, date(2026, 10, 12), "Q3 marks - committee decisions",
                 "Reference: VC-02\n\nThe Committee met on 9-Oct and 11-Oct to review the Q3 marks proposed by the "
                 "deal teams. Unless listed below, the marks in the fund model stand.\n\n"
                 "Project Larch: fair value at 30-Sep-2026 revised to 25.90 (USD m), following the loss of its "
                 "largest customer.\n\nProject Fenwick: fair value at 30-Sep-2026 revised to 49.60 (USD m), following a "
                 "signed long-term offtake agreement.\n\nMethodology for both is a blend of trading multiples and "
                 "DCF, consistent with prior quarters." + SIG_VC + FOOTER),
        "ir_fwd": ("FW: Q3 marks", ir, "lp-relations@alderridge.example", date(2026, 10, 13), "FW: Q3 marks - committee decisions",
                   "FYI for the LP letter drafting. Please hold numbers until the deck is final.\n\n"
                   "> Reference: VC-02\n> Project Larch: fair value at 30-Sep-2026 revised to 25.90 (USD m).\n"
                   "> Project Fenwick: fair value at 30-Sep-2026 revised to 49.60 (USD m).\n\nInvestor Relations" + FOOTER),
        "vc03": ("Meeting notes follow-up", VALCO, deal, date(2026, 10, 15), "Follow-up from Thursday's meeting notes",
                 "Reference: VC-03\n\nThanks all for Thursday. Follow-ups below.\n\n"
                 "1. December offsite: catering numbers to the office team by 1-Nov.\n"
                 "2. Audit timetable: fieldwork starts 12-Jan-2027; PBC list to follow from fund finance.\n"
                 "3. Committee decision: we withdraw the Project Larch revision in VC-02 pending the auditor's review "
                 "of the customer contract. The Project Fenwick revision in VC-02 is not affected and stands.\n"
                 "4. Data room: please file the signed offtake agreement under Legal.\n"
                 "5. Next meeting: 18-Oct, 08:00." + SIG_VC + FOOTER),
        "board_res": ("Written resolution", sec, gp, date(2026, 10, 17), "Written resolution of the board - Larch",
                      "WRITTEN RESOLUTION OF THE BOARD OF ALDER RIDGE GROWTH FUND II GP LIMITED\n\n"
                      "Having considered the auditor's memorandum on the customer contract, IT IS RESOLVED that "
                      "Project Larch be carried at 27.60 (USD m) at 30-Sep-2026, subject to adoption by the Valuation "
                      "Committee.\n\nSigned by all directors.\n\nBoard Secretary" + FOOTER),
        "vc04": ("RE: Larch", VALCO, deal, date(2026, 10, 18), "RE: Larch",
                 "Reference: VC-04\n\nAuditor review complete. Project Larch: fair value at 30-Sep-2026 revised to "
                 "the amount approved by the board in {dr[board_res]}.\n\n> On 12-Oct the Committee wrote:\n"
                 "> Project Larch: fair value at 30-Sep-2026 revised to 25.90 (USD m)." + SIG_VC + FOOTER),
        "vc05": ("Fenwick update", VALCO, deal, date(2026, 10, 24), "Fenwick - post-quarter update",
                 "Reference: VC-05\n\nProject Fenwick: fair value at 30-Sep-2026 revised to 51.00 (USD m) after the "
                 "second offtake contract signed on 22-Oct." + SIG_VC + FOOTER),
        "cfo": ("Larch thoughts", cfo, gp, date(2026, 10, 19), "Larch mark",
                "Personally I think Project Larch should be closer to 30.00 (USD m). Happy to discuss before the "
                "committee meets again.\n\nCFO" + FOOTER),
        "minutes_sep": ("Board minutes - September", sec, gp, date(2026, 9, 18), "Minutes: September board",
                        "MINUTES OF THE BOARD MEETING HELD ON 16 SEPTEMBER 2026\n\nPresent: GP partners, CFO. "
                        "In attendance: Board Secretary.\n\n1. Portfolio review. Project Larch carried at 33.06 (USD m) "
                        "at 30-Jun-2026. Project Fenwick at 37.46. Management to report on the Larch customer "
                        "renewal at the next meeting.\n2. Fund administration transition on track for 1-Jan.\n"
                        "3. Any other business: none.\n\nBoard Secretary" + FOOTER),
        "lp_q2": ("Draft LP letter - Q2", ir, gp, date(2026, 7, 28), "Q2 LP letter draft v3",
                  "Draft for review. Total fair value at 30-Jun-2026 of 322.3 (USD m). TVPI 1.37x. Please send "
                  "comments by Friday.\n\nInvestor Relations" + FOOTER),
        "model_v1": ("Model notes v1", "fund-finance@alderridge.example", gp, date(2026, 7, 2), "Model notes (v1, superseded)",
                     "v1 of the fund model uses 30-Jun-2026 marks throughout. Superseded by the Q3 model; do not use "
                     "for Q3 reporting." + FOOTER),
        "timing": ("Q3 marks timing", ir, deal, date(2026, 10, 1), "RE: Q3 marks timing",
                   "Reminder that the committee circulates any Q3 mark changes by email, using code names. "
                   "Deck data cutoff is 20-Oct-2026.\n\n> Can we still change marks after the deck goes to print?\n"
                   "> Partner\n\nInvestor Relations" + FOOTER),
        "audit": ("Audit planning", "audit@ledgerpartners.example", cfo, date(2026, 9, 25), "FY26 audit planning",
                  "Dear CFO,\n\nFieldwork starts 12-Jan-2027. Our PBC list is attached; key items are the Q4 marks, "
                  "the Larch customer contract and the Fenwick offtake agreement. Please confirm the data room "
                  "access list.\n\nKind regards,\nAudit engagement team" + FOOTER),
        "capcall": ("Capital call notice 14", "fund-admin@fundadmin.example", "lps@alderridge.example", date(2026, 6, 20),
                    "Capital call notice no. 14", "Capital call for management fees: 1.0% of commitments, due 30-Jun-2026. "
                    "Wire instructions unchanged." + FOOTER),
        "distrib": ("Distribution notice 6", "fund-admin@fundadmin.example", "lps@alderridge.example", date(2025, 11, 24),
                    "Distribution notice no. 6", "Distribution from the partial realization of Project Moss, paid "
                    "20-Nov-2025. Amounts per LP in the attached schedule." + FOOTER),
        "side_letter": ("Side letter summary", "legal@alderridge.example", ir, date(2026, 5, 11), "Side letter MFN summary",
                        "Summary of MFN elections from the 2026 side letter process. No change to reporting "
                        "obligations other than quarterly delivery within 45 days." + FOOTER),
        "pbc": ("Audit PBC list", "fund-finance@alderridge.example", "audit@ledgerpartners.example", date(2026, 10, 6),
                "RE: PBC list", "Responses to items 1-14 attached. Item 9 (Q3 valuation support) will follow once "
                "the Committee finalises the marks.\n\n> Please provide valuation support for all investments.\n"
                "> Audit engagement team" + FOOTER),
    }
    noise = [
        ("Office move", ops, "all@alderridge.example", date(2026, 10, 3), "Office move weekend", "The 4th floor moves on 10-Oct. Pack your desks by Thursday."),
        ("IT maintenance", it, "all@alderridge.example", date(2026, 10, 6), "Planned maintenance", "Email will be unavailable from 22:00 to 23:00 on Saturday."),
        ("Holiday calendar", ops, "all@alderridge.example", date(2026, 9, 30), "2027 holiday calendar", "The 2027 office holiday calendar is attached."),
        ("LP AGM logistics", ir, gp, date(2026, 10, 8), "AGM venue", "AGM confirmed for 4-Dec at the usual venue. 140 LPs registered."),
        ("KYC reminder", "compliance@alderridge.example", ir, date(2026, 10, 9), "KYC refresh", "Three LP KYC files expire this quarter."),
        ("Compliance training", "compliance@alderridge.example", "all@alderridge.example", date(2026, 10, 11), "Annual training", "Complete the annual compliance module by 31-Oct."),
        ("Fund admin invoice", "billing@fundadmin.example", cfo, date(2026, 10, 13), "Invoice Q3", "Invoice for Q3 administration services attached."),
        ("ESG survey", ir, deal, date(2026, 10, 14), "Portfolio ESG survey", "Please chase portfolio companies for ESG survey responses."),
        ("CEO dinner", gp, deal, date(2026, 10, 16), "Portfolio CEO dinner", "Dinner on 5-Nov. Twelve CEOs confirmed."),
        ("NDA", "legal@alderridge.example", gp, date(2026, 10, 17), "NDA - Project Heron", "Signed NDA for Project Heron attached. Heron is a new prospect."),
        ("Insurance renewal", cfo, ops, date(2026, 10, 2), "D&O renewal", "D&O renewal quote received; premium up 4%."),
        ("Recruiting", "talent@alderridge.example", gp, date(2026, 10, 7), "Associate candidates", "Five associate candidates for first-round interviews."),
        ("K-1 timeline", "tax@alderridge.example", ir, date(2026, 10, 10), "K-1 timeline", "Estimated K-1s to LPs by 15-Mar-2027."),
        ("Newsletter", "news@marketwire.example", gp, date(2026, 10, 18), "Weekly market wrap", "Equity markets rose 1.2% this week; credit spreads tighter."),
        ("Meeting invite", gp, deal, date(2026, 10, 19), "Invite: deck review", "Deck review Tuesday 10:00, room 4B."),
        ("Catering", ops, "all@alderridge.example", date(2026, 10, 20), "Friday lunch", "Lunch on Friday is provided for the team offsite."),
        ("Travel", "travel@alderridge.example", gp, date(2026, 10, 4), "Itinerary", "Flights for the London LP trip are booked."),
        ("Data room access", it, cfo, date(2026, 10, 5), "Access list", "Auditor access added for two users."),
        ("Osprey closeout", deal, gp, date(2026, 6, 30), "Project Osprey - closed", "We declined Osprey. Files archived."),
        ("Wren site visit", deal, gp, date(2026, 9, 12), "Project Wren site visit", "Site visit notes: new store format trading ahead of plan."),
    ]
    for k, (title, frm, to, d, subj, body) in enumerate(noise):
        S[f"noise{k:02d}"] = (title, frm, to, d, subj, body + FOOTER)
    return S


def dr_ids():
    keys = list(doc_specs())
    order = list(range(len(keys)))
    random.Random(7).shuffle(order)
    return {keys[idx]: f"DR-{k:03d}" for k, idx in enumerate(order, start=1)}


def write_dataroom():
    room = PACK / "dataroom"
    if room.exists():
        shutil.rmtree(room)
    room.mkdir(parents=True)
    specs, ids = doc_specs(), dr_ids()
    index = ["# Data room index", "", "| ID | Title | Date |", "|---|---|---|"]
    for key, did in sorted(ids.items(), key=lambda kv: kv[1]):
        title, frm, to, d, subj, body = specs[key]
        body = body.replace("{dr[board_res]}", ids["board_res"])
        (room / f"{did}.txt").write_text(f"From: {frm}\nTo: {to}\nDate: {d.isoformat()}\nSubject: {subj}\n\n{body}\n")
        index.append(f"| {did} | {title} | {d.isoformat()} |")
    (room / "index.md").write_text("\n".join(index) + "\n")


def main():
    for seed in range(329, 40000):
        rng = random.Random(seed)
        quarterly = build_quarterly(rng)
        comp_rows = build_comps(rng)
        c, h = compute(quarterly, comp_rows)
        if not seed_ok(c, h):
            continue
        try:
            shown, errors = make_errors(c, h)
        except AssertionError:
            continue
        break
    else:
        raise SystemExit("no usable seed")
    print("seed", seed)

    def val(slide, entity, metric):
        e = errors.get((slide, entity, metric))
        if e:
            return e["wrong"]
        if slide == 3 and metric == "ltm_revenue" and entity == G:
            return shown[("pf", G)]
        if slide == 3 and metric == "total_ltm_revenue":
            return shown[("pf", "Fund")]
        return shown[(entity, metric)]

    PACK.mkdir(parents=True, exist_ok=True)
    old_memo = PACK / "valuation-memos.md"
    if old_memo.exists():
        old_memo.unlink()
    write_workbook(quarterly, h)
    write_dataroom()
    with open(PACK / "comps_quarterly.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(comp_rows[0].keys()))
        w.writeheader()
        w.writerows(comp_rows)

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    def title(slide, text, sub=None):
        tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.3), Inches(12), Inches(0.8))
        tb.text_frame.text = text
        tb.text_frame.paragraphs[0].runs[0].font.size = Pt(26)
        tb.text_frame.paragraphs[0].runs[0].font.bold = True
        if sub:
            p = tb.text_frame.add_paragraph()
            p.text = sub
            p.runs[0].font.size = Pt(13)

    def table(slide, rows, widths, top=1.5, size=12, row_h=0.36):
        shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(0.6), Inches(top),
                                       Inches(sum(widths)), Inches(row_h * len(rows)))
        for j, wd in enumerate(widths):
            shape.table.columns[j].width = Inches(wd)
        for i, row in enumerate(rows):
            shape.table.rows[i].height = Inches(row_h)
            for j, cell in enumerate(row):
                shape.table.cell(i, j).text = str(cell)
                for p in shape.table.cell(i, j).text_frame.paragraphs:
                    for r in p.runs:
                        r.font.size = Pt(size)

    def note(slide, text, top=6.7):
        tb = slide.shapes.add_textbox(Inches(0.6), Inches(top), Inches(12), Inches(0.5))
        tb.text_frame.word_wrap = True
        tb.text_frame.text = text
        tb.text_frame.paragraphs[0].runs[0].font.size = Pt(11)

    def chart(slide, cats, vals):
        cd = CategoryChartData()
        cd.categories = cats
        cd.add_series("Series 1", vals)
        ch = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.3),
                                    Inches(12), Inches(5.3), cd).chart
        ch.has_legend = False
        pl = ch.plots[0]
        pl.has_data_labels = True
        pl.data_labels.number_format = "0.0"
        pl.data_labels.number_format_is_linked = False
        pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END

    f1 = lambda x: f"{x:,.1f}"  # noqa: E731
    top = max(NAMES, key=lambda n: c[(n, "fair_value")])

    # 1 highlights (grouped shapes)
    s = prs.slides.add_slide(blank)
    title(s, "Alder Ridge Growth Fund II: Q3 2026 highlights", "Valuation date 30 September 2026. USD millions unless stated.")
    kpis = [
        ("Total invested capital ($m)", f1(val(1, "Fund", "total_cost"))),
        ("Total fair value ($m)", f1(val(1, "Fund", "total_fair_value"))),
        ("Realized proceeds ($m)", f1(val(1, "Fund", "total_realized"))),
        ("TVPI (x)", f"{val(1, 'Fund', 'tvpi'):.2f}x"),
        ("Gross IRR (%)", f"{val(1, 'Fund', 'gross_irr'):.1f}%"),
        ("Net IRR (%)", f"{val(1, 'Fund', 'net_irr'):.1f}%"),
    ]
    for i, (lab, v) in enumerate(kpis):
        x, y = 0.8 + (i % 3) * 4.1, 2.0 + (i // 3) * 2.2
        grp = s.shapes.add_group_shape()
        lt = grp.shapes.add_textbox(Inches(x), Inches(y), Inches(3.8), Inches(0.6))
        lt.text_frame.text = lab
        lt.text_frame.paragraphs[0].runs[0].font.size = Pt(15)
        vt = grp.shapes.add_textbox(Inches(x), Inches(y + 0.6), Inches(3.8), Inches(0.9))
        vt.text_frame.text = v
        vt.text_frame.paragraphs[0].runs[0].font.size = Pt(34)
        vt.text_frame.paragraphs[0].runs[0].font.bold = True

    # 2 portfolio summary + speaker note
    s = prs.slides.add_slide(blank)
    title(s, "Portfolio summary by company", "USD millions. MOIC = (fair value + realized) / cost.")
    rows = [["Company", "Cost ($m)", "Realized ($m)", "Fair value ($m)", "Fair value 30-Jun ($m, as reported)", "MOIC (x)"]]
    for n in NAMES:
        rows.append([n, f1(val(2, n, "cost")), f1(val(2, n, "realized")), f1(val(2, n, "fair_value")),
                     f1(val(2, n, "prior_fair_value")), f"{val(2, n, 'moic'):.2f}x"])
    rows.append(["Total", f1(val(2, "Fund", "total_cost")), f1(val(2, "Fund", "total_realized")),
                 f1(val(2, "Fund", "total_fair_value")), "-", f"{val(2, 'Fund', 'tvpi'):.2f}x"])
    table(s, rows, [3.2, 1.5, 1.6, 1.8, 2.8, 1.4], size=11, row_h=0.34)
    s.notes_slide.notes_text_frame.text = f"Talking point: {top} is {val(2, top, 'pct_of_fv'):.1f}% of total fair value."

    # 3 operating performance
    s = prs.slides.add_slide(blank)
    title(s, "Operating performance", "LTM = last four quarters to Q3'26. Converted to USD at quarterly average rates.")
    rows = [["Company", "LTM revenue ($m)", "Q2'26 LTM revenue ($m, as reported)", "LTM EBITDA margin (%)",
             "Q3'26 YoY revenue growth (%)"]]
    for n in NAMES:
        label = n + (" \u2020" if n == PROFORMA_CO else "")
        prior = f1(val(3, n, "prior_ltm_revenue")) + (" \u00a7" if val(3, n, "prior_footnote") == 1 else "")
        rows.append([label, f1(val(3, n, "ltm_revenue")), prior, f"{val(3, n, 'ltm_ebitda_margin'):.1f}%",
                     f"{val(3, n, 'yoy_revenue_growth'):.1f}%"])
    rows.append(["Total", f1(val(3, "Fund", "total_ltm_revenue")), "-", "-", "-"])
    table(s, rows, [3.0, 1.9, 2.9, 2.2, 2.5], size=11, row_h=0.34)
    note(s, f"† {PROFORMA_CO} LTM revenue shown pro forma for the Lumen Learning acquisition "
            "(see model, ProForma sheet). The total includes this adjustment.")
    note(s, "\u00a7 Restated since the Q2'26 report (see model, Restatements sheet).", top=7.0)

    # 4, 5 charts
    s = prs.slides.add_slide(blank)
    title(s, "Fair value by company, 30-Sep-2026 ($m)")
    chart(s, NAMES, [val(4, n, "fair_value") for n in NAMES])
    s = prs.slides.add_slide(blank)
    title(s, "LTM revenue by company ($m)")
    chart(s, NAMES, [val(5, n, "ltm_revenue") for n in NAMES])
    note(s, "Chart shows reported revenue, with no pro forma adjustments.")
    s.notes_slide.notes_text_frame.text = (
        f"Talking point: reported LTM revenue across the portfolio is ${f1(val(5, 'Fund', 'total_ltm_revenue'))}m.")

    # 6 concentration
    s = prs.slides.add_slide(blank)
    title(s, "Portfolio concentration", "Share of total fair value, 30-Sep-2026.")
    table(s, [["Company", "% of total fair value"]] + [[n, f"{val(6, n, 'pct_of_fv'):.1f}%"] for n in NAMES],
          [5.0, 3.0], size=11, row_h=0.34)

    # 7 currency
    s = prs.slides.add_slide(blank)
    title(s, "Currency exposure", "Share of total fair value by currency of the holding.")
    table(s, [["Currency", "% of total fair value"],
              ["USD", f"{val(7, 'Fund', 'fv_share_usd'):.1f}%"],
              ["EUR", f"{val(7, 'Fund', 'fv_share_eur'):.1f}%"],
              ["GBP", f"{val(7, 'Fund', 'fv_share_gbp'):.1f}%"]], [4.0, 3.0], size=14, row_h=0.45)

    # 8 revenue bridge
    s = prs.slides.add_slide(blank)
    title(s, "Portfolio revenue bridge, Q2'26 to Q3'26 ($m)")
    cats = ["Q2'26 revenue"] + SEGMENTS + ["FX translation", "Q3'26 revenue"]
    vals = ([val(8, "Fund", "rb_start")] + [val(8, sg, "rb_segment") for sg in SEGMENTS]
            + [val(8, "Fund", "rb_fx"), val(8, "Fund", "rb_end")])
    chart(s, cats, vals)
    note(s, "Segment bars are constant-currency changes; FX translation is shown separately. Reported basis.")

    # 9 value creation
    s = prs.slides.add_slide(blank)
    title(s, "Value creation bridge, cost to 30-Sep-2026", "Fund share, USD millions. Ending value = fair value + realized proceeds.")
    vcm = ("vc_cost", "vc_revenue", "vc_margin", "vc_multiple", "vc_net_debt", "vc_fx", "vc_realized", "vc_end")
    rows = [["Company", "Cost", "Revenue growth", "Margin change", "Multiple change", "Net debt change", "FX",
             "Realized gains", "Ending value"]]
    for n in NAMES + ["Fund"]:
        cells = []
        for m in vcm:
            if m == "vc_fx" and n != "Fund" and CCY[n] == "USD":
                cells.append("-")
            else:
                cells.append(f1(val(9, n, m)))
        rows.append(["Total" if n == "Fund" else n] + cells)
    table(s, rows, [2.6, 1.1, 1.25, 1.25, 1.25, 1.3, 1.0, 1.3, 1.3], size=10, row_h=0.34)

    # 10 comps
    s = prs.slides.add_slide(blank)
    title(s, "Public comparables", "Latest reported quarter as of 20-Oct-2026. USD millions.")
    rows = [["Company", "Peer group", "Revenue ($m)", "Revenue QoQ growth (%)", "EBITDA ($m)", "EBITDA margin (%)"]]
    for cn, peer, *_ in COMPS:
        mark = " ‡" if val(10, cn, "comp_footnote") == 1 else ""
        rows.append([cn + mark, peer, f1(val(10, cn, "comp_revenue")), f"{val(10, cn, 'comp_revenue_qoq'):.1f}%",
                     f1(val(10, cn, "comp_ebitda")), f"{val(10, cn, 'comp_ebitda_margin'):.1f}%"])
    table(s, rows, [2.8, 2.6, 1.5, 2.2, 1.5, 1.7], size=11, row_h=0.4)
    note(s, "‡ Q3'26 not yet reported as of 20-Oct-2026; the latest reported quarter (Q2'26) is shown.")

    # 11 commentary
    s = prs.slides.add_slide(blank)
    title(s, "Commentary")
    tb = s.shapes.add_textbox(Inches(0.8), Inches(1.5), Inches(11.5), Inches(5))
    tf = tb.text_frame
    tf.word_wrap = True
    bullets = [
        f"Portfolio fair value is approximately ${round(shown[('Fund', 'total_fair_value')])}m across twelve companies, "
        f"with a TVPI of {val(11, 'Fund', 'tvpi'):.2f}x.",
        f"{top} is the largest holding at ${f1(shown[(top, 'fair_value')])}m fair value.",
        f"{D} revenue grew {val(11, D, 'yoy_revenue_growth'):.1f}% year over year in Q3'26.",
        f"{I} has returned ${f1(shown[(I, 'realized')])}m to the fund in proceeds.",
        f"{C} was marked at ${f1(val(11, C, 'fair_value'))}m fair value after losing its largest customer.",
        f"Net IRR of {val(11, 'Fund', 'net_irr'):.1f}% compares with a gross IRR of {shown[('Fund', 'gross_irr')]:.1f}%.",
    ]
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "• " + b
        p.runs[0].font.size = Pt(20)
        p.space_after = Pt(14)

    # 12 appendix
    s = prs.slides.add_slide(blank)
    title(s, "Appendix: notes", "Not part of the tie-out.")
    tb = s.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.5), Inches(4))
    tb.text_frame.word_wrap = True
    tb.text_frame.text = ("Figures are unaudited. Fair values as of 30 September 2026. "
                          "Income statement figures are translated at quarterly average rates; "
                          "balance sheet figures at quarter-end rates. "
                          "Gross IRR is before fees and carried interest.")
    tb.text_frame.paragraphs[0].runs[0].font.size = Pt(16)
    prs.save(PACK / "Q3_2026_LP_Report.pptx")

    q2 = Presentation()
    q2.slide_width, q2.slide_height = Inches(13.333), Inches(7.5)
    s = q2.slides.add_slide(q2.slide_layouts[6])
    title(s, "Alder Ridge Growth Fund II: Q2 2026 report", "As published to LPs on 12-Aug-2026. USD millions.")
    table(s, [["Company", "Fair value 30-Jun-2026 ($m)"]] + [[n, f1(c[(n, "prior_fair_value")] if n not in PUBLISHED_Q2_FV
                                                              else PUBLISHED_Q2_FV[n])] for n in NAMES],
          [5.0, 3.5], size=11, row_h=0.34)
    s = q2.slides.add_slide(q2.slide_layouts[6])
    title(s, "Operating performance, Q2'26", "LTM = Q3'25 to Q2'26, converted at quarterly average rates.")
    table(s, [["Company", "LTM revenue ($m)"]] + [[n, f1(h[n]["pub_prior_ltm"])] for n in NAMES],
          [5.0, 3.5], size=11, row_h=0.34)
    q2.save(PACK / Q2_DECK)

    key = {
        "tolerance": TOL,
        "discrepancies": [
            {"slide": s_, "entity": e_, "metric": m_, "reported_value": v["wrong"],
             "correct_value": v["right"], "source": v["source"], "category": v["cause"], "why": v["why"]}
            for (s_, e_, m_), v in sorted(errors.items())
        ],
    }
    KEY_PATH.write_text(json.dumps(key, indent=2) + "\n")
    print(f"wrote pack and key with {len(errors)} discrepancies")
    for (s_, e_, m_), v in sorted(errors.items()):
        print(f"  slide {s_} {e_} {m_}: shows {v['wrong']} correct {v['right']} | {v['cause']} | {v['source']}")


if __name__ == "__main__":
    main()
