import ctypes
import os
import sqlite3
import subprocess
import sys

# Ensure C core is compiled
C_SRC = os.path.join(os.path.dirname(__file__), "audit_core.c")
SO_PATH = os.path.join(os.path.dirname(__file__), "audit_core.so")

if not os.path.exists(SO_PATH) and os.path.exists(C_SRC):
    try:
        subprocess.run(
            ["gcc", "-O3", "-shared", "-fPIC", "-fopenmp", C_SRC, "-o", SO_PATH],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass


class UInt128(ctypes.Structure):
    _fields_ = [("lo", ctypes.c_uint64), ("hi", ctypes.c_uint64)]


def audit(db_path):
    # Open database read-only
    abs_path = os.path.abspath(db_path)
    uri = f"file:{abs_path}?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
    except sqlite3.OperationalError:
        conn = sqlite3.connect(db_path)

    cur = conn.cursor()

    # 1. Accounts
    accounts_rows = cur.execute("SELECT id, owner FROM accounts ORDER BY id").fetchall()
    if not accounts_rows:
        conn.close()
        return

    acc_id_to_idx = {aid: idx for idx, (aid, _) in enumerate(accounts_rows)}
    num_accounts = len(accounts_rows)

    labeled_accounts = [
        (acc_id_to_idx[aid], owner)
        for aid, owner in accounts_rows
        if owner is not None
    ]
    distinct_labels = sorted(list(set(owner for _, owner in labeled_accounts)))
    num_labels = len(distinct_labels)
    label_to_idx = {l: idx for idx, l in enumerate(distinct_labels)}

    label_target_masks = [0] * num_labels
    labeled_acc_bits = {}
    for bit_idx, (acc_idx, owner) in enumerate(labeled_accounts):
        mask = 1 << bit_idx
        labeled_acc_bits[acc_idx] = mask
        label_target_masks[label_to_idx[owner]] |= mask

    # 2. Revisions
    revisions = cur.execute(
        "SELECT claim, recorded, account, email, begins, ends FROM revisions ORDER BY claim, recorded"
    ).fetchall()

    # 3. Tickets
    tickets = cur.execute(
        "SELECT id, account, happened, cutoff, disputed FROM tickets ORDER BY id"
    ).fetchall()
    conn.close()

    if not tickets:
        return

    # Emails mapping
    email_to_idx = {}

    def get_email_idx(e):
        norm = e.strip().casefold()
        if norm not in email_to_idx:
            email_to_idx[norm] = len(email_to_idx)
        return email_to_idx[norm]

    # Pre-scan distinct cutoffs
    distinct_cutoffs = sorted(list(set(t[3] for t in tickets)))
    cutoff_to_idx = {c: idx for idx, c in enumerate(distinct_cutoffs)}

    # Selected claims per cutoff
    cutoff_claims = [[] for _ in distinct_cutoffs]
    INT64_MAX = (1 << 63) - 1

    for c_idx, c_val in enumerate(distinct_cutoffs):
        latest = {}
        for claim, recorded, account, email, begins, ends in revisions:
            if recorded <= c_val:
                latest[claim] = (account, email, begins, ends)
        for claim_id, (account, email, begins, ends) in latest.items():
            if account is not None and account in acc_id_to_idx:
                acc_idx = acc_id_to_idx[account]
                em_idx = get_email_idx(email)
                b = begins
                e = INT64_MAX if ends is None else ends
                cutoff_claims[c_idx].append((acc_idx, em_idx, b, e))

    num_emails = len(email_to_idx)
    V = num_accounts + num_emails

    # Convert acc_bits to array of size V
    acc_bits_arr = (UInt128 * V)()
    for acc_idx, mask in labeled_acc_bits.items():
        acc_bits_arr[acc_idx].lo = mask & 0xFFFFFFFFFFFFFFFF
        acc_bits_arr[acc_idx].hi = (mask >> 64) & 0xFFFFFFFFFFFFFFFF

    label_target_masks_arr = (UInt128 * num_labels)()
    for idx, mask in enumerate(label_target_masks):
        label_target_masks_arr[idx].lo = mask & 0xFFFFFFFFFFFFFFFF
        label_target_masks_arr[idx].hi = (mask >> 64) & 0xFFFFFFFFFFFFFFFF

    label_names_arr = (ctypes.c_char_p * num_labels)()
    for idx, name in enumerate(distinct_labels):
        label_names_arr[idx] = name.encode("utf-8")

    # Cutoff arrays
    num_cutoffs = len(distinct_cutoffs)
    cutoff_claim_counts = (ctypes.c_int * num_cutoffs)()
    claims_u_ptrs = (ctypes.POINTER(ctypes.c_int) * num_cutoffs)()
    claims_v_ptrs = (ctypes.POINTER(ctypes.c_int) * num_cutoffs)()
    claims_id_ptrs = (ctypes.POINTER(ctypes.c_int) * num_cutoffs)()
    claims_begins_ptrs = (ctypes.POINTER(ctypes.c_int64) * num_cutoffs)()
    claims_ends_ptrs = (ctypes.POINTER(ctypes.c_int64) * num_cutoffs)()
    claims_email_idx_ptrs = (ctypes.POINTER(ctypes.c_int) * num_cutoffs)()

    keep_alive = []

    for c_idx, claims in enumerate(cutoff_claims):
        count = len(claims)
        cutoff_claim_counts[c_idx] = count
        if count > 0:
            arr_u = (ctypes.c_int * count)()
            arr_v = (ctypes.c_int * count)()
            arr_id = (ctypes.c_int * count)()
            arr_b = (ctypes.c_int64 * count)()
            arr_e = (ctypes.c_int64 * count)()
            arr_em = (ctypes.c_int * count)()

            for i, (acc_idx, em_idx, b, e) in enumerate(claims):
                arr_u[i] = acc_idx
                arr_v[i] = num_accounts + em_idx
                arr_id[i] = i
                arr_b[i] = b
                arr_e[i] = e
                arr_em[i] = em_idx

            claims_u_ptrs[c_idx] = arr_u
            claims_v_ptrs[c_idx] = arr_v
            claims_id_ptrs[c_idx] = arr_id
            claims_begins_ptrs[c_idx] = arr_b
            claims_ends_ptrs[c_idx] = arr_e
            claims_email_idx_ptrs[c_idx] = arr_em
            keep_alive.extend([arr_u, arr_v, arr_id, arr_b, arr_e, arr_em])

    # Tickets array
    num_tickets = len(tickets)
    tickets_id = (ctypes.c_int64 * num_tickets)()
    tickets_start_node = (ctypes.c_int * num_tickets)()
    tickets_happened = (ctypes.c_int64 * num_tickets)()
    tickets_cutoff_idx = (ctypes.c_int * num_tickets)()
    tickets_disputed_email_idx = (ctypes.c_int * num_tickets)()

    for i, (tid, acc, happened, cutoff, disputed) in enumerate(tickets):
        tickets_id[i] = tid
        tickets_start_node[i] = acc_id_to_idx[acc]
        tickets_happened[i] = happened
        tickets_cutoff_idx[i] = cutoff_to_idx[cutoff]
        if disputed is not None:
            norm_disp = disputed.strip().casefold()
            disp_idx = email_to_idx.get(norm_disp, -1)
        else:
            disp_idx = -1
        tickets_disputed_email_idx[i] = disp_idx

    lib = ctypes.CDLL(SO_PATH)
    lib.run_audit_c.argtypes = [
        ctypes.c_int,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_char_p),
        ctypes.POINTER(UInt128),
        ctypes.POINTER(UInt128),
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int)),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int)),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int)),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int64)),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int64)),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int)),
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_int64),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int64),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
    ]
    lib.run_audit_c.restype = None

    lib.run_audit_c(
        V,
        num_labels,
        label_names_arr,
        label_target_masks_arr,
        acc_bits_arr,
        num_cutoffs,
        cutoff_claim_counts,
        claims_u_ptrs,
        claims_v_ptrs,
        claims_id_ptrs,
        claims_begins_ptrs,
        claims_ends_ptrs,
        claims_email_idx_ptrs,
        num_tickets,
        tickets_id,
        tickets_start_node,
        tickets_happened,
        tickets_cutoff_idx,
        tickets_disputed_email_idx,
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        audit(sys.argv[1])
