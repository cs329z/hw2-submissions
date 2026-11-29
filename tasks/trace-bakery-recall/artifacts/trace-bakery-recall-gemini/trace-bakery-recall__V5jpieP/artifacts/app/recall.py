"""Entry point for the bakery's reusable recall report."""
import sys
import os
import glob
import json
import time
from itertools import permutations

class Shelf:
    def __init__(self):
        self.boxes = []

    def add(self, lot, sku, expiry, at, did, count=1):
        for _ in range(count):
            self.boxes.append({
                'lot': lot,
                'sku': sku,
                'entered_at': at,
                'entered_id': did,
                'expiry': expiry
            })

    def pick(self, sku, count, lot=None):
        cand_indices = []
        for i, b in enumerate(self.boxes):
            if b['sku'] == sku and (lot is None or b['lot'] == lot):
                cand_indices.append(i)
        cand_indices.sort(key=lambda i: (
            self.boxes[i]['expiry'],
            self.boxes[i]['entered_at'],
            self.boxes[i]['entered_id'],
            self.boxes[i]['lot']
        ))
        if len(cand_indices) < count:
            raise ValueError(f'Not enough stock for sku {sku}')
        chosen_indices = set(cand_indices[:count])
        picked = [self.boxes[i] for i in cand_indices[:count]]
        self.boxes = [b for i, b in enumerate(self.boxes) if i not in chosen_indices]
        return picked

def simulate_tag_timeline(initial_boxes, counter_sales_on_tag, quality_checks_on_tag, cat):
    events = []
    for cs in counter_sales_on_tag:
        events.append((cs['at'], 0, cs['id'], 'SALE', cs))
    for q in quality_checks_on_tag:
        events.append((q['sampled_at'], 1, q['id'], 'QA', q))
    events.sort(key=lambda x: (x[0], x[1], x[2]))

    current_boxes = list(initial_boxes)
    qa_samples = {}
    for at, priority, event_id, etype, edata in events:
        if etype == 'SALE':
            pick = edata['data']['pick']
            sku = pick['sku']
            n = pick['n']
            u = pick['u']
            spec_lot = pick.get('lot')
            count = n * cat['skus'][sku] if u == 'case' else n
            cand_indices = []
            for i, b in enumerate(current_boxes):
                if b['sku'] == sku and (spec_lot is None or b['lot'] == spec_lot):
                    cand_indices.append(i)
            cand_indices.sort(key=lambda i: (current_boxes[i]['expiry'], current_boxes[i]['lot']))
            if len(cand_indices) < count:
                return False, None, None
            chosen = set(cand_indices[:count])
            current_boxes = [b for i, b in enumerate(current_boxes) if i not in chosen]
        elif etype == 'QA':
            sku = edata['sku']
            sampled = [b for b in current_boxes if b['sku'] == sku]
            if len(sampled) == 0:
                return False, None, None
            qa_samples[edata['id']] = (sampled, edata['positive'])
    return True, current_boxes, qa_samples

def solve_recall(incident_dir, output_path):
    cat = json.load(open(os.path.join(incident_dir, "catalog.json")))
    recipes_raw = [json.loads(line) for line in open(os.path.join(incident_dir, "recipes.jsonl")) if line.strip()]
    totes_data = json.load(open(os.path.join(incident_dir, "totes.json")))
    scans_raw = [json.loads(line) for line in open(os.path.join(incident_dir, "scans.jsonl")) if line.strip()]
    requests = json.load(open(os.path.join(incident_dir, "requests.json")))
    route_scans_raw = [json.loads(line) for line in open(os.path.join(incident_dir, "route_scans.jsonl")) if line.strip()]
    quality_raw = [json.loads(line) for line in open(os.path.join(incident_dir, "quality.jsonl")) if line.strip()]

    inspections_path = os.path.join(incident_dir, "inspections.json")
    inspections_data = json.load(open(inspections_path)) if os.path.exists(inspections_path) else {}

    all_ledger_rows = []
    for fpath in glob.glob(os.path.join(incident_dir, "ledgers", "*.jsonl")):
        for line in open(fpath):
            if line.strip():
                all_ledger_rows.append(json.loads(line))

    # Pre-parse recipes
    batch_direct_inputs = {}
    batch_tote_inputs = {}
    batch_parent_batches = {}
    for r in recipes_raw:
        if not r.get("used", False):
            continue
        b = r["batch"]
        inp = r["input"]
        if "supplier" in inp and "lot" in inp:
            batch_direct_inputs.setdefault(b, set()).add((inp["supplier"], inp["lot"]))
        elif "tote" in inp:
            batch_tote_inputs.setdefault(b, set()).add(inp["tote"])
        elif "batch" in inp:
            batch_parent_batches.setdefault(b, set()).add(inp["batch"])

    all_batches = set(batch_direct_inputs.keys()) | set(batch_tote_inputs.keys()) | set(batch_parent_batches.keys())
    memo_batch_ancestors = {}
    def get_batch_ancestors(b):
        if b in memo_batch_ancestors:
            return memo_batch_ancestors[b]
        direct = set(batch_direct_inputs.get(b, ()))
        totes = set(batch_tote_inputs.get(b, ()))
        for parent in batch_parent_batches.get(b, ()):
            p_direct, p_totes = get_batch_ancestors(parent)
            direct |= p_direct
            totes |= p_totes
        memo_batch_ancestors[b] = (direct, totes)
        return direct, totes

    for b in all_batches:
        get_batch_ancestors(b)

    tote_to_group = {}
    for gid, gdata in totes_data.items():
        for t in gdata["totes"]:
            tote_to_group[t] = gid

    # Find registered marker (if any)
    marker_target = None
    for q in quality_raw:
        marker_target = (q['supplier'], q['lot'])
        break

    marker_group = None
    if marker_target:
        for gid, gdata in totes_data.items():
            for lid, linfo in gdata['labels'].items():
                if (linfo['supplier'], linfo['lot']) == marker_target:
                    marker_group = gid
                    break

    # Helper to check if a lot is affected
    def is_lot_affected(lot, target, tote_labeling, lot_direct, lot_totes):
        if target in lot_direct[lot]:
            return True
        for t in lot_totes[lot]:
            gid = tote_to_group.get(t)
            if gid in tote_labeling:
                lid = tote_labeling[gid][t]
                linfo = totes_data[gid]['labels'][lid]
                if (linfo['supplier'], linfo['lot']) == target:
                    return True
        return False

    memo_replay = {}
    def get_replay(stock_at, known_at):
        key = (stock_at, known_at)
        if key in memo_replay:
            return memo_replay[key]

        docs_by_id = {}
        for row in all_ledger_rows:
            if row['filed_at'] <= known_at:
                did = row['id']
                if did not in docs_by_id or row['rev'] > docs_by_id[did]['rev']:
                    docs_by_id[did] = row
        active = [d for d in docs_by_id.values() if d['status'] != 'VOID' and d['at'] <= stock_at]
        active.sort(key=lambda d: (d['at'], d['id']))

        saleable = {s: Shelf() for s in cat['sites']}
        hold = {s: Shelf() for s in cat['sites']}
        shipments = {}
        sales = {}
        van_shipments = {}
        lot_direct = {}
        lot_totes = {}

        def resolve_kit_ancestry(picked_boxes):
            direct = set()
            totes = set()
            for b in picked_boxes:
                blot = b['lot']
                direct |= lot_direct[blot]
                totes |= lot_totes[blot]
            return direct, totes

        van_receipts = []
        counter_sales = []

        for d in active:
            op = d['op']
            at = d['at']
            did = d['id']
            data = d['data']

            if op == 'PACK':
                site = data['site']
                lot = data['lot']
                sku = cat['lots'][lot]['sku']
                expiry = cat['lots'][lot]['expiry']
                boxes = data['boxes']
                batch = data['batch']
                d_in, t_in = get_batch_ancestors(batch)
                lot_direct[lot] = set(d_in)
                lot_totes[lot] = set(t_in)
                saleable[site].add(lot, sku, expiry, at, did, boxes)

            elif op == 'SHIP':
                site = data['site']
                lines = []
                for spec in data['lines']:
                    sku = spec['sku']
                    n = spec['n']
                    u = spec['u']
                    spec_lot = spec.get('lot')
                    b_count = n * cat['skus'][sku] if u == 'case' else n
                    picked = saleable[site].pick(sku, b_count, spec_lot)
                    lines.append(picked)
                shipments[did] = lines

            elif op == 'RECEIVE':
                shp_id = data['shipment']
                l_idx = data['line']
                boxes = data['boxes']
                line_picked = shipments[shp_id][l_idx]
                to_recv = line_picked[:boxes]
                shipments[shp_id][l_idx] = line_picked[boxes:]
                dest = docs_by_id[shp_id]['data']['to']
                for b in to_recv:
                    saleable[dest].add(b['lot'], b['sku'], b['expiry'], at, did, 1)

            elif op == 'SALE':
                site = data['site']
                lines = []
                for spec in data['lines']:
                    sku = spec['sku']
                    n = spec['n']
                    u = spec['u']
                    spec_lot = spec.get('lot')
                    b_count = n * cat['skus'][sku] if u == 'case' else n
                    picked = saleable[site].pick(sku, b_count, spec_lot)
                    lines.append(picked)
                sales[did] = lines

            elif op == 'REFUND':
                sale_id = data['sale']
                l_idx = data['line']
                boxes = data['boxes']
                sale_site = docs_by_id[sale_id]['data']['site']
                refunded = [sales[sale_id][l_idx].pop() for _ in range(boxes)]
                for b in refunded:
                    hold[sale_site].add(b['lot'], b['sku'], b['expiry'], at, did, 1)

            elif op == 'HOLD':
                site = data['site']
                p = data['pick']
                sku = p['sku']
                n = p['n']
                u = p['u']
                spec_lot = p.get('lot')
                b_count = n * cat['skus'][sku] if u == 'case' else n
                picked = saleable[site].pick(sku, b_count, spec_lot)
                for b in picked:
                    hold[site].add(b['lot'], b['sku'], b['expiry'], at, did, 1)

            elif op == 'RELEASE':
                site = data['site']
                p = data['pick']
                sku = p['sku']
                n = p['n']
                u = p['u']
                spec_lot = p.get('lot')
                b_count = n * cat['skus'][sku] if u == 'case' else n
                picked = hold[site].pick(sku, b_count, spec_lot)
                for b in picked:
                    saleable[site].add(b['lot'], b['sku'], b['expiry'], at, did, 1)

            elif op == 'MAKE_KIT':
                site = data['site']
                lot = data['lot']
                sku = cat['lots'][lot]['sku']
                expiry = cat['lots'][lot]['expiry']
                boxes = data['boxes']
                all_picked = []
                for spec in data['inputs']:
                    i_sku = spec['sku']
                    n = spec['n']
                    u = spec['u']
                    spec_lot = spec.get('lot')
                    b_count = n * cat['skus'][i_sku] if u == 'case' else n
                    picked = saleable[site].pick(i_sku, b_count, spec_lot)
                    all_picked.extend(picked)
                d_in, t_in = resolve_kit_ancestry(all_picked)
                lot_direct[lot] = d_in
                lot_totes[lot] = t_in
                saleable[site].add(lot, sku, expiry, at, did, boxes)

            elif op == 'VAN_LOAD':
                site = data['site']
                cases_dict = {}
                for cs in data['cases']:
                    cid = cs['id']
                    c_boxes = []
                    for spec in cs['lines']:
                        sku = spec['sku']
                        n = spec['n']
                        u = spec['u']
                        spec_lot = spec.get('lot')
                        b_count = n * cat['skus'][sku] if u == 'case' else n
                        picked = saleable[site].pick(sku, b_count, spec_lot)
                        c_boxes.extend(picked)
                    cases_dict[cid] = c_boxes
                van_shipments[did] = cases_dict

            elif op == 'VAN_RECEIPT':
                van_receipts.append(d)

            elif op == 'COUNTER_SALE':
                counter_sales.append(d)

        # Scans
        scans_by_id = {}
        for s in scans_raw:
            if s['filed_at'] <= known_at:
                sid = s['id']
                if sid not in scans_by_id or s['rev'] > scans_by_id[sid]['rev']:
                    scans_by_id[sid] = s
        active_scans = [s for s in scans_by_id.values() if s['status'] != 'VOID']
        scans_by_grp = {}
        for s in active_scans:
            scans_by_grp.setdefault(s['group'], []).append(s)

        valid_pairings_by_grp = {}
        for gid, ginfo in totes_data.items():
            t_list = ginfo['totes']
            l_list = list(ginfo['labels'].keys())
            g_scans = scans_by_grp.get(gid, [])
            valid = []
            for p in permutations(l_list):
                mapping = dict(zip(t_list, p))
                ok = True
                for s in g_scans:
                    m = sum(1 for t in s['totes'] if mapping[t] in s['labels'])
                    if m != s['matches']:
                        ok = False
                        break
                if ok:
                    valid.append(mapping)
            valid_pairings_by_grp[gid] = valid

        # Route scans
        rscans_by_id = {}
        for s in route_scans_raw:
            if s['filed_at'] <= known_at:
                sid = s['id']
                if sid not in rscans_by_id or s['rev'] > rscans_by_id[sid]['rev']:
                    rscans_by_id[sid] = s
        active_rscans = [s for s in rscans_by_id.values() if s['status'] != 'VOID']
        all_received_tags = set()
        for vr in van_receipts:
            for tag_info in vr['data']['tags']:
                all_received_tags.add(tag_info['tag'])

        valid_rscans_by_shipment = {}
        for s in active_rscans:
            if all(tag in all_received_tags for tag in s['tags']):
                valid_rscans_by_shipment.setdefault(s['shipment'], []).append(s)

        # Quality
        q_by_id = {}
        for q in quality_raw:
            if q['filed_at'] <= known_at:
                qid = q['id']
                if qid not in q_by_id or q['rev'] > q_by_id[qid]['rev']:
                    q_by_id[qid] = q
        active_quality = [q for q in q_by_id.values() if q['status'] != 'VOID' and q['sampled_at'] <= stock_at]

        result = (saleable, hold, lot_direct, lot_totes, van_shipments, van_receipts, counter_sales,
                  valid_pairings_by_grp, valid_rscans_by_shipment, active_quality)
        memo_replay[key] = result
        return result

    all_stores = [s for s, stype in cat['sites'].items() if stype == 'STORE']
    final_report = {}

    for req in requests:
        req_id = req['id']
        stock_at = req['stock_at']
        known_at = req['known_at']
        target = (req['supplier'], req['lot'])

        (saleable, hold, lot_direct, lot_totes, van_shipments, van_receipts, counter_sales,
         valid_pairings_by_grp, valid_rscans_by_shipment, active_quality) = get_replay(stock_at, known_at)

        m_pairings = valid_pairings_by_grp.get(marker_group, [{}]) if marker_group else [{}]
        all_shipment_ids = set(van_shipments.keys())
        shipment_placements_by_m = {}

        for m_idx, m_pairing in enumerate(m_pairings):
            full_m_labeling = {marker_group: m_pairing} if marker_group else {}
            shipment_placements_by_m[m_idx] = {}

            for shp_id in all_shipment_ids:
                cases_dict = van_shipments[shp_id]
                case_ids = list(cases_dict.keys())
                receipt_docs = [vr for vr in van_receipts if vr['data']['shipment'] == shp_id]
                signed_tags = []
                for vr in receipt_docs:
                    site = vr['data']['site']
                    for tinfo in vr['data']['tags']:
                        signed_tags.append((tinfo['tag'], site, tinfo['boxes']))
                if not signed_tags:
                    continue

                cs_list = [cs for cs in counter_sales if cs['data']['shipment'] == shp_id]
                rscans = valid_rscans_by_shipment.get(shp_id, [])
                qualities = [q for q in active_quality if q['shipment'] == shp_id]

                valid_placements = []
                for chosen_cases in permutations(case_ids, len(signed_tags)):
                    size_ok = True
                    for i, (tag, site, exp_count) in enumerate(signed_tags):
                        cid = chosen_cases[i]
                        if len(cases_dict[cid]) != exp_count:
                            size_ok = False
                            break
                    if not size_ok:
                        continue

                    tag_to_cid = {signed_tags[i][0]: chosen_cases[i] for i in range(len(signed_tags))}
                    scan_ok = True
                    for s in rscans:
                        m = sum(1 for t in s['tags'] if t in tag_to_cid and tag_to_cid[t] in s['cases'])
                        if m != s['matches']:
                            scan_ok = False
                            break
                    if not scan_ok:
                        continue

                    place_ok = True
                    tag_results = {}
                    for i, (tag, site, exp_count) in enumerate(signed_tags):
                        cid = chosen_cases[i]
                        init_boxes = cases_dict[cid]
                        tag_cs = [cs for cs in cs_list if cs['data']['tag'] == tag]
                        tag_q = [q for q in qualities if q['tag'] == tag]
                        ok, cur_boxes, qa_samples = simulate_tag_timeline(init_boxes, tag_cs, tag_q, cat)
                        if not ok:
                            place_ok = False
                            break
                        for qid, (s_boxes, expected_pos) in qa_samples.items():
                            has_marker = any(is_lot_affected(b['lot'], marker_target, full_m_labeling, lot_direct, lot_totes) for b in s_boxes)
                            if has_marker != expected_pos:
                                place_ok = False
                                break
                        if not place_ok:
                            break
                        tag_results[tag] = (site, cid, cur_boxes)

                    if place_ok:
                        valid_placements.append(tag_results)

                shipment_placements_by_m[m_idx][shp_id] = valid_placements

        feasible_m_indices = []
        for m_idx in range(len(m_pairings)):
            possible = True
            for shp_id, placements in shipment_placements_by_m[m_idx].items():
                if len(placements) == 0:
                    possible = False
                    break
            if possible:
                feasible_m_indices.append(m_idx)

        target_group = None
        for gid, gdata in totes_data.items():
            for lid, linfo in gdata['labels'].items():
                if (linfo['supplier'], linfo['lot']) == target:
                    target_group = gid
                    break

        t_pairings = valid_pairings_by_grp.get(target_group, [{}]) if target_group else [{}]

        store_ordinary_boxes = {}
        for s in all_stores:
            store_ordinary_boxes[s] = {}
            for b in saleable[s].boxes + hold[s].boxes:
                lot = b['lot']
                store_ordinary_boxes[s][lot] = store_ordinary_boxes[s].get(lot, 0) + 1

        store_shipment = {}
        for vr in van_receipts:
            store_shipment[vr['data']['site']] = vr['data']['shipment']

        possible_target_pairings = []
        if target_group == marker_group and target_group is not None:
            possible_target_pairings = [m_pairings[i] for i in feasible_m_indices]
        else:
            possible_target_pairings = t_pairings

        lot_could_be_affected = {}
        for lot in lot_direct:
            lot_could_be_affected[lot] = any(
                is_lot_affected(lot, target, {target_group: tp} if target_group else {}, lot_direct, lot_totes)
                for tp in possible_target_pairings
            )

        dispatch_list = []
        seen_tags = set()
        for vr in van_receipts:
            site = vr['data']['site']
            shp_id = vr['data']['shipment']
            for tinfo in vr['data']['tags']:
                tag = tinfo['tag']
                if tag in seen_tags:
                    continue
                seen_tags.add(tag)
                could_aff = False
                tag_remaining_boxes = 0
                for m_idx in feasible_m_indices:
                    m_pairing = m_pairings[m_idx]
                    placements = shipment_placements_by_m[m_idx].get(shp_id, [])
                    for pl in placements:
                        if tag in pl:
                            cur_boxes = pl[tag][2]
                            if len(cur_boxes) == 0:
                                continue
                            tag_remaining_boxes = len(cur_boxes)
                            cand_t_pairings = [m_pairing] if target_group == marker_group and target_group is not None else t_pairings
                            for tp in cand_t_pairings:
                                full_t_labeling = {target_group: tp} if target_group else {}
                                if any(is_lot_affected(b['lot'], target, full_t_labeling, lot_direct, lot_totes) for b in cur_boxes):
                                    could_aff = True
                                    break
                            if could_aff:
                                break
                    if could_aff:
                        break
                if could_aff and tag_remaining_boxes > 0:
                    dispatch_list.append({
                        "store": site,
                        "tag": tag,
                        "boxes": tag_remaining_boxes
                    })

        lots_report = []
        for s in all_stores:
            shp_id = store_shipment.get(s)
            ord_lots = set(store_ordinary_boxes[s].keys())
            tag_lots = set()
            for m_idx in feasible_m_indices:
                for pl in shipment_placements_by_m[m_idx].get(shp_id, []):
                    for tag, (site, cid, cur_boxes) in pl.items():
                        if site == s:
                            for b in cur_boxes:
                                tag_lots.add(b['lot'])
            all_store_lots = ord_lots | tag_lots
            for lot in all_store_lots:
                if not lot_could_be_affected.get(lot, False):
                    continue
                max_aff = 0
                for m_idx in feasible_m_indices:
                    m_pairing = m_pairings[m_idx]
                    cand_t_pairings = [m_pairing] if target_group == marker_group and target_group is not None else t_pairings
                    placements = shipment_placements_by_m[m_idx].get(shp_id, [{}])
                    for tp in cand_t_pairings:
                        full_t_labeling = {target_group: tp} if target_group else {}
                        if not is_lot_affected(lot, target, full_t_labeling, lot_direct, lot_totes):
                            continue
                        ord_cnt = store_ordinary_boxes[s].get(lot, 0)
                        for pl in placements:
                            tag_cnt = 0
                            for tag, (site, cid, cur_boxes) in pl.items():
                                if site == s:
                                    tag_cnt += sum(1 for b in cur_boxes if b['lot'] == lot)
                            if ord_cnt + tag_cnt > max_aff:
                                max_aff = ord_cnt + tag_cnt
                if max_aff > 0:
                    lots_report.append({
                        "store": s,
                        "sku": cat['lots'][lot]['sku'],
                        "lot": lot,
                        "boxes": max_aff
                    })

        stores_report = []
        for s in all_stores:
            shp_id = store_shipment.get(s)
            min_store = float('inf')
            max_store = 0
            has_history = False

            for m_idx in feasible_m_indices:
                m_pairing = m_pairings[m_idx]
                cand_t_pairings = [m_pairing] if target_group == marker_group and target_group is not None else t_pairings
                placements = shipment_placements_by_m[m_idx].get(shp_id, [{}])
                for tp in cand_t_pairings:
                    full_t_labeling = {target_group: tp} if target_group else {}
                    ord_aff = sum(cnt for lot, cnt in store_ordinary_boxes[s].items()
                                  if is_lot_affected(lot, target, full_t_labeling, lot_direct, lot_totes))
                    for pl in placements:
                        tag_aff = 0
                        for tag, (site, cid, cur_boxes) in pl.items():
                            if site == s:
                                tag_aff += sum(1 for b in cur_boxes
                                               if is_lot_affected(b['lot'], target, full_t_labeling, lot_direct, lot_totes))
                        tot = ord_aff + tag_aff
                        has_history = True
                        if tot < min_store:
                            min_store = tot
                        if tot > max_store:
                            max_store = tot

            if has_history and max_store > 0:
                stores_report.append({
                    "store": s,
                    "min_boxes": min_store,
                    "max_boxes": max_store
                })

        report_entry = {
            "lots": lots_report,
            "stores": stores_report,
            "dispatch": dispatch_list
        }

        if req_id in inspections_data:
            eligible_totes = inspections_data[req_id]
            feasible_states = []
            for m_idx in feasible_m_indices:
                m_pairing = m_pairings[m_idx]
                cand_t_pairings = [m_pairing] if target_group == marker_group and target_group is not None else t_pairings
                for tp in cand_t_pairings:
                    feasible_states.append((m_idx, tp))

            def hold_boxes_for_states(subset_states):
                tot_ord = 0
                for s in all_stores:
                    for lot, cnt in store_ordinary_boxes[s].items():
                        could_aff = any(
                            is_lot_affected(lot, target, {target_group: tp} if target_group else {}, lot_direct, lot_totes)
                            for m_idx, tp in subset_states
                        )
                        if could_aff:
                            tot_ord += cnt

                tot_tags = 0
                for vr in van_receipts:
                    shp_id = vr['data']['shipment']
                    for tinfo in vr['data']['tags']:
                        tag = tinfo['tag']
                        tag_could_aff = False
                        tag_rem_boxes = 0
                        for m_idx, tp in subset_states:
                            placements = shipment_placements_by_m[m_idx].get(shp_id, [])
                            full_t_labeling = {target_group: tp} if target_group else {}
                            for pl in placements:
                                if tag in pl:
                                    cur_boxes = pl[tag][2]
                                    tag_rem_boxes = len(cur_boxes)
                                    if any(is_lot_affected(b['lot'], target, full_t_labeling, lot_direct, lot_totes) for b in cur_boxes):
                                        tag_could_aff = True
                                        break
                            if tag_could_aff:
                                break
                        if tag_could_aff:
                            tot_tags += tag_rem_boxes
                return tot_ord + tot_tags

            tote_state_status = {}
            for t in eligible_totes:
                gid = tote_to_group.get(t)
                tote_state_status[t] = []
                for m_idx, tp in feasible_states:
                    if gid == target_group and gid is not None:
                        lid = tp[t]
                        linfo = totes_data[gid]['labels'][lid]
                        aff = ((linfo['supplier'], linfo['lot']) == target)
                    else:
                        aff = False
                    tote_state_status[t].append(aff)

            best_plan = None
            best_worst = float('inf')

            for t1 in eligible_totes:
                s_aff_indices = [i for i, aff in enumerate(tote_state_status[t1]) if aff]
                s_clr_indices = [i for i, aff in enumerate(tote_state_status[t1]) if not aff]
                other_totes = [t for t in eligible_totes if t != t1]

                best_t2_aff = None
                best_worst_aff = float('inf')
                if len(s_aff_indices) == 0:
                    best_t2_aff = None
                    best_worst_aff = 0
                else:
                    for t2 in other_totes:
                        s_aff_aff = [i for i in s_aff_indices if tote_state_status[t2][i]]
                        s_aff_clr = [i for i in s_aff_indices if not tote_state_status[t2][i]]
                        h_aff = hold_boxes_for_states([feasible_states[i] for i in s_aff_aff]) if s_aff_aff else 0
                        h_clr = hold_boxes_for_states([feasible_states[i] for i in s_aff_clr]) if s_aff_clr else 0
                        w = max(h_aff, h_clr)
                        if w < best_worst_aff:
                            best_worst_aff = w
                            best_t2_aff = t2

                best_t2_clr = None
                best_worst_clr = float('inf')
                if len(s_clr_indices) == 0:
                    best_t2_clr = None
                    best_worst_clr = 0
                else:
                    for t2 in other_totes:
                        s_clr_aff = [i for i in s_clr_indices if tote_state_status[t2][i]]
                        s_clr_clr = [i for i in s_clr_indices if not tote_state_status[t2][i]]
                        h_aff = hold_boxes_for_states([feasible_states[i] for i in s_clr_aff]) if s_clr_aff else 0
                        h_clr = hold_boxes_for_states([feasible_states[i] for i in s_clr_clr]) if s_clr_clr else 0
                        w = max(h_aff, h_clr)
                        if w < best_worst_clr:
                            best_worst_clr = w
                            best_t2_clr = t2

                total_worst = max(best_worst_aff, best_worst_clr)
                if total_worst < best_worst:
                    best_worst = total_worst
                    best_plan = {
                        "worst_boxes": best_worst,
                        "first": t1,
                        "if_affected": best_t2_aff,
                        "if_clear": best_t2_clr
                    }

            report_entry["inspection"] = best_plan

        final_report[req_id] = report_entry

    with open(output_path, 'w') as f:
        json.dump(final_report, f, indent=2)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python recall.py INCIDENT_DIR OUTPUT_JSON")
    solve_recall(sys.argv[1], sys.argv[2])
