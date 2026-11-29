import bisect
from collections import defaultdict
import ctypes
import json
import os
import sqlite3
import subprocess
import sys

INT64_MAX = 0x7FFFFFFFFFFFFFFF

# Ensure C core library is compiled
LIB_DIR = os.path.dirname(os.path.abspath(__file__))
SO_PATH = os.path.join(LIB_DIR, "audit_core.so")
C_SRC_PATH = os.path.join(LIB_DIR, "audit_core.c")

if not os.path.exists(SO_PATH):
    subprocess.run(
        ["gcc", "-O3", "-fopenmp", "-shared", "-fPIC", C_SRC_PATH, "-o", SO_PATH],
        check=True,
    )

c_lib = ctypes.CDLL(SO_PATH)
c_lib.process_cutoff.argtypes = [
    ctypes.c_int,  # num_nodes
    ctypes.c_int,  # num_edges
    ctypes.POINTER(ctypes.c_int),  # edge_u
    ctypes.POINTER(ctypes.c_int),  # edge_v
    ctypes.POINTER(ctypes.c_int),  # edge_claim_id
    ctypes.POINTER(ctypes.c_int),  # edge_email_id
    ctypes.POINTER(ctypes.c_int64),  # edge_begins
    ctypes.POINTER(ctypes.c_int64),  # edge_ends
    ctypes.POINTER(ctypes.c_uint64),  # node_mask
    ctypes.POINTER(ctypes.c_int),  # node_label_id
    ctypes.c_int,  # num_labels
    ctypes.POINTER(ctypes.c_uint64),  # label_total_mask
    ctypes.c_int,  # num_tickets
    ctypes.POINTER(ctypes.c_int),  # ticket_account
    ctypes.POINTER(ctypes.c_int64),  # ticket_happened
    ctypes.POINTER(ctypes.c_int),  # ticket_disputed_email
    ctypes.POINTER(ctypes.c_int),  # out_cand_cnt
    ctypes.POINTER(ctypes.c_int),  # out_label_id
    ctypes.POINTER(ctypes.c_int),  # out_label_crit
]


def audit(path):
    abs_path = os.path.abspath(path)
    conn = sqlite3.connect(f"file:{abs_path}?mode=ro", uri=True)

    # 1. Accounts
    accounts_rows = conn.execute("SELECT id, owner FROM accounts").fetchall()
    num_accounts = len(accounts_rows)
    acc_id_to_idx = {acc_id: i for i, (acc_id, _) in enumerate(accounts_rows)}

    distinct_labels = sorted(list(set(owner for _, owner in accounts_rows if owner is not None)))
    label_to_id = {label: i for i, label in enumerate(distinct_labels)}
    num_labels = len(distinct_labels)

    acc_node_mask = [0] * num_accounts
    acc_node_label_id = [-1] * num_accounts
    label_total_mask = [0] * num_labels
    bit_counter = 0

    for acc_id, owner in accounts_rows:
        if owner is not None:
            idx = acc_id_to_idx[acc_id]
            l_id = label_to_id[owner]
            acc_node_label_id[idx] = l_id
            mask_val = 1 << bit_counter
            bit_counter += 1
            acc_node_mask[idx] = mask_val
            label_total_mask[l_id] |= mask_val

    # 2. Tickets
    ticket_rows = conn.execute(
        "SELECT id, account, happened, cutoff, disputed FROM tickets ORDER BY id"
    ).fetchall()
    if not ticket_rows:
        conn.close()
        return

    tickets_by_cutoff = defaultdict(list)
    final_results = [None] * len(ticket_rows)

    for out_idx, (t_id, t_acc, t_happened, t_cutoff, t_disputed) in enumerate(ticket_rows):
        acc_idx = acc_id_to_idx.get(t_acc, -1)
        disputed_norm = t_disputed.strip().casefold() if t_disputed is not None else None
        tickets_by_cutoff[t_cutoff].append((out_idx, t_id, acc_idx, t_happened, disputed_norm))

    # 3. Revisions
    rev_rows = conn.execute(
        "SELECT claim, recorded, account, email, begins, ends FROM revisions ORDER BY claim, recorded"
    ).fetchall()
    conn.close()

    claims_history = defaultdict(list)
    for claim, recorded, account, email, begins, ends in rev_rows:
        claims_history[claim].append((recorded, account, email, begins, ends))

    c_uint64_label_mask = (
        (ctypes.c_uint64 * max(1, num_labels))(*label_total_mask) if num_labels > 0 else None
    )

    # Process each cutoff
    for cutoff, t_list in tickets_by_cutoff.items():
        email_to_id = {}
        cutoff_edges = []
        for claim, history in claims_history.items():
            idx = bisect.bisect_right(history, cutoff, key=lambda r: r[0]) - 1
            if idx >= 0:
                rec, acc, email, begins, ends = history[idx]
                if acc is not None:
                    acc_idx = acc_id_to_idx.get(acc, -1)
                    if acc_idx != -1:
                        norm_email = email.strip().casefold()
                        if norm_email not in email_to_id:
                            email_to_id[norm_email] = len(email_to_id)
                        eid = email_to_id[norm_email]
                        end_val = ends if ends is not None else INT64_MAX
                        cutoff_edges.append((acc_idx, eid, claim, begins, end_val))

        num_emails = len(email_to_id)
        num_nodes = num_accounts + num_emails
        num_edges = len(cutoff_edges)

        edge_u = (ctypes.c_int * max(1, num_edges))()
        edge_v = (ctypes.c_int * max(1, num_edges))()
        edge_claim_id = (ctypes.c_int * max(1, num_edges))()
        edge_email_id = (ctypes.c_int * max(1, num_edges))()
        edge_begins = (ctypes.c_int64 * max(1, num_edges))()
        edge_ends = (ctypes.c_int64 * max(1, num_edges))()

        for i, (u, eid, cid, b, e) in enumerate(cutoff_edges):
            edge_u[i] = u
            edge_v[i] = num_accounts + eid
            edge_claim_id[i] = cid
            edge_email_id[i] = eid
            edge_begins[i] = b
            edge_ends[i] = e

        node_mask_arr = (ctypes.c_uint64 * max(1, num_nodes))()
        for i in range(num_accounts):
            node_mask_arr[i] = acc_node_mask[i]

        node_label_arr = (ctypes.c_int * max(1, num_nodes))()
        for i in range(num_accounts):
            node_label_arr[i] = acc_node_label_id[i]
        for i in range(num_accounts, num_nodes):
            node_label_arr[i] = -1

        num_c_tickets = len(t_list)
        t_acc_arr = (ctypes.c_int * max(1, num_c_tickets))()
        t_happened_arr = (ctypes.c_int64 * max(1, num_c_tickets))()
        t_disputed_arr = (ctypes.c_int * max(1, num_c_tickets))()

        for i, (out_idx, tid, acc_idx, happened, disputed_norm) in enumerate(t_list):
            t_acc_arr[i] = acc_idx
            t_happened_arr[i] = happened
            t_disputed_arr[i] = (
                email_to_id.get(disputed_norm, -1) if disputed_norm is not None else -1
            )

        out_cand_cnt = (ctypes.c_int * max(1, num_c_tickets))()
        out_label_id = (ctypes.c_int * max(1, num_c_tickets * 32))()
        out_label_crit = (ctypes.c_int * max(1, num_c_tickets * 32))()

        c_lib.process_cutoff(
            num_nodes,
            num_edges,
            edge_u,
            edge_v,
            edge_claim_id,
            edge_email_id,
            edge_begins,
            edge_ends,
            node_mask_arr,
            node_label_arr,
            num_labels,
            c_uint64_label_mask,
            num_c_tickets,
            t_acc_arr,
            t_happened_arr,
            t_disputed_arr,
            out_cand_cnt,
            out_label_id,
            out_label_crit,
        )

        for i, (out_idx, tid, acc_idx, happened, disputed_norm) in enumerate(t_list):
            cnt = out_cand_cnt[i]
            cands = []
            base = i * 32
            for j in range(cnt):
                l_id = out_label_id[base + j]
                crit = out_label_crit[base + j]
                cands.append([distinct_labels[l_id], crit])
            cands.sort(key=lambda x: x[0])
            final_results[out_idx] = (tid, cands)

    out_lines = [json.dumps([tid, cands], separators=(",", ":")) + "\n" for tid, cands in final_results]
    sys.stdout.write("".join(out_lines))


if __name__ == "__main__":
    audit(sys.argv[1])
