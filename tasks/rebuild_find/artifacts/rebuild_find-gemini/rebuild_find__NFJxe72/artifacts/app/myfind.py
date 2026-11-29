#!/usr/bin/env python3
import sys
import os
import stat
import time
import errno
import ctypes
import subprocess

libc = ctypes.CDLL(None)
FNM_CASEFOLD = 16

def fnmatch_c(pat: str, s: str, casefold: bool = False) -> bool:
    flags = FNM_CASEFOLD if casefold else 0
    b_pat = pat.encode('utf-8', errors='surrogateescape')
    b_s = s.encode('utf-8', errors='surrogateescape')
    return libc.fnmatch(b_pat, b_s, flags) == 0

def base_name(path: str) -> str:
    # Mimics gnulib base_name
    p = 0
    n = len(path)
    while p < n and path[p] == '/':
        p += 1
    if p == n:
        return '/'
    last = p
    in_slash = False
    while p < n:
        if path[p] == '/':
            in_slash = True
        else:
            if in_slash:
                last = p
                in_slash = False
        p += 1
    lc = path[last:]
    l = len(lc)
    while l > 1 and lc[l - 1] == '/':
        l -= 1
    has_slash = 1 if l < len(lc) and lc[l] == '/' else 0
    return lc[:l + has_slash]

def compute_h(path: str) -> str:
    # Mimics GNU find %h
    s = list(path)
    n = len(s)
    rax = n - 1
    while rax >= 0 and s[rax] == '/':
        rax -= 1
    if rax > 0:
        if rax + 1 < n and s[rax + 1] == '/':
            s = s[:rax + 1]
    s_str = ''.join(s)
    idx = s_str.rfind('/')
    if idx == -1:
        return '.'
    return s_str[:idx]

class QuitException(Exception):
    pass

class Context:
    def __init__(self, follow_links=False):
        self.follow_links = follow_links
        self.maxdepth = None
        self.mindepth = None
        self.depth_first = False
        self.had_error = False
        self.prune_requested = False
        self.exec_plus_handlers = []

class Item:
    def __init__(self, path, starting_point, depth, st=None, st_l=None, is_broken_symlink=False):
        self.path = path
        self.starting_point = starting_point
        self.depth = depth
        self.st = st       # effective stat (target if follow_links and valid, else lstat)
        self.st_l = st_l   # lstat always
        self.is_broken_symlink = is_broken_symlink

def get_type_char(st_mode):
    if stat.S_ISREG(st_mode):
        return 'f'
    elif stat.S_ISDIR(st_mode):
        return 'd'
    elif stat.S_ISLNK(st_mode):
        return 'l'
    elif stat.S_ISFIFO(st_mode):
        return 'p'
    elif stat.S_ISSOCK(st_mode):
        return 's'
    elif stat.S_ISCHR(st_mode):
        return 'c'
    elif stat.S_ISBLK(st_mode):
        return 'b'
    return 'U'

def get_Y_char(item):
    if not stat.S_ISLNK(item.st_l.st_mode):
        return get_type_char(item.st_l.st_mode)
    try:
        st_target = os.stat(item.path)
        return get_type_char(st_target.st_mode)
    except OSError as e:
        if e.errno == errno.ENOENT:
            return 'N'
        elif e.errno == errno.ELOOP:
            return 'L'
        else:
            return '?'

def c_snprintf(fmt_str: str, val, is_d=False, is_m=False):
    b_fmt = fmt_str.encode('utf-8', errors='surrogateescape')
    if is_d or is_m:
        needed = libc.snprintf(None, 0, b_fmt, int(val))
        buf = ctypes.create_string_buffer(needed + 1)
        libc.snprintf(buf, needed + 1, b_fmt, int(val))
    else:
        b_val = val if isinstance(val, bytes) else str(val).encode('utf-8', errors='surrogateescape')
        needed = libc.snprintf(None, 0, b_fmt, b_val)
        buf = ctypes.create_string_buffer(needed + 1)
        libc.snprintf(buf, needed + 1, b_fmt, b_val)
    return buf.value

def parse_printf_format(fmt: str):
    tokens = []
    i = 0
    n = len(fmt)
    while i < n:
        if fmt[i] == '\\':
            if i + 1 < n:
                c = fmt[i + 1]
                if c == 'n':
                    tokens.append(('LITERAL', b'\n'))
                elif c == 't':
                    tokens.append(('LITERAL', b'\t'))
                elif c == '\\':
                    tokens.append(('LITERAL', b'\\'))
                elif c == '0':
                    tokens.append(('LITERAL', b'\0'))
                else:
                    tokens.append(('LITERAL', ('\\' + c).encode('utf-8', errors='surrogateescape')))
                i += 2
            else:
                tokens.append(('LITERAL', b'\\'))
                i += 1
        elif fmt[i] == '%':
            if i + 1 < n and fmt[i + 1] == '%':
                tokens.append(('LITERAL', b'%'))
                i += 2
                continue
            i += 1
            flags = ''
            while i < n and fmt[i] in '-+ #0':
                flags += fmt[i]
                i += 1
            width = ''
            while i < n and fmt[i].isdigit():
                width += fmt[i]
                i += 1
            precision = ''
            if i < n and fmt[i] == '.':
                precision += '.'
                i += 1
                while i < n and fmt[i].isdigit():
                    precision += fmt[i]
                    i += 1
            if i >= n:
                break
            directive_char = fmt[i]
            i += 1
            time_k = None
            if directive_char == 'T':
                if i < n:
                    time_k = fmt[i]
                    i += 1
                else:
                    time_k = ''
            tokens.append(('DIRECTIVE', flags, width, precision, directive_char, time_k))
        else:
            start = i
            while i < n and fmt[i] not in ('\\', '%'):
                i += 1
            tokens.append(('LITERAL', fmt[start:i].encode('utf-8', errors='surrogateescape')))
    return tokens

def format_item(tokens, item):
    out = []
    for tok in tokens:
        if tok[0] == 'LITERAL':
            out.append(tok[1])
        elif tok[0] == 'DIRECTIVE':
            flags, width, precision, spec, time_k = tok[1:]
            prefix = f"{flags}{width}{precision}"
            if spec == 'p':
                fmt = f"%{prefix}s"
                out.append(c_snprintf(fmt, item.path))
            elif spec == 'f':
                fmt = f"%{prefix}s"
                out.append(c_snprintf(fmt, base_name(item.path)))
            elif spec == 'h':
                fmt = f"%{prefix}s"
                out.append(c_snprintf(fmt, compute_h(item.path)))
            elif spec == 'P':
                fmt = f"%{prefix}s"
                if item.depth == 0:
                    val = ""
                else:
                    sp = item.starting_point
                    val = item.path[len(sp):].lstrip('/')
                out.append(c_snprintf(fmt, val))
            elif spec == 'H':
                fmt = f"%{prefix}s"
                out.append(c_snprintf(fmt, item.starting_point))
            elif spec == 's':
                fmt = f"%{prefix}s"
                out.append(c_snprintf(fmt, str(item.st.st_size)))
            elif spec == 'd':
                fmt = f"%{prefix}d"
                out.append(c_snprintf(fmt, item.depth, is_d=True))
            elif spec == 'm':
                fmt = f"%{prefix}o"
                mode_oct = item.st.st_mode & 0o7777
                out.append(c_snprintf(fmt, mode_oct, is_m=True))
            elif spec == 'M':
                fmt = f"%{prefix}s"
                mode_str = stat.filemode(item.st.st_mode)
                out.append(c_snprintf(fmt, mode_str))
            elif spec == 'y':
                fmt = f"%{prefix}s"
                out.append(c_snprintf(fmt, get_type_char(item.st.st_mode)))
            elif spec == 'Y':
                fmt = f"%{prefix}s"
                out.append(c_snprintf(fmt, get_Y_char(item)))
            elif spec == 'l':
                fmt = f"%{prefix}s"
                if stat.S_ISLNK(item.st.st_mode):
                    try:
                        val = os.readlink(item.path)
                    except OSError:
                        val = ""
                else:
                    val = ""
                out.append(c_snprintf(fmt, val))
            elif spec == 'T':
                fmt = f"%{prefix}s"
                mtime_ns = item.st.st_mtime_ns
                sec = mtime_ns // 1_000_000_000
                nsec = mtime_ns % 1_000_000_000
                if time_k == '@':
                    val = f"{sec}.{nsec:09d}0"
                else:
                    lt = time.localtime(sec)
                    if time_k == 'Y':
                        val = f"{lt.tm_year:04d}"
                    elif time_k == 'm':
                        val = f"{lt.tm_mon:02d}"
                    elif time_k == 'd':
                        val = f"{lt.tm_mday:02d}"
                    elif time_k == 'H':
                        val = f"{lt.tm_hour:02d}"
                    elif time_k == 'M':
                        val = f"{lt.tm_min:02d}"
                    elif time_k == 'S':
                        val = f"{lt.tm_sec:02d}.{nsec:09d}0"
                    else:
                        val = ""
                out.append(c_snprintf(fmt, val))
    return b"".join(out)

# AST Nodes
class Node:
    pass

class UnaryOp(Node):
    def __init__(self, op, operand):
        self.op = op
        self.operand = operand

class BinaryOp(Node):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right

class Primary(Node):
    def __init__(self, func):
        self.func = func

def eval_ast(node, item, ctx):
    if isinstance(node, Primary):
        return node.func(item, ctx)
    elif isinstance(node, UnaryOp):
        return not eval_ast(node.operand, item, ctx)
    elif isinstance(node, BinaryOp):
        if node.op == 'AND':
            if not eval_ast(node.left, item, ctx):
                return False
            return eval_ast(node.right, item, ctx)
        elif node.op == 'OR':
            if eval_ast(node.left, item, ctx):
                return True
            return eval_ast(node.right, item, ctx)
    return True

# Build Predicates
def make_name_pred(pat, casefold):
    def pred(item, ctx):
        bname = base_name(item.path)
        return fnmatch_c(pat, bname, casefold=casefold)
    return pred

def make_path_pred(pat, casefold):
    def pred(item, ctx):
        return fnmatch_c(pat, item.path, casefold=casefold)
    return pred

def make_type_pred(type_chars_set):
    def pred(item, ctx):
        tc = get_type_char(item.st.st_mode)
        return tc in type_chars_set
    return pred

def make_xtype_pred(type_chars_set):
    def pred(item, ctx):
        if stat.S_ISLNK(item.st_l.st_mode):
            try:
                st_target = os.stat(item.path)
                tc = get_type_char(st_target.st_mode)
            except OSError as e:
                if e.errno == errno.ELOOP:
                    ctx.had_error = True
                    sys.stderr.write(f"find: '{item.path}': Too many levels of symbolic links\n")
                    return False
                tc = 'l'
            if ctx.follow_links:
                tc = 'l'
        else:
            tc = get_type_char(item.st.st_mode)
        return tc in type_chars_set
    return pred

def make_empty_pred():
    def pred(item, ctx):
        st = item.st
        if stat.S_ISREG(st.st_mode):
            return st.st_size == 0
        elif stat.S_ISDIR(st.st_mode):
            try:
                with os.scandir(item.path) as it:
                    for _ in it:
                        return False
                return True
            except OSError:
                ctx.had_error = True
                return False
        return False
    return pred

def make_size_pred(size_str):
    prefix = ''
    s = size_str
    if s.startswith('+') or s.startswith('-'):
        prefix = s[0]
        s = s[1:]
    suffix = 'b'
    if s and s[-1] in 'cwbkMG':
        suffix = s[-1]
        s = s[:-1]
    units_target = int(s)
    unit_bytes = {
        'c': 1,
        'w': 2,
        'b': 512,
        'k': 1024,
        'M': 1024 * 1024,
        'G': 1024 * 1024 * 1024,
    }[suffix]

    def pred(item, ctx):
        sz = item.st.st_size
        if sz == 0:
            units = 0
        else:
            units = (sz + unit_bytes - 1) // unit_bytes
        if prefix == '+':
            return units > units_target
        elif prefix == '-':
            return units < units_target
        else:
            return units == units_target
    return pred

def make_perm_pred(perm_str):
    prefix = ''
    p = perm_str
    if p.startswith('-') or p.startswith('/'):
        prefix = p[0]
        p = p[1:]
    target_mode = int(p, 8)

    def pred(item, ctx):
        fmode = item.st.st_mode & 0o7777
        if prefix == '-':
            return (fmode & target_mode) == target_mode
        elif prefix == '/':
            if target_mode == 0:
                return True
            return bool(fmode & target_mode)
        else:
            return fmode == target_mode
    return pred

def make_newer_pred(ref_path, follow_links):
    try:
        if follow_links:
            ref_st = os.stat(ref_path)
        else:
            ref_st = os.lstat(ref_path)
    except OSError as e:
        sys.stderr.write(f"find: '{ref_path}': {e.strerror}\n")
        sys.exit(1)
    ref_mtime_ns = ref_st.st_mtime_ns

    def pred(item, ctx):
        return item.st.st_mtime_ns > ref_mtime_ns
    return pred

def make_links_pred(links_str):
    prefix = ''
    s = links_str
    if s.startswith('+') or s.startswith('-'):
        prefix = s[0]
        s = s[1:]
    target = int(s)

    def pred(item, ctx):
        nlink = item.st.st_nlink
        if prefix == '+':
            return nlink > target
        elif prefix == '-':
            return nlink < target
        else:
            return nlink == target
    return pred

def make_print_pred():
    def pred(item, ctx):
        sys.stdout.buffer.write(item.path.encode('utf-8', errors='surrogateescape') + b'\n')
        return True
    return pred

def make_print0_pred():
    def pred(item, ctx):
        sys.stdout.buffer.write(item.path.encode('utf-8', errors='surrogateescape') + b'\0')
        return True
    return pred

def make_printf_pred(fmt_str):
    parsed = parse_printf_format(fmt_str)
    def pred(item, ctx):
        sys.stdout.buffer.write(format_item(parsed, item))
        return True
    return pred

def make_prune_pred():
    def pred(item, ctx):
        ctx.prune_requested = True
        return True
    return pred

def make_quit_pred():
    def pred(item, ctx):
        raise QuitException()
    return pred

def make_exec_semi_pred(cmd_args):
    def pred(item, ctx):
        resolved_args = []
        for a in cmd_args:
            resolved_args.append(a.replace('{}', item.path))
        try:
            res = subprocess.run(resolved_args)
            return res.returncode == 0
        except OSError:
            ctx.had_error = True
            return False
    return pred

class ExecPlusHandler:
    def __init__(self, cmd_prefix, ctx):
        self.cmd_prefix = cmd_prefix
        self.files = []
        self.ctx = ctx

    def add(self, path):
        self.files.append(path)

    def flush(self):
        if not self.files:
            return
        cmd = list(self.cmd_prefix) + self.files
        self.files = []
        try:
            res = subprocess.run(cmd)
            if res.returncode != 0:
                self.ctx.had_error = True
        except OSError:
            self.ctx.had_error = True

def make_exec_plus_pred(cmd_prefix, ctx):
    handler = ExecPlusHandler(cmd_prefix, ctx)
    ctx.exec_plus_handlers.append(handler)
    def pred(item, ctx):
        handler.add(item.path)
        return True
    return pred

def parse_command_line(argv):
    i = 0
    n = len(argv)
    follow_links = False

    # Options before starting points: -P, -L
    while i < n and argv[i] in ('-P', '-L'):
        if argv[i] == '-L':
            follow_links = True
        elif argv[i] == '-P':
            follow_links = False
        i += 1

    ctx = Context(follow_links=follow_links)

    # Starting points
    starting_points = []
    expr_start = None
    while i < n:
        arg = argv[i]
        if arg.startswith('-') or arg in ('(', ')', '!'):
            expr_start = i
            break
        starting_points.append(arg)
        i += 1

    if not starting_points:
        starting_points = ['.']

    raw_tokens = argv[expr_start:] if expr_start is not None else []
    
    # First pass over raw_tokens: extract global options and build predicate tokens
    i = 0
    num_tokens = len(raw_tokens)
    parsed_tokens = []
    has_print_action = False

    while i < num_tokens:
        tok = raw_tokens[i]
        if tok == '-maxdepth':
            ctx.maxdepth = int(raw_tokens[i + 1])
            parsed_tokens.append(('PRIMARY', lambda item, c: True))
            i += 2
        elif tok == '-mindepth':
            ctx.mindepth = int(raw_tokens[i + 1])
            parsed_tokens.append(('PRIMARY', lambda item, c: True))
            i += 2
        elif tok == '-depth':
            ctx.depth_first = True
            parsed_tokens.append(('PRIMARY', lambda item, c: True))
            i += 1
        elif tok in ('(', ')'):
            parsed_tokens.append((tok, tok))
            i += 1
        elif tok in ('!', '-not'):
            parsed_tokens.append(('OP', '!'))
            i += 1
        elif tok in ('-a', '-and'):
            parsed_tokens.append(('OP', 'AND'))
            i += 1
        elif tok in ('-o', '-or'):
            parsed_tokens.append(('OP', 'OR'))
            i += 1
        elif tok == '-name':
            parsed_tokens.append(('PRIMARY', make_name_pred(raw_tokens[i + 1], casefold=False)))
            i += 2
        elif tok == '-iname':
            parsed_tokens.append(('PRIMARY', make_name_pred(raw_tokens[i + 1], casefold=True)))
            i += 2
        elif tok == '-path':
            parsed_tokens.append(('PRIMARY', make_path_pred(raw_tokens[i + 1], casefold=False)))
            i += 2
        elif tok == '-ipath':
            parsed_tokens.append(('PRIMARY', make_path_pred(raw_tokens[i + 1], casefold=True)))
            i += 2
        elif tok == '-type':
            type_chars = set(raw_tokens[i + 1].split(','))
            parsed_tokens.append(('PRIMARY', make_type_pred(type_chars)))
            i += 2
        elif tok == '-xtype':
            type_chars = set(raw_tokens[i + 1].split(','))
            parsed_tokens.append(('PRIMARY', make_xtype_pred(type_chars)))
            i += 2
        elif tok == '-empty':
            parsed_tokens.append(('PRIMARY', make_empty_pred()))
            i += 1
        elif tok == '-size':
            parsed_tokens.append(('PRIMARY', make_size_pred(raw_tokens[i + 1])))
            i += 2
        elif tok == '-perm':
            parsed_tokens.append(('PRIMARY', make_perm_pred(raw_tokens[i + 1])))
            i += 2
        elif tok == '-newer':
            parsed_tokens.append(('PRIMARY', make_newer_pred(raw_tokens[i + 1], ctx.follow_links)))
            i += 2
        elif tok == '-links':
            parsed_tokens.append(('PRIMARY', make_links_pred(raw_tokens[i + 1])))
            i += 2
        elif tok == '-true':
            parsed_tokens.append(('PRIMARY', lambda item, c: True))
            i += 1
        elif tok == '-false':
            parsed_tokens.append(('PRIMARY', lambda item, c: False))
            i += 1
        elif tok == '-print':
            has_print_action = True
            parsed_tokens.append(('PRIMARY', make_print_pred()))
            i += 1
        elif tok == '-print0':
            has_print_action = True
            parsed_tokens.append(('PRIMARY', make_print0_pred()))
            i += 1
        elif tok == '-printf':
            has_print_action = True
            parsed_tokens.append(('PRIMARY', make_printf_pred(raw_tokens[i + 1])))
            i += 2
        elif tok == '-prune':
            parsed_tokens.append(('PRIMARY', make_prune_pred()))
            i += 1
        elif tok == '-quit':
            parsed_tokens.append(('PRIMARY', make_quit_pred()))
            i += 1
        elif tok == '-exec':
            has_print_action = True
            j = i + 1
            cmd_args = []
            while j < num_tokens and raw_tokens[j] not in (';', '+'):
                cmd_args.append(raw_tokens[j])
                j += 1
            if j < num_tokens and raw_tokens[j] == ';':
                parsed_tokens.append(('PRIMARY', make_exec_semi_pred(cmd_args)))
                i = j + 1
            elif j < num_tokens and raw_tokens[j] == '+':
                if not cmd_args or cmd_args[-1] != '{}':
                    sys.stderr.write("find: missing argument to `-exec'\n")
                    sys.exit(1)
                cmd_prefix = cmd_args[:-1]
                parsed_tokens.append(('PRIMARY', make_exec_plus_pred(cmd_prefix, ctx)))
                i = j + 1
            else:
                raise ValueError("Missing delimiter for -exec")
        else:
            raise ValueError(f"Unknown predicate {tok}")

    # If no action was specified that inhibits default -print, append default -print
    if not has_print_action:
        if parsed_tokens:
            wrapped = [('(', '(')] + parsed_tokens + [(')', ')')]
            wrapped.append(('OP', 'AND'))
            wrapped.append(('PRIMARY', make_print_pred()))
            parsed_tokens = wrapped
        else:
            parsed_tokens = [('PRIMARY', make_print_pred())]

    # Insert implied AND between adjacent primaries / parens
    def can_end(t):
        return t[0] in ('PRIMARY', ')')
    def can_start(t):
        return t[0] in ('PRIMARY', '(') or (t[0] == 'OP' and t[1] == '!')

    full_tokens = []
    for idx, t in enumerate(parsed_tokens):
        if idx > 0 and can_end(parsed_tokens[idx - 1]) and can_start(t):
            full_tokens.append(('OP', 'AND'))
        full_tokens.append(t)

    # Shunting-yard algorithm to build AST
    output = []
    op_stack = []
    prec = {'OR': 1, 'AND': 2, '!': 3}

    for ttype, val in full_tokens:
        if ttype == 'PRIMARY':
            output.append(Primary(val))
        elif ttype == '(':
            op_stack.append(('(', '('))
        elif ttype == ')':
            while op_stack and op_stack[-1][0] != '(':
                op, _ = op_stack.pop()
                if op == '!':
                    operand = output.pop()
                    output.append(UnaryOp(op, operand))
                else:
                    right = output.pop()
                    left = output.pop()
                    output.append(BinaryOp(op, left, right))
            if not op_stack:
                raise ValueError("Mismatched parens")
            op_stack.pop()
        elif ttype == 'OP':
            op = val
            if op == '!':
                while op_stack and op_stack[-1][0] != '(' and prec.get(op_stack[-1][0], 0) > prec[op]:
                    top_op, _ = op_stack.pop()
                    if top_op == '!':
                        operand = output.pop()
                        output.append(UnaryOp(top_op, operand))
                    else:
                        right = output.pop()
                        left = output.pop()
                        output.append(BinaryOp(top_op, left, right))
                op_stack.append(('!', '!'))
            else:
                while op_stack and op_stack[-1][0] != '(' and prec.get(op_stack[-1][0], 0) >= prec[op]:
                    top_op, _ = op_stack.pop()
                    if top_op == '!':
                        operand = output.pop()
                        output.append(UnaryOp(top_op, operand))
                    else:
                        right = output.pop()
                        left = output.pop()
                        output.append(BinaryOp(top_op, left, right))
                op_stack.append((op, op))

    while op_stack:
        top_op, _ = op_stack.pop()
        if top_op == '(':
            raise ValueError("Mismatched parens")
        if top_op == '!':
            operand = output.pop()
            output.append(UnaryOp(top_op, operand))
        else:
            right = output.pop()
            left = output.pop()
            output.append(BinaryOp(top_op, left, right))

    ast = output[0] if output else None
    return ctx, starting_points, ast

def process_file(ast, item, ctx):
    if ctx.mindepth is not None and item.depth < ctx.mindepth:
        return True
    try:
        return eval_ast(ast, item, ctx)
    except QuitException:
        raise
    except Exception:
        ctx.had_error = True
        return False

def traverse(ast, ctx, starting_points):
    try:
        for sp in starting_points:
            follow = ctx.follow_links or sp.endswith('/')
            try:
                st_l = os.lstat(sp)
            except OSError as e:
                ctx.had_error = True
                sys.stderr.write(f"find: '{sp}': {e.strerror}\n")
                continue

            is_broken = False
            if follow and stat.S_ISLNK(st_l.st_mode):
                try:
                    st = os.stat(sp)
                except OSError as e:
                    if e.errno == errno.ELOOP:
                        ctx.had_error = True
                        sys.stderr.write(f"find: '{sp}': Too many levels of symbolic links\n")
                        continue
                    st = st_l
                    is_broken = True
            else:
                st = st_l

            ancestors = set()
            if stat.S_ISDIR(st.st_mode):
                ancestors.add((st.st_dev, st.st_ino))

            item = Item(sp, sp, 0, st=st, st_l=st_l, is_broken_symlink=is_broken)
            traverse_dir(ast, ctx, item, ancestors)

    except QuitException:
        pass
    finally:
        for h in ctx.exec_plus_handlers:
            h.flush()

def traverse_dir(ast, ctx, item, ancestors):
    is_dir = stat.S_ISDIR(item.st.st_mode)
    ctx.prune_requested = False

    if not ctx.depth_first:
        process_file(ast, item, ctx)

    prune = ctx.prune_requested
    can_descend = is_dir and not prune
    if ctx.maxdepth is not None and item.depth >= ctx.maxdepth:
        can_descend = False

    if can_descend:
        try:
            with os.scandir(item.path) as it:
                entries = list(it)
        except OSError as e:
            ctx.had_error = True
            sys.stderr.write(f"find: '{item.path}': {e.strerror}\n")
            entries = []

        for entry in entries:
            child_name = entry.name
            if item.path.endswith('/'):
                child_path = item.path + child_name
            else:
                child_path = item.path + '/' + child_name

            try:
                c_st_l = os.lstat(child_path)
            except OSError as e:
                ctx.had_error = True
                sys.stderr.write(f"find: '{child_path}': {e.strerror}\n")
                continue

            c_is_broken = False
            if ctx.follow_links and stat.S_ISLNK(c_st_l.st_mode):
                try:
                    c_st = os.stat(child_path)
                except OSError as e:
                    if e.errno == errno.ELOOP:
                        ctx.had_error = True
                        sys.stderr.write(f"find: '{child_path}': Too many levels of symbolic links\n")
                        continue
                    c_st = c_st_l
                    c_is_broken = True
            else:
                c_st = c_st_l

            c_is_dir = stat.S_ISDIR(c_st.st_mode)

            # File system loop detection under -L
            if ctx.follow_links and c_is_dir:
                key = (c_st.st_dev, c_st.st_ino)
                if key in ancestors:
                    ctx.had_error = True
                    sys.stderr.write(f"find: File system loop detected; '{child_path}' is part of the same file system loop\n")
                    continue

            new_ancestors = set(ancestors)
            if c_is_dir:
                new_ancestors.add((c_st.st_dev, c_st.st_ino))

            c_item = Item(child_path, item.starting_point, item.depth + 1, st=c_st, st_l=c_st_l, is_broken_symlink=c_is_broken)
            traverse_dir(ast, ctx, c_item, new_ancestors)

    if ctx.depth_first:
        process_file(ast, item, ctx)

def main():
    ctx, starting_points, ast = parse_command_line(sys.argv[1:])
    traverse(ast, ctx, starting_points)
    sys.exit(1 if ctx.had_error else 0)

if __name__ == '__main__':
    main()
