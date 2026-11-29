"""For each wrong value, find where the true value is printed in the hidden filing (table, row label, units)."""
import json, sys, re
sys.path.insert(0, sys.argv[3] + '/oracle')
from extract import table_rows, clean, lhtml, scale_of, UNIT_RE
det = json.load(open(sys.argv[1] + '/verifier/details.json'))
T = sys.argv[2]
for n, f in sorted(det['filings'].items()):
    bad = [k for k, v in f['fields'].items() if not v['ok'] and k != 'period_end']
    if not bad or f['correct'] == 0:
        continue
    doc = lhtml.fromstring(open(f'{T}/tests/hidden/{n}', 'rb').read())
    tables = [t for t in doc.xpath('//table') if not t.xpath('ancestor::table')]
    for k in bad:
        want = f['fields'][k]['want']
        hits = []
        for ti, t in enumerate(tables):
            for l, v, raw in table_rows(t):
                for unit in (1, 1e3, 1e6):
                    if any(abs(x * unit - want) <= max(0.5 * unit, 1e-4 * abs(want)) for x in v):
                        hits.append((ti, l[:70], unit))
                        break
        print(f"{n} {k} want={want}: " + (" || ".join(f"T{ti} '{l}' x{u:g}" for ti, l, u in hits[:3]) or "NOT FOUND in tables"))
