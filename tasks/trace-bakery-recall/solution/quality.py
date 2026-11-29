"""Condition all possible last-mile placements on the same upstream marker history."""
from collections import defaultdict
from itertools import permutations

def visible_quality(rows,known,stock_at):
    versions={}
    for r in rows:
        if r['filed_at']<=known and (r['id'] not in versions or r['rev']>versions[r['id']]['rev']):
            versions[r['id']]=r
    return [r for r in versions.values() if r['status']=='POSTED' and r['sampled_at']<=stock_at]

def projections(groups,clues,marker,target):
    """Keep pairs of target/marker tote sets because both arise from just one label pairing."""
    for g,desc in groups.items():
        identities={k:(x['supplier'],x['lot']) for k,x in desc['labels'].items()}
        if marker not in identities.values():continue
        totes=desc['totes']
        tests=[([totes.index(t) for t in r['totes']],set(r['labels']),r['matches']) for r in clues[g]]
        patterns=set()
        for labels in permutations(identities):
            if all(sum(labels[i] in keys for i in positions)==n for positions,keys,n in tests):
                signal=frozenset(t for t,l in zip(totes,labels) if identities[l]==marker)
                reported=frozenset(t for t,l in zip(totes,labels) if identities[l]==target)
                patterns.add((signal,reported))
        return g,patterns
    return None,{(frozenset(),frozenset())}

def scenarios(book, groups, scans, notes, filings, target, ordinary_placements):
    from custody import placement_options
    from labels import permitted_totes
    owner,options=permitted_totes(groups,scans,target)
    if not notes:return owner,[(options,ordinary_placements)]
    marker=notes[0]['supplier'],notes[0]['lot']
    group,patterns=projections(groups,scans,marker,target)
    by_van=defaultdict(list)
    for n in notes:
        if (n['supplier'],n['lot'])!=marker:raise ValueError('The incident has multiple marker registrations.')
        by_van[n['shipment']].append(n)
        if n['shipment'] not in book.vans:raise ValueError('A sample references an absent van.')
    possible={}
    result=[]
    for marked,reported in patterns:
        if marked not in possible:
            possible[marked]=placement_options(book,filings,(marker,marked,by_van))
        placement=possible[marked]
        if placement is not None:
            world=options.copy()
            if group is not None:world[group]={reported}
            result.append((world,placement))
    if not result:raise ValueError('No joint history matches the quality records.')
    return owner,result
