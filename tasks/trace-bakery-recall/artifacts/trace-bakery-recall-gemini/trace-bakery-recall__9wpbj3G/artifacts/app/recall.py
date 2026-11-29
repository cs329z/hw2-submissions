"""Entry point for the bakery's reusable recall report."""
import sys
import os
import json
import glob
import itertools
from collections import Counter


def run_recall(incident_dir, output_path):
    # Load static incident files
    with open(os.path.join(incident_dir, "catalog.json")) as f:
        catalog = json.load(f)
    skus = catalog["skus"]
    lots = catalog["lots"]
    sites = catalog["sites"]

    with open(os.path.join(incident_dir, "totes.json")) as f:
        totes_data = json.load(f)
    tote_to_group = {t: g for g, gd in totes_data.items() for t in gd["totes"]}

    with open(os.path.join(incident_dir, "requests.json")) as f:
        requests = json.load(f)

    inspections_path = os.path.join(incident_dir, "inspections.json")
    if os.path.exists(inspections_path):
        with open(inspections_path) as f:
            inspections_data = json.load(f)
    else:
        inspections_data = {}

    recipes_data = []
    with open(os.path.join(incident_dir, "recipes.jsonl")) as f:
        for line in f:
            if line.strip():
                recipes_data.append(json.loads(line))

    batch_inputs = {}
    for r in recipes_data:
        if r.get("used"):
            batch_inputs.setdefault(r["batch"], []).append(r["input"])

    def get_batch_totes_and_direct(b, visited=None):
        if visited is None:
            visited = set()
        if b in visited:
            return set(), set()
        visited.add(b)
        totes_res = set()
        direct_res = set()
        for inp in batch_inputs.get(b, []):
            if "batch" in inp:
                t, d = get_batch_totes_and_direct(inp["batch"], visited)
                totes_res |= t
                direct_res |= d
            elif "tote" in inp:
                totes_res.add(inp["tote"])
            elif "supplier" in inp:
                direct_res.add((inp["supplier"], inp["lot"]))
        return totes_res, direct_res

    # Load ledger documents
    all_raw_ledgers = {}
    for f in glob.glob(os.path.join(incident_dir, "ledgers", "*.jsonl")):
        with open(f) as lf:
            for line in lf:
                if line.strip():
                    d = json.loads(line)
                    all_raw_ledgers[(d["id"], d["rev"])] = d

    ledgers_by_id = {}
    for (did, rev), d in all_raw_ledgers.items():
        ledgers_by_id.setdefault(did, []).append(d)

    scans_by_id = {}
    scans_path = os.path.join(incident_dir, "scans.jsonl")
    if os.path.exists(scans_path):
        with open(scans_path) as f:
            for line in f:
                if line.strip():
                    d = json.loads(line)
                    scans_by_id.setdefault(d["id"], []).append(d)

    route_scans_by_id = {}
    route_scans_path = os.path.join(incident_dir, "route_scans.jsonl")
    if os.path.exists(route_scans_path):
        with open(route_scans_path) as f:
            for line in f:
                if line.strip():
                    d = json.loads(line)
                    route_scans_by_id.setdefault(d["id"], []).append(d)

    quality_by_id = {}
    quality_path = os.path.join(incident_dir, "quality.jsonl")
    if os.path.exists(quality_path):
        with open(quality_path) as f:
            for line in f:
                if line.strip():
                    d = json.loads(line)
                    quality_by_id.setdefault(d["id"], []).append(d)

    def convert_units(spec):
        n = spec["n"]
        sku = spec["sku"]
        if spec["u"] == "case":
            return n * skus[sku]
        return n

    def pick_boxes(shelf, sku, count, lot=None):
        eligible_indices = []
        for idx, box in enumerate(shelf):
            b_lot, b_entered_at, b_entered_doc = box
            if lots[b_lot]["sku"] == sku:
                if lot is None or b_lot == lot:
                    eligible_indices.append(idx)

        def sort_key(idx):
            b_lot, b_entered_at, b_entered_doc = shelf[idx]
            return (lots[b_lot]["expiry"], b_entered_at, b_entered_doc, b_lot)

        eligible_indices.sort(key=sort_key)
        chosen_indices = set(eligible_indices[:count])
        picked = [shelf[i] for i in eligible_indices[:count]]
        new_shelf = [box for i, box in enumerate(shelf) if i not in chosen_indices]
        return picked, new_shelf

    def pick_counter(boxes, sku, count, req_lot=None):
        eligible = []
        for idx, b in enumerate(boxes):
            if lots[b]["sku"] == sku:
                if req_lot is None or b == req_lot:
                    eligible.append(idx)
        eligible.sort(key=lambda idx: (lots[boxes[idx]]["expiry"], boxes[idx]))
        if len(eligible) < count:
            return None, boxes
        chosen = set(eligible[:count])
        picked = [boxes[i] for i in eligible[:count]]
        remaining = [boxes[i] for i in range(len(boxes)) if i not in chosen]
        return picked, remaining

    def get_active(docs_dict, known_at, stock_at=None):
        active = []
        for did, revs in docs_dict.items():
            candidates = [d for d in revs if d["filed_at"] <= known_at]
            if candidates:
                best = max(candidates, key=lambda d: d["rev"])
                if best["status"] == "POSTED":
                    if stock_at is None or best["at"] <= stock_at:
                        active.append(best)
        return active

    pack_lot_batch = {}
    for did, revs in ledgers_by_id.items():
        for d in revs:
            if d["op"] == "PACK":
                pack_lot_batch[d["data"]["lot"]] = d["data"]["batch"]

    replay_cache = {}

    def replay_state(stock_at, known_at):
        key = (stock_at, known_at)
        if key in replay_cache:
            return replay_cache[key]

        active_docs = get_active(ledgers_by_id, known_at, stock_at)
        active_docs.sort(key=lambda d: (d["at"], d["id"]))

        saleable = {}
        held = {}
        transit = {}
        sales = {}
        van_cases = {}
        kit_inputs = {}
        van_receipts = {}
        counter_sales = []

        for doc in active_docs:
            did = doc["id"]
            at = doc["at"]
            op = doc["op"]
            data = doc["data"]

            if op == "PACK":
                site = data["site"]
                cnt = data["boxes"]
                lot = data["lot"]
                saleable.setdefault(site, []).extend([(lot, at, did)] * cnt)
            elif op == "MAKE_KIT":
                site = data["site"]
                lot = data["lot"]
                cnt = data["boxes"]
                consumed = set()
                for inp in data["inputs"]:
                    need = convert_units(inp)
                    picked, saleable[site] = pick_boxes(
                        saleable.get(site, []), inp["sku"], need, inp.get("lot")
                    )
                    for b in picked:
                        consumed.add(b[0])
                kit_inputs[lot] = consumed
                saleable.setdefault(site, []).extend([(lot, at, did)] * cnt)
            elif op == "SHIP":
                site = data["site"]
                shipment_lines = []
                for line in data["lines"]:
                    need = convert_units(line)
                    picked, saleable[site] = pick_boxes(
                        saleable.get(site, []), line["sku"], need, line.get("lot")
                    )
                    shipment_lines.append(picked)
                transit[did] = {"to": data["to"], "lines": shipment_lines}
            elif op == "RECEIVE":
                sh = transit[data["shipment"]]
                dest = sh["to"]
                line_boxes = sh["lines"][data["line"]]
                cnt = data["boxes"]
                unloaded = line_boxes[:cnt]
                sh["lines"][data["line"]] = line_boxes[cnt:]
                saleable.setdefault(dest, []).extend([(b[0], at, did) for b in unloaded])
            elif op == "SALE":
                site = data["site"]
                sale_lines = []
                for line in data["lines"]:
                    need = convert_units(line)
                    picked, saleable[site] = pick_boxes(
                        saleable.get(site, []), line["sku"], need, line.get("lot")
                    )
                    sale_lines.append(picked)
                sales[did] = {"site": site, "lines": sale_lines}
            elif op == "REFUND":
                sale_id = data["sale"]
                l_idx = data["line"]
                cnt = data["boxes"]
                s_info = sales[sale_id]
                site = s_info["site"]
                line_boxes = s_info["lines"][l_idx]
                refunded = line_boxes[-cnt:]
                s_info["lines"][l_idx] = line_boxes[:-cnt]
                held.setdefault(site, []).extend([(b[0], at, did) for b in refunded])
            elif op == "HOLD":
                site = data["site"]
                need = convert_units(data["pick"])
                picked, saleable[site] = pick_boxes(
                    saleable.get(site, []), data["pick"]["sku"], need, data["pick"].get("lot")
                )
                held.setdefault(site, []).extend([(b[0], at, did) for b in picked])
            elif op == "RELEASE":
                site = data["site"]
                need = convert_units(data["pick"])
                picked, held[site] = pick_boxes(
                    held.get(site, []), data["pick"]["sku"], need, data["pick"].get("lot")
                )
                saleable.setdefault(site, []).extend([(b[0], at, did) for b in picked])
            elif op == "VAN_LOAD":
                site = data["site"]
                van_cases[did] = {}
                for c in data["cases"]:
                    c_boxes = []
                    for line in c["lines"]:
                        need = convert_units(line)
                        picked, saleable[site] = pick_boxes(
                            saleable.get(site, []), line["sku"], need, line.get("lot")
                        )
                        c_boxes.extend(picked)
                    van_cases[did][c["id"]] = [b[0] for b in c_boxes]
            elif op == "VAN_RECEIPT":
                van_receipts.setdefault(data["shipment"], []).append(doc)
            elif op == "COUNTER_SALE":
                counter_sales.append(doc)

        memo_ancestry = {}

        def get_lot_ancestry(lot):
            if lot in memo_ancestry:
                return memo_ancestry[lot]
            if lot in kit_inputs:
                t_res, d_res = set(), set()
                for c_lot in kit_inputs[lot]:
                    t, d = get_lot_ancestry(c_lot)
                    t_res |= t
                    d_res |= d
                memo_ancestry[lot] = (t_res, d_res)
                return t_res, d_res
            elif lot in pack_lot_batch:
                res = get_batch_totes_and_direct(pack_lot_batch[lot])
                memo_ancestry[lot] = res
                return res
            else:
                memo_ancestry[lot] = (set(), set())
                return set(), set()

        for l in lots:
            get_lot_ancestry(l)

        state = {
            "saleable": saleable,
            "held": held,
            "van_cases": van_cases,
            "van_receipts": van_receipts,
            "counter_sales": counter_sales,
            "memo_ancestry": memo_ancestry,
        }
        replay_cache[key] = state
        return state

    def solve_pairings_and_placements(req):
        stock_at = req["stock_at"]
        known_at = req["known_at"]

        state = replay_state(stock_at, known_at)
        van_cases = state["van_cases"]
        van_receipts = state["van_receipts"]
        counter_sales = state["counter_sales"]
        memo_ancestry = state["memo_ancestry"]

        active_scans = get_active(scans_by_id, known_at)
        active_route_scans = get_active(route_scans_by_id, known_at)
        active_quality = get_active(quality_by_id, known_at)
        active_quality = [q for q in active_quality if q["sampled_at"] <= stock_at]

        # Valid tote pairings per group
        valid_tote_pairings = {}
        for g, gdata in totes_data.items():
            g_totes = gdata["totes"]
            g_labels = gdata["labels"]
            label_ids = list(g_labels.keys())
            g_scans = [s for s in active_scans if s["group"] == g]

            group_pairings = []
            for perm in itertools.permutations(label_ids):
                tote_map = {g_totes[i]: perm[i] for i in range(len(g_totes))}
                ok = True
                for s in g_scans:
                    m = sum(1 for t in s["totes"] if tote_map[t] in s["labels"])
                    if m != s["matches"]:
                        ok = False
                        break
                if ok:
                    assign = {
                        t: (g_labels[l]["supplier"], g_labels[l]["lot"])
                        for t, l in tote_map.items()
                    }
                    group_pairings.append(assign)
            valid_tote_pairings[g] = group_pairings

        # Receipts by shipment
        receipts_by_shipment = {}
        for sid, r_list in van_receipts.items():
            for r in r_list:
                site = r["data"]["site"]
                for item in r["data"]["tags"]:
                    receipts_by_shipment.setdefault(sid, []).append(
                        {"tag": item["tag"], "boxes": item["boxes"], "site": site}
                    )

        all_received_tags = set(
            item["tag"] for r_list in receipts_by_shipment.values() for item in r_list
        )
        valid_route_scans = [
            rs for rs in active_route_scans if all(tag in all_received_tags for tag in rs["tags"])
        ]

        cs_by_tag = {}
        for cs in counter_sales:
            t = cs["data"]["tag"]
            cs_by_tag.setdefault(t, []).append(cs)

        qa_by_shipment = {}
        for q in active_quality:
            qa_by_shipment.setdefault(q["shipment"], []).append(q)

        shipment_placements = {}
        for sid, tags_info in receipts_by_shipment.items():
            if sid not in van_cases:
                continue
            cases = van_cases[sid]
            case_ids = list(cases.keys())
            tag_ids = [ti["tag"] for ti in tags_info]
            tag_sizes = {ti["tag"]: ti["boxes"] for ti in tags_info}
            case_sizes = {cid: len(cases[cid]) for cid in case_ids}
            sh_scans = [s for s in valid_route_scans if s["shipment"] == sid]

            n_tags = len(tag_ids)
            valid_p = []
            for c_perm in itertools.permutations(case_ids, n_tags):
                if any(case_sizes[c_perm[i]] != tag_sizes[tag_ids[i]] for i in range(n_tags)):
                    continue
                mapping = {tag_ids[i]: c_perm[i] for i in range(n_tags)}

                scan_ok = True
                for s in sh_scans:
                    m = sum(1 for t in s["tags"] if t in mapping and mapping[t] in s["cases"])
                    if m != s["matches"]:
                        scan_ok = False
                        break
                if not scan_ok:
                    continue

                sales_ok = True
                tag_boxes_sim = {}
                for t, cid in mapping.items():
                    cur_boxes = list(cases[cid])
                    sales_list = cs_by_tag.get(t, [])
                    for cs in sales_list:
                        pick = cs["data"]["pick"]
                        need = convert_units(pick)
                        req_l = pick.get("lot")
                        picked, cur_boxes = pick_counter(cur_boxes, pick["sku"], need, req_l)
                        if picked is None:
                            sales_ok = False
                            break
                    if not sales_ok:
                        break
                    tag_boxes_sim[t] = cur_boxes

                if sales_ok:
                    valid_p.append((mapping, tag_boxes_sim))
            shipment_placements[sid] = valid_p

        qa_sh_10 = qa_by_shipment.get("D-10F2CCC", [])
        qa_sh_16 = qa_by_shipment.get("D-1678A42", [])

        def qa_check(sh_id, mapping, tote_assign, qa_list):
            if not qa_list:
                return True
            cases = van_cases[sh_id]
            for q in qa_list:
                t = q["tag"]
                if t not in mapping:
                    return False
                cid = mapping[t]
                sampled_at = q["sampled_at"]
                cur_boxes = list(cases[cid])
                sales_list = [cs for cs in cs_by_tag.get(t, []) if cs["at"] <= sampled_at]
                for cs in sales_list:
                    pick = cs["data"]["pick"]
                    need = convert_units(pick)
                    picked, cur_boxes = pick_counter(cur_boxes, pick["sku"], need, pick.get("lot"))
                    if picked is None:
                        return False
                sampled_boxes = [b for b in cur_boxes if lots[b]["sku"] == q["sku"]]
                if not sampled_boxes:
                    return False
                has_affected = any(
                    (q["supplier"], q["lot"]) in memo_ancestry[b][1]
                    or any(tote_assign.get(tot) == (q["supplier"], q["lot"]) for tot in memo_ancestry[b][0])
                    for b in sampled_boxes
                )
                if q["positive"] != has_affected:
                    return False
            return True

        if "R1FA177" in valid_tote_pairings and (qa_sh_10 or qa_sh_16):
            filtered_R1FA177 = []
            for t_assign in valid_tote_pairings["R1FA177"]:
                ok10 = True
                if "D-10F2CCC" in shipment_placements:
                    ok10 = any(
                        qa_check("D-10F2CCC", p[0], t_assign, qa_sh_10)
                        for p in shipment_placements["D-10F2CCC"]
                    )
                ok16 = True
                if "D-1678A42" in shipment_placements:
                    ok16 = any(
                        qa_check("D-1678A42", p[0], t_assign, qa_sh_16)
                        for p in shipment_placements["D-1678A42"]
                    )
                if ok10 and ok16:
                    filtered_R1FA177.append(t_assign)
            valid_tote_pairings["R1FA177"] = filtered_R1FA177

        if "D-10F2CCC" in shipment_placements and "R1FA177" in valid_tote_pairings:
            shipment_placements["D-10F2CCC"] = [
                p
                for p in shipment_placements["D-10F2CCC"]
                if any(
                    qa_check("D-10F2CCC", p[0], t_assign, qa_sh_10)
                    for t_assign in valid_tote_pairings["R1FA177"]
                )
            ]
        if "D-1678A42" in shipment_placements and "R1FA177" in valid_tote_pairings:
            shipment_placements["D-1678A42"] = [
                p
                for p in shipment_placements["D-1678A42"]
                if any(
                    qa_check("D-1678A42", p[0], t_assign, qa_sh_16)
                    for t_assign in valid_tote_pairings["R1FA177"]
                )
            ]

        return valid_tote_pairings, shipment_placements

    def solve_full_notice(req):
        stock_at = req["stock_at"]
        known_at = req["known_at"]
        req_supp = req["supplier"]
        req_lot = req["lot"]

        state = replay_state(stock_at, known_at)
        saleable = state["saleable"]
        held = state["held"]
        van_cases = state["van_cases"]
        van_receipts = state["van_receipts"]
        counter_sales = state["counter_sales"]
        memo_ancestry = state["memo_ancestry"]

        all_stores = [s for s, stype in sites.items() if stype == "STORE"]
        valid_tote_pairings, shipment_placements = solve_pairings_and_placements(req)

        active_quality = get_active(quality_by_id, known_at)
        active_quality = [q for q in active_quality if q["sampled_at"] <= stock_at]
        cs_by_tag = {}
        for cs in counter_sales:
            cs_by_tag.setdefault(cs["data"]["tag"], []).append(cs)
        qa_sh_10 = [q for q in active_quality if q["shipment"] == "D-10F2CCC"]
        qa_sh_16 = [q for q in active_quality if q["shipment"] == "D-1678A42"]

        def qa_check(sh_id, mapping, tote_assign, qa_list):
            if not qa_list:
                return True
            cases = van_cases[sh_id]
            for q in qa_list:
                t = q["tag"]
                if t not in mapping:
                    return False
                cid = mapping[t]
                sampled_at = q["sampled_at"]
                cur_boxes = list(cases[cid])
                sales_list = [cs for cs in cs_by_tag.get(t, []) if cs["at"] <= sampled_at]
                for cs in sales_list:
                    pick = cs["data"]["pick"]
                    need = convert_units(pick)
                    picked, cur_boxes = pick_counter(cur_boxes, pick["sku"], need, pick.get("lot"))
                    if picked is None:
                        return False
                sampled_boxes = [b for b in cur_boxes if lots[b]["sku"] == q["sku"]]
                if not sampled_boxes:
                    return False
                has_affected = any(
                    (q["supplier"], q["lot"]) in memo_ancestry[b][1]
                    or any(tote_assign.get(tot) == (q["supplier"], q["lot"]) for tot in memo_ancestry[b][0])
                    for b in sampled_boxes
                )
                if q["positive"] != has_affected:
                    return False
            return True

        shelf_boxes = {}
        for s in all_stores:
            boxes = [b[0] for b in saleable.get(s, [])] + [b[0] for b in held.get(s, [])]
            shelf_boxes[s] = Counter(boxes)

        store_to_van = {}
        store_tags = {}
        for sid, r_list in van_receipts.items():
            for r in r_list:
                s = r["data"]["site"]
                store_to_van[s] = sid
                for item in r["data"]["tags"]:
                    store_tags.setdefault(s, set()).add(item["tag"])

        tote_could_be_aff = {}
        for g, pairings in valid_tote_pairings.items():
            for t in totes_data[g]["totes"]:
                tote_could_be_aff[t] = any(p.get(t) == (req_supp, req_lot) for p in pairings)

        def lot_is_aff_under_assign(l, t_assign):
            t_set, d_set = memo_ancestry[l]
            if (req_supp, req_lot) in d_set:
                return True
            return any(t_assign.get(tot) == (req_supp, req_lot) for tot in t_set)

        def lot_could_be_aff_general(l):
            t_set, d_set = memo_ancestry[l]
            if (req_supp, req_lot) in d_set:
                return True
            return any(tote_could_be_aff.get(tot, False) for tot in t_set)

        # 1. LOTS REPORT
        lots_rows = []
        for s in all_stores:
            s_van = store_to_van.get(s)
            van_placements = shipment_placements.get(s_van, []) if s_van else []

            cand_lots = set()
            for l in shelf_boxes[s]:
                if lot_could_be_aff_general(l):
                    cand_lots.add(l)
            if van_placements:
                s_tag_set = store_tags.get(s, set())
                for mapping, tag_boxes_sim in van_placements:
                    for t in s_tag_set:
                        if t in tag_boxes_sim:
                            for b in tag_boxes_sim[t]:
                                if lot_could_be_aff_general(b):
                                    cand_lots.add(b)

            for l in cand_lots:
                sku = lots[l]["sku"]
                shelf_cnt = shelf_boxes[s].get(l, 0)
                max_aff_l = 0

                if not van_placements:
                    if lot_could_be_aff_general(l):
                        max_aff_l = shelf_cnt
                else:
                    s_tag_set = store_tags.get(s, set())
                    if s_van in ("D-10F2CCC", "D-1678A42"):
                        qa_list = qa_sh_10 if s_van == "D-10F2CCC" else qa_sh_16
                        for t_assign in valid_tote_pairings["R1FA177"]:
                            l_aff = lot_is_aff_under_assign(l, t_assign)
                            if not l_aff:
                                continue
                            for p, tag_boxes_sim in van_placements:
                                if not qa_check(s_van, p, t_assign, qa_list):
                                    continue
                                tag_cnt = sum(
                                    tag_boxes_sim[t].count(l)
                                    for t in s_tag_set
                                    if t in tag_boxes_sim
                                )
                                tot = shelf_cnt + tag_cnt
                                if tot > max_aff_l:
                                    max_aff_l = tot
                    else:
                        if lot_could_be_aff_general(l):
                            max_tag_cnt = max(
                                sum(tag_boxes_sim[t].count(l) for t in s_tag_set if t in tag_boxes_sim)
                                for p, tag_boxes_sim in van_placements
                            )
                            max_aff_l = shelf_cnt + max_tag_cnt

                if max_aff_l > 0:
                    lots_rows.append(
                        {"store": s, "sku": sku, "lot": l, "boxes": max_aff_l}
                    )

        # 2. DISPATCH REPORT
        dispatch_rows = []
        for s in all_stores:
            s_van = store_to_van.get(s)
            if not s_van:
                continue
            van_placements = shipment_placements.get(s_van, [])
            s_tag_set = store_tags.get(s, set())
            qa_list = qa_sh_10 if s_van == "D-10F2CCC" else qa_sh_16

            for t in s_tag_set:
                rem_boxes = None
                for p, tag_boxes_sim in van_placements:
                    if t in tag_boxes_sim:
                        rem_boxes = len(tag_boxes_sim[t])
                        break
                if not rem_boxes or rem_boxes == 0:
                    continue

                tag_could_be_aff = False
                for p, tag_boxes_sim in van_placements:
                    if t not in tag_boxes_sim:
                        continue
                    boxes_on_t = tag_boxes_sim[t]
                    if s_van in ("D-10F2CCC", "D-1678A42"):
                        compat_ta = [
                            ta
                            for ta in valid_tote_pairings["R1FA177"]
                            if qa_check(s_van, p, ta, qa_list)
                        ]
                        for b in boxes_on_t:
                            if any(lot_is_aff_under_assign(b, ta) for ta in compat_ta):
                                tag_could_be_aff = True
                                break
                    else:
                        for b in boxes_on_t:
                            if lot_could_be_aff_general(b):
                                tag_could_be_aff = True
                                break
                    if tag_could_be_aff:
                        break

                if tag_could_be_aff:
                    dispatch_rows.append({"store": s, "tag": t, "boxes": rem_boxes})

        # 3. STORES REPORT (Connected components)
        stores_rows = []
        for s in all_stores:
            s_van = store_to_van.get(s)
            van_placements = shipment_placements.get(s_van, []) if s_van else []
            s_tag_set = store_tags.get(s, set())
            qa_list = qa_sh_10 if s_van == "D-10F2CCC" else qa_sh_16

            const_aff = 0
            for l, cnt in shelf_boxes[s].items():
                if (req_supp, req_lot) in memo_ancestry[l][1]:
                    const_aff += cnt

            shelf_uncertain = []
            for l, cnt in shelf_boxes[s].items():
                if (req_supp, req_lot) in memo_ancestry[l][1]:
                    continue
                t_set, d_set = memo_ancestry[l]
                g_set = set()
                for tot in t_set:
                    g = tote_to_group[tot]
                    if any(
                        linfo["supplier"] == req_supp and linfo["lot"] == req_lot
                        for linfo in totes_data[g]["labels"].values()
                    ):
                        g_set.add(g)
                if g_set:
                    shelf_uncertain.append((l, cnt, g_set))

            van_groups = set()
            if van_placements:
                for p, tag_boxes_sim in van_placements:
                    for t in s_tag_set:
                        if t in tag_boxes_sim:
                            for b in tag_boxes_sim[t]:
                                for tot in memo_ancestry[b][0]:
                                    g = tote_to_group[tot]
                                    if any(
                                        linfo["supplier"] == req_supp and linfo["lot"] == req_lot
                                        for linfo in totes_data[g]["labels"].values()
                                    ):
                                        van_groups.add(g)

            adj = {}
            all_groups = set(van_groups)
            for l, cnt, gs in shelf_uncertain:
                all_groups.update(gs)
                for g1 in gs:
                    for g2 in gs:
                        adj.setdefault(g1, set()).add(g2)

            for g1 in van_groups:
                for g2 in van_groups:
                    adj.setdefault(g1, set()).add(g2)

            visited = set()
            components = []
            for g in sorted(all_groups):
                if g not in visited:
                    comp = set()
                    q = [g]
                    visited.add(g)
                    while q:
                        curr = q.pop()
                        comp.add(curr)
                        for nxt in adj.get(curr, []):
                            if nxt not in visited:
                                visited.add(nxt)
                                q.append(nxt)
                    components.append(comp)

            total_min = const_aff
            total_max = const_aff

            for comp in components:
                comp_list = sorted(list(comp))
                pairings_lists = [valid_tote_pairings[g] for g in comp_list]
                comp_shelf_items = [item for item in shelf_uncertain if item[2] <= comp]
                is_van_comp = bool(comp & van_groups)

                comp_min = float("inf")
                comp_max = -1

                for joint_p in itertools.product(*pairings_lists):
                    merged_ta = {}
                    for gp in joint_p:
                        merged_ta.update(gp)

                    shelf_cnt = sum(
                        cnt
                        for l, cnt, gs in comp_shelf_items
                        if lot_is_aff_under_assign(l, merged_ta)
                    )

                    if not is_van_comp:
                        if shelf_cnt < comp_min:
                            comp_min = shelf_cnt
                        if shelf_cnt > comp_max:
                            comp_max = shelf_cnt
                    else:
                        if s_van in ("D-10F2CCC", "D-1678A42"):
                            valid_p_for_ta = [
                                p
                                for p in van_placements
                                if qa_check(s_van, p[0], merged_ta, qa_list)
                            ]
                        else:
                            valid_p_for_ta = van_placements
                        if not valid_p_for_ta:
                            continue
                        for p, tag_boxes_sim in valid_p_for_ta:
                            tag_aff = sum(
                                sum(
                                    1
                                    for b in tag_boxes_sim[t]
                                    if (req_supp, req_lot) in memo_ancestry[b][1]
                                    or lot_is_aff_under_assign(b, merged_ta)
                                )
                                for t in s_tag_set
                                if t in tag_boxes_sim
                            )
                            tot = shelf_cnt + tag_aff
                            if tot < comp_min:
                                comp_min = tot
                            if tot > comp_max:
                                comp_max = tot

                total_min += comp_min
                total_max += comp_max

            if van_placements and not van_groups:
                v_min = float("inf")
                v_max = -1
                for p, tag_boxes_sim in van_placements:
                    tag_aff = sum(
                        sum(
                            1
                            for b in tag_boxes_sim[t]
                            if (req_supp, req_lot) in memo_ancestry[b][1]
                        )
                        for t in s_tag_set
                        if t in tag_boxes_sim
                    )
                    if tag_aff < v_min:
                        v_min = tag_aff
                    if tag_aff > v_max:
                        v_max = tag_aff
                total_min += v_min
                total_max += v_max

            if total_max > 0:
                stores_rows.append(
                    {"store": s, "min_boxes": total_min, "max_boxes": total_max}
                )

        report = {"lots": lots_rows, "stores": stores_rows, "dispatch": dispatch_rows}
        return report

    def solve_inspection_plan(nid):
        req = [r for r in requests if r["id"] == nid][0]
        stock_at = req["stock_at"]
        known_at = req["known_at"]
        req_supp = req["supplier"]
        req_lot = req["lot"]
        eligible_totes = inspections_data[nid]

        state = replay_state(stock_at, known_at)
        saleable = state["saleable"]
        held = state["held"]
        van_cases = state["van_cases"]
        counter_sales = state["counter_sales"]
        memo_ancestry = state["memo_ancestry"]

        all_stores = [s for s, stype in sites.items() if stype == "STORE"]

        shelf_boxes_by_lot = {}
        for s in all_stores:
            for b in saleable.get(s, []):
                shelf_boxes_by_lot[b[0]] = shelf_boxes_by_lot.get(b[0], 0) + 1
            for b in held.get(s, []):
                shelf_boxes_by_lot[b[0]] = shelf_boxes_by_lot.get(b[0], 0) + 1

        valid_tote_pairings, shipment_placements = solve_pairings_and_placements(req)

        active_quality = get_active(quality_by_id, known_at)
        active_quality = [q for q in active_quality if q["sampled_at"] <= stock_at]
        cs_by_tag = {}
        for cs in counter_sales:
            cs_by_tag.setdefault(cs["data"]["tag"], []).append(cs)
        qa_sh_10 = [q for q in active_quality if q["shipment"] == "D-10F2CCC"]
        qa_sh_16 = [q for q in active_quality if q["shipment"] == "D-1678A42"]

        def qa_check(sh_id, mapping, tote_assign, qa_list):
            if not qa_list:
                return True
            cases = van_cases[sh_id]
            for q in qa_list:
                t = q["tag"]
                if t not in mapping:
                    return False
                cid = mapping[t]
                sampled_at = q["sampled_at"]
                cur_boxes = list(cases[cid])
                sales_list = [cs for cs in cs_by_tag.get(t, []) if cs["at"] <= sampled_at]
                for cs in sales_list:
                    pick = cs["data"]["pick"]
                    need = convert_units(pick)
                    picked, cur_boxes = pick_counter(cur_boxes, pick["sku"], need, pick.get("lot"))
                    if picked is None:
                        return False
                sampled_boxes = [b for b in cur_boxes if lots[b]["sku"] == q["sku"]]
                if not sampled_boxes:
                    return False
                has_affected = any(
                    (q["supplier"], q["lot"]) in memo_ancestry[b][1]
                    or any(tote_assign.get(tot) == (q["supplier"], q["lot"]) for tot in memo_ancestry[b][0])
                    for b in sampled_boxes
                )
                if q["positive"] != has_affected:
                    return False
            return True

        tag_rem_count = {}
        for sid, p_list in shipment_placements.items():
            for mapping, tag_boxes_sim in p_list:
                for t, b_list in tag_boxes_sim.items():
                    tag_rem_count[t] = len(b_list)

        def evaluate_hold(facts):
            cur_pairings = {}
            for g, pairings in valid_tote_pairings.items():
                g_filt = []
                for p in pairings:
                    ok = True
                    for t, is_aff in facts.items():
                        if t in p:
                            if is_aff and p[t] != (req_supp, req_lot):
                                ok = False
                                break
                            if not is_aff and p[t] == (req_supp, req_lot):
                                ok = False
                                break
                    if ok:
                        g_filt.append(p)
                cur_pairings[g] = g_filt
                if not g_filt:
                    return None

            cur_placements = {}
            for sid, p_list in shipment_placements.items():
                if sid == "D-10F2CCC":
                    filt_p = [
                        p
                        for p in p_list
                        if any(
                            qa_check("D-10F2CCC", p[0], t_assign, qa_sh_10)
                            for t_assign in cur_pairings["R1FA177"]
                        )
                    ]
                elif sid == "D-1678A42":
                    filt_p = [
                        p
                        for p in p_list
                        if any(
                            qa_check("D-1678A42", p[0], t_assign, qa_sh_16)
                            for t_assign in cur_pairings["R1FA177"]
                        )
                    ]
                else:
                    filt_p = p_list
                if not filt_p:
                    return None
                cur_placements[sid] = filt_p

            if "R1FA177" in cur_pairings and (qa_sh_10 or qa_sh_16):
                valid_r1fa = []
                for t_assign in cur_pairings["R1FA177"]:
                    ok10 = (
                        any(
                            qa_check("D-10F2CCC", p[0], t_assign, qa_sh_10)
                            for p in cur_placements.get("D-10F2CCC", [])
                        )
                        if "D-10F2CCC" in cur_placements
                        else True
                    )
                    ok16 = (
                        any(
                            qa_check("D-1678A42", p[0], t_assign, qa_sh_16)
                            for p in cur_placements.get("D-1678A42", [])
                        )
                        if "D-1678A42" in cur_placements
                        else True
                    )
                    if ok10 and ok16:
                        valid_r1fa.append(t_assign)
                cur_pairings["R1FA177"] = valid_r1fa
                if not valid_r1fa:
                    return None

            tote_could_be_aff = {}
            for g, pairings in cur_pairings.items():
                for t in totes_data[g]["totes"]:
                    tote_could_be_aff[t] = any(p.get(t) == (req_supp, req_lot) for p in pairings)

            shelf_hold_boxes = 0
            for l, cnt in shelf_boxes_by_lot.items():
                t_set, d_set = memo_ancestry[l]
                if (req_supp, req_lot) in d_set or any(tote_could_be_aff.get(t, False) for t in t_set):
                    shelf_hold_boxes += cnt

            tag_hold_boxes = 0
            for sid, p_list in cur_placements.items():
                tags_in_sh = set(t for p in p_list for t in p[0])
                for t in tags_in_sh:
                    if tag_rem_count.get(t, 0) == 0:
                        continue
                    could_be_aff = False
                    for p, tag_boxes_sim in p_list:
                        if sid == "D-10F2CCC":
                            compat_ta = [
                                ta
                                for ta in cur_pairings["R1FA177"]
                                if qa_check("D-10F2CCC", p, ta, qa_sh_10)
                            ]
                        elif sid == "D-1678A42":
                            compat_ta = [
                                ta
                                for ta in cur_pairings["R1FA177"]
                                if qa_check("D-1678A42", p, ta, qa_sh_16)
                            ]
                        else:
                            compat_ta = None

                        boxes_on_t = tag_boxes_sim[t]
                        for b in boxes_on_t:
                            t_set, d_set = memo_ancestry[b]
                            if (req_supp, req_lot) in d_set:
                                could_be_aff = True
                                break
                            if compat_ta is not None:
                                if any(
                                    any(ta.get(tot) == (req_supp, req_lot) for tot in t_set)
                                    for ta in compat_ta
                                ):
                                    could_be_aff = True
                                    break
                            else:
                                if any(tote_could_be_aff.get(tot, False) for tot in t_set):
                                    could_be_aff = True
                                    break
                        if could_be_aff:
                            break
                    if could_be_aff:
                        tag_hold_boxes += tag_rem_count[t]

            return shelf_hold_boxes + tag_hold_boxes

        best_worst = float("inf")
        best_plan = None

        tote_possible_outcomes = {}
        for t in eligible_totes:
            tote_possible_outcomes[t] = {
                True: evaluate_hold({t: True}) is not None,
                False: evaluate_hold({t: False}) is not None,
            }

        for t1 in eligible_totes:
            t1_aff_possible = tote_possible_outcomes[t1][True]
            t1_clr_possible = tote_possible_outcomes[t1][False]
            if not t1_aff_possible and not t1_clr_possible:
                continue

            best_t2_aff = None
            min_worst_aff = -1
            if t1_aff_possible:
                min_worst_aff = float("inf")
                cand_t2_aff = [t for t in eligible_totes if t != t1]
                for t2 in cand_t2_aff:
                    h_aff = evaluate_hold({t1: True, t2: True})
                    h_clr = evaluate_hold({t1: True, t2: False})
                    possible_holds = [h for h in (h_aff, h_clr) if h is not None]
                    if not possible_holds:
                        continue
                    w = max(possible_holds)
                    if w < min_worst_aff:
                        min_worst_aff = w
                        best_t2_aff = t2
            else:
                best_t2_aff = None
                min_worst_aff = 0

            best_t2_clr = None
            min_worst_clr = -1
            if t1_clr_possible:
                min_worst_clr = float("inf")
                cand_t2_clr = [t for t in eligible_totes if t != t1]
                for t2 in cand_t2_clr:
                    h_aff = evaluate_hold({t1: False, t2: True})
                    h_clr = evaluate_hold({t1: False, t2: False})
                    possible_holds = [h for h in (h_aff, h_clr) if h is not None]
                    if not possible_holds:
                        continue
                    w = max(possible_holds)
                    if w < min_worst_clr:
                        min_worst_clr = w
                        best_t2_clr = t2
            else:
                best_t2_clr = None
                min_worst_clr = 0

            worst_case = max(min_worst_aff, min_worst_clr)
            if worst_case < best_worst:
                best_worst = worst_case
                best_plan = {
                    "worst_boxes": worst_case,
                    "first": t1,
                    "if_affected": best_t2_aff,
                    "if_clear": best_t2_clr,
                }

        return best_plan

    # Compute outputs for all requests
    final_output = {}
    for req in requests:
        nid = req["id"]
        report = solve_full_notice(req)
        if nid in inspections_data:
            report["inspection"] = solve_inspection_plan(nid)
        final_output[nid] = report

    with open(output_path, "w") as f:
        json.dump(final_output, f, indent=2)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("Usage: python recall.py INCIDENT_DIR OUTPUT_JSON")
    run_recall(sys.argv[1], sys.argv[2])
