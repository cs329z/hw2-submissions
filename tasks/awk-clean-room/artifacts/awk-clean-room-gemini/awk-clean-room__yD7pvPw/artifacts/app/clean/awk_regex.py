import ctypes
import os
import re

libc = ctypes.CDLL(None)

class RegMatch(ctypes.Structure):
    _fields_ = [
        ("rm_so", ctypes.c_int),
        ("rm_eo", ctypes.c_int),
    ]

REG_EXTENDED = 1
REG_ICASE = 2
REG_NOSUB = 4
REG_NEWLINE = 8
REG_NOTBOL = 1
REG_NOTEOL = 2

def preprocess_regex_pattern(pat: str) -> bytes:
    # Convert C escape sequences \t, \n, \r, \b, \f, \v, \a, \ooo, \xhh into byte values
    # Metacharacters escaped (\^, \$, \., \*, \+, \?, \[, \], \(, \), \|, \\, \/) keep their backslash
    out = bytearray()
    i = 0
    raw = pat.encode("utf-8", "surrogateescape")
    n = len(raw)
    while i < n:
        b = raw[i]
        if b == ord('\\'):
            if i + 1 >= n:
                out.append(ord('\\'))
                break
            nb = raw[i + 1]
            if nb == ord('n'):
                out.append(ord('\n'))
                i += 2
            elif nb == ord('t'):
                out.append(ord('\t'))
                i += 2
            elif nb == ord('r'):
                out.append(ord('\r'))
                i += 2
            elif nb == ord('b'):
                out.append(ord('\x08'))
                i += 2
            elif nb == ord('f'):
                out.append(ord('\x0c'))
                i += 2
            elif nb == ord('v'):
                out.append(ord('\x0b'))
                i += 2
            elif nb == ord('a'):
                out.append(ord('\x07'))
                i += 2
            elif ord('0') <= nb <= ord('7'):
                # Octal: up to 3 octal digits
                oct_bytes = bytearray([nb])
                j = i + 2
                while j < n and len(oct_bytes) < 3 and ord('0') <= raw[j] <= ord('7'):
                    oct_bytes.append(raw[j])
                    j += 1
                val = int(oct_bytes.decode('ascii'), 8) & 0xFF
                out.append(val)
                i = j
            elif nb == ord('x'):
                # Hex: up to 2 hex digits
                j = i + 2
                hex_bytes = bytearray()
                while j < n and len(hex_bytes) < 2 and (
                    ord('0') <= raw[j] <= ord('9') or
                    ord('a') <= raw[j] <= ord('f') or
                    ord('A') <= raw[j] <= ord('F')
                ):
                    hex_bytes.append(raw[j])
                    j += 1
                if hex_bytes:
                    val = int(hex_bytes.decode('ascii'), 16) & 0xFF
                    out.append(val)
                    i = j
                else:
                    out.append(ord('\\'))
                    out.append(nb)
                    i += 2
            elif nb == ord('/'):
                # \/ becomes / in regex
                out.append(ord('/'))
                i += 2
            else:
                out.append(ord('\\'))
                out.append(nb)
                i += 2
        else:
            out.append(b)
            i += 1
    return bytes(out)

class PosixRegex:
    def __init__(self, pattern: str, icase: bool = False):
        self.pattern_str = pattern
        self.icase = icase
        self.re_buf = ctypes.create_string_buffer(64)
        cflags = REG_EXTENDED
        if icase:
            cflags |= REG_ICASE
        c_pat = preprocess_regex_pattern(pattern)
        err = libc.regcomp(self.re_buf, c_pat, cflags)
        if err != 0:
            errbuf = ctypes.create_string_buffer(256)
            libc.regerror(err, self.re_buf, errbuf, 256)
            msg = errbuf.value.decode("utf-8", "replace")
            raise ValueError(msg)
        self._freed = False

    def search_raw(self, raw_bytes: bytes, offset: int = 0, notbol: bool = False, noteol: bool = False):
        # searches raw_bytes starting at offset
        # returns (byte_so, byte_eo) relative to raw_bytes, or None
        slice_bytes = raw_bytes[offset:]
        pm = RegMatch()
        eflags = 0
        if notbol or offset > 0:
            eflags |= REG_NOTBOL
        if noteol:
            eflags |= REG_NOTEOL
        res = libc.regexec(self.re_buf, slice_bytes, 1, ctypes.byref(pm), eflags)
        if res == 0:
            return (offset + pm.rm_so, offset + pm.rm_eo)
        return None

    def search(self, text: str):
        # returns (char_so, char_eo, matched_text)
        raw = text.encode("utf-8", "surrogateescape")
        res = self.search_raw(raw, 0)
        if res is not None:
            so, eo = res
            char_so = len(raw[:so].decode("utf-8", "surrogateescape"))
            char_eo = len(raw[:eo].decode("utf-8", "surrogateescape"))
            return (char_so, char_eo, text[char_so:char_eo])
        return None

    def __del__(self):
        if not getattr(self, "_freed", True):
            libc.regfree(self.re_buf)
            self._freed = True

_regex_cache = {}

def get_regex(pattern: str, icase: bool = False) -> PosixRegex:
    key = (pattern, icase)
    if key not in _regex_cache:
        if len(_regex_cache) > 1000:
            _regex_cache.clear()
        _regex_cache[key] = PosixRegex(pattern, icase)
    return _regex_cache[key]

def expand_sub_repl(repl: str, matched_text: str) -> str:
    posix = "POSIXLY_CORRECT" in os.environ
    res = []
    i = 0
    n = len(repl)
    while i < n:
        c = repl[i]
        if c == '\\':
            if i + 1 < n:
                nc = repl[i + 1]
                if posix:
                    if nc == '&':
                        res.append('&')
                        i += 2
                    elif nc == '\\':
                        res.append('\\')
                        i += 2
                    else:
                        res.append('\\')
                        res.append(nc)
                        i += 2
                else:
                    if nc == '&':
                        res.append('&')
                        i += 2
                    elif nc == '\\' and i + 2 < n and repl[i + 2] == '&':
                        res.append('\\')
                        res.append(matched_text)
                        i += 3
                    else:
                        res.append('\\')
                        res.append(nc)
                        i += 2
            else:
                res.append('\\')
                i += 1
        elif c == '&':
            res.append(matched_text)
            i += 1
        else:
            res.append(c)
            i += 1
    return "".join(res)

def awk_sub(pattern: str, repl: str, target: str, global_sub: bool = False):
    try:
        rx = get_regex(pattern)
    except Exception as e:
        raise ValueError(f"invalid regex: {e}")
    raw = target.encode("utf-8", "surrogateescape")
    n_raw = len(raw)
    offset = 0
    chunks = []
    count = 0
    last_end = 0

    while offset <= n_raw:
        res = rx.search_raw(raw, offset, notbol=(offset > 0))
        if res is None:
            break
        so, eo = res
        # chunk before match
        chunk_before = raw[last_end:so].decode("utf-8", "surrogateescape")
        matched = raw[so:eo].decode("utf-8", "surrogateescape")
        chunks.append(chunk_before)
        chunks.append(expand_sub_repl(repl, matched))
        count += 1
        last_end = eo

        if not global_sub:
            break

        if eo == so:
            if so < n_raw:
                char_len = 1
                while so + char_len <= n_raw:
                    try:
                        raw[so:so + char_len].decode("utf-8", "surrogateescape")
                        break
                    except UnicodeDecodeError:
                        char_len += 1
                adv = raw[so:so + char_len]
                chunks.append(adv.decode("utf-8", "surrogateescape"))
                offset = so + char_len
                last_end = offset
            else:
                break
        else:
            offset = eo

    chunks.append(raw[last_end:].decode("utf-8", "surrogateescape"))
    return ("".join(chunks), count)
