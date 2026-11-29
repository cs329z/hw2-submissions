"""Resolve feasible tote labels and exact per-store exposure for the public task."""
from collections import Counter, defaultdict
from itertools import permutations, product


def visible_scans(scans, cutoff):
    current={}
    for row in scans:
        previous=current.get(row['id'])
        if row['filed_at']<=cutoff and (previous is None or row['rev']>previous['rev']):
            current[row['id']]=row
    by_group=defaultdict(list)
    for row in current.values():
        if row['status']=='POSTED':
            by_group[row['group']].append(row)
    return by_group


def permitted_totes(groups, scans, ingredient):
    ownership={}
    options={}
    for g,desc in groups.items():
        totes=desc['totes']
        ownership.update({t:g for t in totes})
        suspect={label for label,data in desc['labels'].items()
                 if (data['supplier'],data['lot'])==ingredient}
        if not suspect:
            options[g]={frozenset()}
            continue
        constraints=[]
        for row in scans[g]:
            positions=[totes.index(t) for t in row['totes']]
            constraints.append((positions,set(row['labels']),row['matches']))
        possibilities=set()
        for allocation in permutations(desc['labels']):
            if all(sum(allocation[i] in subset for i in ix)==n for ix,subset,n in constraints):
                possibilities.add(frozenset(t for t,label in zip(totes,allocation) if label in suspect))
        if not possibilities:
            raise ValueError('No admissible labels in '+g)
        options[g]=possibilities
    return ownership,options


def store_bounds(stock, ancestry, ingredient, ownership, options):
    """Factor the ORs representing affected finished lots into independent components."""
    base=0
    possible_rows=[]
    weights=[]
    cover=defaultdict(dict)
    adjacent=defaultdict(set)
    for lot,n in stock.items():
        roots=ancestry[lot]
        if ingredient in roots:
            base+=n
            possible_rows.append(lot)
            continue
        local=defaultdict(set)
        for root in roots:
            if isinstance(root,str):
                local[ownership[root]].add(root)
        relevant={}
        constant=False
        for g,used in local.items():
            hits={pat for pat in options[g] if used.intersection(pat)}
            if hits and len(hits)==len(options[g]):
                constant=True
                break
            if hits:
                relevant[g]=hits
        if not constant and not relevant:
            continue
        possible_rows.append(lot)
        if constant:
            base+=n
            continue
        bit=1<<len(weights)
        weights.append(n)
        for g,hits in relevant.items():
            adjacent[g].update(relevant)
            for pat in options[g]:
                cover[g][pat]=cover[g].get(pat,0)|(bit if pat in hits else 0)

    low=high=base
    todo=set(adjacent)
    while todo:
        stack=[todo.pop()]
        component=set(stack)
        while stack:
            neighbors=adjacent[stack.pop()]&todo
            todo-=neighbors
            stack.extend(neighbors)
            component.update(neighbors)
        masks={0}
        for g in component:
            masks={previous|mask for previous in masks for mask in set(cover[g].values())}
        totals=[sum(q for i,q in enumerate(weights) if mask&(1<<i)) for mask in masks]
        low+=min(totals)
        high+=max(totals)
    return possible_rows,low,high


def assess_world(book, ingredient, ownership, options, placements):
    per_site=defaultdict(Counter)
    for (site,held),rows in book.shelves.items():
        if book.catalog['sites'][site]=='STORE':
            for (_,_,lot),qty in rows.items():
                per_site[site][lot]+=qty
    by_shop, tag_roots, tag_counts = placements
    lots=[]; stores=[]; dispatch=[]
    for site in sorted(set(per_site) | set(by_shop)):
        minima=[]; maxima=[]; lots_to_pull=Counter()
        for counter_stock in by_shop.get(site,[Counter()]):
            stock=per_site[site] + counter_stock
            possible,mn,mx=store_bounds(stock,book.origins,ingredient,ownership,options)
            minima.append(mn)
            maxima.append(mx)
            for lot in possible:
                lots_to_pull[lot]=max(lots_to_pull[lot],stock[lot])
        if max(maxima):
            stores.append(dict(store=site,min_boxes=min(minima),max_boxes=max(maxima)))
        for lot,n in sorted(lots_to_pull.items()):
            lots.append(dict(store=site,sku=book.catalog['lots'][lot]['sku'],lot=lot,boxes=n))
    possible_bad_totes=set().union(*(pattern for patterns in options.values() for pattern in patterns))
    for (site,tag),roots in sorted(tag_roots.items()):
        if ingredient in roots or not roots.isdisjoint(possible_bad_totes):
            dispatch.append(dict(store=site,tag=tag,boxes=tag_counts[site,tag]))
    return dict(lots=lots,stores=stores,dispatch=dispatch)

def assess(book,ingredient,owner,worlds):
    views=[assess_world(book,ingredient,owner,options,placement) for options,placement in worlds]
    if len(views)==1:return views[0]
    lot_counts={};tag_counts={};ranges=[]
    for row in views:
        for item in row['lots']:
            key=item['store'],item['sku'],item['lot']
            lot_counts[key]=max(lot_counts.get(key,0),item['boxes'])
        for item in row['dispatch']:tag_counts[item['store'],item['tag']]=item['boxes']
        ranges.append({r['store']:(r['min_boxes'],r['max_boxes']) for r in row['stores']})
    stores=sorted(set().union(*(r.keys() for r in ranges)))
    return {'lots':[dict(store=s,sku=k,lot=l,boxes=q) for (s,k,l),q in sorted(lot_counts.items())],
            'dispatch':[dict(store=s,tag=t,boxes=q) for (s,t),q in sorted(tag_counts.items())],
            'stores':[dict(store=s,min_boxes=min(v.get(s,(0,0))[0] for v in ranges),
                           max_boxes=max(v.get(s,(0,0))[1] for v in ranges)) for s in stores]}
