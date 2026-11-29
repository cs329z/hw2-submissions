"""Historical support-ticket ownership audit."""
import ctypes
import json
import os
import sqlite3
import subprocess
import sys


def get_lib():
    so_path = "/app/audit_fast.so"
    c_path = "/app/audit_fast.c"
    if not os.path.exists(so_path):
        subprocess.run(
            ["gcc", "-O3", "-fopenmp", "-shared", "-fPIC", c_path, "-o", so_path],
            check=True,
        )
    lib = ctypes.CDLL(so_path)

    lib.init_graph.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.init_graph.restype = None

    lib.set_node_info.argtypes = [ctypes.c_int, ctypes.c_uint64, ctypes.c_int]
    lib.set_node_info.restype = None

    lib.set_label_mask.argtypes = [ctypes.c_int, ctypes.c_uint64]
    lib.set_label_mask.restype = None

    lib.reset_edges.argtypes = []
    lib.reset_edges.restype = None

    lib.add_claim_edge.argtypes = [
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int64,
        ctypes.c_int64,
        ctypes.c_int,
    ]
    lib.add_claim_edge.restype = None

    lib.solve_tickets.argtypes = [
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int64),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
    ]
    lib.solve_tickets.restype = None

    lib.free_all.argtypes = []
    lib.free_all.restype = None

    return lib


def audit(path):
    # Connect read-only
    abs_path = os.path.abspath(path)
    connection = sqlite3.connect(f"file:{abs_path}?mode=ro", uri=True)

    tickets = connection.execute(
        "SELECT id, account, happened, cutoff, disputed FROM tickets ORDER BY id"
    ).fetchall()

    if not tickets:
        return

    accounts = connection.execute("SELECT id, owner FROM accounts ORDER BY id").fetchall()
    acc_ids = [a[0] for a in accounts]
    acc_to_idx = {aid: i for i, aid in enumerate(acc_ids)}
    owners = [a[1] for a in accounts]

    distinct_labels = sorted(list(set(o for o in owners if o is not None)))
    label_to_idx = {lbl: i for i, lbl in enumerate(distinct_labels)}

    labeled_accs = [i for i, o in enumerate(owners) if o is not None]
    acc_bit = {acc_idx: (1 << k) for k, acc_idx in enumerate(labeled_accs)}

    label_all_accounts_mask = [0] * len(distinct_labels)
    for k, acc_idx in enumerate(labeled_accs):
        lbl = owners[acc_idx]
        l_idx = label_to_idx[lbl]
        label_all_accounts_mask[l_idx] |= 1 << k

    rev_emails = connection.execute(
        "SELECT DISTINCT email FROM revisions WHERE email IS NOT NULL"
    ).fetchall()
    ticket_disputes = connection.execute(
        "SELECT DISTINCT disputed FROM tickets WHERE disputed IS NOT NULL"
    ).fetchall()

    all_emails = set()
    for (e,) in rev_emails:
        all_emails.add(e.strip().casefold())
    for (d,) in ticket_disputes:
        all_emails.add(d.strip().casefold())

    email_list = sorted(list(all_emails))
    email_to_idx = {e: i for i, e in enumerate(email_list)}

    num_acc = len(accounts)
    num_email = len(email_list)
    num_vertices = num_acc + num_email

    rev_cnt = connection.execute("SELECT COUNT(*) FROM revisions").fetchone()[0]
    max_edges = rev_cnt

    lib = get_lib()
    lib.init_graph(num_vertices, max_edges, len(distinct_labels))

    for i, o in enumerate(owners):
        mask = acc_bit.get(i, 0)
        owner_idx = label_to_idx.get(o, -1)
        lib.set_node_info(i, mask, owner_idx)

    for j, mask in enumerate(label_all_accounts_mask):
        lib.set_label_mask(j, mask)

    cutoff_groups = {}
    for t_idx, t in enumerate(tickets):
        cutoff_groups.setdefault(t[3], []).append((t_idx, t))

    MAX_LABELS = 64
    N_tickets = len(tickets)
    cand_count_arr = (ctypes.c_int * N_tickets)()
    cand_label_arr = (ctypes.c_int * (N_tickets * MAX_LABELS))()
    cand_crit_arr = (ctypes.c_int * (N_tickets * MAX_LABELS))()

    INT64_MAX = 9223372036854775807

    for cutoff, group in cutoff_groups.items():
        lib.reset_edges()
        rows = connection.execute(
            """
            SELECT claim, account, email, begins, ends
            FROM (
                SELECT claim, account, email, begins, ends,
                       ROW_NUMBER() OVER (PARTITION BY claim ORDER BY recorded DESC) as rn
                FROM revisions
                WHERE recorded <= ?
            )
            WHERE rn = 1 AND account IS NOT NULL
        """,
            (cutoff,),
        ).fetchall()

        for claim_id, acc, email, begins, ends in rows:
            u = acc_to_idx[acc]
            v = num_acc + email_to_idx[email.strip().casefold()]
            e_end = ends if ends is not None else INT64_MAX
            lib.add_claim_edge(
                u, v, claim_id, begins, e_end, email_to_idx[email.strip().casefold()]
            )

        G_len = len(group)
        g_acc = (ctypes.c_int * G_len)()
        g_hap = (ctypes.c_int64 * G_len)()
        g_disp = (ctypes.c_int * G_len)()

        g_out_cnt = (ctypes.c_int * G_len)()
        g_out_label = (ctypes.c_int * (G_len * MAX_LABELS))()
        g_out_crit = (ctypes.c_int * (G_len * MAX_LABELS))()

        for idx, (t_idx, t) in enumerate(group):
            g_acc[idx] = acc_to_idx[t[1]]
            g_hap[idx] = t[2]
            disp_str = t[4].strip().casefold() if t[4] is not None else None
            g_disp[idx] = email_to_idx.get(disp_str, -1)

        lib.solve_tickets(G_len, g_acc, g_hap, g_disp, g_out_cnt, g_out_label, g_out_crit)

        for idx, (t_idx, t) in enumerate(group):
            c_cnt = g_out_cnt[idx]
            cand_count_arr[t_idx] = c_cnt
            for c in range(c_cnt):
                cand_label_arr[t_idx * MAX_LABELS + c] = g_out_label[idx * MAX_LABELS + c]
                cand_crit_arr[t_idx * MAX_LABELS + c] = g_out_crit[idx * MAX_LABELS + c]

    lib.free_all()
    connection.close()

    # Output lines in increasing ticket ID order
    out_lines = []
    for t_idx, t in enumerate(tickets):
        tid = t[0]
        c_cnt = cand_count_arr[t_idx]
        cands = []
        for c in range(c_cnt):
            l_idx = cand_label_arr[t_idx * MAX_LABELS + c]
            crit = cand_crit_arr[t_idx * MAX_LABELS + c]
            cands.append([distinct_labels[l_idx], crit])
        out_lines.append(json.dumps([tid, cands], separators=(",", ":")))

    sys.stdout.write("\n".join(out_lines) + "\n")


if __name__ == "__main__":
    audit(sys.argv[1])
