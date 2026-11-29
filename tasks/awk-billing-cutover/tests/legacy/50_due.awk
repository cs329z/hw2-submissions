# 50_due.awk -- age balances forward and issue late notices
#
# Harbor Valley Water CIS nightly batch, step 50.
#
#   input   holds.psv     acct_id|hold_code|hold_until   (with header)
#           accounts.psv  master extract (with header)
#   output  stdout        acct_id|route|bucket|bal_fwd|late_fee|due_date
#           LATE          late_notices.psv
#           EXC           LATE_HELD, DUE_SOON
#
# bal_fwd is what is still unpaid from the bill issued on bal_date; that bill
# was due 21 days after bal_date.  The aging bucket counts whole 30-day steps
# past the due date: 0 current, 1 over 30, 2 over 60, 3 over 90 days.
#
# A late notice (and late fee) is issued when the balance is more than GRACE
# days past due and at least MIN_BAL, unless Collections has the account on
# hold (no end date, or an end date not yet passed).  The fee is FEE_PCT of
# the balance with a minimum of MIN_FEE.  The shutoff date printed on the
# notice is 15 days after the run date.
#
# 2013-02-11 dmt  split out of 60_statements.awk
# 2013-09-30 dmt  holds file from Collections
# 2014-04-03 jpw  DUE_SOON early warning for Collections
# 2017-06-05 jpw  minimum fee 5.00 (Board resolution 17-22)

BEGIN {
    FS = OFS = "|"
    STEP = "50"
    GRACE = 10
    MIN_BAL = 5
    FEE_PCT = 0.015
    MIN_FEE = 5

    run_t = day_start(run_date)
    shutoff = add_days(run_date, 15)
    print "acct_id|name|route|bal_fwd|due_date|days_past|late_fee|shutoff_date" > LATE
}

function exc(code, id, detail) {
    print STEP, code, id, detail > EXC
}

function day_start(d,    t) {
    t = d
    gsub(/-/, " ", t)
    return mktime(t " 00 00 00")
}

function add_days(d, n) {
    return strftime("%Y-%m-%d", day_start(d) + n * 86400)
}

FNR == NR {                             # holds.psv
    if (FNR > 1) {
        hold[$1] = $2
        hold_until[$1] = $3
    }
    next
}

FNR == 1 { next }                       # accounts.psv header

$8 == 0 { next }                        # nothing owing

{
    id = $1
    bal = $8
    due = add_days($9, 21)
    past = int((run_t - day_start(due)) / 86400)
    bucket = int(past / 30)
    if (bucket > 3)
        bucket = 3

    # 2014-04-03 jpw  Collections early warning: large balances falling due
    #                 in the next two weeks
    if (past < 0 && past >= -14 && bal >= 1000)
        exc("DUE_SOON", id, "balance " bal " due " due " in " (-past) " days, late fee would be " bal * FEE_PCT)

    fee = 0
    if (past > GRACE && bal >= MIN_BAL) {
        if (id in hold && (hold_until[id] == "" || hold_until[id] >= run_date))
            exc("LATE_HELD", id, hold[id] " hold, " past " days past due")
        else {
            fee = bal * FEE_PCT
            if (fee < MIN_FEE)
                fee = MIN_FEE
            printf "%s|%s|%s|%.2f|%s|%d|%.2f|%s\n", id, $2, $4, bal, due, past, fee, shutoff > LATE
            nlate++
        }
    }

    printf "%s|%s|%d|%.2f|%.2f|%s\n", id, $4, bucket, bal, fee, due
}

END {
    print "late_notices", nlate + 0 >> STATS
}
