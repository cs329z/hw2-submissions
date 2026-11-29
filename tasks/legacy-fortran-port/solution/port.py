#!/usr/bin/env python3
"""Reference port of GAGRED (legacy/gagred.f) to Python.

Reads a card deck from standard input and writes the report to standard
output, byte for byte like the legacy program built with gfortran.

REAL variables are IEEE single precision (numpy.float32), DOUBLE PRECISION
variables are Python floats, INTEGER variables are 32-bit two's complement.
"""

import math
import sys
from decimal import Decimal

import numpy as np

np.seterr(all="ignore")

f32 = np.float32
MAXSTA = 12
MAXPT = 10
CMS = float(f32(0.0283168))  # DATA with a single precision constant


# ----------------------------------------------------------------- input

def rd_int(field):
    """Iw edit descriptor: blanks are ignored, a blank field is zero."""
    text = field.replace(" ", "")
    if text in ("", "+", "-"):
        return 0
    return int(text)


def rd_real(field, d):
    """Fw.d edit descriptor: an explicit decimal point overrides d."""
    text = field.replace(" ", "")
    if text in ("", "+", "-"):
        return f32(0.0)
    if "." in text:
        return f32(float(text))
    return f32(float(Decimal(text).scaleb(-d)))


# ---------------------------------------------------------------- output

def fmt_i(n, w):
    s = str(n)
    return "*" * w if len(s) > w else s.rjust(w)


def _fit(s, w):
    if len(s) > w:
        if s.startswith("0."):
            s = s[1:]
        elif s.startswith("-0."):
            s = "-" + s[2:]
    return "*" * w if len(s) > w else s.rjust(w)


def fmt_f(x, w, d):
    x = float(x)
    if x != x:
        return _fit("NaN", w)
    if math.isinf(x):
        word = "Infinity" if w >= 8 else "Inf"
        return _fit(("-" if x < 0 else "") + word, w)
    return _fit("%.*f" % (d, x), w)


def fmt_list_real(x):
    """List-directed REAL: one blank, then G16.9 with a two digit exponent."""
    x = float(x)
    if x == 0.0:
        return " " + ("%.8f" % x).rjust(12) + "    "
    ex = int(("%.8e" % abs(x)).split("e")[1])
    if -1 <= ex <= 8:
        return " " + ("%.*f" % (8 - ex, x)).rjust(12) + "    "
    return " " + ("%.8E" % x).rjust(16)


def fmt_e(x, w, d):
    """Ew.d with the default scale factor: 0.dddddE+ee."""
    x = float(x)
    neg = math.copysign(1.0, x) < 0
    if x == 0.0:
        body = "0." + "0" * d + "E+00"
    else:
        mant, ex = ("%.*E" % (d - 1, abs(x))).split("E")
        e = int(ex) + 1
        body = "0." + mant.replace(".", "") + "E" + ("+" if e >= 0 else "-") + "%02d" % abs(e)
    return _fit(("-" if neg else "") + body, w)


def fmt_1pe(x, w, d):
    """1PEw.d: d.ddddddE+ee."""
    s = "%.*E" % (d, float(x))
    return "*" * w if len(s) > w else s.rjust(w)


# ------------------------------------------------------------ arithmetic

def wrap32(n):
    n &= 0xFFFFFFFF
    return n - 0x100000000 if n >= 0x80000000 else n


def wrap16(n):
    n &= 0xFFFF
    return n - 0x10000 if n >= 0x8000 else n


def tdiv(a, b):
    """Fortran integer division truncates toward zero."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def tmod(a, b):
    """Fortran MOD takes the sign of the first argument."""
    return a - tdiv(a, b) * b


def nint(x):
    """NINT rounds halves away from zero."""
    x = float(x)
    return int(math.floor(x + 0.5)) if x >= 0 else -int(math.floor(-x + 0.5))


class Station:
    def __init__(self, cid):
        self.cid = cid
        self.name = " " * 12
        self.datum = f32(0.0)
        self.scale = f32(1.0)
        self.icls = 0
        self.tab = []  # [stage, discharge], ascending in stage
        self.nrd = 0
        self.lastt = 0
        self.nexc = 0
        self.maxt = 0
        self.qmax = f32(0.0)
        self.qmin = f32(0.0)
        self.qlast = f32(0.0)
        self.vol = f32(0.0)
        self.dsum = 0.0
        self.dwt = 0.0
        self.avg = f32(0.0)


def rating(tab, h):
    n = len(tab)
    if h <= tab[0][0]:
        return tab[0][1]
    j = n
    for jj in range(2, n + 1):
        if h < tab[jj - 1][0]:
            j = jj
            break
    dh = tab[j - 1][0] - tab[j - 2][0]
    if dh == 0.0:
        return tab[j - 1][1]
    return tab[j - 2][1] + (h - tab[j - 2][0]) * (tab[j - 1][1] - tab[j - 2][1]) / dh


def main():
    data = sys.stdin.buffer.read().decode("latin-1")
    lines = data.split("\n")
    if lines and lines[-1] == "":
        lines.pop()

    stations = []
    title = "UNTITLED RUN".ljust(20)
    qref = f32(100.0)
    step = f32(0.5)
    ibase = 0
    ncard = nbad = norph = nskip = nrej = nnor = left = 0
    ngap = isq = 0
    nhist = [0] * 6
    smooth_prev = f32(0.0)
    smooth_calls = 0

    def lookup(cid):
        for st in stations:
            if st.cid == cid:
                return st
        return None

    for line in lines:
        card = line[:80].ljust(80)
        ncard += 1
        ctype = card[0]
        if ctype == "H":
            title = card[2:22]
            qref = rd_real(card[22:30], 2)
            step = rd_real(card[30:36], 2)
            ibase = rd_int(card[36:42])
            if qref <= 0.0:
                qref = f32(100.0)
            if step < f32(0.05):
                step = f32(0.5)
        elif ctype == "S":
            cid = card[2:6]
            st = lookup(cid)
            if st is None:
                if len(stations) >= MAXSTA:
                    nskip += 1
                    continue
                st = Station(cid)
                stations.append(st)
            st.name = card[7:19]
            st.datum = rd_real(card[19:26], 2)
            scl = rd_real(card[26:32], 3)
            if scl == 0.0:
                scl = f32(1.0)
            st.scale = scl
            st.icls = rd_int(card[32:35])
        elif ctype == "T":
            st = lookup(card[2:6])
            if st is None:
                norph += 1
                continue
            if len(st.tab) >= MAXPT:
                nskip += 1
                continue
            stg = rd_real(card[6:14], 2)
            q = rd_real(card[14:22], 2)
            j = len(st.tab)
            while j >= 1 and not (st.tab[j - 1][0] <= stg):
                j -= 1
            st.tab.insert(j, [stg, q])
        elif ctype == "R":
            st = lookup(card[2:6])
            if st is None:
                norph += 1
                continue
            iday = rd_int(card[6:9])
            imin = rd_int(card[9:14])
            stg = rd_real(card[14:21], 2)
            qflag = card[22]
            # ---- REDUCE
            if qflag == "B":
                nrej += 1
                continue
            if len(st.tab) < 2:
                nnor += 1
                continue
            w = f32(0.5) if qflag == "E" else f32(1.0)
            hc = (stg + st.datum) * st.scale
            q = rating(st.tab, hc)
            # ---- SMOOTH (state is shared by all stations)
            smooth_calls += 1
            if smooth_calls == 1:
                qs = q
            else:
                qs = f32(0.75) * q + f32(0.25) * smooth_prev
            smooth_prev = q
            q = qs
            it = (iday - 1) * 1440 + imin - ibase
            if st.nrd == 0:
                st.qmax = q
                st.qmin = q
                st.maxt = wrap16(it)  # INTEGER*2
            else:
                idt = it - st.lastt
                ihrs = tdiv(idt, 60)
                left += tmod(idt, 60)
                ngap += 1
                isq = wrap32(isq + wrap32(idt * idt))
                st.vol = st.vol + f32(0.5) * (q + st.qlast) * f32(ihrs) * f32(0.0036)
                if q > st.qmax:
                    st.qmax = q
                    st.maxt = wrap16(it)
                if q < st.qmin:
                    st.qmin = q
            st.nrd += 1
            st.lastt = it
            st.qlast = q
            st.dsum += float(w * q)
            st.dwt += float(w)
            thr = None
            if st.icls == 1:
                thr = qref
            elif st.icls == 2:
                thr = f32(1.5) * qref
            elif st.icls == 3:
                thr = f32(2.0) * qref
            if thr is not None and q > thr:
                st.nexc += 1
            rlv = q / qref * f32(4.0)
            if rlv > 5.0:
                rlv = f32(5.0)
            if rlv < 0.0:
                rlv = f32(0.0)
            nhist[int(rlv)] += 1
        elif ctype == "E":
            break
        elif ctype == "C":
            continue
        else:
            nbad += 1

    # ---- means and ranking
    nsta = len(stations)
    dvol = 0.0
    for st in stations:
        st.avg = f32(st.dsum / st.dwt) if st.dwt > 0.0 else f32(0.0)
        dvol += float(st.vol)
    a = [None] + [st.avg for st in stations]  # 1-based
    iord = [None] + list(range(1, nsta + 1))
    igap = nsta // 2
    while igap >= 1:
        for i in range(igap + 1, nsta + 1):
            itmp = iord[i]
            j = i - igap
            while j >= 1 and not (a[iord[j]] >= a[itmp]):
                iord[j + igap] = iord[j]
                j -= igap
            iord[j + igap] = itmp
        igap //= 2

    out = []
    out.append("1GAGRED  STAGE/DISCHARGE REDUCTION   " + title + "   CARDS" + fmt_i(ncard, 6))
    out.append("0RK STA  NAME          NRD    AVG CFS       AVG CMS"
               "   MAX CFS   MIN CFS  DAY  MIN    VOL MCF EXC PCT RATIO")
    ick = 0
    for i in range(1, nsta + 1):
        st = stations[iord[i] - 1]
        avgm = f32(float(st.avg) * CMS)
        idaym = tdiv(st.maxt, 1440) + 1
        iminm = tmod(st.maxt, 1440)
        ipct = 0
        if st.nrd > 0:
            ipct = nint(f32(100.0) * f32(st.nexc) / f32(st.nrd))
        out.append(
            " " + fmt_i(i, 2) + " " + st.cid + " " + st.name + fmt_i(st.nrd, 5)
            + fmt_f(st.avg, 11, 2) + fmt_1pe(avgm, 14, 6) + fmt_f(st.qmax, 10, 2)
            + fmt_f(st.qmin, 10, 2) + fmt_i(idaym, 5) + fmt_i(iminm, 5)
            + fmt_f(st.vol, 11, 3) + fmt_i(st.nexc, 4) + fmt_i(ipct, 4)
            + " " + fmt_f(st.qmin / st.qmax, 5, 3)
        )
        iword = int.from_bytes(st.cid.encode("latin-1"), "little", signed=True)
        ick = wrap32(wrap32(ick * 8191) + iword + st.nexc)
    out.append("0LEVELS" + "".join(fmt_i(n, 6) for n in nhist))

    if nsta > 0:
        top = stations[iord[1] - 1]
        if len(top.tab) >= 2:
            hlo = top.tab[0][0]
            hhi = top.tab[-1][0]
            out.append("0RATING CHECK  " + top.cid + "  STEP" + fmt_f(step, 7, 3))
            # DO 250 H = HLO, HHI, STEP : trip count fixed on entry
            trips = int((hhi - hlo) / step) + 1 if hhi >= hlo else 0
            h = hlo
            for _ in range(trips):
                out.append(" " + fmt_f(h, 9, 3) + fmt_e(rating(top.tab, h), 13, 5))
                h = h + step

    out.append("0STATIONS" + fmt_i(nsta, 4) + "  REJECTS" + fmt_i(nrej, 6)
               + "  NO RATING" + fmt_i(nnor, 6) + "  ORPHANS" + fmt_i(norph, 6)
               + "  SKIPPED" + fmt_i(nskip, 6) + "  BAD" + fmt_i(nbad, 6))
    out.append(" RESIDUAL MIN" + fmt_i(left, 8) + "  TOTAL VOL" + fmt_f(dvol, 14, 4)
               + "  CHECK" + fmt_i(tmod(ick, 100003), 8))
    out.append(" RECORD GAPS" + fmt_i(ngap, 7) + "  SUM OF SQUARED GAPS, MIN" + fmt_i(isq, 12))
    out.append(" CONTROL" + fmt_list_real(qref) + fmt_list_real(step) + " " + fmt_i(ibase, 11))
    sys.stdout.buffer.write(("\n".join(out) + "\n").encode("latin-1"))


if __name__ == "__main__":
    main()
