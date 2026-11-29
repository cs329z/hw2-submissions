"""Fairness check: list every wrong theory that fits the history.

A theory is the legacy behavior with 1-3 misreadings from generator/mutants.py
applied. It is "ambiguous" if it reproduces every history month's output exactly
but gives a wrong answer for May, without misreading anything that only matters in
May (memos 5 and 6, memo precedence, negative-stock receipts) -- those can only be
learned by reading the text, which is intended. A fair task has none.

Theories that stack per-memo timing patches (memo_k_*) on top of a global clock
rule (memo_clock_*) are skipped: e.g. "always UTC-8, except memos 3 and 4 an hour
earlier" just spells out daylight saving time as special cases; it agrees with the
Pacific-time reading on every memo the history covers, so no history could refute
it. Per-memo patches on their own (like "memo 1 was an hour late") must be refuted.

Run: python3 generator/ambiguity.py <task_dir> [history_dir]
"""
import csv,sys,importlib.util
from itertools import combinations
from pathlib import Path
T=Path(sys.argv[1]); hist=Path(sys.argv[2]) if len(sys.argv)>2 else T/'environment/history'
sys.path.insert(0,str(T/'generator')); import mutants
MAY_ONLY={'ignore_memo_5','ignore_memo_6','location_memo_always_wins','memo_6_from_midnight',
          'memos_ignore_location','receipts_rejected_if_still_negative',
          'memo_5_at_utc','memo_6_at_utc'}  # applying Pacific time to the May memos is the extra step
src0=(T/'solution/reconcile.py').read_text()
def combo(names):
    s=src0
    for n in names:
        for old,new in mutants.MUTANTS[n]:
            if old=="REMOVE_MEMO":
                s="".join(l for l in s.splitlines(keepends=True) if not l.rstrip().endswith(f"# memo {new}")); continue
            if old not in s: return None
            s=s.replace(old,new,1)
    ns={'__name__':'c'};exec(compile(s,'c','exec'),ns);return ns['reconcile']
def recorded(m):
    out=m/'output'; rd=lambda f: list(csv.DictReader((out/f).open()))
    F={(r['item'],r['location']):int(r['quantity']) for r in rd('final_stock.csv')}
    RJ={r['txn_id'] for r in rd('rejected.csv')}
    BO={r['txn_id']:(r['item'],r['location'],int(r['quantity'])) for r in rd('backorders.csv')} if (out/'backorders.csv').exists() else None
    return F,RJ,BO
months=[(m/'data',recorded(m)) for m in sorted(hist.iterdir())]
spec=importlib.util.spec_from_file_location('r',T/'solution/reconcile.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
may=r.reconcile(T/'environment/data'); may=(may[0],set(may[1]),may[2])
pool=[n for n in mutants.MUTANTS if n not in MAY_ONLY]
bad=[]
for k in (1,2,3):
    for c in combinations(pool,k):
        if any(n.startswith('memo_clock_') for n in c) and \
                any(n.startswith('memo_') and n[5].isdigit() for n in c):
            continue
        fn=combo(c)
        if fn is None:
            if len(c) == 1: raise SystemExit(f"mutant {c[0]} no longer applies")
            continue
        ok=True
        for d,(F,RJ,BO) in months:
            try: f,rj,bo=fn(d)
            except Exception: ok=False; break
            if f!=F or set(rj)!=RJ or (BO is not None and bo!=BO): ok=False; break
        if not ok: continue
        try: f,rj,bo=fn(T/'environment/data')
        except Exception: continue
        if (f,set(rj),bo)!=may: bad.append(c)
print(len(bad),'ambiguous wrong theories:',bad[:12])
