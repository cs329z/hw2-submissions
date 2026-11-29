"""Minimize worst-case remaining physically possible exposure after two tote tests."""
from collections import Counter, defaultdict
from functools import lru_cache
from labels import permitted_totes


def choose_inspections(book,group_of,ingredient,roster,worlds):
    # The operational units are ordinary store/lot stocks or identifiable entire counter tags.
    # Count each unit once if any remaining joint history can put an affected box in it.
    ordinary=Counter()
    for (site,_),shelf in book.shelves.items():
        if book.catalog['sites'][site]=='STORE':
            for (_,_,lot),n in shelf.items():ordinary[lot]+=n
    units=[(n,[book.origins[lot]]*len(worlds)) for lot,n in ordinary.items()]
    all_tags=worlds[0][1][2]
    for tag,n in all_tags.items():
        if n:units.append((n,[p[1].get(tag,set()) for _,p in worlds]))
    totals=Counter()
    for n,roots in units:totals[tuple(frozenset(v) for v in roots)]+=n

    @lru_cache(None)
    def after(observations):
        per_world=[]
        for options,_ in worlds:
            bad=set()
            for group,patterns in options.items():
                candidates=[pat for pat in patterns if all((t in pat)==outcome
                            for t,outcome in observations if group_of[t]==group)]
                if not candidates:break
                bad.update(set().union(*candidates))
            else:
                per_world.append(bad)
                continue
            per_world.append(None)
        if all(bad is None for bad in per_world):return None
        return sum(n for roots,n in totals.items() if any(bad is not None and
                   (ingredient in history or not bad.isdisjoint(history)) for history,bad in zip(roots,per_world)))

    choices={}
    first_values={}
    for first in sorted(roster):
        branches={}
        for label,outcome in (('if_affected',True),('if_clear',False)):
            test=(first,outcome)
            if after((test,)) is None:
                branches[label]=None
                continue
            second_scores={}
            for second in roster:
                if second==first:continue
                leaves=[after(tuple(sorted((test,(second,yes))))) for yes in (True,False)]
                second_scores[second]=max(x for x in leaves if x is not None)
            branches[label]=second_scores
        choices[first]=branches
        first_values[first]=max(min(scores.values()) for scores in branches.values() if scores is not None)
    optimum=min(first_values.values())
    allowed={f:{branch:(None if scores is None else sorted(s for s,cost in scores.items() if cost<=optimum))
                for branch,scores in choices[f].items()} for f in choices if first_values[f]==optimum}
    first=min(allowed)
    plan={'worst_boxes':optimum,'first':first}
    plan.update({branch:seconds[0] if seconds is not None else None for branch,seconds in allowed[first].items()})
    return plan,{'worst_boxes':optimum,'first_options':allowed}
