# 80_runlog.awk -- exceptions file and control totals for Operations
#
# Harbor Valley Water CIS nightly batch, step 80.
#
#   input   exc.10 .. exc.60   step|code|acct_id|detail  (one file per step)
#           stats              name|value
#           bills.psv          step 60 (with header)
#   output  EXCOUT  exceptions.psv, every exception of the night in step order
#           stdout  run_log.txt
#
# Operations compares the control totals with the CIS billing register
# before releasing the print file.
#
# 2004-03-02 rkl  original
# 2010-09-14 dmt  exception counts by code
# 2018-10-30 jpw  two decimals on the money lines (OFMT), register shows cents

BEGIN {
    FS = "|"
    OFMT = "%.2f"
    print "step|code|acct_id|detail" > EXCOUT
}

ARGIND <= 6 {                           # exceptions from steps 10..60
    print > EXCOUT
    nexc++
    count[$2]++
    next
}

ARGIND == 7 {                           # stats
    stat[$1] = $2
    next
}

FNR > 1 {                               # bills.psv
    nbill++
    base += $9
    usage += $10
    adjust += $11
    fees += $13
    total += $14
    if ($14 <= 0)
        ncredit++
}

END {
    print "HARBOR VALLEY WATER NIGHTLY BILLING RUN " run_date " BATCH " batch " CYCLE " cycle
    print "READS RECEIVED", stat["reads_in"]
    print "READS ACCEPTED", stat["reads_ok"]
    print "READS MATCHED", stat["reads_matched"]
    print "ACCOUNTS ON FILE", stat["accounts_on_file"]
    print "BILLS PRODUCED", nbill + 0
    print "CREDIT BILLS", ncredit + 0
    print "LATE NOTICES", stat["late_notices"]
    print "BASE CHARGES", base
    print "USAGE CHARGES", usage
    print "ADJUSTMENTS", adjust
    print "LATE FEES", fees
    print "TOTAL BILLED", total
    print "AVERAGE BILL " total / nbill
    print "EXCEPTIONS", nexc + 0
    PROCINFO["sorted_in"] = "@ind_str_asc"
    for (c in count)
        print "  " c, count[c]
}
