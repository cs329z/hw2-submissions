import sys
import os
import json
import glob
import itertools
import time

def solve_recall(incident_dir, output_path):
    t_start = time.time()

    # 1. Load catalogs
    with open(os.path.join(incident_dir, "catalog.json")) as f:
        catalog = json.load(f)
    skus_cases = catalog["skus"]
    lots_info = catalog["lots"]
    sites = catalog["sites"]

    # 2. Recipes & batch closure
    with open(os.path.join(incident_dir, "recipes.jsonl")) as f:
        recipes_raw = [json.loads(line) for line in f if line.strip()]

    batch_inputs = {}
    for r in recipes_raw:
        if r.get("used", False):
            batch_inputs.setdefault(r["batch"], []).append(r["input"])

    batch_totes = {}
    batch_suppliers = {}
    def resolve_batch(b, visited=None):
        if b in batch_totes:
            return batch_totes[b], batch_suppliers[b]
        if visited is None:
            visited = set()
        visited.add(b)
        totes, sups = set(), set()
        for inp in batch_inputs.get(b, []):
            if "tote" in inp:
                totes.add(inp["tote"])
            elif "supplier" in inp and "lot" in inp:
                sups.add((inp["supplier"], inp["lot"]))
            elif "batch" in inp:
                pb = inp["batch"]
                if pb not in visited:
                    bt, bs = resolve_batch(pb, visited)
                    totes.update(bt)
                    sups.update(bs)
        batch_totes[b] = totes
        batch_suppliers[b] = sups
        return totes, sups

    for b in batch_inputs:
        resolve_batch(b)

    # 3. Totes data & connected components
    with open(os.path.join(incident_dir, "totes.json")) as f:
        totes_data = json.load(f)
    tote_to_group = {t: gid for gid, gdata in totes_data.items() for t in gdata["totes"]}

    # Graph of groups co-occurring in batches
    adj_groups = {gid: set() for gid in totes_data}
    for b, totes in batch_totes.items():
        groups = list(set(tote_to_group[t] for t in totes if t in tote_to_group))
        for i in range(len(groups)):
            for j in range(i+1, len(groups)):
                adj_groups[groups[i]].add(groups[j])
                adj_groups[groups[j]].add(groups[i])

    # Connected components
    visited_groups = set()
    components = [] # list of lists of group IDs
    group_to_comp = {}
    for gid in totes_data:
        if gid not in visited_groups:
            comp = []
            q = [gid]
            visited_groups.add(gid)
            for curr in q:
                comp.append(curr)
                for nxt in adj_groups[curr]:
                    if nxt not in visited_groups:
                        visited_groups.add(nxt)
                        q.append(nxt)
            comp_idx = len(components)
            components.append(comp)
            for g in comp:
                group_to_comp[g] = comp_idx

    # 4. Raw ledger rows, scans, route scans, quality, requests, inspections
    with open(os.path.join(incident_dir, "requests.json")) as f:
        requests = json.load(f)

    inspections_map = {}
    insp_path = os.path.join(incident_dir, "inspections.json")
    if os.path.exists(insp_path):
        with open(insp_path) as f:
            inspections_map = json.load(f)

    with open(os.path.join(incident_dir, "scans.jsonl")) as f:
        scans_raw = [json.loads(line) for line in f if line.strip()]

    with open(os.path.join(incident_dir, "route_scans.jsonl")) as f:
        route_scans_raw = [json.loads(line) for line in f if line.strip()]

    with open(os.path.join(incident_dir, "quality.jsonl")) as f:
        quality_raw = [json.loads(line) for line in f if line.strip()]

    ledger_docs_raw = []
    for fpath in glob.glob(os.path.join(incident_dir, "ledgers", "*.jsonl")):
        with open(fpath) as f:
            for line in f:
                if line.strip():
                    ledger_docs_raw.append(json.loads(line))

    class Box:
        __slots__ = ("sku", "lot", "expiry", "shelf_entry_at", "shelf_entry_id")
        def __init__(self, sku, lot, expiry, shelf_entry_at, shelf_entry_id):
            self.sku = sku
            self.lot = lot
            self.expiry = expiry
            self.shelf_entry_at = shelf_entry_at
            self.shelf_entry_id = shelf_entry_id

    def pick_from_shelf(shelf, spec, doc_at, doc_id):
        sku = spec["sku"]
        n = spec["n"]
        u = spec.get("u", "box")
        req_lot = spec.get("lot")
        n_boxes = n * skus_cases[sku] if u == "case" else n
        eligible = [(idx, b) for idx, b in enumerate(shelf) if b.sku == sku and (req_lot is None or b.lot == req_lot)]
        eligible.sort(key=lambda x: (x[1].expiry, x[1].shelf_entry_at, x[1].shelf_entry_id, x[1].lot, x[0]))
        picked_indices = set(x[0] for x in eligible[:n_boxes])
        picked_boxes = [shelf[x[0]] for x in eligible[:n_boxes]]
        new_shelf = [b for idx, b in enumerate(shelf) if idx not in picked_indices]
        shelf.clear()
        shelf.extend(new_shelf)
        return picked_boxes

    # Cache ledger replay by (stock_at, known_at)
    replay_cache = {}

    def get_replay(stock_at, known_at):
        key = (stock_at, known_at)
        if key in replay_cache:
            return replay_cache[key]

        docs_by_id = {}
        for doc in ledger_docs_raw:
            if doc["filed_at"] <= known_at:
                did = doc["id"]
                if did not in docs_by_id or doc["rev"] > docs_by_id[did]["rev"]:
                    docs_by_id[did] = doc

        docs = [d for d in docs_by_id.values() if d["status"] == "POSTED" and d["at"] <= stock_at]
        docs.sort(key=lambda d: (d["at"], d["id"]))

        shelves = {s: {"saleable": [], "hold": []} for s in sites}
        lot_totes = {}
        lot_suppliers = {}
        shipment_lines = {}
        sales_lines = {}
        van_cases = {}
        van_receipts = {}
        counter_sales = {}

        for doc in docs:
            op, data, doc_id, doc_at = doc["op"], doc["data"], doc["id"], doc["at"]
            if op == "PACK":
                lot = data["lot"]
                bt, bs = resolve_batch(data["batch"])
                lot_totes[lot] = set(bt)
                lot_suppliers[lot] = set(bs)
                sku = lots_info[lot]["sku"]
                exp = lots_info[lot]["expiry"]
                for _ in range(data["boxes"]):
                    shelves[data["site"]]["saleable"].append(Box(sku, lot, exp, doc_at, doc_id))
            elif op == "SHIP":
                shipment_lines[doc_id] = [pick_from_shelf(shelves[data["site"]]["saleable"], line, doc_at, doc_id) for line in data["lines"]]
            elif op == "RECEIVE":
                dest = docs_by_id[data["shipment"]]["data"]["to"]
                line = shipment_lines[data["shipment"]][data["line"]]
                unloaded = line[:data["boxes"]]
                shipment_lines[data["shipment"]][data["line"]] = line[data["boxes"]:]
                for b in unloaded:
                    b.shelf_entry_at, b.shelf_entry_id = doc_at, doc_id
                    shelves[dest]["saleable"].append(b)
            elif op == "SALE":
                sales_lines[doc_id] = [pick_from_shelf(shelves[data["site"]]["saleable"], line, doc_at, doc_id) for line in data["lines"]]
            elif op == "REFUND":
                site = docs_by_id[data["sale"]]["data"]["site"]
                restored = [sales_lines[data["sale"]][data["line"]].pop() for _ in range(data["boxes"])]
                for b in restored:
                    b.shelf_entry_at, b.shelf_entry_id = doc_at, doc_id
                    shelves[site]["hold"].append(b)
            elif op == "HOLD":
                for b in pick_from_shelf(shelves[data["site"]]["saleable"], data["pick"], doc_at, doc_id):
                    b.shelf_entry_at, b.shelf_entry_id = doc_at, doc_id
                    shelves[data["site"]]["hold"].append(b)
            elif op == "RELEASE":
                for b in pick_from_shelf(shelves[data["site"]]["hold"], data["pick"], doc_at, doc_id):
                    b.shelf_entry_at, b.shelf_entry_id = doc_at, doc_id
                    shelves[data["site"]]["saleable"].append(b)
            elif op == "MAKE_KIT":
                lot = data["lot"]
                sku = lots_info[lot]["sku"]
                exp = lots_info[lot]["expiry"]
                ktotes, ksups = set(), set()
                for inp in data["inputs"]:
                    for pb in pick_from_shelf(shelves[data["site"]]["saleable"], inp, doc_at, doc_id):
                        ktotes.update(lot_totes[pb.lot])
                        ksups.update(lot_suppliers[pb.lot])
                lot_totes[lot] = ktotes
                lot_suppliers[lot] = ksups
                for _ in range(data["boxes"]):
                    shelves[data["site"]]["saleable"].append(Box(sku, lot, exp, doc_at, doc_id))
            elif op == "VAN_LOAD":
                van_cases[doc_id] = {}
                for c in data["cases"]:
                    van_cases[doc_id][c["id"]] = [b for line in c["lines"] for b in pick_from_shelf(shelves[data["site"]]["saleable"], line, doc_at, doc_id)]
            elif op == "VAN_RECEIPT":
                van_receipts.setdefault(data["shipment"], []).append(doc)
            elif op == "COUNTER_SALE":
                counter_sales.setdefault(data["shipment"], []).append(doc)

        res = (shelves, lot_totes, lot_suppliers, van_cases, van_receipts, counter_sales)
        replay_cache[key] = res
        return res

    # Cache for group pairings by (known_at, gid)
    group_pairings_cache = {}

    def get_group_pairings(gid, known_at):
        key = (gid, known_at)
        if key in group_pairings_cache:
            return group_pairings_cache[key]

        # active scans for gid
        s_by_id = {}
        for s in scans_raw:
            if s["group"] == gid and s["filed_at"] <= known_at:
                if s["id"] not in s_by_id or s["rev"] > s_by_id[s["id"]]["rev"]:
                    s_by_id[s["id"]] = s
        active_scans = [s for s in s_by_id.values() if s["status"] == "POSTED"]

        gdata = totes_data[gid]
        totes = gdata["totes"]
        labels = list(gdata["labels"].keys())
        valid = []
        for p in itertools.permutations(labels):
            m = dict(zip(totes, p))
            if all(sum(1 for t in s["totes"] if m[t] in s["labels"]) == s["matches"] for s in active_scans):
                valid.append(m)
        group_pairings_cache[key] = valid
        return valid

    # Cache for van placements by (stock_at, known_at, sh_id)
    van_pls_cache = {}

    def get_van_placements(sh_id, stock_at, known_at, van_cases, van_receipts, counter_sales):
        key = (sh_id, stock_at, known_at)
        if key in van_pls_cache:
            return van_pls_cache[key]

        cases_dict = van_cases.get(sh_id, {})
        rcpts = van_receipts.get(sh_id, [])
        tags = []
        for r in rcpts:
            for t in r["data"]["tags"]:
                tags.append({"tag": t["tag"], "site": r["data"]["site"], "boxes": t["boxes"], "at": r["at"]})

        if not tags:
            res = ([], [], [])
            van_pls_cache[key] = res
            return res

        # Active route scans
        rs_by_id = {}
        for rs in route_scans_raw:
            if rs["shipment"] == sh_id and rs["filed_at"] <= known_at:
                if rs["id"] not in rs_by_id or rs["rev"] > rs_by_id[rs["id"]]["rev"]:
                    rs_by_id[rs["id"]] = rs
        arrived_tag_ids = set(t["tag"] for t in tags)
        valid_rscans = [rs for rs in rs_by_id.values() if rs["status"] == "POSTED" and all(t in arrived_tag_ids for t in rs["tags"])]

        # Active quality records for this shipment
        q_by_id = {}
        for q in quality_raw:
            if q["shipment"] == sh_id and q["filed_at"] <= known_at:
                if q["id"] not in q_by_id or q["rev"] > q_by_id[q["id"]]["rev"]:
                    q_by_id[q["id"]] = q
        valid_qual = [q for q in q_by_id.values() if q["status"] == "POSTED" and q["sampled_at"] <= stock_at]

        case_ids = list(cases_dict.keys())
        sh_sales = counter_sales.get(sh_id, [])

        valid_pls = []
        for perm in itertools.permutations(case_ids, len(tags)):
            if any(len(cases_dict[c]) != t["boxes"] for t, c in zip(tags, perm)):
                continue
            mapping = {t["tag"]: c for t, c in zip(tags, perm)}
            if any(sum(1 for t in rs["tags"] if mapping[t] in rs["cases"]) != rs["matches"] for rs in valid_rscans):
                continue

            ok = True
            tag_stock_at = {}
            tag_samples = {}
            for t in tags:
                tag_id = t["tag"]
                cur_boxes = list(cases_dict[mapping[tag_id]])
                t_sales = [s for s in sh_sales if s["data"]["tag"] == tag_id]
                t_sales.sort(key=lambda s: (s["at"], s["id"]))
                q_sampled_ats = sorted(set(q["sampled_at"] for q in valid_qual if q["tag"] == tag_id))
                events = [("sale", s["at"], s["id"], s) for s in t_sales] + [("sample", sa, "", sa) for sa in q_sampled_ats]
                events.sort(key=lambda x: (x[1], x[0] != "sale", x[2]))

                for ev_type, ev_at, _, ev_obj in events:
                    if ev_type == "sale":
                        spec = ev_obj["data"]["pick"]
                        sku = spec["sku"]
                        n_b = spec["n"] * skus_cases[sku] if spec.get("u", "box") == "case" else spec["n"]
                        req_l = spec.get("lot")
                        el = [b for b in cur_boxes if b.sku == sku and (req_l is None or b.lot == req_l)]
                        el.sort(key=lambda b: (b.expiry, b.lot))
                        if len(el) < n_b:
                            ok = False
                            break
                        for pb in el[:n_b]:
                            cur_boxes.remove(pb)
                    elif ev_type == "sample":
                        tag_samples[tag_id, ev_at] = list(cur_boxes)
                if not ok:
                    break
                tag_stock_at[tag_id] = list(cur_boxes)
            if not ok:
                continue
            valid_pls.append((mapping, tag_stock_at, tag_samples))

        res = (tags, valid_pls, valid_qual)
        van_pls_cache[key] = res
        return res

    final_report = {}

    for req_idx, req in enumerate(requests):
        req_id = req["id"]
        target_sup = req["supplier"]
        target_lot = req["lot"]
        stock_at = req["stock_at"]
        known_at = req["known_at"]

        shelves, lot_totes, lot_suppliers, van_cases, van_receipts, counter_sales = get_replay(stock_at, known_at)

        # Active quality records overall
        q_by_id = {}
        for q in quality_raw:
            if q["filed_at"] <= known_at:
                if q["id"] not in q_by_id or q["rev"] > q_by_id[q["id"]]["rev"]:
                    q_by_id[q["id"]] = q
        active_qual = [q for q in q_by_id.values() if q["status"] == "POSTED" and q["sampled_at"] <= stock_at]

        # Determine marker group
        marker_gid = None
        marker_sup_lot = None
        if active_qual:
            marker_sup_lot = (active_qual[0]["supplier"], active_qual[0]["lot"])
            for gid, gdata in totes_data.items():
                if any(lbl["supplier"] == marker_sup_lot[0] and lbl["lot"] == marker_sup_lot[1] for lbl in gdata["labels"].values()):
                    marker_gid = gid
                    break

        # Process each van shipment
        van_info = {} # sh_id -> (tags, valid_pls, valid_qual)
        for sh_id in van_cases:
            tags, pls, sh_qual = get_van_placements(sh_id, stock_at, known_at, van_cases, van_receipts, counter_sales)
            if tags:
                van_info[sh_id] = (tags, pls, sh_qual)

        # Store to van mapping
        store_van = {}
        for sh_id, (tags, pls, sh_qual) in van_info.items():
            for t in tags:
                store_van[t["site"]] = sh_id

        # Quality filtering on marker group
        if marker_gid:
            r_marker_pairings = get_group_pairings(marker_gid, known_at)
            # Find compatible pairings of marker_gid
            marker_comp_pairings = [] # list of (p_idx, p_map)
            # van_comp_pls: (p_idx, sh_id) -> list of pl_indices
            van_comp_pls = {}
            for p_idx, p_map in enumerate(r_marker_pairings):
                marker_totes = set(t for t, lbl in p_map.items() if totes_data[marker_gid]["labels"][lbl]["supplier"] == marker_sup_lot[0] and totes_data[marker_gid]["labels"][lbl]["lot"] == marker_sup_lot[1])
                def box_has_marker(b):
                    if marker_sup_lot in lot_suppliers.get(b.lot, set()):
                        return True
                    return bool(lot_totes.get(b.lot, set()) & marker_totes)

                all_vans_ok = True
                for sh_id, (tags, pls, sh_qual) in van_info.items():
                    tag_arrivals = {t["tag"]: t["at"] for t in tags}
                    comp_pls_sh = []
                    for pl_idx, (mapping, tag_stock_at, tag_samples) in enumerate(pls):
                        pl_ok = True
                        for q in sh_qual:
                            tag_id = q["tag"]
                            if tag_arrivals[tag_id] > q["sampled_at"]:
                                pl_ok = False; break
                            sampled_boxes = tag_samples.get((tag_id, q["sampled_at"]), [])
                            sku_boxes = [b for b in sampled_boxes if b.sku == q["sku"]]
                            if not sku_boxes:
                                pl_ok = False; break
                            has_pos = any(box_has_marker(b) for b in sku_boxes)
                            if q["positive"] and not has_pos:
                                pl_ok = False; break
                            if not q["positive"] and has_pos:
                                pl_ok = False; break
                        if pl_ok:
                            comp_pls_sh.append(pl_idx)
                    if not comp_pls_sh:
                        all_vans_ok = False
                        break
                    van_comp_pls[p_idx, sh_id] = comp_pls_sh
                if all_vans_ok:
                    marker_comp_pairings.append((p_idx, p_map))
        else:
            marker_comp_pairings = []
            van_comp_pls = {}

        # For each component C, compute its joint pairings
        # Note: if marker_gid in C, filter C's pairings by marker_comp_pairings
        marker_comp_idx = group_to_comp[marker_gid] if marker_gid else None

        # Build joint pairings per component
        comp_joint_pairings = {} # comp_idx -> list of dict(tote -> label_info)
        # label_info is (supplier, lot)
        for c_idx, comp_groups in enumerate(components):
            if c_idx == marker_comp_idx:
                # Groups in comp other than marker_gid
                other_groups = [g for g in comp_groups if g != marker_gid]
                other_pls = [get_group_pairings(g, known_at) for g in other_groups]
                joint = []
                for p_idx, p_map in marker_comp_pairings:
                    # combine with cartesian product of other groups
                    if not other_groups:
                        full_m = {}
                        for t, lbl in p_map.items():
                            info = totes_data[marker_gid]["labels"][lbl]
                            full_m[t] = (info["supplier"], info["lot"])
                        joint.append((p_idx, full_m))
                    else:
                        for prod in itertools.product(*other_pls):
                            full_m = {}
                            for t, lbl in p_map.items():
                                info = totes_data[marker_gid]["labels"][lbl]
                                full_m[t] = (info["supplier"], info["lot"])
                            for og, om in zip(other_groups, prod):
                                for t, lbl in om.items():
                                    info = totes_data[og]["labels"][lbl]
                                    full_m[t] = (info["supplier"], info["lot"])
                            joint.append((p_idx, full_m))
                comp_joint_pairings[c_idx] = joint
            else:
                group_pls = [get_group_pairings(g, known_at) for g in comp_groups]
                joint = []
                for prod in itertools.product(*group_pls):
                    full_m = {}
                    for g, om in zip(comp_groups, prod):
                        for t, lbl in om.items():
                            info = totes_data[g]["labels"][lbl]
                            full_m[t] = (info["supplier"], info["lot"])
                    joint.append(full_m)
                comp_joint_pairings[c_idx] = joint

        # Helper: is lot L affected under mapping full_m of its component?
        # Note: target is (target_sup, target_lot)
        def lot_is_affected_under(l, full_m):
            if (target_sup, target_lot) in lot_suppliers.get(l, set()):
                return True
            for t in lot_totes.get(l, set()):
                if full_m.get(t) == (target_sup, target_lot):
                    return True
            return False

        # Can lot L ever be affected?
        lot_can_be_affected_cache = {}
        def lot_can_be_affected(l):
            if l in lot_can_be_affected_cache:
                return lot_can_be_affected_cache[l]
            if (target_sup, target_lot) in lot_suppliers.get(l, set()):
                lot_can_be_affected_cache[l] = True
                return True
            l_totes = lot_totes.get(l, set())
            if not l_totes:
                lot_can_be_affected_cache[l] = False
                return False
            # Find component
            c_idx = group_to_comp[tote_to_group[next(iter(l_totes))]]
            j_pls = comp_joint_pairings[c_idx]
            for item in j_pls:
                m = item[1] if c_idx == marker_comp_idx else item
                for t in l_totes:
                    if m.get(t) == (target_sup, target_lot):
                        lot_can_be_affected_cache[l] = True
                        return True
            lot_can_be_affected_cache[l] = False
            return False

        # Now, compute report for each store
        lots_rows = []
        stores_rows = []
        dispatch_rows = []

        store_sites = [s for s, stype in sites.items() if stype == "STORE"]
        store_sites.sort()

        for s_site in store_sites:
            # 1. Ordinary boxes at store
            ord_boxes = shelves[s_site]["saleable"] + shelves[s_site]["hold"]
            ord_by_lot = {}
            for b in ord_boxes:
                ord_by_lot[b.lot] = ord_by_lot.get(b.lot, 0) + 1

            # 2. Van for store
            sh_id = store_van.get(s_site)
            tags_at_store = []
            if sh_id:
                all_tags, pls, sh_qual = van_info[sh_id]
                tags_at_store = [t for t in all_tags if t["site"] == s_site]

            # Allowed placements for this van
            # If sh_id is None, trivial placement
            # If sh_id, placement depends on p_idx if marker_gid
            allowed_pls_by_pidx = {} # p_idx -> list of pl
            all_allowed_pls = set()
            if sh_id:
                all_tags, pls, sh_qual = van_info[sh_id]
                if marker_gid:
                    for p_idx, _ in marker_comp_pairings:
                        comp_pl_indices = van_comp_pls.get((p_idx, sh_id), [])
                        allowed_pls_by_pidx[p_idx] = [pls[i] for i in comp_pl_indices]
                        for i in comp_pl_indices:
                            all_allowed_pls.add(i)
                else:
                    allowed_pls_by_pidx[0] = pls
                    for i in range(len(pls)):
                        all_allowed_pls.add(i)

            # --- LOTS ROWS ---
            # All lots appearing at this store
            store_lots = set(ord_by_lot.keys())
            if sh_id:
                all_tags, pls, sh_qual = van_info[sh_id]
                for pl_idx in all_allowed_pls:
                    mapping, tag_stock_at, tag_samples = pls[pl_idx]
                    for t in tags_at_store:
                        for b in tag_stock_at[t["tag"]]:
                            store_lots.add(b.lot)

            for l in sorted(store_lots):
                if not lot_can_be_affected(l):
                    continue
                # Compute max affected boxes of lot l at s_site
                # If target in direct suppliers: affected in all histories
                is_direct = (target_sup, target_lot) in lot_suppliers.get(l, set())
                l_totes = lot_totes.get(l, set())
                l_comp_idx = group_to_comp[tote_to_group[next(iter(l_totes))]] if l_totes else None

                max_b = 0
                if not sh_id or not tags_at_store:
                    # Only ordinary stock
                    max_b = ord_by_lot.get(l, 0)
                else:
                    all_tags, pls, sh_qual = van_info[sh_id]
                    if is_direct:
                        for pl_idx in all_allowed_pls:
                            mapping, tag_stock_at, tag_samples = pls[pl_idx]
                            c_b = sum(sum(1 for b in tag_stock_at[t["tag"]] if b.lot == l) for t in tags_at_store)
                            if ord_by_lot.get(l, 0) + c_b > max_b:
                                max_b = ord_by_lot.get(l, 0) + c_b
                    elif l_comp_idx != marker_comp_idx:
                        # lot ancestry is independent of van placement!
                        # We know lot can be affected under some pairing of l_comp_idx.
                        # Since l_comp_idx is independent of van and marker, it can be affected under ANY valid placement!
                        for pl_idx in all_allowed_pls:
                            mapping, tag_stock_at, tag_samples = pls[pl_idx]
                            c_b = sum(sum(1 for b in tag_stock_at[t["tag"]] if b.lot == l) for t in tags_at_store)
                            if ord_by_lot.get(l, 0) + c_b > max_b:
                                max_b = ord_by_lot.get(l, 0) + c_b
                    else:
                        # l_comp_idx == marker_comp_idx
                        # must couple with p_idx!
                        for p_idx, full_m in comp_joint_pairings[marker_comp_idx]:
                            if not lot_is_affected_under(l, full_m):
                                continue
                            comp_pls = allowed_pls_by_pidx.get(p_idx, [])
                            for mapping, tag_stock_at, tag_samples in comp_pls:
                                c_b = sum(sum(1 for b in tag_stock_at[t["tag"]] if b.lot == l) for t in tags_at_store)
                                if ord_by_lot.get(l, 0) + c_b > max_b:
                                    max_b = ord_by_lot.get(l, 0) + c_b

                if max_b > 0:
                    lots_rows.append({
                        "store": s_site,
                        "sku": lots_info[l]["sku"],
                        "lot": l,
                        "boxes": max_b
                    })

            # --- STORES ROWS (min_boxes and max_boxes) ---
            # To evaluate min and max truly affected boxes:
            # Under a fixed placement P (and fixed p_idx if marker exists):
            # Boxes at store = ord_boxes + counter_boxes on tags_at_store.
            # Constant affected: boxes with target in lot_suppliers.
            # Independent components C != marker_comp_idx:
            # for each C, evaluate min and max affected over comp_joint_pairings[C].
            # Then sum over C!
            store_min_boxes = float("inf")
            store_max_boxes = 0

            # List of placements to iterate over
            # If marker_comp_idx exists: iterate over (p_idx, full_m) and allowed pls
            # If not: iterate over all_allowed_pls (or single dummy if no tags)
            if not sh_id or not tags_at_store:
                # No van tags at store
                # Only ordinary boxes
                # Precompute component boxes
                comp_ord_boxes = {}
                direct_boxes = 0
                for b in ord_boxes:
                    if (target_sup, target_lot) in lot_suppliers.get(b.lot, set()):
                        direct_boxes += 1
                    else:
                        b_totes = lot_totes.get(b.lot, set())
                        if b_totes:
                            c_idx = group_to_comp[tote_to_group[next(iter(b_totes))]]
                            comp_ord_boxes.setdefault(c_idx, []).append(b)

                # Components other than marker
                comp_bounds = {}
                for c_idx, j_pls in comp_joint_pairings.items():
                    if c_idx == marker_comp_idx:
                        continue
                    boxes_c = comp_ord_boxes.get(c_idx, [])
                    if not boxes_c:
                        comp_bounds[c_idx] = (0, 0)
                        continue
                    vals = [sum(1 for b in boxes_c if lot_is_affected_under(b.lot, m)) for m in j_pls]
                    comp_bounds[c_idx] = (min(vals), max(vals))

                sum_min_other = sum(b[0] for b in comp_bounds.values())
                sum_max_other = sum(b[1] for b in comp_bounds.values())

                if marker_comp_idx is not None:
                    boxes_m = comp_ord_boxes.get(marker_comp_idx, [])
                    for p_idx, full_m in comp_joint_pairings[marker_comp_idx]:
                        val_m = sum(1 for b in boxes_m if lot_is_affected_under(b.lot, full_m))
                        tot_min = direct_boxes + val_m + sum_min_other
                        tot_max = direct_boxes + val_m + sum_max_other
                        if tot_min < store_min_boxes:
                            store_min_boxes = tot_min
                        if tot_max > store_max_boxes:
                            store_max_boxes = tot_max
                else:
                    store_min_boxes = direct_boxes + sum_min_other
                    store_max_boxes = direct_boxes + sum_max_other

            else:
                all_tags, pls, sh_qual = van_info[sh_id]
                # Precompute components of ord_boxes
                comp_ord_boxes = {}
                direct_ord_boxes = 0
                for b in ord_boxes:
                    if (target_sup, target_lot) in lot_suppliers.get(b.lot, set()):
                        direct_ord_boxes += 1
                    else:
                        b_totes = lot_totes.get(b.lot, set())
                        if b_totes:
                            c_idx = group_to_comp[tote_to_group[next(iter(b_totes))]]
                            comp_ord_boxes.setdefault(c_idx, []).append(b)

                # Precompute for each placement pl_idx:
                pl_data = []
                for pl_idx in all_allowed_pls:
                    mapping, tag_stock_at, tag_samples = pls[pl_idx]
                    direct_cnt = direct_ord_boxes
                    comp_boxes = {c: list(comp_ord_boxes.get(c, [])) for c in range(len(components))}
                    for t in tags_at_store:
                        for b in tag_stock_at[t["tag"]]:
                            if (target_sup, target_lot) in lot_suppliers.get(b.lot, set()):
                                direct_cnt += 1
                            else:
                                b_totes = lot_totes.get(b.lot, set())
                                if b_totes:
                                    c_idx = group_to_comp[tote_to_group[next(iter(b_totes))]]
                                    comp_boxes[c_idx].append(b)

                    # For components C != marker_comp_idx, evaluate min and max
                    min_other = 0
                    max_other = 0
                    for c_idx, j_pls in comp_joint_pairings.items():
                        if c_idx == marker_comp_idx:
                            continue
                        boxes_c = comp_boxes[c_idx]
                        if not boxes_c:
                            continue
                        vals = [sum(1 for b in boxes_c if lot_is_affected_under(b.lot, m)) for m in j_pls]
                        min_other += min(vals)
                        max_other += max(vals)
                    pl_data.append((pl_idx, direct_cnt, comp_boxes.get(marker_comp_idx, []), min_other, max_other))

                # Now match with marker pairings
                if marker_comp_idx is not None:
                    # Map pl_idx to its precomputed data
                    pl_data_dict = {d[0]: d for d in pl_data}
                    for p_idx, full_m in comp_joint_pairings[marker_comp_idx]:
                        comp_pl_indices = van_comp_pls.get((p_idx, sh_id), [])
                        for pl_idx in comp_pl_indices:
                            _, direct_cnt, boxes_m, min_other, max_other = pl_data_dict[pl_idx]
                            val_m = sum(1 for b in boxes_m if lot_is_affected_under(b.lot, full_m))
                            tot_min = direct_cnt + val_m + min_other
                            tot_max = direct_cnt + val_m + max_other
                            if tot_min < store_min_boxes:
                                store_min_boxes = tot_min
                            if tot_max > store_max_boxes:
                                store_max_boxes = tot_max
                else:
                    for pl_idx, direct_cnt, _, min_other, max_other in pl_data:
                        tot_min = direct_cnt + min_other
                        tot_max = direct_cnt + max_other
                        if tot_min < store_min_boxes:
                            store_min_boxes = tot_min
                        if tot_max > store_max_boxes:
                            store_max_boxes = tot_max

            if store_max_boxes > 0:
                stores_rows.append({
                    "store": s_site,
                    "min_boxes": store_min_boxes,
                    "max_boxes": store_max_boxes
                })

            # --- DISPATCH ROWS ---
            # For each tag at this store:
            for t in tags_at_store:
                all_tags, pls, sh_qual = van_info[sh_id]
                # remaining boxes on tag
                # Since all valid placements have same remaining count:
                any_pl = next(iter(all_allowed_pls))
                rem_boxes = len(pls[any_pl][1][t["tag"]])
                if rem_boxes == 0:
                    continue

                # Could this tag contain any affected box in at least one feasible joint history?
                could_be_aff = False
                if marker_comp_idx is not None:
                    for p_idx, full_m in comp_joint_pairings[marker_comp_idx]:
                        comp_pl_indices = van_comp_pls.get((p_idx, sh_id), [])
                        for pl_idx in comp_pl_indices:
                            mapping, tag_stock_at, tag_samples = pls[pl_idx]
                            for b in tag_stock_at[t["tag"]]:
                                b_totes = lot_totes.get(b.lot, set())
                                b_comp = group_to_comp[tote_to_group[next(iter(b_totes))]] if b_totes else None
                                if b_comp == marker_comp_idx:
                                    if lot_is_affected_under(b.lot, full_m):
                                        could_be_aff = True; break
                                else:
                                    if lot_can_be_affected(b.lot):
                                        could_be_aff = True; break
                            if could_be_aff:
                                break
                        if could_be_aff:
                            break
                else:
                    for pl_idx in all_allowed_pls:
                        mapping, tag_stock_at, tag_samples = pls[pl_idx]
                        for b in tag_stock_at[t["tag"]]:
                            if lot_can_be_affected(b.lot):
                                could_be_aff = True; break
                        if could_be_aff:
                            break

                if could_be_aff:
                    dispatch_rows.append({
                        "store": s_site,
                        "tag": t["tag"],
                        "boxes": rem_boxes
                    })

        # --- INSPECTIONS ---
        inspection_result = None
        if req_id in inspections_map:
            el_totes = inspections_map[req_id]

            # Precompute ordinary boxes of each lot across ALL stores
            ord_boxes_all_stores = {}
            for s_site in store_sites:
                for b in shelves[s_site]["saleable"] + shelves[s_site]["hold"]:
                    ord_boxes_all_stores[b.lot] = ord_boxes_all_stores.get(b.lot, 0) + 1

            # All non-empty tags across all stores
            # (tag_id, store, sh_id, rem_boxes)
            all_store_tags = []
            for sh_id, (all_tags, pls, sh_qual) in van_info.items():
                if not pls: continue
                sample_pl = pls[0]
                for t in all_tags:
                    if sites[t["site"]] == "STORE":
                        rem = len(sample_pl[1][t["tag"]])
                        if rem > 0:
                            all_store_tags.append((t["tag"], t["site"], sh_id, rem))

            # Helper to compute total hold boxes given test results
            # test_results: dict mapping tote -> bool (True if affected, False if clear)
            def evaluate_hold_boxes(test_results):
                # 1. Filter joint pairings of affected components
                # Check if test_results are possible
                filtered_comp_joint = {}
                for c_idx, j_pls in comp_joint_pairings.items():
                    c_tests = {t: val for t, val in test_results.items() if tote_to_group.get(t) in components[c_idx]}
                    if not c_tests:
                        filtered_comp_joint[c_idx] = j_pls
                        continue

                    valid_j = []
                    for item in j_pls:
                        full_m = item[1] if c_idx == marker_comp_idx else item
                        match = True
                        for t, expected_val in c_tests.items():
                            is_aff = (full_m.get(t) == (target_sup, target_lot))
                            if is_aff != expected_val:
                                match = False
                                break
                        if match:
                            valid_j.append(item)
                    if not valid_j:
                        return None # impossible result!
                    filtered_comp_joint[c_idx] = valid_j

                # Check if marker group has compatible placements for all vans
                filtered_allowed_pls = {} # sh_id -> set of pl_indices
                if marker_comp_idx is not None:
                    valid_p_indices = set(item[0] for item in filtered_comp_joint[marker_comp_idx])
                    for sh_id, (all_tags, pls, sh_qual) in van_info.items():
                        sh_allowed = set()
                        for p_idx in valid_p_indices:
                            sh_allowed.update(van_comp_pls.get((p_idx, sh_id), []))
                        if not sh_allowed:
                            return None # impossible!
                        filtered_allowed_pls[sh_id] = sh_allowed
                else:
                    for sh_id, (all_tags, pls, sh_qual) in van_info.items():
                        filtered_allowed_pls[sh_id] = set(range(len(pls)))

                # Determine potentially affected totes
                pot_totes = set()
                for c_idx, j_pls in filtered_comp_joint.items():
                    for item in j_pls:
                        full_m = item[1] if c_idx == marker_comp_idx else item
                        for t, sup_lot in full_m.items():
                            if sup_lot == (target_sup, target_lot):
                                pot_totes.add(t)

                # Determine potentially affected lots
                def lot_pot_aff(l):
                    if (target_sup, target_lot) in lot_suppliers.get(l, set()):
                        return True
                    return bool(lot_totes.get(l, set()) & pot_totes)

                # Ordinary holds across all stores
                ord_holds = sum(cnt for l, cnt in ord_boxes_all_stores.items() if lot_pot_aff(l))

                # Dispatch holds across all stores
                disp_holds = 0
                for tag_id, tag_store, sh_id, rem in all_store_tags:
                    all_tags, pls, sh_qual = van_info[sh_id]
                    tag_aff = False
                    sh_pl_set = filtered_allowed_pls[sh_id]

                    if marker_comp_idx is not None:
                        for item in filtered_comp_joint[marker_comp_idx]:
                            p_idx, full_m = item
                            p_pls = [pl_i for pl_i in van_comp_pls.get((p_idx, sh_id), []) if pl_i in sh_pl_set]
                            for pl_i in p_pls:
                                for b in pls[pl_i][1][tag_id]:
                                    b_totes = lot_totes.get(b.lot, set())
                                    b_comp = group_to_comp[tote_to_group[next(iter(b_totes))]] if b_totes else None
                                    if b_comp == marker_comp_idx:
                                        if lot_is_affected_under(b.lot, full_m):
                                            tag_aff = True; break
                                    else:
                                        if lot_pot_aff(b.lot):
                                            tag_aff = True; break
                                if tag_aff: break
                            if tag_aff: break
                    else:
                        for pl_i in sh_pl_set:
                            for b in pls[pl_i][1][tag_id]:
                                if lot_pot_aff(b.lot):
                                    tag_aff = True; break
                            if tag_aff: break

                    if tag_aff:
                        disp_holds += rem

                return ord_holds + disp_holds

            # Evaluate possible 1-tote outcomes
            # Check which outcomes of single test on t are possible
            single_outcomes = {}
            for t in el_totes:
                single_outcomes[t, True] = (evaluate_hold_boxes({t: True}) is not None)
                single_outcomes[t, False] = (evaluate_hold_boxes({t: False}) is not None)

            # Search over all plans (t1, t2, t3)
            # t1 in el_totes
            # t2 in el_totes \ {t1} (or None if t1=True impossible)
            # t3 in el_totes \ {t1} (or None if t1=False impossible)
            best_plan = None
            best_worst_boxes = float("inf")

            # Cache pairwise evaluations
            pair_eval_cache = {}
            def get_eval(t_a, r_a, t_b, r_b):
                key = tuple(sorted([(t_a, r_a), (t_b, r_b)]))
                if key not in pair_eval_cache:
                    pair_eval_cache[key] = evaluate_hold_boxes({t_a: r_a, t_b: r_b})
                return pair_eval_cache[key]

            for t1 in el_totes:
                can_aff = single_outcomes[t1, True]
                can_clr = single_outcomes[t1, False]

                t2_candidates = [None] if not can_aff else [t for t in el_totes if t != t1]
                t3_candidates = [None] if not can_clr else [t for t in el_totes if t != t1]

                for t2 in t2_candidates:
                    # Worst case for affected branch
                    worst_aff = 0
                    if can_aff:
                        # outcomes for t2
                        for r2 in (True, False):
                            val = get_eval(t1, True, t2, r2)
                            if val is not None and val > worst_aff:
                                worst_aff = val

                    for t3 in t3_candidates:
                        # Worst case for clear branch
                        worst_clr = 0
                        if can_clr:
                            for r3 in (True, False):
                                val = get_eval(t1, False, t3, r3)
                                if val is not None and val > worst_clr:
                                    worst_clr = val

                        plan_worst = max(worst_aff, worst_clr)
                        if plan_worst < best_worst_boxes:
                            best_worst_boxes = plan_worst
                            best_plan = (t1, t2, t3)

            inspection_result = {
                "worst_boxes": best_worst_boxes,
                "first": best_plan[0],
                "if_affected": best_plan[1],
                "if_clear": best_plan[2]
            }

        report_entry = {
            "lots": lots_rows,
            "stores": stores_rows,
            "dispatch": dispatch_rows
        }
        if inspection_result is not None:
            report_entry["inspection"] = inspection_result

        final_report[req_id] = report_entry

    # Write output JSON
    with open(output_path, "w") as f:
        json.dump(final_report, f, indent=2)

    print(f"Recall completed for {len(requests)} requests in {time.time()-t_start:.2f}s")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("Usage: python recall.py INCIDENT_DIR OUTPUT_JSON")
    solve_recall(sys.argv[1], sys.argv[2])
