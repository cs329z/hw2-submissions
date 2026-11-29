#!/usr/bin/env python3
import sys
import os
import stat
import time
import errno
import ctypes
import re
import subprocess

try:
    libc = ctypes.CDLL('libc.so.6')
    _has_libc = True
except Exception:
    _has_libc = False

def fnmatch_c(pattern, string, flags=0):
    if _has_libc:
        p_bytes = pattern.encode('utf-8', errors='surrogateescape')
        s_bytes = string.encode('utf-8', errors='surrogateescape')
        return libc.fnmatch(p_bytes, s_bytes, flags) == 0
    import fnmatch
    if flags & 16:
        return fnmatch.fnmatchcase(string.lower(), pattern.lower())
    return fnmatch.fnmatchcase(string, pattern)

def sprintf_d(fmt, val):
    if _has_libc:
        buf = ctypes.create_string_buffer(256)
        libc.sprintf(buf, fmt.encode('latin1'), ctypes.c_long(val))
        return buf.value.decode('latin1')
    return fmt % val

def sprintf_o(fmt, val):
    if _has_libc:
        buf = ctypes.create_string_buffer(256)
        libc.sprintf(buf, fmt.encode('latin1'), ctypes.c_ulong(val))
        return buf.value.decode('latin1')
    return fmt % val

class StopTraversal(Exception):
    pass

class Context:
    def __init__(self, relpath, depth, start_point, follow_symlinks, runner_env):
        self.relpath = relpath
        self.depth = depth
        self.start_point = start_point
        self.follow_symlinks = follow_symlinks
        self.runner_env = runner_env
        
        self.pruned = False
        self._lstat_res = None
        self._lstat_err = None
        self._stat_res = None
        self._stat_err = None
        self._target_stat_res = None
        self._target_stat_err = None

    def get_lstat(self):
        if self._lstat_res is None and self._lstat_err is None:
            try:
                self._lstat_res = os.lstat(self.relpath)
            except OSError as e:
                self._lstat_err = e
        return self._lstat_res, self._lstat_err

    def get_stat(self):
        if self._stat_res is None and self._stat_err is None:
            try:
                self._stat_res = os.stat(self.relpath)
            except OSError as e:
                self._stat_err = e
        return self._stat_res, self._stat_err

    def get_effective_stat(self):
        if self.follow_symlinks:
            s, err = self.get_stat()
            if err is not None:
                return self.get_lstat()
            return s, None
        else:
            return self.get_lstat()

    def get_target_stat(self):
        if self._target_stat_res is None and self._target_stat_err is None:
            try:
                self._target_stat_res = os.stat(self.relpath)
            except OSError as e:
                self._target_stat_err = e
        return self._target_stat_res, self._target_stat_err

class ExprNode:
    def eval(self, ctx):
        raise NotImplementedError

class TrueNode(ExprNode):
    def eval(self, ctx):
        return True

class FalseNode(ExprNode):
    def eval(self, ctx):
        return False

class NotNode(ExprNode):
    def __init__(self, operand):
        self.operand = operand
    def eval(self, ctx):
        return not self.operand.eval(ctx)

class BinaryNode(ExprNode):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right

    def eval(self, ctx):
        if self.op in ('-a', '-and'):
            if not self.left.eval(ctx):
                return False
            return self.right.eval(ctx)
        elif self.op in ('-o', '-or'):
            if self.left.eval(ctx):
                return True
            return self.right.eval(ctx)
        elif self.op == ',':
            self.left.eval(ctx)
            return self.right.eval(ctx)
        raise ValueError(f"Unknown binary op: {self.op}")

# Predicates
class NameNode(ExprNode):
    def __init__(self, pattern, casefold=False):
        self.pattern = pattern
        self.flags = 16 if casefold else 0 # 16 is FNM_CASEFOLD

    def eval(self, ctx):
        _, f = split_h_f(ctx.relpath)
        return fnmatch_c(self.pattern, f, self.flags)

class PathNode(ExprNode):
    def __init__(self, pattern, casefold=False):
        self.pattern = pattern
        self.flags = 16 if casefold else 0

    def eval(self, ctx):
        return fnmatch_c(self.pattern, ctx.relpath, self.flags)

def mode_to_type_char(st_mode):
    if stat.S_ISREG(st_mode): return 'f'
    if stat.S_ISDIR(st_mode): return 'd'
    if stat.S_ISLNK(st_mode): return 'l'
    if stat.S_ISFIFO(st_mode): return 'p'
    if stat.S_ISSOCK(st_mode): return 's'
    if stat.S_ISCHR(st_mode): return 'c'
    if stat.S_ISBLK(st_mode): return 'b'
    return 'U'

class TypeNode(ExprNode):
    def __init__(self, type_str):
        self.types = set(type_str.split(','))

    def eval(self, ctx):
        st, err = ctx.get_effective_stat()
        if err is not None or st is None:
            return False
        c = mode_to_type_char(st.st_mode)
        return c in self.types

class XTypeNode(ExprNode):
    def __init__(self, type_str):
        self.types = set(type_str.split(','))

    def eval(self, ctx):
        lst, lerr = ctx.get_lstat()
        if lerr is not None or lst is None:
            return False
        if not stat.S_ISLNK(lst.st_mode):
            c = mode_to_type_char(lst.st_mode)
            return c in self.types
        else:
            if ctx.follow_symlinks:
                return 'l' in self.types
            else:
                tst, terr = ctx.get_target_stat()
                if terr is not None:
                    if terr.errno == errno.ELOOP:
                        sys.stderr.write(f"find: ‘{ctx.relpath}’: Too many levels of symbolic links\n")
                        ctx.runner_env['exit_status'] = 1
                        return False
                    return 'l' in self.types
                c = mode_to_type_char(tst.st_mode)
                return c in self.types

class EmptyNode(ExprNode):
    def eval(self, ctx):
        st, err = ctx.get_effective_stat()
        if err is not None or st is None:
            return False
        if stat.S_ISREG(st.st_mode):
            return st.st_size == 0
        elif stat.S_ISDIR(st.st_mode):
            try:
                with os.scandir(ctx.relpath) as it:
                    for _ in it:
                        return False
                return True
            except OSError:
                return False
        return False

class SizeNode(ExprNode):
    def __init__(self, size_str):
        if size_str.startswith('+'):
            self.op = '+'
            s = size_str[1:]
        elif size_str.startswith('-'):
            self.op = '-'
            s = size_str[1:]
        else:
            self.op = '='
            s = size_str

        if s and s[-1] in ('c', 'w', 'b', 'k', 'M', 'G'):
            self.unit = s[-1]
            self.n = int(s[:-1])
        else:
            self.unit = 'b'
            self.n = int(s)

    def eval(self, ctx):
        st, err = ctx.get_effective_stat()
        if err is not None or st is None:
            return False
        file_bytes = st.st_size

        if self.unit == 'c':
            file_units = file_bytes
        elif self.unit == 'w':
            file_units = (file_bytes + 1) // 2
        elif self.unit == 'b':
            file_units = (file_bytes + 511) // 512
        elif self.unit == 'k':
            file_units = (file_bytes + 1023) // 1024
        elif self.unit == 'M':
            file_units = (file_bytes + 1048575) // 1048576
        elif self.unit == 'G':
            file_units = (file_bytes + 1073741823) // 1073741824

        if self.op == '+':
            return file_units > self.n
        elif self.op == '-':
            return file_units < self.n
        else:
            return file_units == self.n

class PermNode(ExprNode):
    def __init__(self, perm_str):
        if perm_str.startswith('-'):
            self.mode_type = '-'
            self.bits = int(perm_str[1:], 8)
        elif perm_str.startswith('/'):
            self.mode_type = '/'
            self.bits = int(perm_str[1:], 8)
        else:
            self.mode_type = '='
            self.bits = int(perm_str, 8)

    def eval(self, ctx):
        st, err = ctx.get_effective_stat()
        if err is not None or st is None:
            return False
        file_mode = st.st_mode & 0o7777
        if self.mode_type == '-':
            return (file_mode & self.bits) == self.bits
        elif self.mode_type == '/':
            if self.bits == 0:
                return True
            return (file_mode & self.bits) != 0
        else:
            return file_mode == self.bits

class NewerNode(ExprNode):
    def __init__(self, ref_file, follow_symlinks):
        try:
            if follow_symlinks:
                ref_st = os.stat(ref_file)
            else:
                ref_st = os.lstat(ref_file)
            self.ref_mtime_ns = ref_st.st_mtime_ns
        except OSError as e:
            sys.stderr.write(f"find: ‘{ref_file}’: {e.strerror}\n")
            sys.exit(1)

    def eval(self, ctx):
        st, err = ctx.get_effective_stat()
        if err is not None or st is None:
            return False
        return st.st_mtime_ns > self.ref_mtime_ns

class LinksNode(ExprNode):
    def __init__(self, links_str):
        if links_str.startswith('+'):
            self.op = '+'
            self.n = int(links_str[1:])
        elif links_str.startswith('-'):
            self.op = '-'
            self.n = int(links_str[1:])
        else:
            self.op = '='
            self.n = int(links_str)

    def eval(self, ctx):
        st, err = ctx.get_effective_stat()
        if err is not None or st is None:
            return False
        if self.op == '+':
            return st.st_nlink > self.n
        elif self.op == '-':
            return st.st_nlink < self.n
        else:
            return st.st_nlink == self.n

class PrintNode(ExprNode):
    def eval(self, ctx):
        sys.stdout.buffer.write(ctx.relpath.encode('utf-8', errors='surrogateescape') + b'\n')
        return True

class Print0Node(ExprNode):
    def eval(self, ctx):
        sys.stdout.buffer.write(ctx.relpath.encode('utf-8', errors='surrogateescape') + b'\0')
        return True

class PruneNode(ExprNode):
    def eval(self, ctx):
        ctx.pruned = True
        return True

class QuitNode(ExprNode):
    def eval(self, ctx):
        raise StopTraversal()

class ExecSemiNode(ExprNode):
    def __init__(self, cmd):
        self.cmd = cmd

    def eval(self, ctx):
        concrete_cmd = [arg.replace('{}', ctx.relpath) for arg in self.cmd]
        res = subprocess.run(concrete_cmd)
        return res.returncode == 0

class ExecPlusNode(ExprNode):
    def __init__(self, cmd, runner_state):
        self.cmd = cmd
        self.runner_state = runner_state

    def eval(self, ctx):
        self.runner_state['items'].append(ctx.relpath)
        return True

PRINTF_RE = re.compile(r'%([-+ #0]+)?(\d+)?(?:\.(\d+))?(T[@YmdHMS]|[a-zA-Z%])')

def split_h_f(p):
    if p in ('.', '..'):
        return '.', p
    p_stripped = p.rstrip('/')
    if not p_stripped:
        return '/' * (len(p) - 1), '/'
    if '/' not in p:
        return '.', p
    idx = p_stripped.rfind('/')
    if idx == -1:
        return p[:-1], p_stripped + '/'
    base = p_stripped[idx + 1:]
    f = (base + '/') if p.endswith('/') else base
    h = p[:idx]
    return h, f

def format_mode_string(mode):
    if stat.S_ISDIR(mode): tc = 'd'
    elif stat.S_ISCHR(mode): tc = 'c'
    elif stat.S_ISBLK(mode): tc = 'b'
    elif stat.S_ISREG(mode): tc = '-'
    elif stat.S_ISLNK(mode): tc = 'l'
    elif stat.S_ISFIFO(mode): tc = 'p'
    elif stat.S_ISSOCK(mode): tc = 's'
    else: tc = '?'

    r1 = 'r' if mode & 0o400 else '-'
    w1 = 'w' if mode & 0o200 else '-'
    if mode & 0o4000:
        x1 = 's' if (mode & 0o100) else 'S'
    else:
        x1 = 'x' if (mode & 0o100) else '-'

    r2 = 'r' if mode & 0o040 else '-'
    w2 = 'w' if mode & 0o020 else '-'
    if mode & 0o2000:
        x2 = 's' if (mode & 0o010) else 'S'
    else:
        x2 = 'x' if (mode & 0o010) else '-'

    r3 = 'r' if mode & 0o004 else '-'
    w3 = 'w' if mode & 0o002 else '-'
    if mode & 0o1000:
        x3 = 't' if (mode & 0o001) else 'T'
    else:
        x3 = 'x' if (mode & 0o001) else '-'

    return f"{tc}{r1}{w1}{x1}{r2}{w2}{x2}{r3}{w3}{x3}"

def get_y_char(ctx):
    st, err = ctx.get_effective_stat()
    if err is not None or st is None:
        return 'U'
    return mode_to_type_char(st.st_mode)

def get_Y_char(ctx):
    lst, lerr = ctx.get_lstat()
    if lerr is not None or lst is None:
        return 'U'
    if not stat.S_ISLNK(lst.st_mode):
        return mode_to_type_char(lst.st_mode)
    try:
        tst = os.stat(ctx.relpath)
        return mode_to_type_char(tst.st_mode)
    except OSError as e:
        if e.errno == errno.ENOENT:
            return 'N'
        elif e.errno == errno.ELOOP:
            return 'L'
        else:
            return '?'

class PrintfNode(ExprNode):
    def __init__(self, fmt_str):
        self.fmt_str = fmt_str

    def eval(self, ctx):
        res, stop = self._format(ctx)
        sys.stdout.buffer.write(res.encode('utf-8', errors='surrogateescape'))
        return True

    def _get_field(self, spec, ctx):
        if spec == 'p': return ctx.relpath
        if spec == 'H': return ctx.start_point
        if spec == 'f':
            _, f = split_h_f(ctx.relpath)
            return f
        if spec == 'h':
            h, _ = split_h_f(ctx.relpath)
            return h
        if spec == 'P':
            prefix = ctx.start_point.rstrip('/')
            if not prefix:
                prefix = '/'
            if ctx.relpath == ctx.start_point:
                return ""
            if ctx.relpath.startswith(prefix):
                rem = ctx.relpath[len(prefix):]
                return rem.lstrip('/')
            return ""
        if spec == 's':
            st, _ = ctx.get_effective_stat()
            return str(st.st_size if st else 0)
        if spec == 'd':
            return ctx.depth
        if spec == 'm':
            st, _ = ctx.get_effective_stat()
            return (st.st_mode & 0o7777) if st else 0
        if spec == 'M':
            st, _ = ctx.get_effective_stat()
            return format_mode_string(st.st_mode) if st else ""
        if spec == 'y':
            return get_y_char(ctx)
        if spec == 'Y':
            return get_Y_char(ctx)
        if spec == 'l':
            lst, _ = ctx.get_lstat()
            if lst and stat.S_ISLNK(lst.st_mode):
                try:
                    return os.readlink(ctx.relpath)
                except OSError:
                    return ""
            return ""
        if spec.startswith('T'):
            st, _ = ctx.get_effective_stat()
            ns = st.st_mtime_ns if st else 0
            sec = ns // 1_000_000_000
            nsec = ns % 1_000_000_000
            sub = spec[1]
            if sub == '@':
                return f"{sec}.{nsec:09d}0"
            lt = time.localtime(sec)
            if sub == 'Y': return f"{lt.tm_year:04d}"
            if sub == 'm': return f"{lt.tm_mon:02d}"
            if sub == 'd': return f"{lt.tm_mday:02d}"
            if sub == 'H': return f"{lt.tm_hour:02d}"
            if sub == 'M': return f"{lt.tm_min:02d}"
            if sub == 'S': return f"{lt.tm_sec:02d}.{nsec:09d}0"
        return ""

    def _format(self, ctx):
        out = []
        i = 0
        fmt = self.fmt_str
        n = len(fmt)
        while i < n:
            if fmt[i] == '\\':
                if i + 1 < n:
                    c = fmt[i+1]
                    if c == 'n': out.append('\n')
                    elif c == 't': out.append('\t')
                    elif c == '\\': out.append('\\')
                    elif c == '0': out.append('\0')
                    elif c == 'a': out.append('\a')
                    elif c == 'b': out.append('\b')
                    elif c == 'r': out.append('\r')
                    elif c == 'f': out.append('\f')
                    elif c == 'v': out.append('\v')
                    elif c == 'c': return "".join(out), True
                    else: out.append('\\' + c)
                    i += 2
                else:
                    out.append('\\')
                    i += 1
            elif fmt[i] == '%':
                m = PRINTF_RE.match(fmt, i)
                if m:
                    flags = m.group(1) or ""
                    width = m.group(2) or ""
                    prec = m.group(3)
                    spec = m.group(4)
                    if spec == '%':
                        out.append('%')
                    elif spec in ('d', 'm'):
                        num = int(self._get_field(spec, ctx))
                        f_fmt = f"%{flags}{width}" + (f".{prec}" if prec is not None else "")
                        if spec == 'm':
                            out.append(sprintf_o(f_fmt + 'o', num))
                        else:
                            out.append(sprintf_d(f_fmt + 'd', num))
                    else:
                        s = str(self._get_field(spec, ctx))
                        w = int(width) if width else 0
                        p = int(prec) if prec is not None else None
                        if p is not None:
                            s = s[:p]
                        if '-' in flags:
                            out.append(s.ljust(w))
                        else:
                            out.append(s.rjust(w))
                    i = m.end()
                else:
                    if i + 1 < n:
                        out.append(fmt[i+1])
                        i += 2
                    else:
                        i += 1
            else:
                out.append(fmt[i])
                i += 1
        return "".join(out), False

PRECEDENCE = {
    ',': 1,
    '-o': 2, '-or': 2,
    '-a': 3, '-and': 3,
}

def build_ast(raw_elements):
    elements = []
    for elem in raw_elements:
        if elements:
            prev = elements[-1]
            prev_is_term = isinstance(prev, ExprNode) or prev == ')'
            curr_is_term = isinstance(elem, ExprNode) or elem in ('(', '!', '-not')
            if prev_is_term and curr_is_term:
                elements.append('-a')
        elements.append(elem)

    output_stack = []
    op_stack = []

    for token in elements:
        if isinstance(token, ExprNode):
            output_stack.append(token)
        elif token in ('!', '-not'):
            op_stack.append(token)
        elif token in PRECEDENCE:
            curr_prec = PRECEDENCE[token]
            while op_stack:
                top = op_stack[-1]
                if top in ('!', '-not'):
                    op_stack.pop()
                    operand = output_stack.pop()
                    output_stack.append(NotNode(operand))
                elif top in PRECEDENCE and PRECEDENCE[top] >= curr_prec:
                    op = op_stack.pop()
                    right = output_stack.pop()
                    left = output_stack.pop()
                    output_stack.append(BinaryNode(op, left, right))
                else:
                    break
            op_stack.append(token)
        elif token == '(':
            op_stack.append(token)
        elif token == ')':
            while op_stack and op_stack[-1] != '(':
                top = op_stack.pop()
                if top in ('!', '-not'):
                    operand = output_stack.pop()
                    output_stack.append(NotNode(operand))
                else:
                    right = output_stack.pop()
                    left = output_stack.pop()
                    output_stack.append(BinaryNode(top, left, right))
            if not op_stack:
                sys.exit(1)
            op_stack.pop()

    while op_stack:
        top = op_stack.pop()
        if top in ('!', '-not'):
            operand = output_stack.pop()
            output_stack.append(NotNode(operand))
        elif top in PRECEDENCE:
            right = output_stack.pop()
            left = output_stack.pop()
            output_stack.append(BinaryNode(top, left, right))
        else:
            sys.exit(1)

    if len(output_stack) != 1:
        sys.exit(1)
    return output_stack[0]

def parse_cli(argv):
    follow_symlinks = False
    i = 0
    while i < len(argv):
        if argv[i] == '-P':
            follow_symlinks = False
            i += 1
        elif argv[i] == '-L':
            follow_symlinks = True
            i += 1
        else:
            break

    starting_points = []
    while i < len(argv):
        arg = argv[i]
        if arg.startswith('-') or arg in ('(', ')', '!'):
            break
        starting_points.append(arg)
        i += 1

    if not starting_points:
        starting_points = ['.']

    tokens = argv[i:]
    globals_dict = {'depth': False, 'mindepth': 0, 'maxdepth': None}
    exec_plus_list = []
    raw_elements = []
    has_action = False

    t_idx = 0
    num_tokens = len(tokens)
    while t_idx < num_tokens:
        t = tokens[t_idx]
        if t in ('(', ')', '!', '-not', '-a', '-and', '-o', '-or', ','):
            raw_elements.append(t)
            t_idx += 1
        elif t == '-depth':
            globals_dict['depth'] = True
            raw_elements.append(TrueNode())
            t_idx += 1
        elif t == '-mindepth':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            globals_dict['mindepth'] = int(tokens[t_idx+1])
            raw_elements.append(TrueNode())
            t_idx += 2
        elif t == '-maxdepth':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            globals_dict['maxdepth'] = int(tokens[t_idx+1])
            raw_elements.append(TrueNode())
            t_idx += 2
        elif t == '-true':
            raw_elements.append(TrueNode())
            t_idx += 1
        elif t == '-false':
            raw_elements.append(FalseNode())
            t_idx += 1
        elif t == '-name':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            raw_elements.append(NameNode(tokens[t_idx+1], casefold=False))
            t_idx += 2
        elif t == '-iname':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            raw_elements.append(NameNode(tokens[t_idx+1], casefold=True))
            t_idx += 2
        elif t == '-path' or t == '-ipath':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            raw_elements.append(PathNode(tokens[t_idx+1], casefold=(t == '-ipath')))
            t_idx += 2
        elif t == '-type':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            raw_elements.append(TypeNode(tokens[t_idx+1]))
            t_idx += 2
        elif t == '-xtype':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            raw_elements.append(XTypeNode(tokens[t_idx+1]))
            t_idx += 2
        elif t == '-empty':
            raw_elements.append(EmptyNode())
            t_idx += 1
        elif t == '-size':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            raw_elements.append(SizeNode(tokens[t_idx+1]))
            t_idx += 2
        elif t == '-perm':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            raw_elements.append(PermNode(tokens[t_idx+1]))
            t_idx += 2
        elif t == '-newer':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            raw_elements.append(NewerNode(tokens[t_idx+1], follow_symlinks))
            t_idx += 2
        elif t == '-links':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            raw_elements.append(LinksNode(tokens[t_idx+1]))
            t_idx += 2
        elif t == '-print':
            raw_elements.append(PrintNode())
            has_action = True
            t_idx += 1
        elif t == '-print0':
            raw_elements.append(Print0Node())
            has_action = True
            t_idx += 1
        elif t == '-prune':
            raw_elements.append(PruneNode())
            t_idx += 1
        elif t == '-quit':
            raw_elements.append(QuitNode())
            t_idx += 1
        elif t == '-printf':
            if t_idx + 1 >= num_tokens: sys.exit(1)
            raw_elements.append(PrintfNode(tokens[t_idx+1]))
            has_action = True
            t_idx += 2
        elif t == '-exec':
            j = t_idx + 1
            cmd = []
            while j < num_tokens and tokens[j] not in (';', '+'):
                cmd.append(tokens[j])
                j += 1
            if j >= num_tokens: sys.exit(1)
            term = tokens[j]
            if term == ';':
                raw_elements.append(ExecSemiNode(cmd))
                has_action = True
            else:
                # term == '+'
                if cmd.count('{}') != 1 or cmd[-1] != '{}':
                    sys.exit(1)
                runner = {'cmd': cmd[:-1], 'items': []}
                exec_plus_list.append(runner)
                raw_elements.append(ExecPlusNode(cmd[:-1], runner))
                has_action = True
            t_idx = j + 1
        else:
            sys.exit(1)

    if not raw_elements:
        root_ast = PrintNode()
    else:
        user_ast = build_ast(raw_elements)
        if not has_action:
            root_ast = BinaryNode('-a', user_ast, PrintNode())
        else:
            root_ast = user_ast

    return follow_symlinks, starting_points, globals_dict, exec_plus_list, root_ast

def traverse(start_point, follow_symlinks, globals_dict, root_ast, runner_env):
    try:
        if follow_symlinks:
            try:
                st = os.stat(start_point)
            except OSError as e:
                st = os.lstat(start_point)
        else:
            st = os.lstat(start_point)
    except OSError as e:
        sys.stderr.write(f"find: ‘{start_point}’: {e.strerror}\n")
        runner_env['exit_status'] = 1
        return 1

    maxdepth = globals_dict['maxdepth']
    mindepth = globals_dict['mindepth']
    depth_first = globals_dict['depth']

    def walk(path, depth, dev_ino_stack):
        try:
            lst = os.lstat(path)
        except OSError as e:
            sys.stderr.write(f"find: ‘{path}’: {e.strerror}\n")
            runner_env['exit_status'] = 1
            return

        is_symlink = stat.S_ISLNK(lst.st_mode)

        if not follow_symlinks:
            cur_st = lst
            is_d = stat.S_ISDIR(lst.st_mode)
            loop_err = False
        else:
            if not is_symlink:
                cur_st = lst
                is_d = stat.S_ISDIR(lst.st_mode)
                loop_err = False
            else:
                try:
                    cur_st = os.stat(path)
                    is_d = stat.S_ISDIR(cur_st.st_mode)
                    loop_err = False
                except OSError as e:
                    if e.errno == errno.ELOOP:
                        sys.stderr.write(f"find: ‘{path}’: Too many levels of symbolic links\n")
                        runner_env['exit_status'] = 1
                        return
                    cur_st = lst
                    is_d = False
                    loop_err = False

        if is_d:
            dev_ino = (cur_st.st_dev, cur_st.st_ino)
            if dev_ino in dev_ino_stack:
                sys.stderr.write(f"find: File system loop detected; ‘{path}’ is part of the same file system loop.\n")
                runner_env['exit_status'] = 1
                return
            new_stack = dev_ino_stack | {dev_ino}
        else:
            new_stack = dev_ino_stack

        ctx = Context(path, depth, start_point, follow_symlinks, runner_env)

        if not depth_first:
            if depth >= mindepth:
                root_ast.eval(ctx)
            if is_d and not ctx.pruned:
                if maxdepth is None or depth < maxdepth:
                    try:
                        entries = os.listdir(path)
                    except OSError as e:
                        sys.stderr.write(f"find: ‘{path}’: {e.strerror}\n")
                        runner_env['exit_status'] = 1
                        entries = []
                    for entry in entries:
                        child_path = path + entry if path.endswith('/') else path + '/' + entry
                        walk(child_path, depth + 1, new_stack)
        else:
            # Depth first
            if is_d and not ctx.pruned:
                if maxdepth is None or depth < maxdepth:
                    try:
                        entries = os.listdir(path)
                    except OSError as e:
                        sys.stderr.write(f"find: ‘{path}’: {e.strerror}\n")
                        runner_env['exit_status'] = 1
                        entries = []
                    for entry in entries:
                        child_path = path + entry if path.endswith('/') else path + '/' + entry
                        walk(child_path, depth + 1, new_stack)
            if depth >= mindepth:
                root_ast.eval(ctx)

    walk(start_point, 0, set())
    return runner_env['exit_status']

def main():
    argv = sys.argv[1:]
    try:
        follow_symlinks, starting_points, globals_dict, exec_plus_list, root_ast = parse_cli(argv)
    except Exception as e:
        sys.exit(1)

    runner_env = {'exit_status': 0}

    for sp in starting_points:
        try:
            status = traverse(sp, follow_symlinks, globals_dict, root_ast, runner_env)
        except StopTraversal:
            break

    # Run pending exec plus
    for runner in exec_plus_list:
        if runner['items']:
            res = subprocess.run(runner['cmd'] + runner['items'])
            if res.returncode != 0:
                runner_env['exit_status'] = 1

    sys.exit(runner_env['exit_status'])

if __name__ == '__main__':
    main()
