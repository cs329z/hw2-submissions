"""Reconstruct each physically feasible assignment from depot cases to signed shop tags."""
from collections import Counter, defaultdict
from itertools import permutations

def scans_by_van(rows, known):
    current={}
    for row in rows:
        if row['filed_at']<=known and (row['id'] not in current or row['rev']>current[row['id']]['rev']):
            current[row['id']]=row
    vans=defaultdict(list)
    for row in current.values():
        if row['status']=='POSTED':
            vans[row['shipment']].append(row)
    return vans

def remaining(book, original, sales):
    stock=original.copy()
    metadata=book.catalog['lots']
    for spec in sales:
        sku=spec['sku']
        wanted=spec['n']*(book.catalog['skus'][sku] if spec['u']=='case' else 1)
        eligible=[lot for lot in stock if metadata[lot]['sku']==sku and
                  ('lot' not in spec or lot==spec['lot'])]
        for lot in sorted(eligible,key=lambda lot:(metadata[lot]['expiry'],lot)):
            used=min(wanted,stock[lot])
            stock[lot]-=used
            wanted-=used
            if not stock[lot]:del stock[lot]
            if wanted==0:break
        if wanted:return None
    return stock

def placement_options(book, filings, quality=None):
    """Return possible counter configurations by shop and possible lots remaining at each tag."""
    by_shop={}
    possible_roots=defaultdict(set)
    quantities={}
    for shipment,van in book.vans.items():
        tags=sorted(van['tags'])
        tests=[] if quality is None else quality[2].get(shipment,[])
        if any(t['tag'] not in van['tags'] or van['received'][t['tag']]>t['sampled_at'] for t in tests):return None
        if not tags:continue
        local=set(tags)
        scans=[r for r in filings[shipment] if local.issuperset(r['tags'])]
        viable={}
        for tag in tags:
            store,n=van['tags'][tag]
            viable[tag]={case:left for case,stock in van['cases'].items() if sum(stock.values())==n
                         and (left:=remaining(book,stock,[pick for _,pick in van['sales'][tag]])) is not None}
        for test in tests:
            marker,marked,_=quality
            tag=test['tag']
            earlier=[pick for at,pick in van['sales'][tag] if at<=test['sampled_at']]
            for case in list(viable[tag]):
                at_sample=remaining(book,van['cases'][case],earlier)
                sampled=[lot for lot in at_sample if book.catalog['lots'][lot]['sku']==test['sku']]
                hit=any(marker in book.origins[lot] or not marked.isdisjoint(book.origins[lot]) for lot in sampled)
                if not sampled or hit!=test['positive']:
                    del viable[tag][case]
        store_shapes=defaultdict(set)
        any_world=False
        for cases in permutations(van['cases'],len(tags)):
            assigned=dict(zip(tags,cases))
            if not all(case in viable[tag] for tag,case in assigned.items()):continue
            if not all(sum(assigned[t] in scan['cases'] for t in scan['tags'])==scan['matches'] for scan in scans):continue
            any_world=True
            stock_by_store=defaultdict(Counter)
            for tag,case in assigned.items():
                store,_=van['tags'][tag]
                stock=viable[tag][case]
                stock_by_store[store].update(stock)
                quantities[store,tag]=sum(stock.values())
                for lot in stock:
                    possible_roots[store,tag].update(book.origins[lot])
            for store,stock in stock_by_store.items():
                store_shapes[store].add(tuple(sorted(stock.items())))
        if not any_world:
            if quality is not None:return None
            raise ValueError('No legal signed-case placement for '+shipment)
        for store,shapes in store_shapes.items():
            if store in by_shop:raise ValueError('Unexpectedly correlated van routes at '+store)
            by_shop[store]=[Counter(dict(shape)) for shape in sorted(shapes)]
    return by_shop,possible_roots,quantities
