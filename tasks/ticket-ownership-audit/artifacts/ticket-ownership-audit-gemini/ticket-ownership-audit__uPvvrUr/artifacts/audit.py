"""Historical support-ticket ownership reconstruction."""
import ctypes
import json
import os
import sqlite3
import subprocess
import sys

_SO_PATH = os.path.join(os.path.dirname(__file__), "libaudit.so")
_C_PATH = os.path.join(os.path.dirname(__file__), "libaudit.c")

def _get_lib():
    if not os.path.exists(_SO_PATH):
        subprocess.run(
            ["gcc", "-O3", "-shared", "-fPIC", "-o", _SO_PATH, _C_PATH],
            check=True
        )
    lib = ctypes.CDLL(_SO_PATH)

    lib.create_graph.argtypes = [ctypes.c_int, ctypes.c_int]
    lib.create_graph.restype = ctypes.c_void_p

    lib.free_graph.argtypes = [ctypes.c_void_p]
    lib.free_graph.restype = None

    lib.add_edge.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int64, ctypes.c_int64, ctypes.c_int]
    lib.add_edge.restype = None

    lib.create_dfs_context.argtypes = [ctypes.c_int, ctypes.c_int]
    lib.create_dfs_context.restype = ctypes.c_void_p

    lib.free_dfs_context.argtypes = [ctypes.c_void_p]
    lib.free_dfs_context.restype = None

    lib.solve_ticket.argtypes = [
        ctypes.c_void_p,                 # ctx
        ctypes.c_void_p,                 # g
        ctypes.c_int,                    # s
        ctypes.c_int64,                  # happened
        ctypes.c_int,                    # disputed_email_node
        ctypes.POINTER(ctypes.c_uint64), # account_mask
        ctypes.POINTER(ctypes.c_uint64), # label_masks
        ctypes.c_int,                    # num_labels
        ctypes.c_int,                    # s_label_idx
        ctypes.POINTER(ctypes.c_int),    # out_label_indices
        ctypes.POINTER(ctypes.c_int)     # out_critical_counts
    ]
    lib.solve_ticket.restype = ctypes.c_int
    return lib


def audit(path):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Read tickets first to check if empty
    ticket_rows = cur.execute(
        "SELECT id, account, happened, cutoff, disputed FROM tickets ORDER BY id"
    ).fetchall()
    if not ticket_rows:
        conn.close()
        return

    acc_rows = cur.execute("SELECT id, owner FROM accounts").fetchall()
    if not acc_rows:
        conn.close()
        for tid, _, _, _, _ in ticket_rows:
            print(json.dumps([tid, []], separators=(',', ':')))
        return

    # Map account IDs to dense indices 0..N_A-1
    acc_id_to_idx = {}
    account_labels = []
    account_owner_str = {}
    for aid, owner in acc_rows:
        idx = len(acc_id_to_idx)
        acc_id_to_idx[aid] = idx
        account_labels.append(owner)
        account_owner_str[aid] = owner

    num_accounts = len(acc_id_to_idx)

    # Distinct non-NULL labels, sorted in Python string order
    labels = sorted(list(set(o for o in account_labels if o is not None)))
    num_labels = len(labels)
    label_to_idx = {l: i for i, l in enumerate(labels)}

    if num_labels == 0:
        # No account has any label
        conn.close()
        for tid, _, _, _, _ in ticket_rows:
            print(json.dumps([tid, []], separators=(',', ':')))
        return

    # Map labeled accounts to bit index 0..K-1
    labeled_acc_indices = [idx for idx, o in enumerate(account_labels) if o is not None]
    num_labeled = len(labeled_acc_indices)
    labeled_acc_to_bit = {idx: i for i, idx in enumerate(labeled_acc_indices)}

    num_words = (num_labeled + 63) // 64

    # Load revisions
    rev_rows = cur.execute(
        "SELECT claim, recorded, account, email, begins, ends FROM revisions"
    ).fetchall()
    conn.close()

    revs_by_claim = {}
    for claim, rec, acc, email, begins, ends in rev_rows:
        if claim not in revs_by_claim:
            revs_by_claim[claim] = []
        revs_by_claim[claim].append((rec, acc, email, begins, ends))

    for claim in revs_by_claim:
        revs_by_claim[claim].sort(key=lambda r: r[0])

    lib = _get_lib()

    needed_cutoffs = sorted(list(set(r[3] for r in ticket_rows)))
    INF = 0x7FFFFFFFFFFFFFFF

    cutoff_data = {}
    max_total_nodes = num_accounts

    for c in needed_cutoffs:
        email_map = {}
        edges = []
        for claim, rlist in revs_by_claim.items():
            chosen = None
            for r in rlist:
                if r[0] <= c:
                    chosen = r
                else:
                    break
            if chosen is not None:
                rec, acc, email, begins, ends = chosen
                if acc is not None and acc in acc_id_to_idx:
                    acc_idx = acc_id_to_idx[acc]
                    norm_email = email.strip().casefold()
                    if norm_email not in email_map:
                        email_map[norm_email] = num_accounts + len(email_map)
                    email_node = email_map[norm_email]
                    end_val = ends if ends is not None else INF
                    edges.append((acc_idx, email_node, begins, end_val))

        total_nodes = num_accounts + len(email_map)
        if total_nodes > max_total_nodes:
            max_total_nodes = total_nodes

        g = lib.create_graph(total_nodes, len(edges) * 2)
        for u, v, b, e in edges:
            lib.add_edge(g, u, v, b, e, v)
        cutoff_data[c] = (g, email_map)

    # Bitmask arrays
    account_mask_arr = (ctypes.c_uint64 * (max_total_nodes * num_words))()
    for idx, bit in labeled_acc_to_bit.items():
        w_idx = bit // 64
        b_idx = bit % 64
        account_mask_arr[idx * num_words + w_idx] |= (1 << b_idx)

    label_masks_arr = (ctypes.c_uint64 * (num_labels * num_words))()
    for idx, bit in labeled_acc_to_bit.items():
        l_idx = label_to_idx[account_labels[idx]]
        w_idx = bit // 64
        b_idx = bit % 64
        label_masks_arr[l_idx * num_words + w_idx] |= (1 << b_idx)

    ctx = lib.create_dfs_context(max_total_nodes + 16, num_words)

    out_labels = (ctypes.c_int * num_labels)()
    out_counts = (ctypes.c_int * num_labels)()

    lines = []
    for tid, t_acc, happened, cutoff, disputed in ticket_rows:
        if t_acc not in acc_id_to_idx:
            lines.append(f"[{tid},[]]\n")
            continue

        g, email_map = cutoff_data[cutoff]
        s = acc_id_to_idx[t_acc]

        disp_node = -1
        if disputed is not None:
            norm_disp = disputed.strip().casefold()
            disp_node = email_map.get(norm_disp, -1)

        s_owner = account_owner_str.get(t_acc)
        s_l_idx = label_to_idx[s_owner] if s_owner in label_to_idx else -1

        cand_cnt = lib.solve_ticket(
            ctx,
            g,
            s,
            happened,
            disp_node,
            account_mask_arr,
            label_masks_arr,
            num_labels,
            s_l_idx,
            out_labels,
            out_counts
        )

        candidates = []
        for i in range(cand_cnt):
            candidates.append([labels[out_labels[i]], out_counts[i]])

        lines.append(json.dumps([tid, candidates], separators=(',', ':')) + "\n")
        if len(lines) >= 5000:
            sys.stdout.write("".join(lines))
            lines.clear()

    if lines:
        sys.stdout.write("".join(lines))
        lines.clear()

    lib.free_dfs_context(ctx)
    for g, _ in cutoff_data.values():
        lib.free_graph(g)


if __name__ == "__main__":
    audit(sys.argv[1])
