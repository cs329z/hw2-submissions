"""Entry point for the bakery's reusable recall report."""
import glob
import itertools
import json
import os
import sys
from collections import defaultdict


class Box:
    __slots__ = ('sku', 'lot', 'expiry', 'entry_at', 'entry_id')

    def __init__(self, sku, lot, expiry, entry_at, entry_id):
        self.sku = sku
        self.lot = lot
        self.expiry = expiry
        self.entry_at = entry_at
        self.entry_id = entry_id

    def key(self):
        return (self.expiry, self.entry_at, self.entry_id, self.lot)


def pick_from_shelf(shelf, sku, n, u, catalog, lot=None):
    count = n * catalog['skus'][sku] if u == 'case' else n
    eligible = [b for b in shelf if b.sku == sku and (lot is None or b.lot == lot)]
    eligible.sort(key=lambda b: b.key())
    if len(eligible) < count:
        raise ValueError(f"Insufficient stock on shelf: need {count}, have {len(eligible)} for {sku}")
    chosen = eligible[:count]
    chosen_ids = set(id(b) for b in chosen)
    new_shelf = [b for b in shelf if id(b) not in chosen_ids]
    return chosen, new_shelf


def simulate_tag_sales(initial_boxes, sales_list, catalog):
    cur_boxes = list(initial_boxes)
    for sale in sales_list:
        pick = sale['data']['pick']
        sku = pick['sku']
        lot = pick.get('lot')
        u = pick['u']
        n = pick['n']
        count = n * catalog['skus'][sku] if u == 'case' else n
        match_idx = [i for i, b in enumerate(cur_boxes) if b.sku == sku and (lot is None or b.lot == lot)]
        match_idx.sort(key=lambda i: (cur_boxes[i].expiry, cur_boxes[i].lot))
        if len(match_idx) < count:
            return False, []
        chosen_idx = set(match_idx[:count])
        cur_boxes = [b for i, b in enumerate(cur_boxes) if i not in chosen_idx]
    return True, cur_boxes


def process_recall(incident_dir):
    with open(os.path.join(incident_dir, 'catalog.json')) as f:
        catalog = json.load(f)
    with open(os.path.join(incident_dir, 'recipes.jsonl')) as f:
        recipe_rows = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(incident_dir, 'totes.json')) as f:
        totes_data = json.load(f)
    with open(os.path.join(incident_dir, 'scans.jsonl')) as f:
        scan_rows = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(incident_dir, 'route_scans.jsonl')) as f:
        route_scan_rows = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(incident_dir, 'quality.jsonl')) as f:
        quality_rows = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(incident_dir, 'requests.json')) as f:
        requests_data = json.load(f)

    inspections_path = os.path.join(incident_dir, 'inspections.json')
    if os.path.exists(inspections_path):
        with open(inspections_path) as f:
            inspections_data = json.load(f)
    else:
        inspections_data = {}

    all_ledger_rows = []
    for fn in glob.glob(os.path.join(incident_dir, 'ledgers', '*.jsonl')):
        with open(fn) as f:
            for line in f:
                if line.strip():
                    all_ledger_rows.append(json.loads(line))

    # Transitive closure of recipes
    batches = {}
    for r in recipe_rows:
        if not r.get('used'):
            continue
        b = r['batch']
        if b not in batches:
            batches[b] = {'batches': set(), 'totes': set(), 'ingredients': set()}
        inp = r['input']
        if 'batch' in inp:
            batches[b]['batches'].add(inp['batch'])
        elif 'tote' in inp:
            batches[b]['totes'].add(inp['tote'])
        elif 'supplier' in inp and 'lot' in inp:
            batches[b]['ingredients'].add((inp['supplier'], inp['lot']))

    changed = True
    while changed:
        changed = False
        for b, data in batches.items():
            for pb in list(data['batches']):
                if pb in batches:
                    for ppb in batches[pb]['batches']:
                        if ppb not in data['batches']:
                            data['batches'].add(ppb)
                            changed = True
                    for t in batches[pb]['totes']:
                        if t not in data['totes']:
                            data['totes'].add(t)
                            changed = True
                    for ing in batches[pb]['ingredients']:
                        if ing not in data['ingredients']:
                            data['ingredients'].add(ing)
                            changed = True

    tote_to_group = {t: gid for gid, g in totes_data.items() for t in g['totes']}

    # Delivery group connected components
    adj = defaultdict(set)
    for b, data in batches.items():
        groups = set(tote_to_group[t] for t in data['totes'] if t in tote_to_group)
        for g1 in groups:
            for g2 in groups:
                adj[g1].add(g2)

    comp_map = {}
    visited = set()
    components = []
    for gid in totes_data:
        if gid not in visited:
            comp = []
            q = [gid]
            visited.add(gid)
            while q:
                curr = q.pop()
                comp.append(curr)
                for nxt in adj[curr]:
                    if nxt not in visited:
                        visited.add(nxt)
                        q.append(nxt)
            components.append(comp)

    for i, comp in enumerate(components):
        for gid in comp:
            comp_map[gid] = i

    # Quality marker target and delivery group
    marker_target = None
    for q in quality_rows:
        if q.get('status') != 'VOID':
            marker_target = (q['supplier'], q['lot'])
            break

    marker_group = None
    if marker_target:
        for gid, g in totes_data.items():
            if any((l['supplier'], l['lot']) == marker_target for l in g['labels'].values()):
                marker_group = gid
                break

    stores = sorted([s for s, t in catalog['sites'].items() if t == 'STORE'])

    # Cache ledger replay by (stock_at, known_at)
    replay_cache = {}

    def get_replay(stock_at, known_at):
        key = (stock_at, known_at)
        if key in replay_cache:
            return replay_cache[key]

        docs_by_id = {}
        for d in all_ledger_rows:
            if d['filed_at'] <= known_at:
                did = d['id']
                if did not in docs_by_id or d['rev'] > docs_by_id[did]['rev']:
                    docs_by_id[did] = d

        active_docs = [d for d in docs_by_id.values() if d.get('status') == 'POSTED' and d['at'] <= stock_at]
        active_docs.sort(key=lambda d: (d['at'], d['id']))

        saleable = {s: [] for s in catalog['sites']}
        holds = {s: [] for s in catalog['sites']}
        shipments = {}
        sales = {}
        van_loads = {}
        lot_ancestry = {}
        van_receipts = defaultdict(list)
        counter_sales_by_shipment = defaultdict(list)

        for doc in active_docs:
            op = doc['op']
            data = doc['data']
            at = doc['at']
            doc_id = doc['id']

            if op == 'PACK':
                site = data['site']
                lot = data['lot']
                boxes = data['boxes']
                b = data['batch']
                lot_ancestry[lot] = {
                    'totes': set(batches[b]['totes']) if b in batches else set(),
                    'ingredients': set(batches[b]['ingredients']) if b in batches else set()
                }
                sku = catalog['lots'][lot]['sku']
                exp = catalog['lots'][lot]['expiry']
                for _ in range(boxes):
                    saleable[site].append(Box(sku, lot, exp, at, doc_id))
            elif op == 'SHIP':
                site = data['site']
                to_site = data['to']
                s_lines = []
                for line in data['lines']:
                    chosen, saleable[site] = pick_from_shelf(saleable[site], line['sku'], line['n'], line['u'], catalog, line.get('lot'))
                    s_lines.append(chosen)
                shipments[doc_id] = {'site': site, 'to': to_site, 'lines': s_lines}
            elif op == 'RECEIVE':
                ship_id = data['shipment']
                l_idx = data['line']
                boxes = data['boxes']
                s_info = shipments[ship_id]
                dest = s_info['to']
                cur = s_info['lines'][l_idx]
                chosen = cur[:boxes]
                s_info['lines'][l_idx] = cur[boxes:]
                for b in chosen:
                    b.entry_at = at
                    b.entry_id = doc_id
                    saleable[dest].append(b)
            elif op == 'SALE':
                site = data['site']
                s_lines = []
                for line in data['lines']:
                    chosen, saleable[site] = pick_from_shelf(saleable[site], line['sku'], line['n'], line['u'], catalog, line.get('lot'))
                    s_lines.append(chosen)
                sales[doc_id] = {'site': site, 'lines': s_lines}
            elif op == 'REFUND':
                sale_id = data['sale']
                l_idx = data['line']
                boxes = data['boxes']
                s_info = sales[sale_id]
                orig_site = s_info['site']
                cur = s_info['lines'][l_idx]
                chosen = cur[-boxes:]
                s_info['lines'][l_idx] = cur[:-boxes]
                for b in reversed(chosen):
                    b.entry_at = at
                    b.entry_id = doc_id
                    holds[orig_site].append(b)
            elif op == 'HOLD':
                site = data['site']
                pick = data['pick']
                chosen, saleable[site] = pick_from_shelf(saleable[site], pick['sku'], pick['n'], pick['u'], catalog, pick.get('lot'))
                for b in chosen:
                    b.entry_at = at
                    b.entry_id = doc_id
                    holds[site].append(b)
            elif op == 'RELEASE':
                site = data['site']
                pick = data['pick']
                chosen, holds[site] = pick_from_shelf(holds[site], pick['sku'], pick['n'], pick['u'], catalog, pick.get('lot'))
                for b in chosen:
                    b.entry_at = at
                    b.entry_id = doc_id
                    saleable[site].append(b)
            elif op == 'MAKE_KIT':
                site = data['site']
                lot = data['lot']
                boxes = data['boxes']
                commingled_totes = set()
                commingled_ings = set()
                for inp in data['inputs']:
                    chosen, saleable[site] = pick_from_shelf(saleable[site], inp['sku'], inp['n'], inp['u'], catalog, inp.get('lot'))
                    for b in chosen:
                        commingled_totes.update(lot_ancestry[b.lot]['totes'])
                        commingled_ings.update(lot_ancestry[b.lot]['ingredients'])
                lot_ancestry[lot] = {'totes': commingled_totes, 'ingredients': commingled_ings}
                sku = catalog['lots'][lot]['sku']
                exp = catalog['lots'][lot]['expiry']
                for _ in range(boxes):
                    saleable[site].append(Box(sku, lot, exp, at, doc_id))
            elif op == 'VAN_LOAD':
                site = data['site']
                vcases = {}
                for c in data['cases']:
                    cid = c['id']
                    c_boxes = []
                    for line in c['lines']:
                        chosen, saleable[site] = pick_from_shelf(saleable[site], line['sku'], line['n'], line['u'], catalog, line.get('lot'))
                        c_boxes.extend(chosen)
                    vcases[cid] = c_boxes
                van_loads[doc_id] = {'site': site, 'cases': vcases}
            elif op == 'VAN_RECEIPT':
                van_receipts[data['shipment']].append(doc)
            elif op == 'COUNTER_SALE':
                counter_sales_by_shipment[data['shipment']].append(doc)

        replay_cache[key] = (saleable, holds, shipments, sales, van_loads, lot_ancestry, van_receipts, counter_sales_by_shipment)
        return replay_cache[key]

    final_output = {}

    for req in requests_data:
        nid = req['id']
        stock_at = req['stock_at']
        known_at = req['known_at']
        target_ing = (req['supplier'], req['lot'])

        (saleable, holds, shipments, sales, van_loads, lot_ancestry, van_receipts, counter_sales_by_shipment) = get_replay(stock_at, known_at)

        # Tote scans
        s_by_id = {}
        for s in scan_rows:
            if s['filed_at'] <= known_at:
                sid = s['id']
                if sid not in s_by_id or s['rev'] > s_by_id[sid]['rev']:
                    s_by_id[sid] = s
        active_scans = [s for s in s_by_id.values() if s.get('status') == 'POSTED']
        scans_by_group = defaultdict(list)
        for s in active_scans:
            scans_by_group[s['group']].append(s)

        # Route scans
        r_by_id = {}
        for r in route_scan_rows:
            if r['filed_at'] <= known_at:
                rid = r['id']
                if rid not in r_by_id or r['rev'] > r_by_id[rid]['rev']:
                    r_by_id[rid] = r
        active_rscans = [r for r in r_by_id.values() if r.get('status') == 'POSTED']
        rscans_by_van = defaultdict(list)
        for r in active_rscans:
            rscans_by_van[r['shipment']].append(r)

        # Quality documents
        q_by_id = {}
        for q in quality_rows:
            if q['filed_at'] <= known_at:
                qid = q['id']
                if qid not in q_by_id or q['rev'] > q_by_id[qid]['rev']:
                    q_by_id[qid] = q
        active_qdocs = [q for q in q_by_id.values() if q.get('status') == 'POSTED' and q['sampled_at'] <= stock_at]
        qdocs_by_van_tag = defaultdict(lambda: defaultdict(list))
        for q in active_qdocs:
            qdocs_by_van_tag[q['shipment']][q['tag']].append(q)

        # Tags received by van
        tags_by_van = defaultdict(dict)
        for vid, rcpts in van_receipts.items():
            for r in rcpts:
                site = r['data']['site']
                at = r['at']
                for t_info in r['data']['tags']:
                    tags_by_van[vid][t_info['tag']] = {
                        'site': site, 'boxes': t_info['boxes'], 'received_at': at
                    }

        # Counter sales by van tag
        sales_by_van_tag = defaultdict(lambda: defaultdict(list))
        for vid, s_list in counter_sales_by_shipment.items():
            s_list_sorted = sorted(s_list, key=lambda d: (d['at'], d['id']))
            for s in s_list_sorted:
                sales_by_van_tag[vid][s['data']['tag']].append(s)

        def get_group_pairings(gid):
            gdata = totes_data[gid]
            t_list = gdata['totes']
            l_list = list(gdata['labels'].keys())
            g_scans = scans_by_group[gid]
            valid = []
            for p in itertools.permutations(l_list):
                tote_to_label = dict(zip(t_list, p))
                ok = True
                for s in g_scans:
                    m = sum(1 for t in s['totes'] if tote_to_label[t] in s['labels'])
                    if m != s['matches']:
                        ok = False
                        break
                if ok:
                    valid.append(tote_to_label)
            return valid

        def get_valid_placements(vid, p_marker):
            cases_dict = van_loads[vid]['cases']
            case_ids = list(cases_dict.keys())
            tags_dict = tags_by_van[vid]
            tag_ids = list(tags_dict.keys())
            if not tag_ids:
                return [({}, {})]

            valid_rscans = [r for r in rscans_by_van[vid] if all(t in tags_dict for t in r['tags'])]

            valid_placements = []
            for c_perm in itertools.permutations(case_ids, len(tag_ids)):
                assignment = dict(zip(tag_ids, c_perm))
                if any(len(cases_dict[assignment[tag]]) != tags_dict[tag]['boxes'] for tag in tag_ids):
                    continue
                if any(sum(1 for t in r['tags'] if assignment[t] in r['cases']) != r['matches'] for r in valid_rscans):
                    continue

                tag_fail = False
                final_tag_boxes = {}
                for tag, cid in assignment.items():
                    initial_boxes = cases_dict[cid]
                    tag_sales = sales_by_van_tag[vid][tag]
                    tag_qdocs = qdocs_by_van_tag[vid][tag]
                    events = [('sale', s['at'], s['id'], s) for s in tag_sales] + \
                             [('quality', q['sampled_at'], q['id'], q) for q in tag_qdocs]
                    events.sort(key=lambda x: (x[1], 0 if x[0] == 'sale' else 1, x[2]))

                    cur_boxes = list(initial_boxes)
                    for ev_type, ev_at, ev_id, ev_data in events:
                        if ev_type == 'sale':
                            ok, cur_boxes = simulate_tag_sales(cur_boxes, [ev_data], catalog)
                            if not ok:
                                tag_fail = True
                                break
                        elif ev_type == 'quality':
                            q = ev_data
                            if tags_dict[tag]['received_at'] > q['sampled_at']:
                                tag_fail = True
                                break
                            sku_boxes = [b for b in cur_boxes if b.sku == q['sku']]
                            if len(sku_boxes) == 0:
                                tag_fail = True
                                break
                            has_marker = False
                            for b in sku_boxes:
                                anc = lot_ancestry[b.lot]
                                if marker_target in anc['ingredients']:
                                    has_marker = True
                                    break
                                if marker_group and any(p_marker.get(t) and (totes_data[marker_group]['labels'][p_marker[t]]['supplier'], totes_data[marker_group]['labels'][p_marker[t]]['lot']) == marker_target for t in anc['totes']):
                                    has_marker = True
                                    break
                            if q['positive'] != has_marker:
                                tag_fail = True
                                break
                    if tag_fail:
                        break
                    final_tag_boxes[tag] = cur_boxes

                if not tag_fail:
                    valid_placements.append((assignment, final_tag_boxes))
            return valid_placements

        # Feasible marker pairings
        if marker_group:
            marker_scan_pairings = get_group_pairings(marker_group)
            feasible_marker_pairings = []
            for p in marker_scan_pairings:
                if all(len(get_valid_placements(vid, p)) > 0 for vid in tags_by_van):
                    feasible_marker_pairings.append(p)
        else:
            feasible_marker_pairings = [{}]

        is_target_marker = (target_ing == marker_target)

        # Precompute van placements
        van_placements_by_p = {}
        for idx_p, pm in enumerate(feasible_marker_pairings):
            van_placements_by_p[idx_p] = {vid: get_valid_placements(vid, pm) for vid in tags_by_van}

        # Precompute component pairings
        comp_pairings = {}
        for c_idx, comp in enumerate(components):
            pairings_per_g = [get_group_pairings(gid) for gid in comp]
            prod = []
            for p_tuple in itertools.product(*pairings_per_g):
                comb = {}
                for p in p_tuple:
                    comb.update(p)
                prod.append(comb)
            comp_pairings[c_idx] = prod

        # Precompute lot info for this notice
        lot_comp = {}
        lot_direct = {}
        lot_aff_by_comp_p = {}

        for lot, anc in lot_ancestry.items():
            lot_direct[lot] = (target_ing in anc['ingredients'])
            c_set = set(comp_map[tote_to_group[t]] for t in anc['totes'] if t in tote_to_group)
            if c_set:
                c = next(iter(c_set))
                lot_comp[lot] = c
                aff_arr = []
                for p in comp_pairings[c]:
                    is_aff = lot_direct[lot] or any(p.get(t) and (totes_data[tote_to_group[t]]['labels'][p[t]]['supplier'], totes_data[tote_to_group[t]]['labels'][p[t]]['lot']) == target_ing for t in anc['totes'])
                    aff_arr.append(is_aff)
                lot_aff_by_comp_p[lot] = aff_arr
            else:
                lot_comp[lot] = None
                lot_aff_by_comp_p[lot] = [lot_direct[lot]]

        # Evaluate stores, lots, and dispatch
        lots_max = defaultdict(int)
        store_min = defaultdict(lambda: float('inf'))
        store_max = defaultdict(int)
        dispatch_tags = set()

        for s in stores:
            s_van = next((vid for vid, tdict in tags_by_van.items() if any(info['site'] == s for info in tdict.values())), None)
            s_tags = [tag for tag, info in tags_by_van[s_van].items() if info['site'] == s] if s_van else []

            s_shelf_lot_boxes = defaultdict(int)
            for b in saleable[s] + holds[s]:
                s_shelf_lot_boxes[b.lot] += 1
            s_shelf_lots = set(s_shelf_lot_boxes.keys())

            for idx_p, pm in enumerate(feasible_marker_pairings):
                placements = van_placements_by_p[idx_p][s_van] if s_van else [({}, {})]

                for assignment, final_tag_boxes in placements:
                    s_counter_lot_boxes = defaultdict(int)
                    tag_lots = defaultdict(set)
                    for tag in s_tags:
                        for b in final_tag_boxes[tag]:
                            s_counter_lot_boxes[b.lot] += 1
                            tag_lots[tag].add(b.lot)

                    store_lots = s_shelf_lots | set(s_counter_lot_boxes.keys())
                    store_comps = set(lot_comp[l] for l in store_lots if lot_comp[l] is not None)

                    direct_boxes = sum(s_shelf_lot_boxes[l] + s_counter_lot_boxes[l] for l in store_lots if lot_direct[l])

                    c_min_sum = 0
                    c_max_sum = 0
                    for c in store_comps:
                        c_lots = [l for l in store_lots if lot_comp[l] == c]
                        if marker_group and c == comp_map[marker_group]:
                            p_c_idx = next(i for i, p in enumerate(comp_pairings[c]) if p == pm)
                            aff_c = sum(s_shelf_lot_boxes[l] + s_counter_lot_boxes[l] for l in c_lots if lot_aff_by_comp_p[l][p_c_idx] and not lot_direct[l])
                            c_min_sum += aff_c
                            c_max_sum += aff_c
                        else:
                            min_aff_c = float('inf')
                            max_aff_c = 0
                            for p_idx in range(len(comp_pairings[c])):
                                aff_c = sum(s_shelf_lot_boxes[l] + s_counter_lot_boxes[l] for l in c_lots if lot_aff_by_comp_p[l][p_idx] and not lot_direct[l])
                                if aff_c < min_aff_c:
                                    min_aff_c = aff_c
                                if aff_c > max_aff_c:
                                    max_aff_c = aff_c
                            c_min_sum += min_aff_c
                            c_max_sum += max_aff_c

                    tot_min = direct_boxes + c_min_sum
                    tot_max = direct_boxes + c_max_sum
                    store_min[s] = min(store_min[s], tot_min)
                    store_max[s] = max(store_max[s], tot_max)

                    for l in store_lots:
                        boxes = s_shelf_lot_boxes[l] + s_counter_lot_boxes[l]
                        if boxes > 0:
                            c = lot_comp[l]
                            can_be_aff = lot_direct[l]
                            if not can_be_aff and c is not None:
                                if marker_group and c == comp_map[marker_group]:
                                    p_c_idx = next(i for i, p in enumerate(comp_pairings[c]) if p == pm)
                                    can_be_aff = lot_aff_by_comp_p[l][p_c_idx]
                                else:
                                    can_be_aff = any(lot_aff_by_comp_p[l])
                            if can_be_aff:
                                sku = catalog['lots'][l]['sku']
                                lots_max[(s, sku, l)] = max(lots_max[(s, sku, l)], boxes)

                    for tag in s_tags:
                        tag_can_aff = any(
                            lot_direct[l] or (
                                lot_comp[l] is not None and (
                                    lot_aff_by_comp_p[l][next(i for i, p in enumerate(comp_pairings[lot_comp[l]]) if p == pm)]
                                    if marker_group and lot_comp[l] == comp_map[marker_group]
                                    else any(lot_aff_by_comp_p[l])
                                )
                            )
                            for l in tag_lots[tag]
                        )
                        if tag_can_aff:
                            dispatch_tags.add((s, tag, len(final_tag_boxes[tag])))

        lots_list = [{"store": s, "sku": sku, "lot": lot, "boxes": b} for (s, sku, lot), b in lots_max.items() if b > 0]
        stores_list = [{"store": s, "min_boxes": store_min[s], "max_boxes": store_max[s]} for s in stores if store_max[s] > 0]
        dispatch_list = [{"store": s, "tag": tag, "boxes": b} for (s, tag, b) in sorted(dispatch_tags) if b > 0]

        report = {
            "lots": lots_list,
            "stores": stores_list,
            "dispatch": dispatch_list
        }

        # Inspection plan if requested
        if nid in inspections_data:
            cands = inspections_data[nid]
            cand_groups = sorted(list(set(tote_to_group[t] for t in cands if t in tote_to_group)))
            pairings_list = [get_group_pairings(gid) for gid in cand_groups]

            cand_pairings = []
            for p_tuple in itertools.product(*pairings_list):
                comb = {}
                for p in p_tuple:
                    comb.update(p)
                cand_pairings.append(comb)

            if is_target_marker:
                J_list = []
                for p in feasible_marker_pairings:
                    tote_st = {t: bool(p.get(t) and (totes_data[marker_group]['labels'][p[t]]['supplier'], totes_data[marker_group]['labels'][p[t]]['lot']) == target_ing) for t in cands}
                    aff_lots = set()
                    for lot, anc in lot_ancestry.items():
                        if target_ing in anc['ingredients']:
                            aff_lots.add(lot)
                        elif marker_group and any(p.get(t) and (totes_data[marker_group]['labels'][p[t]]['supplier'], totes_data[marker_group]['labels'][p[t]]['lot']) == target_ing for t in anc['totes']):
                            aff_lots.add(lot)
                    aff_tags = set()
                    for vid in tags_by_van:
                        for assignment, final_tag_boxes in get_valid_placements(vid, p):
                            for tag, b_list in final_tag_boxes.items():
                                if any(b.lot in aff_lots for b in b_list):
                                    aff_tags.add(tag)
                    J_list.append({'tote_status': tote_st, 'aff_lots': aff_lots, 'aff_tags': aff_tags})
            else:
                all_placements = defaultdict(list)
                for pm in feasible_marker_pairings:
                    for vid in tags_by_van:
                        all_placements[vid].extend(get_valid_placements(vid, pm))

                J_list = []
                for comb_p in cand_pairings:
                    tote_st = {t: bool(comb_p.get(t) and (totes_data[tote_to_group[t]]['labels'][comb_p[t]]['supplier'], totes_data[tote_to_group[t]]['labels'][comb_p[t]]['lot']) == target_ing) for t in cands}
                    aff_lots = set()
                    for lot, anc in lot_ancestry.items():
                        if target_ing in anc['ingredients']:
                            aff_lots.add(lot)
                        elif any(comb_p.get(t) and (totes_data[tote_to_group[t]]['labels'][comb_p[t]]['supplier'], totes_data[tote_to_group[t]]['labels'][comb_p[t]]['lot']) == target_ing for t in anc['totes']):
                            aff_lots.add(lot)
                    aff_tags = set()
                    for vid, pl_list in all_placements.items():
                        for assignment, final_tag_boxes in pl_list:
                            for tag, b_list in final_tag_boxes.items():
                                if any(b.lot in aff_lots for b in b_list):
                                    aff_tags.add(tag)
                    J_list.append({'tote_status': tote_st, 'aff_lots': aff_lots, 'aff_tags': aff_tags})

            lot_shelf_total = defaultdict(int)
            for s in stores:
                for b in saleable[s] + holds[s]:
                    lot_shelf_total[b.lot] += 1

            tag_remaining_boxes = {}
            for vid, tdict in tags_by_van.items():
                pl = get_valid_placements(vid, feasible_marker_pairings[0])
                for tag, b_list in pl[0][1].items():
                    tag_remaining_boxes[tag] = len(b_list)

            def eval_subset_hold(subset_indices):
                if not subset_indices:
                    return 0
                pot_lots = set()
                pot_tags = set()
                for idx in subset_indices:
                    pot_lots.update(J_list[idx]['aff_lots'])
                    pot_tags.update(J_list[idx]['aff_tags'])
                return sum(lot_shelf_total[l] for l in pot_lots) + sum(tag_remaining_boxes[t] for t in pot_tags)

            best_plan = None
            min_worst = float('inf')

            for T1 in cands:
                I_aff = [i for i in range(len(J_list)) if J_list[i]['tote_status'][T1] == True]
                I_clr = [i for i in range(len(J_list)) if J_list[i]['tote_status'][T1] == False]

                # Branch affected
                if not I_aff:
                    best_T2 = None
                    worst_aff = 0
                else:
                    best_T2 = None
                    min_w_aff = float('inf')
                    for T2 in cands:
                        if T2 == T1:
                            continue
                        I_aa = [i for i in I_aff if J_list[i]['tote_status'][T2] == True]
                        I_ac = [i for i in I_aff if J_list[i]['tote_status'][T2] == False]
                        w = max(eval_subset_hold(I_aa) if I_aa else 0, eval_subset_hold(I_ac) if I_ac else 0)
                        if w < min_w_aff:
                            min_w_aff = w
                            best_T2 = T2
                    worst_aff = min_w_aff

                # Branch clear
                if not I_clr:
                    best_T3 = None
                    worst_clr = 0
                else:
                    best_T3 = None
                    min_w_clr = float('inf')
                    for T3 in cands:
                        if T3 == T1:
                            continue
                        I_ca = [i for i in I_clr if J_list[i]['tote_status'][T3] == True]
                        I_cc = [i for i in I_clr if J_list[i]['tote_status'][T3] == False]
                        w = max(eval_subset_hold(I_ca) if I_ca else 0, eval_subset_hold(I_cc) if I_cc else 0)
                        if w < min_w_clr:
                            min_w_clr = w
                            best_T3 = T3
                    worst_clr = min_w_clr

                pw = max(worst_aff, worst_clr)
                if pw < min_worst:
                    min_worst = pw
                    best_plan = {
                        "worst_boxes": pw,
                        "first": T1,
                        "if_affected": best_T2,
                        "if_clear": best_T3
                    }

            report["inspection"] = best_plan

        final_output[nid] = report

    return final_output


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python recall.py INCIDENT_DIR OUTPUT_JSON")
    incident_dir = sys.argv[1]
    output_json = sys.argv[2]
    result = process_recall(incident_dir)
    with open(output_json, 'w') as f:
        json.dump(result, f, indent=2)
