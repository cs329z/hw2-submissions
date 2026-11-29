#!/usr/bin/env python3
import sys
import os
import stat
import time
import subprocess
import ctypes
import re

try:
    libc = ctypes.CDLL(None)
    libc.fnmatch.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
    libc.fnmatch.restype = ctypes.c_int
    FNM_CASEFOLD = (1 << 4)
    def c_fnmatch(pattern, string, casefold=False):
        flags = FNM_CASEFOLD if casefold else 0
        p_bytes = pattern if isinstance(pattern, bytes) else os.fsencode(pattern)
        s_bytes = string if isinstance(string, bytes) else os.fsencode(string)
        return libc.fnmatch(p_bytes, s_bytes, flags) == 0
except Exception:
    import fnmatch
    def c_fnmatch(pattern, string, casefold=False):
        if casefold:
            return fnmatch.fnmatchcase(string.lower(), pattern.lower())
        return fnmatch.fnmatchcase(string, pattern)

class QuitException(Exception):
    pass

class ExecPlusCollector:
    def __init__(self, cmd_prefix):
        self.cmd_prefix = cmd_prefix
        self.files = []
        self.had_error = False

    def add(self, filepath):
        self.files.append(filepath)

    def flush(self):
        if not self.files:
            return
        cmd = self.cmd_prefix + self.files
        try:
            res = subprocess.run(cmd)
            if res.returncode != 0:
                self.had_error = True
        except Exception:
            self.had_error = True
        self.files = []

def parse_size_spec(val):
    sign = 0
    if val.startswith('+'):
        sign = 1
        val = val[1:]
    elif val.startswith('-'):
        sign = -1
        val = val[1:]
    
    unit = 'b' # default 512-byte blocks
    if val and val[-1] in ('c', 'w', 'b', 'k', 'M', 'G'):
        unit = val[-1]
        val = val[:-1]
    
    num = int(val)
    return sign, num, unit

def match_size(file_size, sign, num, unit):
    if unit == 'c':
        cur = file_size
    elif unit == 'w':
        cur = (file_size + 1) // 2
    elif unit == 'b':
        cur = (file_size + 511) // 512
    elif unit == 'k':
        cur = (file_size + 1023) // 1024
    elif unit == 'M':
        cur = (file_size + 1048575) // (1024 * 1024)
    elif unit == 'G':
        cur = (file_size + 1073741823) // (1024 * 1024 * 1024)
    else:
        cur = (file_size + 511) // 512

    if sign == 0:
        return cur == num
    elif sign > 0:
        return cur > num
    else:
        return cur < num

def mode_to_symbolic(st_mode):
    if stat.S_ISDIR(st_mode): res = ['d']
    elif stat.S_ISLNK(st_mode): res = ['l']
    elif stat.S_ISCHR(st_mode): res = ['c']
    elif stat.S_ISBLK(st_mode): res = ['b']
    elif stat.S_ISFIFO(st_mode): res = ['p']
    elif stat.S_ISSOCK(st_mode): res = ['s']
    else: res = ['-']
    
    # user
    res.append('r' if st_mode & stat.S_IRUSR else '-')
    res.append('w' if st_mode & stat.S_IWUSR else '-')
    if st_mode & stat.S_ISUID:
        res.append('s' if st_mode & stat.S_IXUSR else 'S')
    else:
        res.append('x' if st_mode & stat.S_IXUSR else '-')
        
    # group
    res.append('r' if st_mode & stat.S_IRGRP else '-')
    res.append('w' if st_mode & stat.S_IWGRP else '-')
    if st_mode & stat.S_ISGID:
        res.append('s' if st_mode & stat.S_IXGRP else 'S')
    else:
        res.append('x' if st_mode & stat.S_IXGRP else '-')
        
    # other
    res.append('r' if st_mode & stat.S_IROTH else '-')
    res.append('w' if st_mode & stat.S_IWOTH else '-')
    if st_mode & stat.S_ISVTX:
        res.append('t' if st_mode & stat.S_IXOTH else 'T')
    else:
        res.append('x' if st_mode & stat.S_IXOTH else '-')
        
    return ''.join(res)

def get_type_char(st_mode):
    if stat.S_ISDIR(st_mode): return 'd'
    if stat.S_ISLNK(st_mode): return 'l'
    if stat.S_ISREG(st_mode): return 'f'
    if stat.S_ISFIFO(st_mode): return 'p'
    if stat.S_ISSOCK(st_mode): return 's'
    if stat.S_ISBLK(st_mode): return 'b'
    if stat.S_ISCHR(st_mode): return 'c'
    return 'U'

PRINTF_TOKEN_RE = re.compile(
    r'\\([nt\\0])|'
    r'%([#0+\- ]*)(\d*)(?:\.(\d+))?(?:T([YmdHMS@])|([%pfhPHsdmMyYl]))|'
    r'%'
)

def evaluate_printf(fmt, info):
    out_parts = []
    last_end = 0
    for m in PRINTF_TOKEN_RE.finditer(fmt):
        start, end = m.span()
        if start > last_end:
            out_parts.append(fmt[last_end:start].encode('utf-8', errors='surrogateescape'))
        last_end = end
        
        esc, flags, width, prec, time_k, direct = m.groups()
        if esc is not None:
            if esc == 'n': out_parts.append(b'\n')
            elif esc == 't': out_parts.append(b'\t')
            elif esc == '\\': out_parts.append(b'\\')
            elif esc == '0': out_parts.append(b'\x00')
        elif time_k is not None:
            st = info['st']
            ns = st.st_mtime_ns
            sec = ns // 1_000_000_000
            rem = ns % 1_000_000_000
            lt = time.localtime(sec)
            if time_k == '@':
                val = f"{sec}.{rem:09d}0"
            elif time_k == 'Y':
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
                val = f"{lt.tm_sec:02d}.{rem:09d}0"
            else:
                val = ''
                
            if prec:
                val = val[:int(prec)]
            w = int(width) if width else 0
            if '-' in flags:
                formatted = val.ljust(w)
            else:
                formatted = val.rjust(w)
            out_parts.append(formatted.encode('utf-8', errors='surrogateescape'))
        elif direct is not None:
            if direct == '%':
                out_parts.append(b'%')
            elif direct == 'm':
                st = info['st']
                mode = st.st_mode & 0o7777
                fmt_spec = '%'
                if '-' in flags: fmt_spec += '-'
                if '+' in flags: fmt_spec += '+'
                if ' ' in flags: fmt_spec += ' '
                if '#' in flags: fmt_spec += '#'
                if '0' in flags: fmt_spec += '0'
                if width: fmt_spec += width
                if prec: fmt_spec += '.' + prec
                fmt_spec += 'o'
                buf = ctypes.create_string_buffer(100)
                libc.sprintf(buf, fmt_spec.encode(), ctypes.c_ulong(mode))
                out_parts.append(buf.value)
            elif direct == 'd':
                depth = info['depth']
                fmt_spec = '%'
                if '-' in flags: fmt_spec += '-'
                if '+' in flags: fmt_spec += '+'
                if ' ' in flags: fmt_spec += ' '
                if '#' in flags: fmt_spec += '#'
                if '0' in flags: fmt_spec += '0'
                if width: fmt_spec += width
                if prec: fmt_spec += '.' + prec
                fmt_spec += 'd'
                buf = ctypes.create_string_buffer(100)
                libc.sprintf(buf, fmt_spec.encode(), ctypes.c_long(depth))
                out_parts.append(buf.value)
            elif direct == 's':
                st = info['st']
                size = st.st_size
                val = str(size)
                if prec:
                    val = val[:int(prec)]
                w = int(width) if width else 0
                if '-' in flags:
                    formatted = val.ljust(w)
                else:
                    formatted = val.rjust(w)
                out_parts.append(formatted.encode('utf-8', errors='surrogateescape'))
            else:
                if direct == 'p': val = info['p']
                elif direct == 'f': val = info['f']
                elif direct == 'h': val = info['h']
                elif direct == 'P': val = info['P']
                elif direct == 'H': val = info['H']
                elif direct == 'M': val = info['M']
                elif direct == 'y': val = info['y']
                elif direct == 'Y': val = info['Y']
                elif direct == 'l': val = info['l']
                else: val = ''
                
                if prec:
                    val = val[:int(prec)]
                w = int(width) if width else 0
                if '-' in flags:
                    formatted = val.ljust(w)
                else:
                    formatted = val.rjust(w)
                out_parts.append(formatted.encode('utf-8', errors='surrogateescape'))
        else:
            out_parts.append(b'%')
            
    if last_end < len(fmt):
        out_parts.append(fmt[last_end:].encode('utf-8', errors='surrogateescape'))
        
    return b''.join(out_parts)

def get_h_f(p, is_start_point):
    if not is_start_point:
        idx = p.rfind('/')
        if idx == 0:
            h = '/'
        else:
            h = p[:idx]
        f = p[idx+1:]
        return h, f

    if '/' not in p:
        return '.', p
    if p.replace('/', '') == '':
        return p[:-1], '/'

    p_strip = p.rstrip('/')
    trailing_count = len(p) - len(p_strip)
    f_base = p_strip if '/' not in p_strip else p_strip[p_strip.rfind('/')+1:]
    f = f_base + ('/' if trailing_count > 0 else '')

    if trailing_count > 0:
        if p == './':
            return '.', f
        if p_strip == '..':
            return '.', f
        if p_strip == '.':
            return p[:-1], f
        if '/' not in p_strip:
            return p[:-1], f
        idx = p_strip.rfind('/')
        dirpart = p_strip[:idx]
        return ('' if dirpart == '' else dirpart), f

    idx = p.rfind('/')
    dirpart = p[:idx]
    return ('' if dirpart == '' else dirpart), f

def parse_args(argv):
    i = 0
    follow_symlinks = False
    while i < len(argv):
        arg = argv[i]
        if arg == '-P':
            follow_symlinks = False
            i += 1
        elif arg == '-L':
            follow_symlinks = True
            i += 1
        else:
            break

    KNOWN_PREDICATES = {
        '-maxdepth', '-mindepth', '-depth',
        '-name', '-iname', '-path', '-ipath',
        '-type', '-xtype', '-empty', '-size',
        '-perm', '-newer', '-links', '-true', '-false',
        '-print', '-print0', '-prune', '-quit',
        '-exec', '-printf',
        '-a', '-and', '-o', '-or', '-not', '!', '(', ')'
    }
    
    starting_points = []
    while i < len(argv):
        arg = argv[i]
        if arg in KNOWN_PREDICATES or arg.startswith('-') or arg in ('(', ')'):
            break
        starting_points.append(arg)
        i += 1
        
    expr_tokens = argv[i:]
    if not starting_points:
        starting_points = ['.']
        
    return follow_symlinks, starting_points, expr_tokens

def parse_expression(tokens, exec_collectors):
    maxdepth = None
    mindepth = None
    depth_first = False
    
    items = []
    i = 0
    n = len(tokens)
    
    while i < n:
        tok = tokens[i]
        if tok == '-maxdepth':
            maxdepth = int(tokens[i+1])
            i += 2
        elif tok == '-mindepth':
            mindepth = int(tokens[i+1])
            i += 2
        elif tok == '-depth':
            depth_first = True
            i += 1
        elif tok in ('-name', '-iname', '-path', '-ipath', '-type', '-xtype', '-size', '-perm', '-newer', '-links', '-printf'):
            items.append((tok, tokens[i+1]))
            i += 2
        elif tok in ('-empty', '-true', '-false', '-print', '-print0', '-prune', '-quit'):
            items.append((tok,))
            i += 1
        elif tok in ('(', ')', '!', '-not', '-a', '-and', '-o', '-or'):
            items.append((tok,))
            i += 1
        elif tok == '-exec':
            exec_args = []
            i += 1
            is_plus = False
            while i < n:
                if tokens[i] == ';':
                    i += 1
                    break
                elif tokens[i] == '+':
                    if exec_args and exec_args[-1] == '{}':
                        is_plus = True
                        i += 1
                        break
                    else:
                        exec_args.append(tokens[i])
                        i += 1
                else:
                    exec_args.append(tokens[i])
                    i += 1
            if is_plus:
                collector = ExecPlusCollector(exec_args[:-1])
                exec_collectors.append(collector)
                items.append(('-exec_plus', collector))
            else:
                items.append(('-exec_semi', exec_args))
        else:
            i += 1
            
    has_print_action = False
    for item in items:
        tok = item[0]
        if tok in ('-print', '-print0', '-printf', '-exec_semi', '-exec_plus'):
            has_print_action = True
            break
            
    if not has_print_action:
        if items:
            items = [('(',)] + items + [(')',), ('-print',)]
        else:
            items = [('-print',)]
            
    def is_operand_end(item):
        tok = item[0]
        return tok not in ('(', '!', '-not', '-a', '-and', '-o', '-or') or tok == ')'
        
    def is_operand_start(item):
        tok = item[0]
        return tok not in (')', '-a', '-and', '-o', '-or')
        
    expanded_items = []
    for idx, item in enumerate(items):
        if idx > 0 and is_operand_end(items[idx-1]) and is_operand_start(item):
            expanded_items.append(('-a',))
        expanded_items.append(item)
        
    output_queue = []
    op_stack = []
    
    for item in expanded_items:
        tok = item[0]
        if tok in ('!', '-not'):
            op_stack.append(('NOT',))
        elif tok in ('-a', '-and'):
            while op_stack and op_stack[-1][0] in ('NOT', 'AND'):
                output_queue.append(op_stack.pop())
            op_stack.append(('AND',))
        elif tok in ('-o', '-or'):
            while op_stack and op_stack[-1][0] in ('NOT', 'AND', 'OR'):
                output_queue.append(op_stack.pop())
            op_stack.append(('OR',))
        elif tok == '(':
            op_stack.append(('(',))
        elif tok == ')':
            while op_stack and op_stack[-1][0] != '(':
                output_queue.append(op_stack.pop())
            if op_stack and op_stack[-1][0] == '(':
                op_stack.pop()
        else:
            output_queue.append(item)
            
    while op_stack:
        output_queue.append(op_stack.pop())
        
    ast_stack = []
    for item in output_queue:
        tok = item[0]
        if tok == 'NOT':
            operand = ast_stack.pop()
            ast_stack.append(('NOT', operand))
        elif tok == 'AND':
            r = ast_stack.pop()
            l = ast_stack.pop()
            ast_stack.append(('AND', l, r))
        elif tok == 'OR':
            r = ast_stack.pop()
            l = ast_stack.pop()
            ast_stack.append(('OR', l, r))
        else:
            ast_stack.append(item)
            
    ast = ast_stack[0] if ast_stack else None
    return maxdepth, mindepth, depth_first, ast

def eval_ast(node, ctx):
    tok = node[0]
    if tok == 'AND':
        left = eval_ast(node[1], ctx)
        if not left:
            return False
        return eval_ast(node[2], ctx)
    elif tok == 'OR':
        left = eval_ast(node[1], ctx)
        if left:
            return True
        return eval_ast(node[2], ctx)
    elif tok == 'NOT':
        return not eval_ast(node[1], ctx)
    
    # Primaries
    if tok == '-true':
        return True
    elif tok == '-false':
        return False
    elif tok == '-name':
        return c_fnmatch(node[1], ctx['f_pure'], casefold=False)
    elif tok == '-iname':
        return c_fnmatch(node[1], ctx['f_pure'], casefold=True)
    elif tok == '-path':
        return c_fnmatch(node[1], ctx['p'], casefold=False)
    elif tok == '-ipath':
        return c_fnmatch(node[1], ctx['p'], casefold=True)
    elif tok == '-type':
        types = node[1].split(',')
        return ctx['type_char'] in types
    elif tok == '-xtype':
        if ctx['symlink_loop']:
            ctx['global_state']['had_error'] = True
            sys.stderr.write(f"find: ‘{ctx['p']}’: Too many levels of symbolic links\n")
            return False
        types = node[1].split(',')
        return ctx['xtype_char'] in types
    elif tok == '-empty':
        st = ctx['st']
        if stat.S_ISDIR(st.st_mode):
            try:
                entries = os.listdir(ctx['p'])
                return len(entries) == 0
            except Exception:
                return False
        elif stat.S_ISREG(st.st_mode):
            return st.st_size == 0
        return False
    elif tok == '-size':
        sign, num, unit = parse_size_spec(node[1])
        return match_size(ctx['st'].st_size, sign, num, unit)
    elif tok == '-perm':
        val = node[1]
        mode = ctx['st'].st_mode & 0o7777
        if val.startswith('-'):
            req = int(val[1:], 8)
            return (mode & req) == req
        elif val.startswith('/'):
            req = int(val[1:], 8)
            if req == 0:
                return True
            return (mode & req) != 0
        else:
            req = int(val, 8)
            return mode == req
    elif tok == '-newer':
        ref_file = node[1]
        try:
            ref_st = os.stat(ref_file)
            return ctx['st'].st_mtime_ns > ref_st.st_mtime_ns
        except Exception:
            ctx['global_state']['had_error'] = True
            return False
    elif tok == '-links':
        val = node[1]
        nlink = ctx['st'].st_nlink
        if val.startswith('+'):
            return nlink > int(val[1:])
        elif val.startswith('-'):
            return nlink < int(val[1:])
        else:
            return nlink == int(val)
    elif tok == '-print':
        p_bytes = ctx['p'].encode('utf-8', errors='surrogateescape')
        sys.stdout.buffer.write(p_bytes + b'\n')
        return True
    elif tok == '-print0':
        p_bytes = ctx['p'].encode('utf-8', errors='surrogateescape')
        sys.stdout.buffer.write(p_bytes + b'\x00')
        return True
    elif tok == '-prune':
        ctx['pruned'][0] = True
        return True
    elif tok == '-quit':
        raise QuitException()
    elif tok == '-printf':
        res = evaluate_printf(node[1], ctx)
        sys.stdout.buffer.write(res)
        return True
    elif tok == '-exec_semi':
        cmd_template = node[1]
        p_str = ctx['p']
        cmd = [p_str if c == '{}' else c for c in cmd_template]
        try:
            res = subprocess.run(cmd)
            return res.returncode == 0
        except Exception:
            return False
    elif tok == '-exec_plus':
        collector = node[1]
        collector.add(ctx['p'])
        return True
        
    return True

def process_file_info(path, H, P, depth, is_start_point, follow_symlinks):
    try:
        lst = os.lstat(path)
    except Exception as e:
        sys.stderr.write(f"find: ‘{path}’: {e.strerror}\n")
        return None

    is_symlink = stat.S_ISLNK(lst.st_mode)
    broken_symlink = False
    symlink_loop = False
    target_st = None
    
    if is_symlink:
        try:
            target_st = os.stat(path)
        except OSError as e:
            if e.errno == 40: # ELOOP
                symlink_loop = True
            else:
                broken_symlink = True

    if follow_symlinks:
        if is_symlink and not broken_symlink and not symlink_loop:
            st = target_st
        else:
            st = lst
    else:
        st = lst

    h, f = get_h_f(path, is_start_point)
    f_pure = f.rstrip('/')
    
    y = get_type_char(st.st_mode)
    if is_symlink:
        if symlink_loop:
            Y = 'L'
        elif broken_symlink:
            Y = 'N'
        elif target_st is not None:
            Y = get_type_char(target_st.st_mode)
        else:
            Y = '?'
    else:
        Y = y

    if follow_symlinks:
        xtype_char = get_type_char(lst.st_mode)
    else:
        if is_symlink:
            if broken_symlink:
                xtype_char = 'l'
            elif symlink_loop:
                xtype_char = '?'
            elif target_st is not None:
                xtype_char = get_type_char(target_st.st_mode)
            else:
                xtype_char = '?'
        else:
            xtype_char = get_type_char(lst.st_mode)

    type_char = get_type_char(st.st_mode)
    mode_str = mode_to_symbolic(st.st_mode)

    if stat.S_ISLNK(st.st_mode):
        try:
            link_target = os.readlink(path)
        except Exception:
            link_target = ''
    else:
        link_target = ''

    return {
        'path': path,
        'p': path,
        'h': h,
        'f': f,
        'f_pure': f_pure,
        'H': H,
        'P': P,
        'depth': depth,
        'st': st,
        'lst': lst,
        'target_st': target_st,
        'is_symlink': is_symlink,
        'broken_symlink': broken_symlink,
        'symlink_loop': symlink_loop,
        'type_char': type_char,
        'xtype_char': xtype_char,
        'y': y,
        'Y': Y,
        'M': mode_str,
        'l': link_target
    }

def main():
    follow_symlinks, starting_points, expr_tokens = parse_args(sys.argv[1:])
    exec_collectors = []
    maxdepth, mindepth, depth_first, ast = parse_expression(expr_tokens, exec_collectors)

    global_state = {'had_error': False}

    for start_point in starting_points:
        visited_dirs = set()
        
        def traverse(cur_path, H, P, depth):
            is_start = (depth == 0)
            info = process_file_info(cur_path, H, P, depth, is_start, follow_symlinks)
            if info is None:
                global_state['had_error'] = True
                return

            if info['symlink_loop'] and follow_symlinks:
                sys.stderr.write(f"find: ‘{cur_path}’: Too many levels of symbolic links\n")
                global_state['had_error'] = True
                return

            is_dir = stat.S_ISDIR(info['st'].st_mode)
            dir_key = None
            if is_dir:
                dir_key = (info['st'].st_dev, info['st'].st_ino)
                if dir_key in visited_dirs:
                    sys.stderr.write(f"find: File system loop detected; ‘{cur_path}’ is part of the same file system loop.\n")
                    global_state['had_error'] = True
                    return

            can_descend = is_dir and (maxdepth is None or depth < maxdepth)
            
            pruned = [False]
            ctx = info
            ctx['pruned'] = pruned
            ctx['global_state'] = global_state

            if not depth_first:
                if mindepth is None or depth >= mindepth:
                    eval_ast(ast, ctx)
                if can_descend and not pruned[0]:
                    visited_dirs.add(dir_key)
                    try:
                        entries = os.listdir(cur_path)
                    except Exception as e:
                        sys.stderr.write(f"find: ‘{cur_path}’: {e.strerror}\n")
                        global_state['had_error'] = True
                        entries = []
                    
                    sep = '' if cur_path.endswith('/') else '/'
                    P_sep = '' if (P == '' or P.endswith('/')) else '/'
                    for entry in entries:
                        child_path = cur_path + sep + entry
                        child_P = (P + P_sep + entry) if P != '' else entry
                        traverse(child_path, H, child_P, depth + 1)
                    visited_dirs.remove(dir_key)
            else:
                if can_descend:
                    visited_dirs.add(dir_key)
                    try:
                        entries = os.listdir(cur_path)
                    except Exception as e:
                        sys.stderr.write(f"find: ‘{cur_path}’: {e.strerror}\n")
                        global_state['had_error'] = True
                        entries = []
                    
                    sep = '' if cur_path.endswith('/') else '/'
                    P_sep = '' if (P == '' or P.endswith('/')) else '/'
                    for entry in entries:
                        child_path = cur_path + sep + entry
                        child_P = (P + P_sep + entry) if P != '' else entry
                        traverse(child_path, H, child_P, depth + 1)
                    visited_dirs.remove(dir_key)
                if mindepth is None or depth >= mindepth:
                    eval_ast(ast, ctx)

        try:
            traverse(start_point, start_point, '', 0)
        except QuitException:
            break

    for c in exec_collectors:
        c.flush()
        if c.had_error:
            global_state['had_error'] = True

    if global_state['had_error']:
        sys.exit(1)
    sys.exit(0)

if __name__ == '__main__':
    main()
