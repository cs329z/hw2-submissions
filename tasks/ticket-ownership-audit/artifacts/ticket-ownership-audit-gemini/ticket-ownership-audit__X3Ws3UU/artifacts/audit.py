import os
import sys
import json
import sqlite3
import ctypes

def get_engine():
    dir_path = os.path.dirname(os.path.abspath(__file__))
    so_path = os.path.join(dir_path, "engine.so")
    c_path = os.path.join(dir_path, "engine.c")
    if not os.path.exists(so_path) or os.path.getmtime(c_path) > os.path.getmtime(so_path):
        import subprocess
        subprocess.check_call([
            "gcc", "-O3", "-shared", "-fPIC", "-pthread",
            "-o", so_path, c_path
        ])
    lib = ctypes.CDLL(so_path)
    lib.run_audit.argtypes = [
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_char_p),
        ctypes.POINTER(ctypes.c_size_t),
        ctypes.POINTER(ctypes.c_int),
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int)),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int)),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int64)),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int64)),
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_int64),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int64),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
        ctypes.c_int
    ]
    return lib

def audit(db_path):
    conn = sqlite3.connect(f"file:{os.path.abspath(db_path)}?mode=ro", uri=True)
    cursor = conn.cursor()

    ticket_rows = cursor.execute(
        "SELECT id, account, happened, cutoff, disputed FROM tickets ORDER BY id"
    ).fetchall()

    if not ticket_rows:
        return

    acc_rows = cursor.execute("SELECT id, owner FROM accounts ORDER BY id").fetchall()
    acc_map = {}
    label_to_id = {}
    for idx, (aid, owner) in enumerate(acc_rows):
        acc_map[aid] = idx
        if owner is not None and owner not in label_to_id:
            label_to_id[owner] = None

    sorted_labels = sorted(label_to_id.keys())
    for idx, l in enumerate(sorted_labels):
        label_to_id[l] = idx

    num_accounts = len(acc_rows)
    num_labels = len(sorted_labels)

    account_labels = (ctypes.c_int * max(num_accounts, 1))()
    for idx, (aid, owner) in enumerate(acc_rows):
        account_labels[idx] = label_to_id[owner] if owner is not None else -1

    label_json_bytes = [json.dumps(l).encode('utf-8') for l in sorted_labels]
    c_label_json = (ctypes.c_char_p * max(num_labels, 1))()
    c_label_lens = (ctypes.c_size_t * max(num_labels, 1))()
    for idx, b in enumerate(label_json_bytes):
        c_label_json[idx] = b
        c_label_lens[idx] = len(b)

    rev_rows = cursor.execute(
        "SELECT claim, recorded, account, email, begins, ends FROM revisions"
    ).fetchall()

    cutoffs = sorted(list(set(row[3] for row in ticket_rows)))
    cutoff_to_idx = {c: i for i, c in enumerate(cutoffs)}
    num_cutoffs = len(cutoffs)

    email_to_id = {}
    def get_email_id(em_str):
        if em_str is None:
            return -1
        em_norm = em_str.strip().casefold()
        if em_norm not in email_to_id:
            email_to_id[em_norm] = len(email_to_id)
        return email_to_id[em_norm]

    cutoff_edge_counts = (ctypes.c_int * num_cutoffs)()
    c_cutoff_claim_accs = (ctypes.POINTER(ctypes.c_int) * num_cutoffs)()
    c_cutoff_claim_emails = (ctypes.POINTER(ctypes.c_int) * num_cutoffs)()
    c_cutoff_claim_begins = (ctypes.POINTER(ctypes.c_int64) * num_cutoffs)()
    c_cutoff_claim_ends = (ctypes.POINTER(ctypes.c_int64) * num_cutoffs)()

    keep_alive = []
    INT64_MAX = (1 << 63) - 1

    for c_idx, cutoff in enumerate(cutoffs):
        best = {}
        for cid, rec, acc, em, beg, end in rev_rows:
            if rec <= cutoff:
                prev = best.get(cid)
                if prev is None or rec > prev[0]:
                    best[cid] = (rec, acc, em, beg, end)

        selected = [v for v in best.values() if v[1] is not None]
        m = len(selected)
        cutoff_edge_counts[c_idx] = m

        arr_acc = (ctypes.c_int * max(m, 1))()
        arr_em = (ctypes.c_int * max(m, 1))()
        arr_beg = (ctypes.c_int64 * max(m, 1))()
        arr_end = (ctypes.c_int64 * max(m, 1))()

        for i, (rec, acc, em, beg, end) in enumerate(selected):
            arr_acc[i] = acc_map[acc]
            arr_em[i] = get_email_id(em)
            arr_beg[i] = beg
            arr_end[i] = end if end is not None else INT64_MAX

        c_cutoff_claim_accs[c_idx] = arr_acc
        c_cutoff_claim_emails[c_idx] = arr_em
        c_cutoff_claim_begins[c_idx] = arr_beg
        c_cutoff_claim_ends[c_idx] = arr_end
        keep_alive.extend([arr_acc, arr_em, arr_beg, arr_end])

    num_emails = len(email_to_id)

    num_tickets = len(ticket_rows)
    ticket_ids = (ctypes.c_int64 * num_tickets)()
    ticket_accs = (ctypes.c_int * num_tickets)()
    ticket_happened = (ctypes.c_int64 * num_tickets)()
    ticket_cutoff_idx = (ctypes.c_int * num_tickets)()
    ticket_disputed = (ctypes.c_int * num_tickets)()

    for i, (tid, acc, hap, cut, disp) in enumerate(ticket_rows):
        ticket_ids[i] = tid
        ticket_accs[i] = acc_map[acc]
        ticket_happened[i] = hap
        ticket_cutoff_idx[i] = cutoff_to_idx[cut]
        if disp is not None:
            d_norm = disp.strip().casefold()
            ticket_disputed[i] = email_to_id.get(d_norm, -1)
        else:
            ticket_disputed[i] = -1

    num_threads = min(os.cpu_count() or 1, 12)

    lib = get_engine()
    lib.run_audit(
        num_accounts, num_emails, num_labels,
        c_label_json, c_label_lens, account_labels,
        num_cutoffs, cutoff_edge_counts,
        c_cutoff_claim_accs, c_cutoff_claim_emails,
        c_cutoff_claim_begins, c_cutoff_claim_ends,
        num_tickets, ticket_ids, ticket_accs, ticket_happened,
        ticket_cutoff_idx, ticket_disputed,
        num_threads
    )

if __name__ == "__main__":
    if len(sys.argv) > 1:
        audit(sys.argv[1])
