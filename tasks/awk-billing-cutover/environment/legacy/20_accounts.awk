# 20_accounts.awk -- attach account master data to tonight's reads
#
# Harbor Valley Water CIS nightly batch, step 20.
#
#   input   accounts.psv  master extract for tonight's cycle (with header)
#           reads.ok      step 10 output (no header)
#   output  stdout  acct_id|name|class|route|service_addr|meter_size|autopay|
#                   read_date|prev_date|days|usage|read_type|reading|prev_reading
#           EXC     UNKNOWN_ACCT, NO_READ, EST_INDUSTRIAL
#           STATS
#
# The master extract is cut at 18:00 by the CIS job HVW0410.  Accounts that
# are closed during the evening still send a final read from the handhelds.
#
# 2004-03-02 rkl  original
# 2010-09-14 dmt  NO_READ exceptions for accounts on the cycle without a read
# 2012-01-30 dmt  EST_INDUSTRIAL: Finance wants estimated I bills checked
# 2014-04-03 jpw  extract gained bal_fwd/bal_date (used by step 50, not here)

BEGIN {
    FS = OFS = "|"
    STEP = "20"
}

function exc(code, id, detail) {
    print STEP, code, id, detail > EXC
}

NR == 1 { next }                        # accounts.psv header

FNR == NR {                             # account master
    name[$1] = $2
    cls[$1] = $3
    route[$1] = $4
    addr[$1] = $5
    msize[$1] = $6
    autopay[$1] = $7
    next
}

{                                       # tonight's reads
    id = $1
    if (name[id] == "") {
        exc("UNKNOWN_ACCT", id, "read of " $2 " for an account not in the master extract")
        next
    }
    have_read[id] = 1

    if ($6 == "E" && cls[id] == "I")
        exc("EST_INDUSTRIAL", id, "estimated read on an industrial meter")

    print id, name[id], cls[id], route[id], addr[id], msize[id], autopay[id],
          $2, $3, $4, $5, $6, $7, $8
    nmatch++
}

END {
    PROCINFO["sorted_in"] = "@ind_str_asc"
    for (id in name)
        if (!(id in have_read))
            exc("NO_READ", id, "cycle " cycle " route " route[id] " no read for " name[id])

    print "accounts_on_file", length(name) >> STATS
    print "reads_matched", nmatch + 0 >> STATS
}
