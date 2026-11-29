# 60_statements.awk -- bills file for the print vendor and the statement print image
#
# Harbor Valley Water CIS nightly batch, step 60.
#
#   input   aging   step 50  acct_id|route|bucket|bal_fwd|late_fee|due_date
#           adj     step 40  acct_id|seq|gl_code|category|amount|memo
#           rated   step 30
#   output  BILLS   bills.psv
#           STMT    statements.txt: 80-column print image, one block per bill,
#                   in mail-sort order (route, then account number)
#           EXC     NAME_TRUNC when the name does not fit the 24-position
#                   window of the #10 envelope
#
# Payment terms from the run date: residential 21 days, commercial 30,
# industrial 15.  Accounts on autopay get the draft notice instead of the
# remittance stub; bills of zero or less get the credit-balance line.
#
# 2004-03-02 rkl  original
# 2009-07-21 dmt  gawk: ARGIND instead of FILENAME tests
# 2011-05-09 dmt  rebill banner
# 2013-02-11 dmt  late notices moved to step 50; balance forward and late
#                 fee lines.  Test for a balance BEFORE the arithmetic below
#                 creates the array entry (TKT-1502, every statement showed
#                 a 0.00 balance forward)
# 2016-08-22 jpw  remittance stub from a template (print vendor spec v4)
# 2020-04-27 jpw  autopay accounts get no stub

BEGIN {
    FS = OFS = "|"
    STEP = "60"
    terms["R"] = 21
    terms["C"] = 30
    terms["I"] = 15
    RULE = sprintf("%80s", "")
    gsub(/ /, "=", RULE)
    STUB = "RETURN WITH PAYMENT  ACCT @ACCT@  @NAME@  DUE @DUE@  PAY @AMT@"
    print "acct_id|name|route|class|read_type|read_date|days|usage|base|usage_chg|adjustments|bal_fwd|late_fee|total_due|due_date|service_addr" > BILLS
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

function money_line(label, amount) {
    printf "  %-56s%12.2f\n", label, amount > STMT
}

ARGIND == 1 {                           # aging: accounts with a balance forward
    bal[$1] = $4
    fee[$1] = $5
    bal_due[$1] = $6
    next
}

ARGIND == 2 {                           # posted adjustment lines
    n = ++nadj[$1]
    adj_memo[$1, n] = $6
    adj_gl[$1, n] = $3
    adj_amt[$1, n] = $5
    adj_total[$1] += $5
    next
}

{                                       # rated bills, keyed for mail sort
    bill[$4 SUBSEP $1] = $0
}

function statement(f,    id, nm, owing, total, due, i, stub) {
    id = f[1]
    nm = f[2]
    owing = (id in bal)
    total = f[17] + adj_total[id] + bal[id] + fee[id]
    due = add_days(run_date, terms[f[3]])

    printf "%s|%s|%s|%s|%s|%s|%d|%d|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%s|%s\n",
        id, toupper(nm), f[4], f[3], f[12], f[8], f[10], f[11], f[15], f[16],
        adj_total[id], bal[id], fee[id], total, due, f[5] > BILLS

    if (length(nm) > 24)
        exc("NAME_TRUNC", id, nm)

    print RULE > STMT
    printf "%-40s%40s\n", "HARBOR VALLEY WATER", "STATEMENT DATE " run_date > STMT
    printf "ACCOUNT %-9s %-24.24s  ROUTE %-6s CLASS %s\n", id, nm, f[4], f[3] > STMT
    printf "SERVICE %-40.40s  METER %s IN\n", f[5], f[6] > STMT
    printf "PERIOD  %s TO %s %3d DAYS  READ %s PREV %s%s\n", f[9], f[8], f[10],
        f[13], f[14], (f[12] == "E" ? " ESTIMATED" : "") > STMT
    if (f[12] == "R")
        print "        ** REBILL - REPLACES THE BILL ISSUED FOR THIS PERIOD **" > STMT
    printf "USAGE   %d CCF\n", f[11] > STMT

    money_line("BASE CHARGE " f[6] " IN METER", f[15])
    money_line("WATER USAGE", f[16])
    for (i = 1; i <= nadj[id]; i++)
        printf "  %-44.44s GL %-8s%12.2f\n", adj_memo[id, i], adj_gl[id, i], adj_amt[id, i] > STMT
    if (owing) {
        money_line("BALANCE FORWARD, DUE " bal_due[id], bal[id])
        if (fee[id] > 0)
            money_line("LATE FEE", fee[id])
    }
    money_line("TOTAL AMOUNT DUE", total)

    if (total <= 0)
        print "  CREDIT BALANCE - NO PAYMENT DUE" > STMT
    else if (f[7] == "Y")
        print "  AUTOPAY: " sprintf("%.2f", total) " WILL BE DRAFTED ON " due > STMT
    else {
        stub = STUB
        gsub(/@ACCT@/, "XXXX" substr(id, length(id) - 3), stub)
        gsub(/@NAME@/, toupper(nm), stub)
        gsub(/@DUE@/, due, stub)
        gsub(/@AMT@/, sprintf("%.2f", total), stub)
        print stub > STMT
    }
}

END {
    PROCINFO["sorted_in"] = "@ind_str_asc"
    for (k in bill) {
        split(bill[k], f, "|")
        statement(f)
    }
    print RULE > STMT
}
