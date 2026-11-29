# 30_rate.awk -- price consumption under the current tariff
#
# Harbor Valley Water CIS nightly batch, step 30.
#
#   input   rates.psv   kind|code|tier|upto|amount   (with header)
#           joined      step 20 output
#   output  stdout      joined fields + |base|usage_chg|current
#           EXC         HIGH_USE (the bill is still produced)
#
# Tariff, Schedule W-1:
#   BASE    monthly service charge by meter size (code = meter size)
#   TIER    inclining blocks by class (code = class); upto is the top of the
#           block in CCF per 30 days, the last block of a class is open-ended
#   REVIEW  average CCF/day above which Customer Service reviews the bill
#
# Both the service charge and the block limits are written for a 30-day
# period and are prorated to the actual number of days read.
#
# 2004-03-02 rkl  original (2 blocks)
# 2008-07-01 dmt  3 residential blocks, Schedule W-1 rev 3
# 2012-06-18 dmt  prorate block limits for short/long periods (TKT-1187)
# 2015-08-14 jpw  REVIEW levels from the rate file instead of hard-coded

BEGIN {
    FS = OFS = "|"
    STEP = "30"
}

function exc(code, id, detail) {
    print STEP, code, id, detail > EXC
}

FNR == NR {                             # rates.psv
    if (FNR == 1)
        next
    if ($1 == "BASE")
        service[$2] = $5
    else if ($1 == "TIER") {
        upto[$2, $3] = $4
        price[$2, $3] = $5
        if ($3 > nblock[$2])
            nblock[$2] = $3
    } else if ($1 == "REVIEW")
        review[$2] = $5
    next
}

{
    id = $1
    class = $3
    size = $6
    days = $10
    usage = $11

    base = service[size] * days / 30

    # walk the blocks: "billed" is the consumption already priced
    charge = 0
    billed = 0
    for (b = 1; b <= nblock[class]; b++) {
        if (usage <= billed)
            break
        top = upto[class, b] * days / 30
        q = (usage < top ? usage : top) - billed
        charge += q * price[class, b]
        billed += q
    }

    avg = usage / days
    if (avg > review[class])
        exc("HIGH_USE", id, "AVG " avg " CCF/DAY, REVIEW LEVEL " review[class])

    printf "%s|%.2f|%.2f|%.2f\n", $0, base, charge, base + charge
}
