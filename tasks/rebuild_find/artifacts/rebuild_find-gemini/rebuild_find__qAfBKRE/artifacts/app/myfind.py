#!/usr/bin/env python3
import sys
import os
import stat
import errno
import time
import ctypes
import subprocess

libc = ctypes.CDLL("libc.so.6")

# Setup libc fnmatch
_c_fnmatch = libc.fnmatch
_c_fnmatch.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
_c_fnmatch.restype = ctypes.c_int
FNM_CASEFOLD = 16

def fnmatch_match(pattern: bytes, name: bytes, casefold: bool = False) -> bool:
    flags = FNM_CASEFOLD if casefold else 0
    return _c_fnmatch(pattern, name, flags) == 0

def gnu_dir_name(path: str) -> str:
    s = list(path)
    idx = len(s) - 1
    while idx >= 0 and s[idx] == '/':
        idx -= 1
    if idx > 0:
        if idx + 1 < len(s) and s[idx + 1] == '/':
            s = s[:idx + 1]
    s_str = ''.join(s)
    last_slash = s_str.rfind('/')
    if last_slash == -1:
        return '.'
    else:
        return s_str[:last_slash]

def gnu_base_name(name: str) -> str:
    if all(c == '/' for c in name):
        return '/'
    i = 0
    while i < len(name) and name[i] == '/':
        i += 1
    base_start = i
    saw_slash = False
    for j in range(i, len(name)):
        if name[j] == '/':
            saw_slash = True
        elif saw_slash:
            base_start = j
            saw_slash = False
    base = name[base_start:]
    k = len(base)
    while k > 1 and base[k - 1] == '/':
        if k == 2 and base[0] == '/':
            break
        if base[k - 2] == '/':
            k -= 1
        else:
            break
    return base[:k]

def get_basename_for_name(path: str) -> str:
    if all(c == '/' for c in path):
        return '/'
    p = path.rstrip('/')
    if not p:
        return '/'
    idx = p.rfind('/')
    if idx == -1:
        return p
    return p[idx+1:]

def get_rel_p(path: str, start_point: str) -> str:
    if path == start_point:
        return ""
    if start_point.endswith('/'):
        return path[len(start_point):]
    else:
        return path[len(start_point) + 1:]

def mode_to_y(m: int) -> str:
    if stat.S_ISREG(m): return 'f'
    if stat.S_ISDIR(m): return 'd'
    if stat.S_ISLNK(m): return 'l'
    if stat.S_ISSOCK(m): return 's'
    if stat.S_ISFIFO(m): return 'p'
    if stat.S_ISCHR(m): return 'c'
    if stat.S_ISBLK(m): return 'b'
    return 'U'

def get_y_and_Y(path: str, follow_symlinks: bool, lst: os.stat_result, st: os.stat_result):
    if not stat.S_ISLNK(lst.st_mode):
        y = mode_to_y(st.st_mode)
        return y, y

    target_y = '?'
    try:
        t_st = os.stat(path)
        target_y = mode_to_y(t_st.st_mode)
    except OSError as e:
        if e.errno in (errno.ENOENT, errno.ENOTDIR):
            target_y = 'N'
        elif e.errno == errno.ELOOP:
            target_y = 'L'
        else:
            target_y = '?'

    if not follow_symlinks:
        y = 'l'
        Y = target_y
    else:
        if target_y in ('N', 'L', '?'):
            y = 'l'
            Y = target_y
        else:
            y = target_y
            Y = target_y
    return y, Y

def format_directive(flags_width_prec: bytes, conv: bytes, val) -> bytes:
    if conv == b'm':
        fmt = b'%' + flags_width_prec + b'o'
        val_arg = ctypes.c_uint(val)
        needed = libc.snprintf(None, 0, fmt, val_arg)
        buf = ctypes.create_string_buffer(needed + 1)
        libc.snprintf(buf, len(buf), fmt, val_arg)
    elif conv == b'd':
        fmt = b'%' + flags_width_prec + b'd'
        val_arg = ctypes.c_int(val)
        needed = libc.snprintf(None, 0, fmt, val_arg)
        buf = ctypes.create_string_buffer(needed + 1)
        libc.snprintf(buf, len(buf), fmt, val_arg)
    else:
        fmt = b'%' + flags_width_prec + b's'
        if isinstance(val, str):
            val_bytes = os.fsencode(val)
        elif isinstance(val, bytes):
            val_bytes = val
        else:
            val_bytes = str(val).encode('ascii')
        val_arg = ctypes.c_char_p(val_bytes)
        needed = libc.snprintf(None, 0, fmt, val_arg)
        buf = ctypes.create_string_buffer(needed + 1)
        libc.snprintf(buf, len(buf), fmt, val_arg)
    return buf.value

def parse_printf_fmt(fmt_bytes: bytes):
    chunks = []
    curr_lit = bytearray()
    i = 0
    n = len(fmt_bytes)
    while i < n:
        b = fmt_bytes[i]
        if b == 92: # '\\'
            i += 1
            if i >= n:
                curr_lit.append(92)
                break
            c = fmt_bytes[i]
            i += 1
            if c == ord('n'): curr_lit.append(ord('\n'))
            elif c == ord('t'): curr_lit.append(ord('\t'))
            elif c == 92: curr_lit.append(92)
            elif c == ord('0'):
                oct_digits = bytearray()
                while i < n and len(oct_digits) < 3 and ord('0') <= fmt_bytes[i] <= ord('7'):
                    oct_digits.append(fmt_bytes[i])
                    i += 1
                if oct_digits:
                    curr_lit.append(int(oct_digits, 8))
                else:
                    curr_lit.append(0)
            elif c == ord('a'): curr_lit.append(7)
            elif c == ord('b'): curr_lit.append(8)
            elif c == ord('r'): curr_lit.append(13)
            elif c == ord('f'): curr_lit.append(12)
            elif c == ord('v'): curr_lit.append(11)
            elif c == ord('c'):
                if curr_lit:
                    chunks.append(('lit', bytes(curr_lit)))
                    curr_lit.clear()
                chunks.append(('stop', b''))
                break
            else:
                curr_lit.append(92)
                curr_lit.append(c)
        elif b == ord('%'):
            i += 1
            if i >= n:
                curr_lit.append(ord('%'))
                break
            if fmt_bytes[i] == ord('%'):
                curr_lit.append(ord('%'))
                i += 1
                continue
            if curr_lit:
                chunks.append(('lit', bytes(curr_lit)))
                curr_lit.clear()
            start_spec = i
            while i < n and fmt_bytes[i] in b'-+ #0':
                i += 1
            while i < n and ord('0') <= fmt_bytes[i] <= ord('9'):
                i += 1
            if i < n and fmt_bytes[i] == ord('.'):
                i += 1
                while i < n and ord('0') <= fmt_bytes[i] <= ord('9'):
                    i += 1
            flags_width_prec = fmt_bytes[start_spec:i]
            if i < n:
                conv_char = bytes([fmt_bytes[i]])
                i += 1
                if conv_char == b'T':
                    if i < n:
                        k_char = bytes([fmt_bytes[i]])
                        i += 1
                        conv = b'T' + k_char
                    else:
                        conv = b'T'
                else:
                    conv = conv_char
                chunks.append(('conv', flags_width_prec, conv))
        else:
            curr_lit.append(b)
            i += 1
    if curr_lit:
        chunks.append(('lit', bytes(curr_lit)))
    return chunks


class QuitException(Exception):
    pass


class TraversalState:
    def __init__(self):
        self.exit_code = 0
        self.pruned = False
        self.ancestors = set()


class GlobalOptions:
    def __init__(self):
        self.maxdepth = None
        self.mindepth = None
        self.depth = False


# AST Nodes
class Node:
    def evaluate(self, path: str, start_point: str, depth: int, follow_symlinks: bool, lst: os.stat_result, st: os.stat_result, state: TraversalState) -> bool:
        raise NotImplementedError


class AndNode(Node):
    def __init__(self, left: Node, right: Node):
        self.left = left
        self.right = right

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        if not self.left.evaluate(path, start_point, depth, follow_symlinks, lst, st, state):
            return False
        return self.right.evaluate(path, start_point, depth, follow_symlinks, lst, st, state)


class OrNode(Node):
    def __init__(self, left: Node, right: Node):
        self.left = left
        self.right = right

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        if self.left.evaluate(path, start_point, depth, follow_symlinks, lst, st, state):
            return True
        return self.right.evaluate(path, start_point, depth, follow_symlinks, lst, st, state)


class NotNode(Node):
    def __init__(self, child: Node):
        self.child = child

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        return not self.child.evaluate(path, start_point, depth, follow_symlinks, lst, st, state)


class TrueNode(Node):
    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        return True


class FalseNode(Node):
    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        return False


class NameNode(Node):
    def __init__(self, pattern: str, casefold: bool):
        self.pat_bytes = os.fsencode(pattern)
        self.casefold = casefold

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        base = get_basename_for_name(path)
        return fnmatch_match(self.pat_bytes, os.fsencode(base), self.casefold)


class PathNode(Node):
    def __init__(self, pattern: str, casefold: bool):
        self.pat_bytes = os.fsencode(pattern)
        self.casefold = casefold

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        return fnmatch_match(self.pat_bytes, os.fsencode(path), self.casefold)


class TypeNode(Node):
    def __init__(self, type_str: str):
        self.allowed = set(type_str.split(','))

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        y, _ = get_y_and_Y(path, follow_symlinks, lst, st)
        return y in self.allowed


class XTypeNode(Node):
    def __init__(self, type_str: str):
        self.allowed = set(type_str.split(','))

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        is_link = stat.S_ISLNK(lst.st_mode)
        if not follow_symlinks:
            if not is_link:
                return mode_to_y(st.st_mode) in self.allowed
            else:
                try:
                    t_st = os.stat(path)
                    c = mode_to_y(t_st.st_mode)
                except OSError as e:
                    if e.errno == errno.ELOOP:
                        sys.stderr.write(f"find: ‘{path}’: {e.strerror}\n")
                        state.exit_code = 1
                        return False
                    elif e.errno in (errno.ENOENT, errno.ENOTDIR):
                        c = 'l'
                    else:
                        sys.stderr.write(f"find: ‘{path}’: {e.strerror}\n")
                        state.exit_code = 1
                        return False
                return c in self.allowed
        else:
            if is_link:
                return 'l' in self.allowed
            else:
                return mode_to_y(st.st_mode) in self.allowed
class EmptyNode(Node):
    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        if stat.S_ISREG(st.st_mode):
            return st.st_size == 0
        elif stat.S_ISDIR(st.st_mode):
            try:
                return len(os.listdir(path)) == 0
            except OSError:
                return False
        return False


class SizeNode(Node):
    def __init__(self, prefix: str, number: int, unit_bytes: int):
        self.prefix = prefix
        self.number = number
        self.unit_bytes = unit_bytes

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        file_size = st.st_size
        if file_size == 0:
            units = 0
        else:
            units = (file_size + self.unit_bytes - 1) // self.unit_bytes

        if self.prefix == '+':
            return units > self.number
        elif self.prefix == '-':
            return units < self.number
        else:
            return units == self.number


class PermNode(Node):
    def __init__(self, prefix: str, mode_val: int):
        self.prefix = prefix
        self.mode_val = mode_val

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        file_perm = st.st_mode & 0o7777
        if self.prefix == '-':
            if self.mode_val == 0:
                return True
            return (file_perm & self.mode_val) == self.mode_val
        elif self.prefix == '/':
            if self.mode_val == 0:
                return True
            return (file_perm & self.mode_val) != 0
        else:
            return file_perm == self.mode_val


class NewerNode(Node):
    def __init__(self, ref_mtime_ns: int):
        self.ref_mtime_ns = ref_mtime_ns

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        return st.st_mtime_ns > self.ref_mtime_ns


class LinksNode(Node):
    def __init__(self, prefix: str, number: int):
        self.prefix = prefix
        self.number = number

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        nlink = st.st_nlink
        if self.prefix == '+':
            return nlink > self.number
        elif self.prefix == '-':
            return nlink < self.number
        else:
            return nlink == self.number


class PrintNode(Node):
    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        sys.stdout.buffer.write(os.fsencode(path) + b'\n')
        return True


class Print0Node(Node):
    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        sys.stdout.buffer.write(os.fsencode(path) + b'\0')
        return True


class PruneNode(Node):
    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        state.pruned = True
        return True


class QuitNode(Node):
    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        raise QuitException()


class PrintfNode(Node):
    def __init__(self, format_str: str):
        self.chunks = parse_printf_fmt(os.fsencode(format_str))

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        out = bytearray()
        for chunk in self.chunks:
            ctype = chunk[0]
            if ctype == 'lit':
                out.extend(chunk[1])
            elif ctype == 'stop':
                sys.stdout.buffer.write(out)
                sys.stdout.buffer.flush()
                return True
            elif ctype == 'conv':
                spec = chunk[1]
                conv = chunk[2]
                if conv == b'p':
                    out.extend(format_directive(spec, b'p', path))
                elif conv == b'f':
                    out.extend(format_directive(spec, b'f', gnu_base_name(path)))
                elif conv == b'h':
                    out.extend(format_directive(spec, b'h', gnu_dir_name(path)))
                elif conv == b'P':
                    out.extend(format_directive(spec, b'P', get_rel_p(path, start_point)))
                elif conv == b'H':
                    out.extend(format_directive(spec, b'H', start_point))
                elif conv == b's':
                    out.extend(format_directive(spec, b's', str(st.st_size)))
                elif conv == b'd':
                    out.extend(format_directive(spec, b'd', depth))
                elif conv == b'm':
                    out.extend(format_directive(spec, b'm', st.st_mode & 0o7777))
                elif conv == b'M':
                    out.extend(format_directive(spec, b'M', stat.filemode(st.st_mode)))
                elif conv == b'y':
                    y, _ = get_y_and_Y(path, follow_symlinks, lst, st)
                    out.extend(format_directive(spec, b'y', y))
                elif conv == b'Y':
                    _, Y = get_y_and_Y(path, follow_symlinks, lst, st)
                    out.extend(format_directive(spec, b'Y', Y))
                elif conv == b'l':
                    target = os.readlink(path) if stat.S_ISLNK(st.st_mode) else ""
                    out.extend(format_directive(spec, b'l', target))
                elif conv.startswith(b'T'):
                    k = conv[1:2].decode('ascii', errors='replace')
                    sec = st.st_mtime_ns // 1_000_000_000
                    ns = st.st_mtime_ns % 1_000_000_000
                    if k == '@':
                        val = f"{sec}.{ns:09d}0"
                    else:
                        tm = time.localtime(sec)
                        if k == 'Y': val = f"{tm.tm_year:04d}"
                        elif k == 'm': val = f"{tm.tm_mon:02d}"
                        elif k == 'd': val = f"{tm.tm_mday:02d}"
                        elif k == 'H': val = f"{tm.tm_hour:02d}"
                        elif k == 'M': val = f"{tm.tm_min:02d}"
                        elif k == 'S': val = f"{tm.tm_sec:02d}.{ns:09d}0"
                        else: val = ""
                    out.extend(format_directive(spec, conv, val))
        sys.stdout.buffer.write(out)
        return True


class ExecSemiNode(Node):
    def __init__(self, cmd_template: list):
        self.cmd_template = cmd_template

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        cmd = [arg.replace('{}', path) for arg in self.cmd_template]
        try:
            res = subprocess.run(cmd)
            return res.returncode == 0
        except OSError as e:
            sys.stderr.write(f"find: ‘{cmd[0]}’: {e.strerror}\n")
            return False


class ExecPlusNode(Node):
    def __init__(self, cmd_prefix: list):
        self.cmd_prefix = cmd_prefix
        self.accumulated = []

    def evaluate(self, path, start_point, depth, follow_symlinks, lst, st, state):
        self.accumulated.append(path)
        return True

    def flush(self, state: TraversalState):
        if not self.accumulated:
            return
        files = self.accumulated
        self.accumulated = []
        batch = []
        batch_size = 0
        max_batch_bytes = 128 * 1024
        for f in files:
            f_len = len(os.fsencode(f))
            if batch and (batch_size + f_len > max_batch_bytes or len(batch) >= 1000):
                cmd = self.cmd_prefix + batch
                try:
                    res = subprocess.run(cmd)
                    if res.returncode != 0:
                        state.exit_code = 1
                except OSError as e:
                    sys.stderr.write(f"find: ‘{cmd[0]}’: {e.strerror}\n")
                    state.exit_code = 1
                batch = []
                batch_size = 0
            batch.append(f)
            batch_size += f_len
        if batch:
            cmd = self.cmd_prefix + batch
            try:
                res = subprocess.run(cmd)
                if res.returncode != 0:
                    state.exit_code = 1
            except OSError as e:
                sys.stderr.write(f"find: ‘{cmd[0]}’: {e.strerror}\n")
                state.exit_code = 1


def parse_expression(tokens: list, follow_symlinks: bool, global_options: GlobalOptions, exec_plus_nodes: list):
    pos = 0
    inhibiting_actions = False

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def consume():
        nonlocal pos
        t = tokens[pos]
        pos += 1
        return t

    def is_primary_start(tok):
        if tok is None: return False
        return tok in ('(', '!', '-not', '-maxdepth', '-mindepth', '-depth',
                       '-name', '-iname', '-path', '-ipath', '-type', '-xtype',
                       '-empty', '-size', '-perm', '-newer', '-links',
                       '-true', '-false', '-print', '-print0', '-prune',
                       '-quit', '-exec', '-printf')

    def parse_expr():
        return parse_or()

    def parse_or():
        node = parse_and()
        while peek() in ('-o', '-or'):
            consume()
            right = parse_and()
            node = OrNode(node, right)
        return node

    def parse_and():
        node = parse_not()
        while True:
            if peek() in ('-a', '-and'):
                consume()
                right = parse_not()
                node = AndNode(node, right)
            elif is_primary_start(peek()):
                right = parse_not()
                node = AndNode(node, right)
            else:
                break
        return node

    def parse_not():
        if peek() in ('!', '-not'):
            consume()
            return NotNode(parse_not())
        return parse_primary()

    def parse_primary():
        nonlocal inhibiting_actions
        tok = peek()
        if tok is None:
            raise SyntaxError("Unexpected end of expression")
        if tok == '(':
            consume()
            node = parse_expr()
            if peek() != ')':
                sys.stderr.write("find: invalid expression; missing `)'\n")
                sys.exit(1)
            consume()
            return node
        elif tok == ')':
            sys.stderr.write("find: invalid expression; unexpected `)'\n")
            sys.exit(1)
        elif tok == '-maxdepth':
            consume()
            val = int(consume())
            global_options.maxdepth = val
            return TrueNode()
        elif tok == '-mindepth':
            consume()
            val = int(consume())
            global_options.mindepth = val
            return TrueNode()
        elif tok == '-depth':
            consume()
            global_options.depth = True
            return TrueNode()
        elif tok == '-name':
            consume()
            return NameNode(consume(), casefold=False)
        elif tok == '-iname':
            consume()
            return NameNode(consume(), casefold=True)
        elif tok == '-path':
            consume()
            return PathNode(consume(), casefold=False)
        elif tok == '-ipath':
            consume()
            return PathNode(consume(), casefold=True)
        elif tok == '-type':
            consume()
            return TypeNode(consume())
        elif tok == '-xtype':
            consume()
            return XTypeNode(consume())
        elif tok == '-empty':
            consume()
            return EmptyNode()
        elif tok == '-size':
            consume()
            size_str = consume()
            prefix = ''
            if size_str.startswith(('+', '-')):
                prefix = size_str[0]
                size_str = size_str[1:]
            unit = 'b'
            if size_str and size_str[-1] in 'cwbkMG':
                unit = size_str[-1]
                size_str = size_str[:-1]
            number = int(size_str)
            unit_map = {
                'c': 1,
                'w': 2,
                'b': 512,
                'k': 1024,
                'M': 1024 * 1024,
                'G': 1024 * 1024 * 1024,
            }
            return SizeNode(prefix, number, unit_map[unit])
        elif tok == '-perm':
            consume()
            mode_str = consume()
            prefix = ''
            if mode_str.startswith(('-', '/')):
                prefix = mode_str[0]
                mode_str = mode_str[1:]
            mode_val = int(mode_str, 8)
            return PermNode(prefix, mode_val)
        elif tok == '-newer':
            consume()
            ref_file = consume()
            try:
                if follow_symlinks:
                    ref_st = os.stat(ref_file)
                else:
                    ref_st = os.lstat(ref_file)
                return NewerNode(ref_st.st_mtime_ns)
            except OSError as e:
                sys.stderr.write(f"find: ‘{ref_file}’: {e.strerror}\n")
                sys.exit(1)
        elif tok == '-links':
            consume()
            links_str = consume()
            prefix = ''
            if links_str.startswith(('+', '-')):
                prefix = links_str[0]
                links_str = links_str[1:]
            return LinksNode(prefix, int(links_str))
        elif tok == '-true':
            consume()
            return TrueNode()
        elif tok == '-false':
            consume()
            return FalseNode()
        elif tok == '-print':
            consume()
            inhibiting_actions = True
            return PrintNode()
        elif tok == '-print0':
            consume()
            inhibiting_actions = True
            return Print0Node()
        elif tok == '-prune':
            consume()
            return PruneNode()
        elif tok == '-quit':
            consume()
            return QuitNode()
        elif tok == '-printf':
            consume()
            inhibiting_actions = True
            return PrintfNode(consume())
        elif tok == '-exec':
            consume()
            inhibiting_actions = True
            cmd_tokens = []
            exec_type = None
            while pos < len(tokens):
                t = consume()
                if t == ';':
                    exec_type = ';'
                    break
                elif t == '+':
                    if cmd_tokens and cmd_tokens[-1] == '{}':
                        exec_type = '+'
                        cmd_tokens.pop()
                        break
                    else:
                        sys.stderr.write("find: missing argument to `-exec'\n")
                        sys.exit(1)
                else:
                    cmd_tokens.append(t)
            if exec_type is None:
                sys.stderr.write("find: missing argument to `-exec'\n")
                sys.exit(1)
            if exec_type == ';':
                return ExecSemiNode(cmd_tokens)
            else:
                node = ExecPlusNode(cmd_tokens)
                exec_plus_nodes.append(node)
                return node
        else:
            sys.stderr.write(f"find: unknown predicate `{tok}'\n")
            sys.exit(1)

    if not tokens:
        ast = PrintNode()
    else:
        ast = parse_expr()
        if pos < len(tokens):
            sys.stderr.write(f"find: paths must precede expression: `{tokens[pos]}'\n")
            sys.exit(1)
        if not inhibiting_actions:
            ast = AndNode(ast, PrintNode())

    return ast


def traverse_entry(path: str, start_point: str, depth: int, follow_symlinks: bool,
                   options: GlobalOptions, state: TraversalState, ast: Node):
    if options.maxdepth is not None and depth > options.maxdepth:
        return

    try:
        lst = os.lstat(path)
    except OSError as e:
        sys.stderr.write(f"find: ‘{path}’: {e.strerror}\n")
        state.exit_code = 1
        return

    st = lst
    target_st = None
    if follow_symlinks:
        try:
            target_st = os.stat(path)
            st = target_st
        except OSError as e:
            if e.errno == errno.ELOOP:
                sys.stderr.write(f"find: ‘{path}’: {e.strerror}\n")
                state.exit_code = 1
                return
            elif e.errno in (errno.ENOENT, errno.ENOTDIR):
                target_st = None
                st = lst
            else:
                sys.stderr.write(f"find: ‘{path}’: {e.strerror}\n")
                state.exit_code = 1
                return

    is_dir = stat.S_ISDIR(st.st_mode)

    if is_dir:
        dev_ino = (st.st_dev, st.st_ino)
        if dev_ino in state.ancestors:
            sys.stderr.write(f"find: File system loop detected; ‘{path}’ is part of the same file system loop.\n")
            state.exit_code = 1
            return

    can_descend = is_dir and (options.maxdepth is None or depth < options.maxdepth)

    if not options.depth:
        state.pruned = False
        if options.mindepth is None or depth >= options.mindepth:
            ast.evaluate(path, start_point, depth, follow_symlinks, lst, st, state)
        if can_descend and not state.pruned:
            descend(path, start_point, depth, follow_symlinks, options, state, ast, st)
    else:
        if can_descend:
            descend(path, start_point, depth, follow_symlinks, options, state, ast, st)
        if options.mindepth is None or depth >= options.mindepth:
            ast.evaluate(path, start_point, depth, follow_symlinks, lst, st, state)


def descend(path: str, start_point: str, depth: int, follow_symlinks: bool,
            options: GlobalOptions, state: TraversalState, ast: Node, st: os.stat_result):
    dev_ino = (st.st_dev, st.st_ino)
    state.ancestors.add(dev_ino)
    try:
        try:
            entries = os.listdir(path)
        except OSError as e:
            sys.stderr.write(f"find: ‘{path}’: {e.strerror}\n")
            state.exit_code = 1
            return

        for name in entries:
            if path.endswith('/'):
                child_path = path + name
            else:
                child_path = path + '/' + name
            traverse_entry(child_path, start_point, depth + 1, follow_symlinks, options, state, ast)
    finally:
        state.ancestors.remove(dev_ino)


def main():
    args = sys.argv[1:]
    follow_symlinks = False

    while args and args[0] in ('-P', '-L'):
        follow_symlinks = (args[0] == '-L')
        args.pop(0)

    # Starting points
    starting_points = []
    expr_start_idx = len(args)
    for idx, arg in enumerate(args):
        if arg.startswith('-') or arg in ('(', ')', '!'):
            expr_start_idx = idx
            break
        starting_points.append(arg)

    expression_tokens = args[expr_start_idx:]
    if not starting_points:
        starting_points = ['.']

    global_options = GlobalOptions()
    exec_plus_nodes = []
    state = TraversalState()

    try:
        ast = parse_expression(expression_tokens, follow_symlinks, global_options, exec_plus_nodes)
    except Exception as e:
        sys.stderr.write(f"find: error parsing expression: {e}\n")
        sys.exit(1)

    try:
        for sp in starting_points:
            traverse_entry(sp, sp, 0, follow_symlinks, global_options, state, ast)
    except QuitException:
        pass
    finally:
        for node in exec_plus_nodes:
            node.flush(state)

    sys.exit(state.exit_code)


if __name__ == '__main__':
    main()
