"""Reusable recall report generator for bakery incidents."""
import sys
import os
import json
import glob
import itertools
from collections import defaultdict

def load_data(incident_dir):
    with open(os.path.join(incident_dir, "catalog.json")) as f:
        catalog = json.load(f)
    with open(os.path.join(incident_dir, "recipes.jsonl")) as f:
        recipes = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(incident_dir, "totes.json")) as f:
        totes = json.load(f)
    with open(os.path.join(incident_dir, "scans.jsonl")) as f:
        scans = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(incident_dir, "requests.json")) as f:
        requests = json.load(f)
    with open(os.path.join(incident_dir, "route_scans.jsonl")) as f:
        route_scans = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(incident_dir, "quality.jsonl")) as f:
        quality = [json.loads(line) for line in f if line.strip()]
    
    inspections = {}
    insp_path = os.path.join(incident_dir, "inspections.json")
    if os.path.exists(insp_path):
        with open(insp_path) as f:
            inspections = json.load(f)

    ledger_rows = []
    for p in glob.glob(os.path.join(incident_dir, "ledgers", "*.jsonl")):
        with open(p) as f:
            for line in f:
                if line.strip():
                    ledger_rows.append(json.loads(line))

    # Precompute batch DAG
    batch_direct = defaultdict(set)
    batch_totes = defaultdict(set)
    batch_parents = defaultdict(set)

    for r in recipes:
        if not r.get("used", False):
            continue
        b = r["batch"]
        inp = r["input"]
        if "supplier" in inp:
            batch_direct[b].add((inp["supplier"], inp["lot"]))
        elif "tote" in inp:
            batch_totes[b].add(inp["tote"])
        elif "batch" in inp:
            batch_parents[b].add(inp["batch"])

    all_batches = set(batch_direct.keys()) | set(batch_totes.keys()) | set(batch_parents.keys())
    for p_set in batch_parents.values():
        all_batches.update(p_set)

    changed = True
    while changed:
        changed = False
        for b in list(all_batches):
            for p in batch_parents[b]:
                old_d_len = len(batch_direct[b])
                batch_direct[b].update(batch_direct[p])
                if len(batch_direct[b]) > old_d_len:
                    changed = True
                old_t_len = len(batch_totes[b])
                batch_totes[b].update(batch_totes[p])
                if len(batch_totes[b]) > old_t_len:
                    changed = True

    return {
        "catalog": catalog,
        "recipes": recipes,
        "totes": totes,
        "scans": scans,
        "requests": requests,
        "route_scans": route_scans,
        "quality": quality,
        "inspections": inspections,
        "ledger_rows": ledger_rows,
        "batch_direct": batch_direct,
        "batch_totes": batch_totes
    }

def pick_from_shelf(shelf, catalog, sku, count, lot=None):
    shelf.sort(key=lambda x: (x[0], x[1], x[2], x[3]))
    picked = []
    rem = count
    i = 0
    while i < len(shelf) and rem > 0:
        entry = shelf[i]
        exp, eat, eid, elot, cnt = entry
        entry_sku = catalog["lots"][elot]["sku"]
        if entry_sku == sku and (lot is None or elot == lot):
            take = min(cnt, rem)
            picked.extend([elot] * take)
            entry[4] -= take
            rem -= take
            if entry[4] == 0:
                shelf.pop(i)
                continue
        i += 1
    if rem > 0:
        raise ValueError(f"Insufficient stock for {sku} {lot}: wanted {count}, missing {rem}")
    return picked

def add_to_shelf(shelf, catalog, lot_list, entry_at, entry_id):
    counts = defaultdict(int)
    for l in lot_list:
        counts[l] += 1
    for l, cnt in counts.items():
        exp = catalog["lots"][l]["expiry"]
        shelf.append([exp, entry_at, entry_id, l, cnt])

def replay_ledger(data, stock_at, known_at):
    catalog = data["catalog"]
    batch_direct = data["batch_direct"]
    batch_totes = data["batch_totes"]
    ledger_rows = data["ledger_rows"]

    by_id = defaultdict(list)
    for row in ledger_rows:
        if row["filed_at"] <= known_at:
            by_id[row["id"]].append(row)
    chosen_docs = []
    for doc_id, rows in by_id.items():
        max_rev = max(r["rev"] for r in rows)
        cands = [r for r in rows if r["rev"] == max_rev]
        chosen = cands[0]
        if chosen["status"] == "VOID":
            continue
        if chosen["at"] > stock_at:
            continue
        chosen_docs.append(chosen)

    chosen_docs.sort(key=lambda d: (d["at"], d["id"]))

    saleable = defaultdict(list)
    hold = defaultdict(list)
    shipments = {}
    sales = {}
    van_loads = {}
    van_receipts = defaultdict(list)
    counter_sales = defaultdict(list)
    lot_direct = defaultdict(set)
    lot_totes = defaultdict(set)

    for doc in chosen_docs:
        op = doc["op"]
        d = doc["data"]
        at = doc["at"]
        doc_id = doc["id"]

        if op == "PACK":
            site = d["site"]
            batch = d["batch"]
            lot = d["lot"]
            boxes = d["boxes"]
            add_to_shelf(saleable[site], catalog, [lot] * boxes, at, doc_id)
            lot_direct[lot].update(batch_direct[batch])
            lot_totes[lot].update(batch_totes[batch])

        elif op == "MAKE_KIT":
            site = d["site"]
            lot = d["lot"]
            boxes = d["boxes"]
            for inp in d["inputs"]:
                u = inp["u"]
                n = inp["n"]
                cnt = n * catalog["skus"][inp["sku"]] if u == "case" else n
                picked = pick_from_shelf(saleable[site], catalog, inp["sku"], cnt, inp.get("lot"))
                for plot in picked:
                    lot_direct[lot].update(lot_direct[plot])
                    lot_totes[lot].update(lot_totes[plot])
            add_to_shelf(saleable[site], catalog, [lot] * boxes, at, doc_id)

        elif op == "SHIP":
            site = d["site"]
            lines = []
            for line in d["lines"]:
                u = line["u"]
                n = line["n"]
                cnt = n * catalog["skus"][line["sku"]] if u == "case" else n
                picked = pick_from_shelf(saleable[site], catalog, line["sku"], cnt, line.get("lot"))
                lines.append(picked)
            shipments[doc_id] = {"to": d["to"], "lines": lines}

        elif op == "RECEIVE":
            ship_id = d["shipment"]
            line_idx = d["line"]
            boxes = d["boxes"]
            to_site = shipments[ship_id]["to"]
            line_queue = shipments[ship_id]["lines"][line_idx]
            unloaded = line_queue[:boxes]
            del line_queue[:boxes]
            add_to_shelf(saleable[to_site], catalog, unloaded, at, doc_id)

        elif op == "HOLD":
            site = d["site"]
            p = d["pick"]
            cnt = p["n"] * catalog["skus"][p["sku"]] if p["u"] == "case" else p["n"]
            picked = pick_from_shelf(saleable[site], catalog, p["sku"], cnt, p.get("lot"))
            add_to_shelf(hold[site], catalog, picked, at, doc_id)

        elif op == "RELEASE":
            site = d["site"]
            p = d["pick"]
            cnt = p["n"] * catalog["skus"][p["sku"]] if p["u"] == "case" else p["n"]
            picked = pick_from_shelf(hold[site], catalog, p["sku"], cnt, p.get("lot"))
            add_to_shelf(saleable[site], catalog, picked, at, doc_id)

        elif op == "SALE":
            site = d["site"]
            lines = []
            for line in d["lines"]:
                u = line["u"]
                n = line["n"]
                cnt = n * catalog["skus"][line["sku"]] if u == "case" else n
                picked = pick_from_shelf(saleable[site], catalog, line["sku"], cnt, line.get("lot"))
                lines.append(picked)
            sales[doc_id] = {"site": site, "lines": lines}

        elif op == "REFUND":
            sale_id = d["sale"]
            line_idx = d["line"]
            boxes = d["boxes"]
            sale_info = sales[sale_id]
            sale_site = sale_info["site"]
            line_queue = sale_info["lines"][line_idx]
            refunded = [line_queue.pop() for _ in range(boxes)]
            add_to_shelf(hold[sale_site], catalog, refunded, at, doc_id)

        elif op == "VAN_LOAD":
            site = d["site"]
            cases_dict = {}
            for c in d["cases"]:
                case_id = c["id"]
                case_boxes = []
                for line in c["lines"]:
                    u = line["u"]
                    n = line["n"]
                    cnt = n * catalog["skus"][line["sku"]] if u == "case" else n
                    picked = pick_from_shelf(saleable[site], catalog, line["sku"], cnt, line.get("lot"))
                    case_boxes.extend(picked)
                cases_dict[case_id] = case_boxes
            van_loads[doc_id] = cases_dict

        elif op == "VAN_RECEIPT":
            shipment = d["shipment"]
            site = d["site"]
            for t in d["tags"]:
                van_receipts[shipment].append({
                    "site": site,
                    "tag": t["tag"],
                    "boxes": t["boxes"],
                    "at": at
                })

        elif op == "COUNTER_SALE":
            tag = d["tag"]
            p = d["pick"]
            cnt = p["n"] * catalog["skus"][p["sku"]] if p["u"] == "case" else p["n"]
            counter_sales[tag].append({
                "at": at,
                "id": doc_id,
                "sku": p["sku"],
                "count": cnt,
                "lot": p.get("lot")
            })

    route_by_id = defaultdict(list)
    for r in data["route_scans"]:
        if r["filed_at"] <= known_at:
            route_by_id[r["id"]].append(r)
    active_route_scans = defaultdict(list)
    for sid, rows in route_by_id.items():
        ch = max(rows, key=lambda x: x["rev"])
        if ch["status"] != "VOID":
            active_route_scans[ch["shipment"]].append(ch)

    quality_by_id = defaultdict(list)
    for q in data["quality"]:
        if q["filed_at"] <= known_at:
            quality_by_id[q["id"]].append(q)
    active_quality = []
    for qid, rows in quality_by_id.items():
        ch = max(rows, key=lambda x: x["rev"])
        if ch["status"] != "VOID" and ch["sampled_at"] <= stock_at:
            active_quality.append(ch)

    return {
        "saleable": saleable,
        "hold": hold,
        "van_loads": van_loads,
        "van_receipts": van_receipts,
        "counter_sales": counter_sales,
        "lot_direct": lot_direct,
        "lot_totes": lot_totes,
        "active_route_scans": active_route_scans,
        "active_quality": active_quality
    }

def simulate_case_on_tag(catalog, case_boxes, tag_sales):
    current_boxes = list(case_boxes)
    for sale in tag_sales:
        sku = sale["sku"]
        req_lot = sale["lot"]
        cnt = sale["count"]
        current_boxes.sort(key=lambda l: (catalog["lots"][l]["expiry"], l))
        picked_indices = []
        for idx, l in enumerate(current_boxes):
            if catalog["lots"][l]["sku"] == sku and (req_lot is None or l == req_lot):
                picked_indices.append(idx)
                if len(picked_indices) == cnt:
                    break
        if len(picked_indices) < cnt:
            return False, []
        for idx in reversed(picked_indices):
            current_boxes.pop(idx)
    return True, current_boxes

def get_van_placements(catalog, ship_id, van_cases, receipts, counter_sales, route_scans):
    tags = [r["tag"] for r in receipts]
    tag_info = {r["tag"]: r for r in receipts}
    cases = list(van_cases.keys())
    
    applicable_scans = []
    received_tag_set = set(tags)
    for sc in route_scans:
        if all(t in received_tag_set for t in sc["tags"]):
            applicable_scans.append(sc)

    valid_placements = []
    for case_perm in itertools.permutations(cases, len(tags)):
        mapping = dict(zip(tags, case_perm))
        size_ok = True
        for tag, cid in mapping.items():
            if len(van_cases[cid]) != tag_info[tag]["boxes"]:
                size_ok = False
                break
        if not size_ok:
            continue
            
        scans_ok = True
        for sc in applicable_scans:
            m = sum(1 for t in sc["tags"] if mapping[t] in sc["cases"])
            if m != sc["matches"]:
                scans_ok = False
                break
        if not scans_ok:
            continue
            
        sales_ok = True
        tag_remaining = {}
        for tag, cid in mapping.items():
            sales = sorted(counter_sales[tag], key=lambda s: (s["at"], s["id"]))
            ok, rem = simulate_case_on_tag(catalog, van_cases[cid], sales)
            if not ok:
                sales_ok = False
                break
            tag_remaining[tag] = (cid, rem)
            
        if not sales_ok:
            continue
        valid_placements.append(tag_remaining)
        
    return valid_placements

def get_group_pairings(data, grp, known_at):
    by_id = defaultdict(list)
    for r in data["scans"]:
        if r["filed_at"] <= known_at:
            by_id[r["id"]].append(r)
    scans = []
    for sid, rows in by_id.items():
        ch = max(rows, key=lambda x: x["rev"])
        if ch["status"] != "VOID" and ch["group"] == grp:
            scans.append(ch)
            
    gdata = data["totes"][grp]
    totes = gdata["totes"]
    labels = list(gdata["labels"].keys())
    
    valid_pairings = []
    for p in itertools.permutations(labels):
        f = dict(zip(totes, p))
        if all(sum(1 for t in sc["totes"] if f[t] in sc["labels"]) == sc["matches"] for sc in scans):
            valid_pairings.append(f)
    return valid_pairings

def check_quality_for_van(catalog, ship_id, placement, receipts, counter_sales, van_cases, quality_checks, lot_is_marker_aff_fn):
    tag_info = {r["tag"]: r for r in receipts}
    for q in quality_checks:
        tag = q["tag"]
        if tag not in placement:
            return False
        cid, _ = placement[tag]
        rec = tag_info[tag]
        if rec["at"] > q["sampled_at"]:
            return False
        sales_up_to_sample = [s for s in counter_sales[tag] if s["at"] <= q["sampled_at"]]
        sales_up_to_sample.sort(key=lambda s: (s["at"], s["id"]))
        ok, rem_at_sample = simulate_case_on_tag(catalog, van_cases[cid], sales_up_to_sample)
        if not ok:
            return False
        sku_boxes = [l for l in rem_at_sample if catalog["lots"][l]["sku"] == q["sku"]]
        if len(sku_boxes) == 0:
            return False
        has_pos = any(lot_is_marker_aff_fn(l) for l in sku_boxes)
        if q["positive"] and not has_pos:
            return False
        if (not q["positive"]) and has_pos:
            return False
    return True

def solve_notice(data, req):
    catalog = data["catalog"]
    target_supp = req["supplier"]
    target_lot = req["lot"]
    stock_at = req["stock_at"]
    known_at = req["known_at"]

    state = replay_ledger(data, stock_at, known_at)
    saleable = state["saleable"]
    hold = state["hold"]
    van_loads = state["van_loads"]
    van_receipts = state["van_receipts"]
    counter_sales = state["counter_sales"]
    lot_direct = state["lot_direct"]
    lot_totes = state["lot_totes"]
    active_route_scans = state["active_route_scans"]
    active_quality = state["active_quality"]

    # Marker group
    m_grp = None
    m_supp = None
    m_lot = None
    if active_quality:
        m_supp = active_quality[0]["supplier"]
        m_lot = active_quality[0]["lot"]
        for grp, gdata in data["totes"].items():
            if any(l["supplier"] == m_supp and l["lot"] == m_lot for l in gdata["labels"].values()):
                m_grp = grp
                break

    raw_van_placements = {}
    for ship_id, receipts in van_receipts.items():
        raw_van_placements[ship_id] = get_van_placements(catalog, ship_id, van_loads[ship_id], receipts, counter_sales, active_route_scans[ship_id])

    marker_pairings = []
    coupled_pls_by_marker = {}

    if m_grp:
        marker_gdata = data["totes"][m_grp]
        cands = get_group_pairings(data, m_grp, known_at)
        for f in cands:
            def lot_marker_aff(l):
                if (m_supp, m_lot) in lot_direct[l]:
                    return True
                for t in lot_totes[l]:
                    if t in f and marker_gdata["labels"][f[t]]["supplier"] == m_supp and marker_gdata["labels"][f[t]]["lot"] == m_lot:
                        return True
                return False
                
            coupled_ok = True
            ship_pls = {}
            for ship_id, receipts in van_receipts.items():
                q_for_van = [q for q in active_quality if q["shipment"] == ship_id]
                if q_for_van:
                    valid_pls = [pl for pl in raw_van_placements[ship_id] 
                                 if check_quality_for_van(catalog, ship_id, pl, receipts, counter_sales, van_loads[ship_id], q_for_van, lot_marker_aff)]
                    if not valid_pls:
                        coupled_ok = False
                        break
                    ship_pls[ship_id] = valid_pls
                else:
                    ship_pls[ship_id] = raw_van_placements[ship_id]

            if coupled_ok:
                idx = len(marker_pairings)
                marker_pairings.append(f)
                coupled_pls_by_marker[idx] = ship_pls
    else:
        marker_pairings = [{}]
        coupled_pls_by_marker[0] = raw_van_placements

    # Target groups
    target_groups = set()
    for grp, gdata in data["totes"].items():
        if any(l["supplier"] == target_supp and l["lot"] == target_lot for l in gdata["labels"].values()):
            target_groups.add(grp)

    # Group pairings cache for target groups (excluding marker group)
    group_pairings_cache = {}
    for grp in target_groups:
        if grp != m_grp:
            group_pairings_cache[grp] = get_group_pairings(data, grp, known_at)

    stores = [s for s, st in catalog["sites"].items() if st == "STORE"]
    
    store_ordinary_stock = defaultdict(lambda: defaultdict(int))
    for store in stores:
        for e in saleable[store] + hold[store]:
            store_ordinary_stock[store][e[3]] += e[4]

    store_van_ship = {}
    store_van_tags = defaultdict(list)
    for ship_id, receipts in van_receipts.items():
        for r in receipts:
            store_van_ship[r["site"]] = ship_id
            store_van_tags[r["site"]].append(r["tag"])

    lot_max_boxes = defaultdict(lambda: defaultdict(int))
    store_min_boxes = {s: 0 for s in stores}
    store_max_boxes = {s: 0 for s in stores}
    tag_could_be_affected = defaultdict(bool)
    tag_boxes_remaining = {}

    for store in stores:
        s_lots = set(store_ordinary_stock[store].keys())
        van_id = store_van_ship.get(store)
        if van_id:
            for cid, cboxes in van_loads[van_id].items():
                s_lots.update(cboxes)

        direct_aff_lots = set(l for l in s_lots if (target_supp, target_lot) in lot_direct[l])

        s_target_groups = set()
        for l in s_lots:
            for t in lot_totes[l]:
                for grp in target_groups:
                    if t in data["totes"][grp]["totes"]:
                        s_target_groups.add(grp)

        has_marker_target = (m_grp in s_target_groups)

        # Build connected components for other groups
        other_target_groups = s_target_groups - ({m_grp} if m_grp else set())
        adj = defaultdict(set)
        for l in s_lots:
            l_grps = set()
            for t in lot_totes[l]:
                for grp in other_target_groups:
                    if t in data["totes"][grp]["totes"]:
                        l_grps.add(grp)
            for g1 in l_grps:
                for g2 in l_grps:
                    if g1 != g2:
                        adj[g1].add(g2)
                        adj[g2].add(g1)

        visited = set()
        components = []
        for g in other_target_groups:
            if g not in visited:
                comp = []
                q = [g]
                visited.add(g)
                while q:
                    curr = q.pop()
                    comp.append(curr)
                    for nxt in adj[curr]:
                        if nxt not in visited:
                            visited.add(nxt)
                            q.append(nxt)
                components.append(comp)

        comp_min = 0
        comp_max = 0
        for comp in components:
            comp_cand_lists = [group_pairings_cache[grp] for grp in comp]
            c_min = float("inf")
            c_max = 0
            
            comp_lots = set()
            for l in store_ordinary_stock[store]:
                if l not in direct_aff_lots:
                    for t in lot_totes[l]:
                        for grp in comp:
                            if t in data["totes"][grp]["totes"]:
                                comp_lots.add(l)

            for p_tuple in itertools.product(*comp_cand_lists):
                f_comp = dict(zip(comp, p_tuple))
                tot = 0
                for l in comp_lots:
                    aff = False
                    for t in lot_totes[l]:
                        for grp, f_grp in f_comp.items():
                            if t in f_grp:
                                lbl = data["totes"][grp]["labels"][f_grp[t]]
                                if lbl["supplier"] == target_supp and lbl["lot"] == target_lot:
                                    aff = True
                                    break
                        if aff:
                            break
                    if aff:
                        cnt = store_ordinary_stock[store][l]
                        tot += cnt
                        if cnt > lot_max_boxes[store][l]:
                            lot_max_boxes[store][l] = cnt
                if tot < c_min:
                    c_min = tot
                if tot > c_max:
                    c_max = tot
            comp_min += c_min
            comp_max += c_max

        # Marker / Van / Direct component for this store
        direct_ord_count = sum(store_ordinary_stock[store][l] for l in direct_aff_lots)
        for l in direct_aff_lots:
            lot_max_boxes[store][l] = max(lot_max_boxes[store][l], store_ordinary_stock[store][l])

        marker_min = float("inf")
        marker_max = 0

        marker_lots = set()
        if has_marker_target:
            for l in s_lots:
                if l not in direct_aff_lots:
                    for t in lot_totes[l]:
                        if t in data["totes"][m_grp]["totes"]:
                            marker_lots.add(l)

        for m_idx, f_marker in enumerate(marker_pairings):
            if van_id:
                v_pls = coupled_pls_by_marker[m_idx].get(van_id, [])
            else:
                v_pls = [{}]

            for pl in v_pls:
                tag_rem_at_store = {}
                for tag in store_van_tags[store]:
                    if tag in pl:
                        cid, rem_boxes = pl[tag]
                        tag_rem_at_store[tag] = rem_boxes
                        tag_boxes_remaining[tag] = len(rem_boxes)

                tot = direct_ord_count
                for l in marker_lots:
                    aff = False
                    for t in lot_totes[l]:
                        if t in f_marker:
                            lbl = data["totes"][m_grp]["labels"][f_marker[t]]
                            if lbl["supplier"] == target_supp and lbl["lot"] == target_lot:
                                aff = True
                                break
                    if aff:
                        cnt = store_ordinary_stock[store][l]
                        tot += cnt
                        if cnt > lot_max_boxes[store][l]:
                            lot_max_boxes[store][l] = cnt

                for tag, rem_boxes in tag_rem_at_store.items():
                    tag_has_aff = False
                    for l in rem_boxes:
                        aff = (l in direct_aff_lots)
                        if not aff and l in marker_lots:
                            for t in lot_totes[l]:
                                if t in f_marker:
                                    lbl = data["totes"][m_grp]["labels"][f_marker[t]]
                                    if lbl["supplier"] == target_supp and lbl["lot"] == target_lot:
                                        aff = True
                                        break
                        if aff:
                            tot += 1
                            tag_has_aff = True

                    if tag_has_aff:
                        tag_could_be_affected[tag] = True

                for l in (direct_aff_lots | marker_lots):
                    aff = (l in direct_aff_lots)
                    if not aff and l in marker_lots:
                        for t in lot_totes[l]:
                            if t in f_marker:
                                lbl = data["totes"][m_grp]["labels"][f_marker[t]]
                                if lbl["supplier"] == target_supp and lbl["lot"] == target_lot:
                                    aff = True
                                    break
                    if aff:
                        cnt = store_ordinary_stock[store].get(l, 0)
                        for tag, rem_boxes in tag_rem_at_store.items():
                            cnt += sum(1 for bl in rem_boxes if bl == l)
                        if cnt > lot_max_boxes[store][l]:
                            lot_max_boxes[store][l] = cnt

                if tot < marker_min:
                    marker_min = tot
                if tot > marker_max:
                    marker_max = tot

        if marker_min == float("inf"):
            marker_min = direct_ord_count
            marker_max = direct_ord_count

        store_min_boxes[store] = comp_min + marker_min
        store_max_boxes[store] = comp_max + marker_max

    lots_out = []
    for store in sorted(stores):
        for lot, cnt in sorted(lot_max_boxes[store].items()):
            if cnt > 0:
                sku = catalog["lots"][lot]["sku"]
                lots_out.append({
                    "store": store,
                    "sku": sku,
                    "lot": lot,
                    "boxes": cnt
                })

    stores_out = []
    for store in sorted(stores):
        if store_max_boxes[store] > 0:
            stores_out.append({
                "store": store,
                "min_boxes": store_min_boxes[store],
                "max_boxes": store_max_boxes[store]
            })

    dispatch_out = []
    for store in sorted(stores):
        for tag in sorted(store_van_tags[store]):
            if tag_could_be_affected[tag] and tag_boxes_remaining.get(tag, 0) > 0:
                dispatch_out.append({
                    "store": store,
                    "tag": tag,
                    "boxes": tag_boxes_remaining[tag]
                })

    return {
        "lots": lots_out,
        "stores": stores_out,
        "dispatch": dispatch_out
    }, state

def solve_clean_inspection(data, req, cand_totes, base_state):
    catalog = data["catalog"]
    target_supp = req["supplier"]
    target_lot = req["lot"]
    known_at = req["known_at"]

    saleable = base_state["saleable"]
    hold = base_state["hold"]
    van_loads = base_state["van_loads"]
    van_receipts = base_state["van_receipts"]
    counter_sales = base_state["counter_sales"]
    lot_direct = base_state["lot_direct"]
    lot_totes = base_state["lot_totes"]
    active_route_scans = base_state["active_route_scans"]
    active_quality = base_state["active_quality"]

    m_grp = None
    m_supp = None
    m_lot = None
    if active_quality:
        m_supp = active_quality[0]["supplier"]
        m_lot = active_quality[0]["lot"]
        for grp, gdata in data["totes"].items():
            if any(l["supplier"] == m_supp and l["lot"] == m_lot for l in gdata["labels"].values()):
                m_grp = grp
                break

    raw_van_placements = {}
    for ship_id, receipts in van_receipts.items():
        raw_van_placements[ship_id] = get_van_placements(catalog, ship_id, van_loads[ship_id], receipts, counter_sales, active_route_scans[ship_id])

    marker_pairings = []
    coupled_pls_by_marker = {}

    if m_grp:
        marker_gdata = data["totes"][m_grp]
        cands = get_group_pairings(data, m_grp, known_at)
        for f in cands:
            def lot_marker_aff(l):
                if (m_supp, m_lot) in lot_direct[l]:
                    return True
                for t in lot_totes[l]:
                    if t in f and marker_gdata["labels"][f[t]]["supplier"] == m_supp and marker_gdata["labels"][f[t]]["lot"] == m_lot:
                        return True
                return False
                
            coupled_ok = True
            ship_pls = {}
            for ship_id, receipts in van_receipts.items():
                q_for_van = [q for q in active_quality if q["shipment"] == ship_id]
                if q_for_van:
                    valid_pls = [pl for pl in raw_van_placements[ship_id] 
                                 if check_quality_for_van(catalog, ship_id, pl, receipts, counter_sales, van_loads[ship_id], q_for_van, lot_marker_aff)]
                    if not valid_pls:
                        coupled_ok = False
                        break
                    ship_pls[ship_id] = valid_pls
                else:
                    ship_pls[ship_id] = raw_van_placements[ship_id]

            if coupled_ok:
                idx = len(marker_pairings)
                marker_pairings.append(f)
                coupled_pls_by_marker[idx] = ship_pls
    else:
        marker_pairings = [{}]
        coupled_pls_by_marker[0] = raw_van_placements

    tote_to_group = {}
    for grp, gdata in data["totes"].items():
        for t in gdata["totes"]:
            tote_to_group[t] = grp

    cand_groups = set(tote_to_group[t] for t in cand_totes)

    target_groups = set()
    for grp, gdata in data["totes"].items():
        if any(l["supplier"] == target_supp and l["lot"] == target_lot for l in gdata["labels"].values()):
            target_groups.add(grp)

    relevant_groups = cand_groups | target_groups
    if m_grp:
        relevant_groups.add(m_grp)

    base_pairings = {}
    for grp in relevant_groups:
        if grp == m_grp:
            base_pairings[grp] = marker_pairings
        else:
            base_pairings[grp] = get_group_pairings(data, grp, known_at)

    def is_tote_aff(t, f):
        grp = tote_to_group[t]
        lbl = data["totes"][grp]["labels"][f[t]]
        return (lbl["supplier"] == target_supp and lbl["lot"] == target_lot)

    stores = [s for s, st in catalog["sites"].items() if st == "STORE"]
    ordinary_boxes_by_lot = defaultdict(int)
    for store in stores:
        for e in saleable[store] + hold[store]:
            ordinary_boxes_by_lot[e[3]] += e[4]

    store_tags = []
    for ship_id, receipts in van_receipts.items():
        for r in receipts:
            if catalog["sites"].get(r["site"]) == "STORE":
                store_tags.append((ship_id, r["tag"]))

    def compute_held_boxes(restricted_pairings):
        tote_could_be_aff = set()
        for grp in target_groups:
            pls = restricted_pairings.get(grp, base_pairings[grp])
            gdata = data["totes"][grp]
            for t in gdata["totes"]:
                if any(is_tote_aff(t, f) for f in pls):
                    tote_could_be_aff.add(t)

        def lot_could_be_aff(l):
            if (target_supp, target_lot) in lot_direct[l]:
                return True
            return any(t in tote_could_be_aff for t in lot_totes[l])

        held = 0
        for l, cnt in ordinary_boxes_by_lot.items():
            if lot_could_be_aff(l):
                held += cnt

        active_m_pairings = restricted_pairings.get(m_grp, base_pairings.get(m_grp, [{}]))
        for ship_id, tag in store_tags:
            tag_could_be_aff = False
            tag_rem_cnt = 0

            for m_idx, f_marker in enumerate(marker_pairings):
                if f_marker not in active_m_pairings:
                    continue
                pls = coupled_pls_by_marker[m_idx].get(ship_id, [])
                for pl in pls:
                    if tag in pl:
                        cid, rem_boxes = pl[tag]
                        tag_rem_cnt = len(rem_boxes)
                        for l in rem_boxes:
                            aff = ((target_supp, target_lot) in lot_direct[l])
                            if not aff and m_grp and m_grp in target_groups:
                                for t in lot_totes[l]:
                                    if t in f_marker and is_tote_aff(t, f_marker):
                                        aff = True
                                        break
                            if not aff:
                                for t in lot_totes[l]:
                                    grp = tote_to_group.get(t)
                                    if grp and grp in target_groups and grp != m_grp:
                                        if t in tote_could_be_aff:
                                            aff = True
                                            break
                            if aff:
                                tag_could_be_aff = True
                                break
                    if tag_could_be_aff:
                        break
                if tag_could_be_aff:
                    break

            if tag_could_be_aff and tag_rem_cnt > 0:
                held += tag_rem_cnt

        return held

    tote_possible_results = {}
    for t in cand_totes:
        grp = tote_to_group[t]
        pls = base_pairings[grp]
        has_true = any(is_tote_aff(t, f) for f in pls)
        has_false = any(not is_tote_aff(t, f) for f in pls)
        tote_possible_results[t] = {True: has_true, False: has_false}

    best_plan = None
    best_worst = float("inf")

    for t1 in cand_totes:
        g1 = tote_to_group[t1]
        t1_aff_ok = tote_possible_results[t1][True]
        t1_clr_ok = tote_possible_results[t1][False]

        cands2 = [t for t in cand_totes if t != t1]
        t2_aff_choices = cands2 if t1_aff_ok else [None]
        t2_clr_choices = cands2 if t1_clr_ok else [None]

        for t2_aff in t2_aff_choices:
            for t2_clr in t2_clr_choices:
                worst_case = 0

                if t1_aff_ok:
                    g1_aff_pls = [f for f in base_pairings[g1] if is_tote_aff(t1, f)]
                    if t2_aff is not None:
                        g2 = tote_to_group[t2_aff]
                        if g1 == g2:
                            t2_results = set(is_tote_aff(t2_aff, f) for f in g1_aff_pls)
                            for r2 in t2_results:
                                g1_both = [f for f in g1_aff_pls if is_tote_aff(t2_aff, f) == r2]
                                held = compute_held_boxes({g1: g1_both})
                                worst_case = max(worst_case, held)
                        else:
                            t2_results = set(is_tote_aff(t2_aff, f) for f in base_pairings[g2])
                            for r2 in t2_results:
                                g2_pls = [f for f in base_pairings[g2] if is_tote_aff(t2_aff, f) == r2]
                                held = compute_held_boxes({g1: g1_aff_pls, g2: g2_pls})
                                worst_case = max(worst_case, held)
                    else:
                        held = compute_held_boxes({g1: g1_aff_pls})
                        worst_case = max(worst_case, held)

                if t1_clr_ok:
                    g1_clr_pls = [f for f in base_pairings[g1] if not is_tote_aff(t1, f)]
                    if t2_clr is not None:
                        g2 = tote_to_group[t2_clr]
                        if g1 == g2:
                            t2_results = set(is_tote_aff(t2_clr, f) for f in g1_clr_pls)
                            for r2 in t2_results:
                                g1_both = [f for f in g1_clr_pls if is_tote_aff(t2_clr, f) == r2]
                                held = compute_held_boxes({g1: g1_both})
                                worst_case = max(worst_case, held)
                        else:
                            t2_results = set(is_tote_aff(t2_clr, f) for f in base_pairings[g2])
                            for r2 in t2_results:
                                g2_pls = [f for f in base_pairings[g2] if is_tote_aff(t2_clr, f) == r2]
                                held = compute_held_boxes({g1: g1_clr_pls, g2: g2_pls})
                                worst_case = max(worst_case, held)
                    else:
                        held = compute_held_boxes({g1: g1_clr_pls})
                        worst_case = max(worst_case, held)

                if worst_case < best_worst:
                    best_worst = worst_case
                    best_plan = {
                        "worst_boxes": best_worst,
                        "first": t1,
                        "if_affected": t2_aff,
                        "if_clear": t2_clr
                    }

    return best_plan

def main():
    if len(sys.argv) < 3:
        print("Usage: python recall.py INCIDENT_DIR OUTPUT_JSON")
        sys.exit(1)
        
    incident_dir = sys.argv[1]
    output_path = sys.argv[2]
    
    data = load_data(incident_dir)
    report_dict = {}

    for req in data["requests"]:
        nid = req["id"]
        res, base_state = solve_notice(data, req)
        if nid in data["inspections"]:
            plan = solve_clean_inspection(data, req, data["inspections"][nid], base_state)
            res["inspection"] = plan
        report_dict[nid] = res

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(report_dict, f, indent=2)

if __name__ == "__main__":
    main()
