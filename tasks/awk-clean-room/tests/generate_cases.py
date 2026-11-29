#!/usr/bin/env python3
"""Generate the hidden test cases for awk-clean-room.

Every expected result comes from running the original program (the one true
awk, release 20231127) inside the task image. Run it there, with the upstream
test directory mounted:

    python3 generate_cases.py /usr/bin/awk UPSTREAM_SRC_DIR > cases.json

A case is kept only if the original produces the same result twice (no
nondeterminism) and finishes within the time limit.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

AWK = sys.argv[1]
UP = sys.argv[2]
R = random.Random(20261122)
CASES = []
TIMEOUT = 10


def add(group, args, stdin='', files=None, fixtures=()):
    CASES.append({'group': group, 'args': list(args), 'stdin': stdin, 'files': dict(files or {}),
                  'fixtures': list(fixtures)})


def rd(path):
    with open(path, 'rb') as f:
        return f.read().decode('latin-1')


# ------------------------------------------------------------------ fixtures
FIX = {
    'test.data': rd(os.path.join(UP, 'testdir', 'test.data')),
    'test.countries': rd(os.path.join(UP, 'testdir', 'test.countries')),
    'countries': rd(os.path.join(UP, 'testdir', 'countries')),
    'emp.data': ''.join('%s %s %s\n' % r for r in [
        ('Beth', '4.00', '0'), ('Dan', '3.75', '0'), ('Kathy', '4.00', '10'), ('Mark', '5.00', '20'),
        ('Mary', '5.50', '22'), ('Susie', '4.25', '18')]),
    'nums': ''.join('%s\n' % x for x in ['1', '2.5', '-3', '1e3', '0x1A', ' 7 ', '+4', '.5', '5.', '1e', 'abc',
                                          '010', '-0', '3.14159265358979', '1e15', '-1e-5', '', 'n/a', '-',
                                          '12abc', '1,000', '999999999999']),
    'para.txt': 'first para line 1\nline 2\n\n\n\nsecond para\nmore text here\n\n  \nthird\n\n',
    'data.csv': 'name,age,city\n"Smith, John",42,"New York"\nJane,35,Boston\n"Quote ""x""",7,\n,,\n'
                'a,"multi\nline",z\nlast,1,2\n',
    'words.txt': 'the quick brown fox jumps over the lazy dog\nThe Dog barks; the fox runs.\n'
                 'tab\tseparated\tline\n  leading and trailing spaces  \n\nUPPER lower MiXeD 123 4.5e2\n',
    'kv.txt': 'alpha=1;beta=2;gamma=3\ndelta=4\nepsilon=;zeta=6;eta\n',
    'log.txt': ''.join('2024-01-%02d %s %s %d\n' % (d, lvl, svc, (d * 37) % 1000)
                       for d, lvl, svc in [(1, 'INFO', 'api'), (1, 'WARN', 'db'), (2, 'ERROR', 'api'),
                                           (3, 'INFO', 'web'), (3, 'INFO', 'api'), (4, 'ERROR', 'db'),
                                           (5, 'WARN', 'web'), (5, 'INFO', 'db'), (6, 'ERROR', 'web'),
                                           (7, 'INFO', 'api')]),
}


def data_text(n=None):
    n = n or R.randint(1, 12)
    lines = []
    for _ in range(n):
        k = R.random()
        if k < 0.6:
            f = [R.choice(['a', 'b', 'foo', 'bar', 'x1', 'Zed', '0', '1', '-2', '3.5', '10', '1e2', '', 'abc def'])
                 for _ in range(R.randint(0, 6))]
            lines.append(R.choice([' ', '  ', '\t', ' \t ']).join(f))
        elif k < 0.8:
            lines.append(','.join(str(R.randint(-50, 200)) for _ in range(R.randint(1, 5))))
        else:
            lines.append(R.choice(['', '   ', 'one', 'a:b:c', 'x=1', '#comment', 'tab\there', 'end.']))
    return '\n'.join(lines) + ('\n' if R.random() < 0.9 else '')


# ================================================================ 1. upstream programs
TD = os.path.join(UP, 'testdir')
SKIP = {'t.match1', 't.randk', 'p.48b', 't.in', 't.in1', 't.pipe', 'p.48', 'p.49', 'p.50'}
for name in sorted(os.listdir(TD)):
    if not (name.startswith('t.') or name.startswith('p.')) or name in SKIP:
        continue
    prog = rd(os.path.join(TD, name))
    data = 'test.data' if name.startswith('t.') else 'test.countries'
    add('upstream', ['-f', 'prog.awk', data], files={'prog.awk': prog}, fixtures=[data])
BF = os.path.join(UP, 'bugs-fixed')
for name in sorted(os.listdir(BF)):
    if not name.endswith('.awk') or name == 'system-status.awk':
        continue
    base = name[:-4]
    files = {'prog.awk': rd(os.path.join(BF, name))}
    args = ['-f', 'prog.awk']
    if os.path.exists(os.path.join(BF, base + '.in')):
        files['input'] = rd(os.path.join(BF, base + '.in'))
        args.append('input')
    add('upstream', args, files=files)


# ================================================================ 2. features
def prog(group, p, stdin=None, args_before=(), args_after=(), fixtures=(), files=None):
    if stdin is None:
        stdin = data_text()
    add(group, list(args_before) + [p] + list(args_after), stdin=stdin, files=files, fixtures=fixtures)


# numbers and conversions
NUMS = ['0', '1', '-1', '0.1', '1e6', '1e7', '123456789', '1234567890123', '0.000001', '1e-7', '3.0', '-0',
        '100000', '1e16', '2^53', '2^53+1', '1/3', '2/3', '-1/3', '1e300*1e300', '-1e300*1e300', 'log(-1)',
        '017', '0x10', '"0x10"+0', '"1e3"+0', '" 12 "+0', '"12abc"+0', '".5"+0', '"+5"+0', '"-.e"+0', '"inf"+0',
        '"nan"+0', '"-inf"+0', '"+nan"+0', '"infinity"+0', '1e308*10', 'int(-3.7)', 'int(3.7)', 'int("4.9x")',
        '-7%3', '7%-3', '-7.5%2', '2**10', '2^0.5', '(-8)^(1/3)', '0^0', '10/4', '1e3 1e3', '1 " " 2']
# Converting NaN, infinities or values outside the 64-bit range to an integer is undefined in C and differs
# between x86_64 and arm64, so %d is applied only to finite values that fit.
NONFINITE = {'1e300*1e300', '-1e300*1e300', 'log(-1)', '"inf"+0', '"nan"+0', '"-inf"+0', '"+nan"+0',
             '"infinity"+0', '1e308*10'}
for e in NUMS:
    if e in NONFINITE:
        prog('numbers', 'BEGIN { x = %s; print x; print x "" ; printf "%%s %%.3g\\n", x, x }' % e, stdin='')
    else:
        prog('numbers', 'BEGIN { x = %s; print x; print x "" ; printf "%%d %%s\\n", x, x }' % e, stdin='')
for fmt in ['%.6g', '%.2f', '%d', '%.30g', '%e', '%x', '%5.1f', '%g', '%.0f', '%s', '%c', '[%s]', '%i']:
    for e in ['3.14159', '1e6', '123456789012', '0.1+0.2', '-2.5', '17', '1/7', '100']:
        # an integer conversion in CONVFMT/OFMT applied to a non-integral double is undefined behavior in C
        if fmt in ('%d', '%x', '%c', '%i') and e in ('3.14159', '0.1+0.2', '-2.5', '1/7'):
            continue
        prog('numbers', 'BEGIN { CONVFMT = "%s"; OFMT = "%s"; x = %s; y = x ""; print x, y; a[x] = 1; for (k in a) print k }'
             % (fmt, fmt, e), stdin='')
for e in ['$1 == $2', '$1 < $2', '$1 "" < $2 ""', '$1+0 < $2+0', '$1 == 0', '$1 == ""', 'x == 0', 'x == ""',
          '$1 > 5', '$1 ~ /^[0-9]+$/', 'length($1) > length($2)', '!$1', '!x', '$1 == $1+0']:
    prog('numbers', '{ print NR ": " (%s) }' % e,
         stdin='1 1.0\n10 9\nabc abd\n1e2 100\n 0x1A 26\n+1 1\n.0 0\n- 0\n\n3 3x\n-0 0\nnan nan\ninf 1e400\n')
for e in ['substr("hello", 2)', 'substr("hello", 0, 2)', 'substr("hello", -1, 3)', 'substr("hello", 1.5, 2.3)',
          'substr("hello", 2, 100)', 'substr("hello", 6)', 'substr("hello", "2", "x")', 'substr(12345, 2, 3)',
          'index("foobar", "ob")', 'index("foo", "")', 'index("", "a")', 'length()', 'length', 'length(12.50)',
          'length(1/3)', 'toupper("aBc1")', 'tolower("ÀBC")', 'sprintf("%5s|%-5s|", "ab", "cd")',
          'sprintf("%c%c%c", 65, "BCD", 256+66)', 'sprintf("%.3s", "abcdef")', 'sprintf("%*d", 6, 42)',
          'sprintf("%-*.*f", 10, 2, 3.14159)', 'sprintf("%+d % d %05d", 5, 5, 5)', 'sprintf("%#o %#x", 8, 255)',
          'sprintf("%5%")', 'sprintf("%d")', 'sprintf("%s %s", "one")', 'sprintf("%z")', 'sprintf("%10.4e", 12345.678)',
          'sprintf("%G %E", 1e-10, 1e10)', 'sprintf("%u", 1)', 'sprintf("%d", 2^62)', 'sprintf("%d", -2^63)',
          'sprintf("%d", "0x11")', 'sprintf("%x", 4095)', 'sprintf("%.10d", 7)', 'sprintf("%c", "")',
          'sprintf("%c", 0) "|"', 'sprintf("%s", 1e20)', 'sprintf("%d", 1e15)', 'sprintf("%.2s%%", "xyz")',
          'sprintf("%5c|", "q")', 'sprintf("%-5d|", -3)', 'sprintf("%ld %hd %lld", 1, 2, 3)', 'sprintf("%a", 1)',
          'sprintf("%.0e", 5)', 'sprintf("%#g", 1)', 'sprintf("%g", 100000)', 'sprintf("%g", 1000000)',
          'sprintf("%.3g", 0.0001234)', 'atan2(0, -1)', 'exp(1)', 'log(10)', 'sqrt(2)', 'sin(1)', 'cos(0)',
          'exp(1000)', 'sqrt(-1)', 'log(0)', 'int("x")', 'sprintf("%s", -0)', '-0', '1 - 1', '0 * -1']:
    prog('strings', 'BEGIN { print %s }' % e, stdin='')
for p in ['{ n = split($0, a); print n; for (i = 1; i <= n; i++) print i, a[i] }',
          '{ n = split($0, a, ","); print n, a[1], a[n] }',
          '{ n = split($0, a, ""); print n; for (i = 1; i <= n; i++) printf "[%s]", a[i]; print "" }',
          '{ n = split($0, a, /[0-9]+/); print n; for (i = 1; i <= n; i++) printf "<%s>", a[i]; print "" }',
          '{ n = split($0, a, " "); print n, a[1] }', '{ n = split($0, a, "."); print n, a[2] }',
          '{ n = split($0, a, "a*"); print n, a[1], a[2] }', '{ n = split("", a); print n, length(a) }',
          '{ s = $0; c = gsub(/o/, "0", s); print c, s }', '{ s = $0; c = sub(/[aeiou]+/, "<&>", s); print c, s }',
          '{ s = $0; gsub(/x*/, "-", s); print s }', '{ s = $0; gsub(//, "-", s); print s }',
          '{ s = $0; gsub(/^/, ">", s); print s }', '{ s = $0; gsub(/$/, "<", s); print s }',
          '{ s = $0; gsub(/a/, "\\\\&", s); print s }', '{ s = $0; gsub(/a/, "\\\\\\\\&", s); print s }',
          '{ s = $0; gsub(/a/, "[\\\\\\\\]", s); print s }', '{ s = $0; gsub("o", "&&", s); print s }',
          '{ s = $0; gsub(".", "X", s); print s }', '{ gsub(/[ \\t]+/, " "); print; print NF }',
          '{ $0 = toupper($0); print $1 }', '{ print match($0, /[0-9]+/), RSTART, RLENGTH }',
          '{ print match($0, /z*/), RSTART, RLENGTH }', '{ print match($0, "o+"), RSTART, RLENGTH }',
          '{ if (match($0, /[a-z]+[0-9]/)) print substr($0, RSTART, RLENGTH) }',
          '{ sub(/$/, "!", $2); print; print NF }', '{ n = gsub(/[[:upper:]]/, "(&)"); print n, $0 }',
          '{ print ($0 ~ /^[[:alpha:]][[:alnum:]_]*$/) ($0 ~ /[[:punct:]]/) ($0 ~ /[[:space:]]/) }',
          '/fo{2}/ { print "two o:", $0 }', '/^(ab|cd)+$/ { print "alt", $0 }', '/a.c/', '/[]a]/', '/[^ -~]/',
          '/\\./ { print "dot", NR }', '$0 ~ "^" $1 { print "self", NR }', '{ r = "^" substr($0, 1, 1); print ($0 ~ r) }',
          '/b{1,2}c/', '/x{0}/ {print "zero", NR}', '/(a|)b/', '/a+?/', '/[a-c]+$/', '/\\$/', '/\\//', '/[[:digit:]]{2,}/']:
    for _ in range(2):
        prog('regex_split', p, stdin=data_text() + R.choice(['foo bar\n', 'aaa abc a.c\n', 'x1 y22 z333\n',
                                                             'ab cd abcd\n', 'Hello World\n', 'b bc bbc bbbc\n']))
# fields and records
FIELD_PROGS = ['{ print NF, $NF, $(NF-1) }', '{ $3 = "X"; print; print NF }', '{ $7 = "seven"; print; print NF }',
               '{ NF = 2; print; print NF }', '{ NF = 5; print; $1 = $1; print }', '{ $0 = $2; print $1, NF }',
               '{ $1 = $1; print }', '{ OFS = "-"; print $1, $2; $1 = $1; print }', '{ NF++; $NF = "new"; print }',
               '{ print $(1+1), $"3", $1.5 }', '{ x = $0; $2 = ""; print; print length(x) - length($0) }',
               '{ NF -= 1; print }', '{ print; getline; print "after getline:", $0, NR }',
               '{ while ((getline line) > 0) n++; print n, NR, line }', 'NR == 2 { next } { print NR, $0 }',
               'END { print NR, $0, NF }', '{ printf "%s|", $0 } END { print "" }', '{ print > "/dev/stderr" }',
               '{ print length() }', '{ $0 = "a b c"; print NF; NF = 1; print $0 }',
               'BEGIN { getline; print "first:", $0, NR } { print NR ": " $0 }', '{ print $-1 }', '{ NF = -1 }',
               '{ $(NF+2) = "far"; print NF; print }', '{ print NR, FNR, FILENAME }']
FS_SET = [None, ',', ':', '\\t', 't', ' ', '[0-9]', '[ ,]+', 'a', '|', '.', '\\|', 'ab', '^', '', '[[:space:]]+']
for p in FIELD_PROGS:
    for _ in range(3):
        fs = R.choice(FS_SET)
        before = [] if fs is None else (['-F', fs] if R.random() < 0.6 else ['-v', 'FS=' + fs])
        prog('fields', p, args_before=before)
for rs in ['""', '";"', '"x"', '"\\n\\n"', '"[0-9]+"', '"a|b"', '"\\t"', '"."', '"^"', '"" ; FS = ":"']:
    for p in ['{ print NR ": [" $0 "] NF=" NF }', '{ print $1 "|" $NF } END { print NR }',
              '{ for (i = 1; i <= NF; i++) printf "<%s>", $i; print "" }']:
        add('records', ['BEGIN { RS = %s } %s' % (rs, p), 'para.txt'], fixtures=['para.txt'])
        add('records', ['BEGIN { RS = %s } %s' % (rs, p)], stdin=data_text() + '\n\n' + data_text())
for p in ['{ print NF ": " $1 " / " $2 " / " $3 }', '{ for (i = 1; i <= NF; i++) printf "[%s]", $i; print "" }',
          'NR > 1 { s += $2 } END { print s }', '{ $2 = "<" $2 ">"; print }']:
    add('records', ['--csv', p, 'data.csv'], fixtures=['data.csv'])
    add('records', ['--csv', '-F', ';', p, 'data.csv'], fixtures=['data.csv'])
add('records', ['--csv', '{ print NF }'], stdin='a,b\n"unterminated,x\n')
add('records', ['BEGIN { RS = "" } { print NR, NF; for (i = 1; i <= NF; i++) print "  " $i }'],
    stdin='\n\n\na b\nc\n\n\nd   e\n  f\n\n')
# arrays and control flow
for p in ['{ for (i = 1; i <= NF; i++) cnt[$i]++ } END { n = 0; for (w in cnt) n++; print n; print ("foo" in cnt), ("zzz" in cnt) }',
          '{ a[NR] = $0 } END { for (i = NR; i > 0; i--) print a[i] }',
          '{ a[$1, $2] = NR } END { for (k in a) { split(k, p, SUBSEP); m++ } print m; print ((1, 2) in a) }',
          'BEGIN { a["x"] = 1; delete a["x"]; print length(a); a[1]; print length(a); delete a; print length(a) }',
          'BEGIN { if (("k" in a) == 0) print "no"; print length(a); a["k"]; print ("k" in a) }',
          'BEGIN { SUBSEP = ":"; a[1, 2] = 3; for (k in a) print k }',
          'BEGIN { a[01] = "one"; a["01"] = "str"; a[1.0] = "x"; n = 0; for (k in a) n++; print n, a[1] }',
          'BEGIN { x[1] = 1; x = 2 }', 'BEGIN { x = 1; x[1] = 2 }', 'function f(a) { a[1] = 5 } BEGIN { f(b); print b[1] }',
          'function f(a) { a = 5 } BEGIN { f(b); print b }', 'function fact(n) { return n <= 1 ? 1 : n * fact(n - 1) } BEGIN { print fact(10), fact(20), fact(25) }',
          'function fib(n) { return n < 2 ? n : fib(n-1) + fib(n-2) } BEGIN { for (i = 0; i < 20; i++) printf "%d ", fib(i); print "" }',
          'function g(x,   loc) { loc = x * 2; glob = loc; return } BEGIN { r = g(4); print r "|" glob "|" loc }',
          'function h(n) { if (n > 0) { print n; h(n - 1) } } BEGIN { h(5) }',
          'function f(x) { x[1] = 1; return length(x) } BEGIN { print f(z); print length(z) }',
          'function f() { return } BEGIN { x = f(); print x + 0, "[" x "]" }',
          'function f(a, b) { return a + b } BEGIN { print f(1), f(1, 2) }', 'function f(a) { return a } BEGIN { print f(1, 2) }',
          'BEGIN { print undefined_fn(1) }', 'function f(f) { return 1 } BEGIN { print f(1) }',
          'BEGIN { for (i = 0; i < 10; i++) { if (i == 3) continue; if (i == 7) break; printf "%d,", i } print "" }',
          'BEGIN { i = 0; do { i++ } while (i < 5); print i; while (i--) printf "%d ", i; print "" }',
          'BEGIN { x = 5; x += x++ + ++x; print x; y = 2; y ^= 3; y %= 5; print y; z = "3x"; z++; print z }',
          'BEGIN { print 1 > 2 ? "a" : "b" }', 'BEGIN { print (1 > 2) ? "a" : "b" }', 'BEGIN { print 1==1, 2<1, "a"<"b", "10"<"9", 10<9 }',
          'BEGIN { print -2^2, 2^3^2, !0 + 1, 1 - -1, 2 - - 2, "a" "b" > "c" }', 'BEGIN { print 1 " " -1; print 1 -1 }',
          'BEGIN { x = "A"; y = x++; print x, y }', 'BEGIN { print length("abc") length("de") }',
          'BEGIN { a = 1; b = 2; print a" "b, a b, a+b "" }', 'BEGIN { $0 = "x y z"; $2 = ""; print NF ":" $0 ":" }',
          '{ s = s $1 } END { print s }', 'NR % 2', 'NR == 1, NR == 3', '/a/, /b/ { print NR": "$0 }', '/a/,/a/',
          'NR==2, 0', 'END { print NR } NR > 3 { exit 3 }', 'BEGIN { exit } END { print "end ran" }',
          'BEGIN { exit 1 } END { print "end"; exit }', '{ exit NR } END { print "end", NR }', 'BEGIN { exit -1 }',
          'BEGIN { exit 256 + 7 }', 'BEGIN { exit "3x" }', '{ nextfile } END { print NR }', 'BEGIN { next }',
          'END { next }', 'function f() { next } { f() }', 'BEGIN { getline x; print "x=" x; getline; print $0 }',
          'BEGIN { while ((getline l) > 0) n++; print n }', 'BEGIN { printf "a\\tb\\\\c\\"d\\/e\\101\\x41\\z\\n" }',
          'BEGIN { print "\\061\\0612" ; print length("\\0") }', 'BEGIN { print substr("abc", 2) > "out1"; close("out1"); while ((getline l < "out1") > 0) print "read", l }',
          'BEGIN { print "x" > "o"; print "y" >> "o"; close("o"); print "z" >> "o" }',
          'BEGIN { print "a" | "cat"; print "b" | "cat"; close("cat"); print "c" }',
          'BEGIN { print "3\\n1\\n2" | "sort"; close("sort"); print "done" }',
          'BEGIN { "echo hello world" | getline; print $2, NR; "echo hello world" | getline x; print "x=" x }',
          'BEGIN { while (("printf \'a\\nb\\nc\\n\'" | getline line) > 0) print "got", line }',
          'BEGIN { r = system("exit 3"); print "r=" r; r = system("echo hi"); print "r=" r }',
          'BEGIN { printf "x" ; system(""); print "y" }', 'BEGIN { print close("nothing") }',
          'BEGIN { print getline < "missing_file" }', 'BEGIN { print "a" > "/no/such/dir/f" }',
          'BEGIN { getline < "data"; print $0; getline x < "data"; print x; close("data"); getline < "data"; print }',
          'BEGIN { fflush(); fflush("x"); print "ok" }', 'BEGIN { printf("%s %s\\n", "p", "q") > "/dev/stdout" }',
          'BEGIN { print 1/0 }', 'BEGIN { print 1%0 }', 'BEGIN { x = 0; print 5 / x }', 'BEGIN { print log("x") }',
          '{ print $(-1) }', 'BEGIN { printf "%d %d\\n", 1 }', 'BEGIN { print substr("x", 1, -1) "|" }',
          'BEGIN { print length(a) ; a[1]=1; print length(a) }', 'BEGIN { split("a b c", arr); print arr[0] "|" arr[3] }',
          'BEGIN { printf "%s\\n" }', 'BEGIN { print > "" }', 'BEGIN { getline x < ""; print "r" }',
          'BEGIN { ARGV[1] = ""; ARGV[2] = "data" } { print FILENAME ": " $0 }',
          'BEGIN { ARGC = 1 } { print "stdin:", $0 }', 'BEGIN { for (i = 0; i < ARGC; i++) print i, ARGV[i] }',
          '{ print v, FILENAME, $0 }', 'BEGIN { print ENVIRON["HOME"] != "", ENVIRON["AWKTEST"] }',
          'BEGIN { print substr("hello", 2, 3) > "/dev/stderr"; print "out" }', 'BEGIN { print -0 "", 0 * -1 "" }',
          'BEGIN { x["a"] = 1; for (k in x) delete x[k]; print length(x) }', 'BEGIN { print index("abc", 98) }',
          'BEGIN { print 1e6, 1e6 "", 123456789, 0.1 + 0.2, 1e-5, 100/3 }', 'BEGIN { OFMT = "%.2f"; print 3.14159, 3.14159 ""; x = 17; print x/2 }',
          'BEGIN { getline line < "data"; n = split(line, f); print n, f[1] }']:
    stdin = data_text()
    files = {'data': data_text()}
    if 'v,' in p:
        add('programs', [p, 'v=1', 'data', 'v=two', 'data'], stdin=stdin, files=files)
    else:
        add('programs', [p, 'data'] if R.random() < 0.3 else [p], stdin=stdin, files=files)
# command line
for args, stdin in [(['--version'], ''), (['-version'], ''), (['-V'], ''), ([], ''), (['-f'], ''), (['-f', 'missing.awk'], ''),
                    (['-v'], ''), (['-v', 'x'], ''), (['-v', '1x=2', 'BEGIN{}'], ''), (['-v', 'x=a\\tb', 'BEGIN { print x }'], ''),
                    (['-v', 'x=3', '-v', 'y=4', 'BEGIN { print x * y }'], ''), (['-vx=5', 'BEGIN { print x }'], ''),
                    (['-F'], 'a b\n'), (['-F', '', '{ print $1 }'], 'abc\n'), (['-Ft', '{ print $1 }'], 'atb\tc\n'),
                    (['-F', 't', '{ print $2 }'], 'atb\tc\n'), (['-F\\t', '{ print $2 }'], 'a\tb c\n'),
                    (['-F', '\\\\|', '{ print $2 }'], 'a|b\n'), (['-x'], ''), (['--', '{ print }'], 'q\n'),
                    (['-d', 'BEGIN { print 1 }'], ''), (['-safe', 'BEGIN { print 1 }'], ''),
                    (['-safe', 'BEGIN { system("echo hi") }'], ''), (['-safe', 'BEGIN { print 1 > "f" }'], ''),
                    (['BEGIN { print ARGV[1] }', 'x=1'], ''), (['{ print x }', 'x=1', '-', 'x=2'], 'line\n'),
                    (['{ print }', 'nofile'], ''), (['{ print }', '.'], ''), (['-f', 'p1', '-f', 'p2', 'data'], ''),
                    (['-f', 'p1', '--version'], ''), (['-f', '-', 'data'], '{ print "from stdin prog:", $0 }'),
                    (['{ print FILENAME, FNR, NR }', 'data', '-', 'data'], 'in\n'), (['BEGIN { printf "%s", "no newline" }'], ''),
                    (['BEGIN {'], ''), (['{ print $1 '], ''), (['BEGIN { print 1 }}'], ''), (['/abc'], ''),
                    (['BEGIN { a = 1 +* 2 }'], ''), (['BEGIN { print "unterminated }'], ''), (['BEGIN { x = 1; ; ; print x }'], ''),
                    (['function f(a, a) { }'], ''), (['function f() { } function f() { }'], ''), (['BEGIN { return 1 }'], ''),
                    (['BEGIN { getline < }'], ''), (['{ print } BEGIN'], ''), (['BEGIN { print length() length }'], ''),
                    (['BEGIN { if (1) else print 2 }'], ''), (['BEGIN\n{ print "nl" }'], ''), (['BEGIN { print 1,\n2 }'], ''),
                    (['BEGIN { print 1 \\\n+ 2 }'], ''), (['BEGIN { x = 1 # comment\nprint x }'], ''),
                    (['BEGIN { printf("%d\\n", 1) ; printf "%d\\n", (2) }'], ''), (['BEGIN { print(1)(2) }'], ''),
                    (['BEGIN { print > "a" "b" }'], ''), (['BEGIN { print "x" > "a" "b" }'], ''), (['BEGIN { $3 = "c"; print NF, $0 }'], ''),
                    (['BEGIN { FS = ":" } { print $2 }'], 'a:b\n'), (['{ FS = ":"; print $2 }'], 'a:b\nc:d\n'),
                    (['BEGIN { getline; FS = ","; print $1; $0 = $0; print $1 }'], 'x,y z\n')]:
    add('cli', args, stdin=stdin, files={'p1': '{ print "p1", $1 }\n', 'p2': 'END { print "p2", NR }\n',
                                         'data': 'one two\nthree four\n'})


# ================================================================ 3. realistic programs (ProgramBench style)
REAL = [
    ('emp.data', '$3 > 0 { print $1, $2 * $3 }'),
    ('emp.data', '$3 == 0 { print $1 }'),
    ('emp.data', '{ printf("total pay for %s is $%.2f\\n", $1, $2 * $3) }'),
    ('emp.data', '{ printf("%-8s $%6.2f\\n", $1, $2 * $3) }'),
    ('emp.data', '$2 >= 5 || $3 >= 20'),
    ('emp.data', 'NF != 3 { print $0, "number of fields is not equal to 3" } $2 < 3.35 { print $0, "rate is below minimum wage" }'),
    ('emp.data', '$3 > 15 { emp = emp + 1 } END { print emp, "employees worked more than 15 hours" }'),
    ('emp.data', '{ pay = pay + $2 * $3 } END { print NR, "employees"; print "total pay is", pay; print "average pay is", pay/NR }'),
    ('emp.data', '$2 > maxrate { maxrate = $2; maxemp = $1 } END { print "highest hourly rate:", maxrate, "for", maxemp }'),
    ('emp.data', '{ names = names $1 " " } END { print names }'),
    ('emp.data', '{ line[NR] = $0 } END { i = NR; while (i > 0) { print line[i]; i = i - 1 } }'),
    ('emp.data', '{ nc = nc + length($0) + 1; nw = nw + NF } END { print NR, "lines,", nw, "words,", nc, "characters" }'),
    ('emp.data', '{ $2 = sprintf("%.1f", $2 * 1.1); print }'),
    ('emp.data', 'BEGIN { OFS = "\\t" } { $1 = $1; print }'),
    ('emp.data', '{ temp = $1; $1 = $2; $2 = temp; print }'),
    ('countries', '{ pop[$4] += $3 } END { for (c in pop) n++; print n; print pop["Asia"], pop["Europe"] }'),
    ('countries', 'BEGIN { FS = "\\t"; printf("%10s %6s %5s   %s\\n\\n", "COUNTRY", "AREA", "POP", "CONTINENT") } { printf("%10s %6d %5d   %s\\n", $1, $2, $3, $4); area += $2; pop += $3 } END { printf("\\n%10s %6d %5d\\n", "TOTAL", area, pop) }'),
    ('countries', '$4 == "Asia" { print $1, 1000 * $3 / $2 }'),
    ('countries', 'length($1) > 6'),
    ('countries', '{ $2 /= 1000; print }'),
    ('countries', 'BEGIN { FS = OFS = "\\t" } $4 ~ /^(North|South) America$/ { $4 = "NA/SA" } { print }'),
    ('log.txt', '{ c[$2]++ } END { print c["INFO"], c["WARN"], c["ERROR"] }'),
    ('log.txt', '$2 == "ERROR" { print $1, $3; n++ } END { printf "%d errors\\n", n }'),
    ('log.txt', '{ split($1, d, "-"); day = d[3] + 0; sum[day] += $4 } END { for (i = 1; i <= 7; i++) printf "%d:%d\\n", i, sum[i] }'),
    ('log.txt', '{ svc[$3] = svc[$3] (svc[$3] ? "," : "") $2 } END { print svc["api"]; print svc["db"]; print svc["web"] }'),
    ('log.txt', 'NR == 1 { min = max = $4 } { if ($4 < min) min = $4; if ($4 > max) max = $4; t += $4 } END { printf "min=%d max=%d avg=%.3f\\n", min, max, t / NR }'),
    ('words.txt', '{ for (i = 1; i <= NF; i++) { w = tolower($i); gsub(/[^a-z]/, "", w); if (w != "") freq[w]++ } } END { print freq["the"], freq["fox"], freq["dog"] }'),
    ('words.txt', '{ for (i = NF; i > 0; i--) printf "%s%s", $i, (i > 1 ? " " : "\\n") }'),
    ('words.txt', '{ print length($0), NF, $1 }'),
    ('words.txt', '{ gsub(/^[ \\t]+|[ \\t]+$/, ""); print "[" $0 "]" }'),
    ('words.txt', '{ n = split($0, ch, ""); s = ""; for (i = n; i >= 1; i--) s = s ch[i]; print s }'),
    ('words.txt', 'length > max { max = length; line = $0 } END { print max, line }'),
    ('words.txt', '{ while (match($0, /[A-Z][a-z]+/)) { print substr($0, RSTART, RLENGTH); $0 = substr($0, RSTART + RLENGTH) } }'),
    ('kv.txt', 'BEGIN { RS = ";|\\n"; FS = "=" } NF { printf "%s -> [%s] (%d)\\n", $1, $2, NF }'),
    ('kv.txt', '{ n = split($0, pairs, ";"); for (i = 1; i <= n; i++) { split(pairs[i], kv, "="); if (kv[2] != "") total += kv[2] } } END { print total }'),
    ('nums', '{ s += $1; if ($1 == $1 + 0) num++ } END { print s, num, NR }'),
    ('nums', '{ printf "%s -> %d %.3f %s\\n", $1, $1, $1, ($1 + 0 == $1) ? "num" : "str" }'),
    ('nums', '$1 > 2'),
    ('nums', '{ x = $1 + 0; print x, int(x), x % 2 }'),
    ('data.csv', 'BEGIN { FS = "," } { print NF, $1 }'),
    ('para.txt', 'BEGIN { RS = ""; FS = "\\n" } { print NR ": " $1 " (" NF " lines)" }'),
    ('test.data', '{ for (i = 1; i <= NF; i++) if ($i ~ /^[0-9]+$/) s += $i } END { print s }'),
    ('test.data', 'NR % 10 == 0 { print NR, $1 }'),
    ('test.data', '{ u[$1]++ } END { for (k in u) n++; print n }'),
    ('test.data', '{ line = $0; while (sub(/[0-9]/, "#", line)) c++ } END { print c }'),
]
for fx, p in REAL:
    add('realistic', [p, fx], fixtures=[fx])
    add('realistic', ['-f', 'prog.awk', fx], files={'prog.awk': p + '\n'}, fixtures=[fx])

# longer programs
LONG = [
    r'''
# word frequency report, sorted by count then word, with a pipe to sort
{ for (i = 1; i <= NF; i++) { w = tolower($i); gsub(/[^a-z0-9]+/, "", w); if (w) n[w]++ } }
END { for (w in n) printf "%5d %s\n", n[w], w | "sort -k1,1nr -k2"; close("sort -k1,1nr -k2"); print "distinct:", length(n) }
''',
    r'''
# simple calculator: evaluates lines like "3 + 4 * 2"
function tok() { while (pos <= length(s) && substr(s, pos, 1) == " ") pos++; return substr(s, pos, 1) }
function num(   v, c) { c = tok(); if (c == "(") { pos++; v = expr(); pos++; return v }
    v = ""; while (pos <= length(s) && substr(s, pos, 1) ~ /[0-9.]/) { v = v substr(s, pos, 1); pos++ } return v + 0 }
function term(   v, c) { v = num(); while ((c = tok()) == "*" || c == "/") { pos++; if (c == "*") v *= num(); else v /= num() } return v }
function expr(   v, c) { v = term(); while ((c = tok()) == "+" || c == "-") { pos++; if (c == "+") v += term(); else v -= term() } return v }
{ s = $0; pos = 1; print $0 " = " expr() }
''',
    r'''
# transpose a matrix
{ for (i = 1; i <= NF; i++) m[NR, i] = $i; if (NF > maxnf) maxnf = NF }
END { for (i = 1; i <= maxnf; i++) { row = ""; for (j = 1; j <= NR; j++) row = row (j > 1 ? " " : "") m[j, i]; print row } }
''',
    r'''
# group by first field, report sums and counts, formatted
NF >= 2 { sum[$1] += $2; cnt[$1]++; if (!($1 in first)) { first[$1] = NR; order[++k] = $1 } }
END { for (i = 1; i <= k; i++) { g = order[i]; printf "%-6s n=%d sum=%g mean=%.4g\n", g, cnt[g], sum[g], sum[g] / cnt[g] } }
''',
    r'''
# state machine: extract blocks between BEGIN_BLOCK and END_BLOCK
/^BEGIN_BLOCK/ { inside = 1; name = $2; next }
/^END_BLOCK/ { inside = 0; printf "%s: %d lines\n", name, lines[name]; next }
inside { lines[name]++; body[name] = body[name] $0 ";" }
END { for (n in body) total += length(body[n]); print "total chars", total }
''',
    r'''
# roman numerals both ways
function toroman(n,   r, i, v, s) { split("1000 900 500 400 100 90 50 40 10 9 5 4 1", v, " "); split("M CM D CD C XC L XL X IX V IV I", s, " ")
    r = ""; for (i = 1; i <= 13; i++) while (n >= v[i]) { r = r s[i]; n -= v[i] } return r }
function fromroman(r,   t, i, c, nx, val) { val["I"]=1; val["V"]=5; val["X"]=10; val["L"]=50; val["C"]=100; val["D"]=500; val["M"]=1000
    t = 0; for (i = 1; i <= length(r); i++) { c = val[substr(r, i, 1)]; nx = val[substr(r, i + 1, 1)]; t += (c < nx) ? -c : c } return t }
{ for (i = 1; i <= NF; i++) if ($i ~ /^[0-9]+$/) printf "%s=%s ", $i, toroman($i); else printf "%s=%d ", $i, fromroman(toupper($i)); print "" }
''',
    r'''
# fixed width report with getline from a second file
BEGIN { while ((getline line < "prices") > 0) { split(line, p, ":"); price[p[1]] = p[2] } close("prices") }
{ item = $1; qty = $2; if (!(item in price)) { printf "%-10s %5s unknown item\n", item, qty; next }
  cost = qty * price[item]; tot += cost; printf "%-10s %5d x %8.2f = %10.2f\n", item, qty, price[item], cost }
END { printf "%-10s %28.2f\n", "TOTAL", tot }
''',
    r'''
# join lines ending in backslash, then number them
/\\$/ { sub(/\\$/, ""); buf = buf $0; next }
{ print ++n ": " buf $0; buf = "" }
END { if (buf != "") print ++n ": " buf "(unterminated)" }
''',
    r'''
# histogram
{ for (i = 1; i <= NF; i++) if ($i ~ /^-?[0-9]+(\.[0-9]+)?$/) { b = int($i / 10); h[b]++; if (b > mx) mx = b; if (b < mn) mn = b } }
END { for (b = mn; b <= mx; b++) { printf "%4d-%-4d|", b * 10, b * 10 + 9; for (j = 0; j < h[b]; j++) printf "*"; print "" } }
''',
    r'''
# uniq -c clone and field-preserving dedupe
$0 != prev { if (NR > 1) printf "%7d %s\n", c, prev; prev = $0; c = 0 } { c++ }
END { if (NR) printf "%7d %s\n", c, prev }
''',
]
INPUTS_LONG = {
    0: lambda: FIX['words.txt'] + data_text(8),
    1: lambda: '3 + 4 * 2\n(1 + 2) * (3 + 4)\n10 / 4 - 1\n2 * 3.5 + 0.25\n7\n((2))\n',
    2: lambda: '1 2 3\n4 5 6\n7 8\n9\n',
    3: lambda: data_text(10) + 'a 1\nb 2\na 3\nc 4.5\nb -1\n',
    4: lambda: 'x\nBEGIN_BLOCK one\nl1\nl2\nEND_BLOCK\nmid\nBEGIN_BLOCK two\nonly\nEND_BLOCK\nBEGIN_BLOCK one\nagain\nEND_BLOCK\n',
    5: lambda: '1 4 9 14 40 90 400 1994 2024 3999\nmcmxciv xiv iv MMXXIV\n',
    6: lambda: 'apple 3\npear 10\nkiwi 2\nmango 1\napple 1\n',
    7: lambda: 'one \\\ntwo\nthree\nfour \\\nfive \\\nsix\nseven \\\n',
    8: lambda: data_text(10) + '5 15 25 33 -4 99 100 7.5\n',
    9: lambda: 'a\na\nb\nb\nb\na\n\n\nc\n',
}
for i, p in enumerate(LONG):
    for _ in range(3):
        add('realistic', ['-f', 'prog.awk'], stdin=INPUTS_LONG[i](), files={'prog.awk': p.lstrip('\n'),
                                                                           'prices': 'apple:0.5\npear:0.25\nkiwi:1.10\nmango:2\n'})


# ================================================================ 4. random programs
VARS = ['x', 'y', 's', 'n']
FIELDS = ['$1', '$2', '$3', '$NF', '$0', 'NF', 'NR', '$(NF-1)']


def rexpr(d=0):
    k = R.random()
    if d > 2 or k < 0.3:
        return R.choice(FIELDS + VARS + ['1', '0', '2.5', '"a"', '"10"', '""', '-1', '1e3', '"x y"', 'a[$1]'])
    if k < 0.55:
        return '(%s %s %s)' % (rexpr(d + 1), R.choice(['+', '-', '*', '+', '-', '*', '^', '<', '>', '==', '!=', '&&', '||', '', '', '<=', '>=']) if R.random() < 0.95 else R.choice(['/', '%']),
                               rexpr(d + 1))
    if k < 0.75:
        f = R.choice(['length(@)', 'substr(@, 2)', 'substr(@, 1, 3)', 'index(@, "a")', 'toupper(@)', 'int(@)',
                      'sprintf("%5.2f", @)', 'sprintf("%d|%s", @, @)', 'split(@, arr)', '(@ ~ /[0-9]/)', '!@', '-@',
                      '(@ "")', '(@ + 0)', 'match(@, /[a-z]+/)'])
        while '@' in f:
            f = f.replace('@', rexpr(d + 1), 1)
        return f
    if k < 0.9:
        return '(%s ? %s : %s)' % (rexpr(d + 1), rexpr(d + 1), rexpr(d + 1))
    return '(%s %s %s)' % (R.choice(VARS), R.choice(['=', '+=', '-=', '*=']), rexpr(d + 1))


def rstmt(d=0):
    k = R.random()
    if d > 1 or k < 0.35:
        lv = R.choice(VARS + ['$2', '$1', 'a[$1]', 'a[NR]'])
        t = R.choice(['print @', 'print @, @', 'printf "%s:%s\\n", @, @', 'LV = @', 'a[@] = @', 'n += @',
                      'gsub(/[aeiou]/, "_", LV)', 'sub(/^./, "<&>", LV)', 'LV = LV @'])
        t = t.replace('LV', lv)
        while '@' in t:
            t = t.replace('@', rexpr(d + 1), 1)
        return t
    if k < 0.55:
        return 'if (%s) { %s } else { %s }' % (rexpr(), rstmt(d + 1), rstmt(d + 1))
    if k < 0.7:
        return 'for (i = 1; i <= NF; i++) { %s }' % rstmt(d + 1)
    if k < 0.8:
        return 'for (k in a) { %s }' % rstmt(d + 1).replace('print', 'cnt++; print') if False else 'for (k in a) cnt++'
    if k < 0.9:
        return '$%d = %s' % (R.randint(1, 5), rexpr())
    return 'NF = %d' % R.randint(0, 4)


def rprog():
    parts = []
    if R.random() < 0.4:
        parts.append('BEGIN { %s }' % R.choice(['OFS = "-"', 'x = 1', 's = "start"', 'CONVFMT = "%.2g"', 'OFMT = "%.3f"', 'FS = ","']))
    for _ in range(R.randint(1, 3)):
        pat = R.choice(['', 'NR > 1 ', '/a/ ', '$1 ', 'NF > 2 ', '%s ' % rexpr(1), '!/^$/ '])
        parts.append('%s{ %s }' % (pat, '; '.join(rstmt() for _ in range(R.randint(1, 3)))))
    parts.append('END { %s }' % R.choice(['print NR, x, y, s, n', 'print length(a), cnt + 0', 'printf "%d %s\\n", n, s',
                                          'for (k in a) t += length(k); print t + 0', 'print $0, NF']))
    return ' '.join(parts)


for _ in range(320):
    add('random', [rprog()], stdin=data_text(R.randint(1, 15)))


# ================================================================ 5. extra cases written with an LLM
# extra_cases.json holds programs Sonnet wrote to cover what the cases above miss (UTF-8
# text, escapes, printf and regex corner cases, the command line, longer programs). As in
# cases.json, args are text (passed to awk as UTF-8) and stdin and file contents are
# latin-1 strings holding the raw bytes.
EXTRA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extra_cases.json')
GROUPS_EXTRA = {'utf8', 'escapes', 'printf', 'regex', 'cli', 'programs', 'getline_io'}
if os.path.exists(EXTRA):
    with open(EXTRA, encoding='utf-8') as f:
        for c in json.load(f):
            if c.get('group') not in GROUPS_EXTRA or not isinstance(c.get('args'), list):
                continue
            add(c['group'], c['args'], stdin=c.get('stdin', ''), files=c.get('files') or {},
                fixtures=[x for x in c.get('fixtures', []) if x in FIX])


# ================================================================ documentation filter
# As in ProgramBench (Sec. 2.2), every case may only use behavior that the documentation
# the agent receives (the manual page and instruction.md) surfaces. Drop cases that use an
# option the manual does not list (--version is named in the instruction), the -F t
# shorthand for a tab, or the undocumented ** operator.
DOC_OPTIONS = {'--csv', '--version'}


def undocumented(case):
    args, i, progs = case['args'], 0, []
    while i < len(args) and args[i].startswith('-') and args[i] != '-':
        a = args[i]
        if a in ('-f', '-v', '-F'):
            if a == '-F' and i + 1 < len(args) and args[i + 1] == 't':
                return '-F t'
            if a == '-f' and i + 1 < len(args):
                progs.append(case['files'].get(args[i + 1], ''))
            i += 2
            continue
        if a[:2] in ('-f', '-v', '-F') and not a.startswith('--'):
            if a == '-Ft':
                return '-F t'
            if a[:2] == '-f':
                progs.append(case['files'].get(a[2:], ''))
            i += 1
            continue
        if a not in DOC_OPTIONS:
            return 'option ' + a
        i += 1
    if not progs and i < len(args):
        progs.append(args[i])
    if any('**' in t for t in progs):
        return '** operator'
    return None


# ================================================================ run
def run(case, tmp):
    for name in case['fixtures']:
        with open(os.path.join(tmp, name), 'wb') as f:
            f.write(FIX[name].encode('latin-1'))
    for name, content in case['files'].items():
        with open(os.path.join(tmp, name), 'wb') as f:
            f.write(content.encode('latin-1'))
    env = {'PATH': '/usr/local/bin:/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': '/root', 'AWKTEST': 'set'}
    try:
        p = subprocess.run(['awk'] + case['args'], executable=AWK, input=case['stdin'].encode('latin-1'), cwd=tmp,
                           env=env, capture_output=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return None
    inputs = set(case['fixtures']) | set(case['files'])
    out = {}
    for name in sorted(os.listdir(tmp)):
        path = os.path.join(tmp, name)
        with open(path, 'rb') as f:
            data = f.read().decode('latin-1')
        if name in inputs and data == (FIX.get(name) if name in case['fixtures'] else case['files'][name]):
            continue
        out[name] = data
    return p.stdout.decode('latin-1'), p.stderr.decode('latin-1'), p.returncode, out


def main():
    kept, dropped = [], 0
    counters = {}
    undoc = {}
    for case in CASES:
        why = undocumented(case)
        if why:
            undoc[why] = undoc.get(why, 0) + 1
            continue
        res = []
        for _ in range(2):
            tmp = tempfile.mkdtemp()
            try:
                res.append(run(case, tmp))
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        if res[0] is None or res[0] != res[1] or len(res[0][0]) > 200000 or res[0][2] < 0:
            dropped += 1
            continue
        counters[case['group']] = counters.get(case['group'], 0) + 1
        stdout, stderr, code, files = res[0]
        kept.append({'id': '%s-%03d' % (case['group'], counters[case['group']]), **case,
                     'expected_stdout': stdout, 'expected_stderr': stderr, 'expected_code': code,
                     'expected_files': files})
    sys.stderr.write('kept %d cases, dropped %d; %r\n' % (len(kept), dropped, counters))
    sys.stderr.write('dropped as undocumented: %r\n' % undoc)
    json.dump({'fixtures': FIX, 'cases': kept}, sys.stdout, indent=0)


if __name__ == '__main__':
    main()
