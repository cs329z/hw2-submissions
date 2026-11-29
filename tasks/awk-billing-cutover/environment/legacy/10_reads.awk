# 10_reads.awk -- validate tonight's meter reads and compute consumption
#
# Harbor Valley Water CIS nightly batch, step 10.
#
#   input   reads.psv   acct_id|read_date|prev_date|reading|prev_reading|read_type
#   output  stdout      acct_id|read_date|prev_date|days|usage|read_type|reading|prev_reading
#           EXC         step|code|acct_id|detail
#           STATS       name|value
#
# A read is rejected (exception, no bill) when it is a second read for the
# same account in one upload, has an unknown read type, or covers a period
# outside 1..62 days.  Everything else is passed on, with informational
# exceptions for register rollovers and zero consumption.
#
# 2004-03-02 rkl  original, from cyc_reads.sh
# 2006-11-20 rkl  7-digit registers on 3" and larger meters: rollover uses
#                 the register width instead of a fixed 100000
# 2009-07-21 dmt  gawk; mktime() instead of the julian-day table
# 2011-05-09 dmt  type R (rebill) reads from the meter-test shop
# 2016-01-12 jpw  ZERO_USE exception for the vacancy report

BEGIN {
    FS = OFS = "|"
    STEP = "10"
}

function exc(code, id, detail) {
    print STEP, code, id, detail > EXC
}

# "2026-06-14" -> seconds since the epoch at local midnight
function day_start(d,    t) {
    t = d
    gsub(/-/, " ", t)
    return mktime(t " 00 00 00")
}

FNR == 1 { next }                       # header

{
    nin++
    id = $1

    if (id in first_read) {
        exc("DUP_READ", id, "read of " $2 " ignored, already have " first_read[id])
        next
    }
    first_read[id] = $2

    if ($6 !~ /^[AER]$/) {
        exc("BAD_TYPE", id, "read type '" $6 "'")
        next
    }

    days = int((day_start($2) - day_start($3)) / 86400)
    if (days < 1 || days > 62) {
        exc("BAD_PERIOD", id, $3 " to " $2)
        next
    }

    cur = $4
    prev = $5
    if (cur < prev) {
        # the register passed 99999 (or 9999999) and started again at zero
        usage = cur + 10 ^ length(prev) - prev
        exc("ROLLOVER", id, length(prev) "-digit register " prev " -> " cur)
    } else
        usage = cur - prev

    if (usage == 0)
        exc("ZERO_USE", id, "no consumption " $3 " to " $2)

    nok++
    print id, $2, $3, days, usage, $6, $4, $5
}

END {
    print "reads_in", nin + 0 >> STATS
    print "reads_ok", nok + 0 >> STATS
}
