# 70_summary.awk -- per-route summary for the field-operations dashboard
#
# Harbor Valley Water CIS nightly batch, step 70.
#
#   input   bills.psv          step 60 (with header)
#           aging              step 50
#           late_notices.psv   step 50 (with header)
#   output  stdout  route|bills|usage_ccf|billed|adjustments|late_notices|
#                   aged_current|aged_30|aged_60|aged_90
#                   one line per route with bills tonight, then TOTAL
#
# The dashboard only displays these figures; they are not reconciled.
# Aging columns include every balance forward on the route, billed tonight
# or not.
#
# 2012-03-05 dmt  original
# 2013-02-11 dmt  late notice count per route
# 2014-04-03 jpw  aging columns

BEGIN {
    FS = OFS = "|"
    print "route|bills|usage_ccf|billed|adjustments|late_notices|aged_current|aged_30|aged_60|aged_90"
}

ARGIND == 1 {                           # bills
    if (FNR == 1)
        next
    r = $3
    nbill[r]++
    ccf[r] += $8
    billed[r] += $14
    adj[r] += $11
    next
}

ARGIND == 2 {                           # aging
    aged[$2, $3] += $4
    next
}

ARGIND == 3 {                           # late notices
    if (FNR > 1)
        late[$3]++
    next
}

END {
    PROCINFO["sorted_in"] = "@ind_str_asc"
    for (r in nbill) {
        print r, nbill[r], ccf[r], billed[r], adj[r], late[r],
            sprintf("%.2f", aged[r, 0]), sprintf("%.2f", aged[r, 1]),
            sprintf("%.2f", aged[r, 2]), sprintf("%.2f", aged[r, 3])
        t_bills += nbill[r]
        t_ccf += ccf[r]
        t_billed += billed[r]
        t_adj += adj[r]
        t_late += late[r]
        for (b = 0; b <= 3; b++)
            t_aged[b] += aged[r, b]
    }
    print "TOTAL", t_bills, t_ccf, t_billed, t_adj, t_late,
        sprintf("%.2f", t_aged[0]), sprintf("%.2f", t_aged[1]),
        sprintf("%.2f", t_aged[2]), sprintf("%.2f", t_aged[3])
}
