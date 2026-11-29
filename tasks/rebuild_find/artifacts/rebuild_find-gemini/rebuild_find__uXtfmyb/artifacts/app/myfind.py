#!/usr/bin/env python3
import sys
import os
import stat
import time
import errno
import re
import subprocess
import ctypes

# Bindings to libc for exact fnmatch and printf formatting
libc = ctypes.CDLL(None)
fnmatch_c = libc.fnmatch
fnmatch_c.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
fnmatch_c.restype = ctypes.c_int
FNM_CASEFOLD = 16

snprintf_c = libc.snprintf

def c_format_str(fmt_bytes, val_bytes):
    req = snprintf_c(None, 0, fmt_bytes, val_bytes)
    buf = ctypes.create_string_buffer(req + 1)
    snprintf_c(buf, req + 1, fmt_bytes, val_bytes)
    return buf.value

def c_format_int(fmt_bytes, val_int):
    req = snprintf_c(None, 0, fmt_bytes, ctypes.c_int(val_int))
    buf = ctypes.create_string_buffer(req + 1)
    snprintf_c(buf, req + 1, fmt_bytes, ctypes.c_int(val_int))
    return buf.value

def c_format_uint(fmt_bytes, val_uint):
    req = snprintf_c(None, 0, fmt_bytes, ctypes.c_uint(val_uint))
    buf = ctypes.create_string_buffer(req + 1)
    snprintf_c(buf, req + 1, fmt_bytes, ctypes.c_uint(val_uint))
    return buf.value


def compute_hf(p):
    if set(p) == {ord(b'/')}:
        return b'/' * (len(p) - 1), b'/'
    if p in (b'.', b'..'):
        return b'.', p
    has_slash = p.endswith(b'/')
    clean = p.rstrip(b'/')
    slash_idx = clean.rfind(b'/')
    if slash_idx == -1:
        dirname = b''
        basename = clean
    elif slash_idx == 0:
        dirname = b'/'
        basename = clean[1:]
    else:
        dirname = clean[:slash_idx]
        basename = clean[slash_idx+1:]

    if dirname == b'/':
        h = b''
    elif dirname == b'':
        h = b'.'
    else:
        h = dirname

    f = basename + (b'/' if has_slash else b'')
    return h, f


def compute_P(path, start_point):
    if path == start_point:
        return b''
    if start_point.endswith(b'/'):
        return path[len(start_point):]
    else:
        return path[len(start_point) + 1:]


def get_type_char(mode):
    if stat.S_ISREG(mode):
        return b'f'
    elif stat.S_ISDIR(mode):
        return b'd'
    elif stat.S_ISLNK(mode):
        return b'l'
    elif stat.S_ISCHR(mode):
        return b'c'
    elif stat.S_ISBLK(mode):
        return b'b'
    elif stat.S_ISFIFO(mode):
        return b'p'
    elif stat.S_ISSOCK(mode):
        return b's'
    elif hasattr(stat, 'S_ISDOOR') and stat.S_ISDOOR(mode):
        return b'D'
    return b'U'


def get_Y_char(path, st):
    if not stat.S_ISLNK(st.st_mode):
        return get_type_char(st.st_mode)
    try:
        target_st = os.stat(path)
        return get_type_char(target_st.st_mode)
    except OSError as e:
        if e.errno == errno.ENOENT:
            return b'N'
        elif e.errno == errno.ELOOP:
            return b'L'
        else:
            return b'?'


class ExecutionContext:
    def __init__(self, follow_links, mindepth, maxdepth, depth_first):
        self.follow_links = follow_links
        self.mindepth = mindepth
        self.maxdepth = maxdepth
        self.depth_first = depth_first
        self.exit_status = 0
        self.pruned = False
        self.ancestors = set()
        self.exec_plus_batches = {}  # action -> list of paths

        # File-specific state populated during traversal
        self.path = b''
        self.start_point = b''
        self.depth = 0
        self.st = None

        # Cached computed properties for current file
        self._h = None
        self._f = None
        self._P = None
        self._sec = None
        self._nsec = None
        self._tm = None

    def reset_file(self, path, start_point, depth, st):
        self.path = path
        self.start_point = start_point
        self.depth = depth
        self.st = st
        self.pruned = False
        self._h = None
        self._f = None
        self._P = None
        self._sec = None
        self._nsec = None
        self._tm = None

    def get_h(self):
        if self._h is None:
            self._h, self._f = compute_hf(self.path)
        return self._h

    def get_f(self):
        if self._f is None:
            self._h, self._f = compute_hf(self.path)
        return self._f

    def get_P(self):
        if self._P is None:
            self._P = compute_P(self.path, self.start_point)
        return self._P

    def _ensure_time(self):
        if self._sec is None:
            self._sec = self.st.st_mtime_ns // 1_000_000_000
            self._nsec = self.st.st_mtime_ns % 1_000_000_000
            self._tm = time.localtime(self._sec)

    def get_directive_val(self, directive):
        if directive == b'p':
            return self.path
        elif directive == b'f':
            return self.get_f()
        elif directive == b'h':
            return self.get_h()
        elif directive == b'P':
            return self.get_P()
        elif directive == b'H':
            return self.start_point
        elif directive == b's':
            return str(self.st.st_size).encode('ascii')
        elif directive == b'M':
            return stat.filemode(self.st.st_mode).encode('ascii')
        elif directive == b'y':
            return get_type_char(self.st.st_mode)
        elif directive == b'Y':
            return get_Y_char(self.path, self.st)
        elif directive == b'l':
            if stat.S_ISLNK(self.st.st_mode):
                try:
                    return os.readlink(self.path)
                except OSError:
                    return b''
            return b''
        elif directive == b'T@':
            self._ensure_time()
            return f"{self._sec}.{self._nsec:09d}0".encode('ascii')
        elif directive.startswith(b'T'):
            self._ensure_time()
            k = directive[1:2].decode('ascii')
            if k == 'Y':
                return f"{self._tm.tm_year:04d}".encode('ascii')
            elif k == 'm':
                return f"{self._tm.tm_mon:02d}".encode('ascii')
            elif k == 'd':
                return f"{self._tm.tm_mday:02d}".encode('ascii')
            elif k == 'H':
                return f"{self._tm.tm_hour:02d}".encode('ascii')
            elif k == 'M':
                return f"{self._tm.tm_min:02d}".encode('ascii')
            elif k == 'S':
                return f"{self._tm.tm_sec:02d}.{self._nsec:09d}0".encode('ascii')
        return b''

    def flush_exec_plus(self):
        for action, batch in self.exec_plus_batches.items():
            if batch:
                cmd = action.base_cmd + batch
                res = subprocess.run(cmd)
                if res.returncode != 0:
                    self.exit_status = 1
                batch.clear()

    def run_batch_if_full(self, action):
        batch = self.exec_plus_batches[action]
        if len(batch) >= 1000 or sum(len(x) for x in batch) >= 100000:
            cmd = action.base_cmd + batch
            res = subprocess.run(cmd)
            if res.returncode != 0:
                self.exit_status = 1
            batch.clear()


# AST Nodes
class AndNode:
    def __init__(self, left, right):
        self.left = left
        self.right = right

    def eval(self, ctx):
        if not self.left.eval(ctx):
            return False
        return self.right.eval(ctx)


class OrNode:
    def __init__(self, left, right):
        self.left = left
        self.right = right

    def eval(self, ctx):
        if self.left.eval(ctx):
            return True
        return self.right.eval(ctx)


class NotNode:
    def __init__(self, child):
        self.child = child

    def eval(self, ctx):
        return not self.child.eval(ctx)


class TrueTest:
    def eval(self, ctx):
        return True


class FalseTest:
    def eval(self, ctx):
        return False


class OptionNode:
    def eval(self, ctx):
        return True


class NamePathTest:
    def __init__(self, pattern, is_path, casefold):
        self.pattern = pattern
        self.is_path = is_path
        self.flags = FNM_CASEFOLD if casefold else 0

    def eval(self, ctx):
        if self.is_path:
            target = ctx.path
        else:
            target = ctx.get_f()
            if ctx.path.endswith(b'/'):
                target = target.rstrip(b'/')
        return fnmatch_c(self.pattern, target, self.flags) == 0


class TypeTest:
    def __init__(self, type_set):
        self.type_set = type_set

    def eval(self, ctx):
        t = get_type_char(ctx.st.st_mode)
        return t in self.type_set


class XTypeTest:
    def __init__(self, type_set):
        self.type_set = type_set

    def eval(self, ctx):
        if ctx.follow_links:
            try:
                lst = os.lstat(ctx.path)
            except OSError:
                lst = ctx.st
            if stat.S_ISLNK(lst.st_mode):
                t = b'l'
            else:
                t = get_type_char(ctx.st.st_mode)
        else:
            if not stat.S_ISLNK(ctx.st.st_mode):
                t = get_type_char(ctx.st.st_mode)
            else:
                try:
                    target_st = os.stat(ctx.path)
                    t = get_type_char(target_st.st_mode)
                except OSError as e:
                    if e.errno == errno.ELOOP:
                        sys.stderr.write(f"find: ‘{os.fsdecode(ctx.path)}’: Too many levels of symbolic links\n")
                        ctx.exit_status = 1
                        t = b'?'
                    elif e.errno == errno.ENOENT:
                        t = b'l'
                    else:
                        ctx.exit_status = 1
                        t = b'?'
        return t in self.type_set


class EmptyTest:
    def eval(self, ctx):
        mode = ctx.st.st_mode
        if stat.S_ISREG(mode):
            return ctx.st.st_size == 0
        elif stat.S_ISDIR(mode):
            try:
                return len(os.listdir(ctx.path)) == 0
            except OSError:
                return False
        return False


class SizeTest:
    def __init__(self, op, num, unit_size):
        self.op = op
        self.num = num
        self.unit_size = unit_size

    def eval(self, ctx):
        size = ctx.st.st_size
        units = 0 if size == 0 else (size + self.unit_size - 1) // self.unit_size
        if self.op == '+':
            return units > self.num
        elif self.op == '-':
            return units < self.num
        else:
            return units == self.num


class PermTest:
    def __init__(self, mode_type, mode_val):
        self.mode_type = mode_type
        self.mode_val = mode_val

    def eval(self, ctx):
        perm = ctx.st.st_mode & 0o7777
        if self.mode_type == '/':
            if self.mode_val == 0:
                return True
            return (perm & self.mode_val) != 0
        elif self.mode_type == '-':
            return (perm & self.mode_val) == self.mode_val
        else:
            return perm == self.mode_val


class NewerTest:
    def __init__(self, ref_mtime_ns):
        self.ref_mtime_ns = ref_mtime_ns

    def eval(self, ctx):
        return ctx.st.st_mtime_ns > self.ref_mtime_ns


class LinksTest:
    def __init__(self, op, num):
        self.op = op
        self.num = num

    def eval(self, ctx):
        nlink = ctx.st.st_nlink
        if self.op == '+':
            return nlink > self.num
        elif self.op == '-':
            return nlink < self.num
        else:
            return nlink == self.num


class PrintAction:
    def eval(self, ctx):
        sys.stdout.buffer.write(ctx.path + b'\n')
        return True


class Print0Action:
    def eval(self, ctx):
        sys.stdout.buffer.write(ctx.path + b'\0')
        return True


class PruneAction:
    def eval(self, ctx):
        ctx.pruned = True
        return True


class QuitAction:
    def eval(self, ctx):
        ctx.flush_exec_plus()
        sys.exit(ctx.exit_status)


class ExecAction:
    def __init__(self, cmd_template):
        self.cmd_template = cmd_template

    def eval(self, ctx):
        cmd = [arg.replace(b'{}', ctx.path) for arg in self.cmd_template]
        res = subprocess.run(cmd)
        return res.returncode == 0


class ExecPlusAction:
    def __init__(self, base_cmd):
        self.base_cmd = base_cmd

    def eval(self, ctx):
        if self not in ctx.exec_plus_batches:
            ctx.exec_plus_batches[self] = []
        ctx.exec_plus_batches[self].append(ctx.path)
        ctx.run_batch_if_full(self)
        return True


FORMAT_RE = re.compile(rb'^%([0#\-+ ]*)(\d+)?(?:\.(\d+))?([%pfhPHsdmMmyYl]|T[@YmdHMS])')

class PrintfAction:
    def __init__(self, fmt):
        self.fmt = fmt
        self.parts = self._compile(fmt)

    def _compile(self, fmt_bytes):
        parts = []
        i = 0
        n = len(fmt_bytes)
        while i < n:
            b = fmt_bytes[i:i+1]
            if b == b'\\':
                if i + 1 < n:
                    nb = fmt_bytes[i+1:i+2]
                    if nb == b'n':
                        parts.append((0, b'\n'))
                        i += 2
                    elif nb == b't':
                        parts.append((0, b'\t'))
                        i += 2
                    elif nb == b'\\':
                        parts.append((0, b'\\'))
                        i += 2
                    elif nb == b'0':
                        parts.append((0, b'\0'))
                        i += 2
                    else:
                        parts.append((0, b'\\' + nb))
                        i += 2
                else:
                    parts.append((0, b'\\'))
                    i += 1
            elif b == b'%':
                m = FORMAT_RE.match(fmt_bytes[i:])
                if m:
                    flags, width, prec, directive = m.groups()
                    i += m.end()
                    flags = flags or b''
                    width = width or b''
                    prec_str = (b'.' + prec) if prec is not None else b''
                    prefix = b'%' + flags + width + prec_str
                    parts.append((1, (prefix, directive)))
                else:
                    parts.append((0, b))
                    i += 1
            else:
                start = i
                while i < n and fmt_bytes[i:i+1] not in (b'\\', b'%'):
                    i += 1
                parts.append((0, fmt_bytes[start:i]))
        return parts

    def eval(self, ctx):
        out = bytearray()
        for ptype, pdata in self.parts:
            if ptype == 0:
                out.extend(pdata)
            else:
                prefix, directive = pdata
                if directive == b'%':
                    out.extend(b'%')
                elif directive == b'd':
                    out.extend(c_format_int(prefix + b'd', ctx.depth))
                elif directive == b'm':
                    out.extend(c_format_uint(prefix + b'o', ctx.st.st_mode & 0o7777))
                else:
                    val = ctx.get_directive_val(directive)
                    out.extend(c_format_str(prefix + b's', val))
        sys.stdout.buffer.write(bytes(out))
        return True


def parse_size(arg):
    op = ''
    if arg.startswith((b'+', b'-')):
        op = chr(arg[0])
        arg = arg[1:]
    suffix = 'b'
    if arg and chr(arg[-1]) in 'cwbkMG':
        suffix = chr(arg[-1])
        num_str = arg[:-1]
    else:
        num_str = arg
    num = int(num_str)
    unit_map = {
        'c': 1,
        'w': 2,
        'b': 512,
        'k': 1024,
        'M': 1024 * 1024,
        'G': 1024 * 1024 * 1024,
    }
    unit_size = unit_map[suffix]
    return SizeTest(op, num, unit_size)


def parse_perm(arg):
    mode_type = 'exact'
    if arg.startswith(b'-'):
        mode_type = '-'
        val = int(arg[1:], 8)
    elif arg.startswith(b'/'):
        mode_type = '/'
        val = int(arg[1:], 8)
    else:
        val = int(arg, 8)
    return PermTest(mode_type, val)


def parse_links(arg):
    op = ''
    if arg.startswith((b'+', b'-')):
        op = chr(arg[0])
        arg = arg[1:]
    num = int(arg)
    return LinksTest(op, num)


def parse_newer(ref_path, follow_links):
    try:
        if follow_links:
            ref_st = os.stat(ref_path)
        else:
            ref_st = os.lstat(ref_path)
    except OSError as e:
        sys.stderr.write(f"find: ‘{os.fsdecode(ref_path)}’: {e.strerror}\n")
        sys.exit(1)
    return NewerTest(ref_st.st_mtime_ns)


def main():
    raw_args = [os.fsencode(a) for a in sys.argv[1:]]

    follow_links = False
    idx = 0
    while idx < len(raw_args):
        arg = raw_args[idx]
        if arg == b'-P':
            follow_links = False
            idx += 1
        elif arg == b'-L':
            follow_links = True
            idx += 1
        else:
            break

    starting_points = []
    while idx < len(raw_args):
        arg = raw_args[idx]
        if arg in (b'(', b'!') or (arg.startswith(b'-') and len(arg) > 1):
            break
        starting_points.append(arg)
        idx += 1

    if not starting_points:
        starting_points = [b'.']

    expr_tokens = raw_args[idx:]

    mindepth = 0
    maxdepth = float('inf')
    depth_first = False

    parsed_tokens = []
    has_print_action = False
    i = 0
    while i < len(expr_tokens):
        tok = expr_tokens[i]
        if tok == b'-maxdepth':
            maxdepth = int(expr_tokens[i+1])
            parsed_tokens.append(OptionNode())
            i += 2
        elif tok == b'-mindepth':
            mindepth = int(expr_tokens[i+1])
            parsed_tokens.append(OptionNode())
            i += 2
        elif tok == b'-depth':
            depth_first = True
            parsed_tokens.append(OptionNode())
            i += 1
        elif tok in (b'-name', b'-iname', b'-path', b'-ipath'):
            pat = expr_tokens[i+1]
            casefold = tok in (b'-iname', b'-ipath')
            is_path = tok in (b'-path', b'-ipath')
            parsed_tokens.append(NamePathTest(pat, is_path, casefold))
            i += 2
        elif tok == b'-type':
            types = set(expr_tokens[i+1].split(b','))
            parsed_tokens.append(TypeTest(types))
            i += 2
        elif tok == b'-xtype':
            types = set(expr_tokens[i+1].split(b','))
            parsed_tokens.append(XTypeTest(types))
            i += 2
        elif tok == b'-empty':
            parsed_tokens.append(EmptyTest())
            i += 1
        elif tok == b'-size':
            spec = expr_tokens[i+1]
            parsed_tokens.append(parse_size(spec))
            i += 2
        elif tok == b'-perm':
            spec = expr_tokens[i+1]
            parsed_tokens.append(parse_perm(spec))
            i += 2
        elif tok == b'-newer':
            ref = expr_tokens[i+1]
            parsed_tokens.append(parse_newer(ref, follow_links))
            i += 2
        elif tok == b'-links':
            spec = expr_tokens[i+1]
            parsed_tokens.append(parse_links(spec))
            i += 2
        elif tok == b'-true':
            parsed_tokens.append(TrueTest())
            i += 1
        elif tok == b'-false':
            parsed_tokens.append(FalseTest())
            i += 1
        elif tok == b'-print':
            has_print_action = True
            parsed_tokens.append(PrintAction())
            i += 1
        elif tok == b'-print0':
            has_print_action = True
            parsed_tokens.append(Print0Action())
            i += 1
        elif tok == b'-prune':
            parsed_tokens.append(PruneAction())
            i += 1
        elif tok == b'-quit':
            parsed_tokens.append(QuitAction())
            i += 1
        elif tok == b'-printf':
            has_print_action = True
            fmt = expr_tokens[i+1]
            parsed_tokens.append(PrintfAction(fmt))
            i += 2
        elif tok == b'-exec':
            j = i + 1
            found_plus = False
            found_semi = False
            while j < len(expr_tokens):
                if expr_tokens[j] == b';':
                    found_semi = True
                    break
                elif expr_tokens[j] == b'+' and j > i + 1 and expr_tokens[j-1] == b'{}':
                    found_plus = True
                    break
                j += 1
            if found_semi:
                cmd = expr_tokens[i+1:j]
                has_print_action = True
                parsed_tokens.append(ExecAction(cmd))
                i = j + 1
            elif found_plus:
                cmd = expr_tokens[i+1:j-1]
                has_print_action = True
                parsed_tokens.append(ExecPlusAction(cmd))
                i = j + 1
            else:
                sys.exit(1)
        elif tok in (b'(', b')', b'!', b'-not', b'-a', b'-and', b'-o', b'-or'):
            parsed_tokens.append(tok)
            i += 1
        else:
            sys.exit(1)

    # Insert implicit -a
    expanded_tokens = []
    def is_atom_or_rparen(t):
        return t == b')' or not isinstance(t, bytes)

    def is_atom_or_lparen_or_not(t):
        return t in (b'(', b'!', b'-not') or not isinstance(t, bytes)

    for k in range(len(parsed_tokens)):
        expanded_tokens.append(parsed_tokens[k])
        if k + 1 < len(parsed_tokens):
            if is_atom_or_rparen(parsed_tokens[k]) and is_atom_or_lparen_or_not(parsed_tokens[k+1]):
                expanded_tokens.append(b'-a')

    # Shunting-yard to build AST
    output = []
    ops = []

    def apply_op(op):
        if op in (b'!', b'-not'):
            c = output.pop()
            output.append(NotNode(c))
        elif op in (b'-a', b'-and'):
            r = output.pop()
            l = output.pop()
            output.append(AndNode(l, r))
        elif op in (b'-o', b'-or'):
            r = output.pop()
            l = output.pop()
            output.append(OrNode(l, r))

    for tok in expanded_tokens:
        if not isinstance(tok, bytes):
            output.append(tok)
        elif tok in (b'!', b'-not'):
            ops.append(tok)
        elif tok in (b'-a', b'-and', b'-o', b'-or'):
            prec = 2 if tok in (b'-a', b'-and') else 1
            while ops and ops[-1] != b'(':
                top = ops[-1]
                top_prec = 3 if top in (b'!', b'-not') else (2 if top in (b'-a', b'-and') else 1)
                if top_prec >= prec:
                    apply_op(ops.pop())
                else:
                    break
            ops.append(tok)
        elif tok == b'(':
            ops.append(tok)
        elif tok == b')':
            while ops and ops[-1] != b'(':
                apply_op(ops.pop())
            ops.pop()  # pop '('
            while ops and ops[-1] in (b'!', b'-not'):
                apply_op(ops.pop())

    while ops:
        apply_op(ops.pop())

    ast = output[0] if output else None

    if not has_print_action:
        if ast is None:
            ast = PrintAction()
        else:
            ast = AndNode(ast, PrintAction())

    ctx = ExecutionContext(follow_links, mindepth, maxdepth, depth_first)

    def traverse(path, start_point, depth, st):
        is_dir = stat.S_ISDIR(st.st_mode)

        if ctx.follow_links and is_dir:
            key = (st.st_dev, st.st_ino)
            if key in ctx.ancestors:
                sys.stderr.write(f"find: File system loop detected; ‘{os.fsdecode(path)}’ is part of the same file system loop as an ancestor.\n")
                ctx.exit_status = 1
                return

        if not ctx.depth_first:
            # Pre-order: evaluate current
            ctx.reset_file(path, start_point, depth, st)
            if depth >= ctx.mindepth:
                ast.eval(ctx)

            if is_dir and not ctx.pruned and depth < ctx.maxdepth:
                if ctx.follow_links:
                    ctx.ancestors.add((st.st_dev, st.st_ino))
                try:
                    try:
                        entries = os.listdir(path)
                    except OSError as e:
                        sys.stderr.write(f"find: ‘{os.fsdecode(path)}’: {e.strerror}\n")
                        ctx.exit_status = 1
                        entries = []

                    for entry_name in entries:
                        if path.endswith(b'/'):
                            child_path = path + entry_name
                        else:
                            child_path = path + b'/' + entry_name

                        try:
                            if ctx.follow_links:
                                try:
                                    child_st = os.stat(child_path)
                                except OSError as e:
                                    if e.errno == errno.ENOENT:
                                        child_st = os.lstat(child_path)
                                    else:
                                        raise
                            else:
                                child_st = os.lstat(child_path)
                        except OSError as e:
                            sys.stderr.write(f"find: ‘{os.fsdecode(child_path)}’: {e.strerror}\n")
                            ctx.exit_status = 1
                            continue

                        traverse(child_path, start_point, depth + 1, child_st)
                finally:
                    if ctx.follow_links:
                        ctx.ancestors.discard((st.st_dev, st.st_ino))
        else:
            # Post-order
            if is_dir and depth < ctx.maxdepth:
                if ctx.follow_links:
                    ctx.ancestors.add((st.st_dev, st.st_ino))
                try:
                    try:
                        entries = os.listdir(path)
                    except OSError as e:
                        sys.stderr.write(f"find: ‘{os.fsdecode(path)}’: {e.strerror}\n")
                        ctx.exit_status = 1
                        entries = []

                    for entry_name in entries:
                        if path.endswith(b'/'):
                            child_path = path + entry_name
                        else:
                            child_path = path + b'/' + entry_name

                        try:
                            if ctx.follow_links:
                                try:
                                    child_st = os.stat(child_path)
                                except OSError as e:
                                    if e.errno == errno.ENOENT:
                                        child_st = os.lstat(child_path)
                                    else:
                                        raise
                            else:
                                child_st = os.lstat(child_path)
                        except OSError as e:
                            sys.stderr.write(f"find: ‘{os.fsdecode(child_path)}’: {e.strerror}\n")
                            ctx.exit_status = 1
                            continue

                        traverse(child_path, start_point, depth + 1, child_st)
                finally:
                    if ctx.follow_links:
                        ctx.ancestors.discard((st.st_dev, st.st_ino))

            ctx.reset_file(path, start_point, depth, st)
            if depth >= ctx.mindepth:
                ast.eval(ctx)

    for sp in starting_points:
        try:
            if ctx.follow_links:
                try:
                    st = os.stat(sp)
                except OSError as e:
                    if e.errno == errno.ENOENT:
                        st = os.lstat(sp)
                    else:
                        raise
            else:
                st = os.lstat(sp)
        except OSError as e:
            sys.stderr.write(f"find: ‘{os.fsdecode(sp)}’: {e.strerror}\n")
            ctx.exit_status = 1
            continue

        traverse(sp, sp, 0, st)

    ctx.flush_exec_plus()
    sys.exit(ctx.exit_status)


if __name__ == '__main__':
    main()
