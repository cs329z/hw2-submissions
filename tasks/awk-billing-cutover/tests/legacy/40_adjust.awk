# 40_adjust.awk -- post adjustment memos against tonight's bills
#
# Harbor Valley Water CIS nightly batch, step 40.
#
#   input   rated            step 30 output
#           adjustments.psv  acct_id|amount|memo|entered_by   (with header)
#   output  stdout  acct_id|seq|gl_code|category|amount|memo
#           EXC     ADJ_NO_BILL, LARGE_ADJ, LEAKAGE_APPROVAL, LEAK_CAP
#
# Memos are keyed by Customer Service during the day.  Amounts are positive
# for charges and negative for credits.  The Aquatrak terminal at the
# Eastside counter (in service since 1998) writes credits as 12.50CR.
# A memo keyed with a zero amount has been voided and is not posted.
#
# Category and GL account come from the memo text:
#   LEAK         4410  leak credit, capped at half the usage charge (Rule 7.3)
#   LEAKAGE ADJ  4415  2015 leak-forgiveness programme, not capped
#   WAIVE        4420  fee waiver
#   METER SWAP   4430  meter exchange
#   ADJ          4400  anything else
#
# 2004-03-02 rkl  original
# 2007-02-26 rkl  Aquatrak CR amounts
# 2011-11-08 dmt  LARGE_ADJ list for Finance (over 500.00)
# 2015-05-04 jpw  LEAKAGE ADJ programme code, GL 4415
# 2016-02-09 jpw  LEAKAGE_APPROVAL for programme memos over 50 PCT
# 2019-03-19 jpw  memos for accounts not billed tonight are reported instead
#                 of being dropped (they are re-keyed on the next cycle)

BEGIN {
    FS = OFS = "|"
    STEP = "40"
    review_limit = 500
    gl["LEAK"] = "4410"
    gl["LEAKAGE ADJ"] = "4415"
    gl["WAIVE"] = "4420"
    gl["METER SWAP"] = "4430"
    gl["ADJ"] = "4400"
}

function exc(code, id, detail) {
    print STEP, code, id, detail > EXC
}

FNR == NR {                             # tonight's rated bills
    usage_chg[$1] = $16
    next
}

FNR == 1 { next }                       # adjustments.psv header

{
    id = $1
    memo = $3

    if (!(id in usage_chg)) {
        exc("ADJ_NO_BILL", id, "not billed tonight, memo " $2 " " memo)
        next
    }

    amt = $2 + 0
    if ($2 ~ /CR$/)
        amt = -amt
    if ($2 == 0)                        # voided
        next
    if ($2 > review_limit)
        exc("LARGE_ADJ", id, $2 " " memo " by " $4)

    cat = "ADJ"
    if (match(memo, /LEAK|LEAKAGE ADJ|WAIVE|METER SWAP|ADJ/))
        cat = substr(memo, RSTART, RLENGTH)

    # 2016-02-09 jpw  programme memos forgiving more than half of a leak are
    #                 listed for Finance approval (they still post)
    if (cat == "LEAKAGE ADJ" && match(memo, /[0-9]+ PCT/)) {
        pct = substr(memo, RSTART, RLENGTH - 4)
        if (pct > 50)
            exc("LEAKAGE_APPROVAL", id, pct " PCT " $2 " " memo " by " $4)
    }

    if (cat == "LEAK" && -amt > usage_chg[id] / 2) {
        exc("LEAK_CAP", id, "credit " (-amt) " reduced to half the usage charge " usage_chg[id])
        amt = -(usage_chg[id] / 2)
    }

    n = ++seq[id]
    printf "%s|%d|%s|%s|%.2f|%s\n", id, n, gl[cat], cat, amt, memo
}
