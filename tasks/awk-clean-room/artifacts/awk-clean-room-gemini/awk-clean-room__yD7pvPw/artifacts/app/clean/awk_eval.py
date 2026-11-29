import math
import random
import re
import subprocess
import sys
from awk_types import *
from awk_runtime import AwkArray
import awk_ast as ast
from awk_regex import get_regex, awk_sub

class BreakException(Exception): pass
class ContinueException(Exception): pass
class NextException(Exception): pass
class NextFileException(Exception): pass

class ReturnException(Exception):
    def __init__(self, val: AwkValue):
        self.val = val

class ExitException(Exception):
    def __init__(self, code: int):
        self.code = code

def eval_target_val(target: ast.Node, rt) -> AwkValue:
    if isinstance(target, ast.Var):
        return rt.get_var(target.name)
    elif isinstance(target, ast.Field):
        idx = int(eval_expr(target.expr, rt).to_num())
        return rt.get_field(idx, target.lineno)
    elif isinstance(target, ast.ArrayRef):
        arr = rt.get_array(target.name)
        subsep = rt.globals.get('SUBSEP', AwkValue.from_str("\034")).to_str()
        key = subsep.join(eval_expr(idx, rt).to_str() for idx in target.index_exprs)
        return arr.get(key)
    raise AwkFatalError("illegal assignment target", target.lineno)

def set_target_val(target: ast.Node, val: AwkValue, rt, lineno: int = 1):
    if isinstance(target, ast.Var):
        rt.set_var(target.name, val)
    elif isinstance(target, ast.Field):
        idx = int(eval_expr(target.expr, rt).to_num())
        rt.set_field(idx, val, lineno)
    elif isinstance(target, ast.ArrayRef):
        arr = rt.get_array(target.name)
        subsep = rt.globals.get('SUBSEP', AwkValue.from_str("\034")).to_str()
        key = subsep.join(eval_expr(idx, rt).to_str() for idx in target.index_exprs)
        arr.set(key, val)
    else:
        raise AwkFatalError("illegal assignment target", lineno)

def eval_stmt(stmt: ast.Node, rt, functions_table=None):
    if stmt is None or isinstance(stmt, ast.EmptyStmt):
        return

    if isinstance(stmt, ast.Block):
        for s in stmt.statements:
            eval_stmt(s, rt, functions_table)
        return

    if isinstance(stmt, ast.ExprStmt):
        eval_expr(stmt.expr, rt, functions_table)
        return

    if isinstance(stmt, ast.If):
        cond = eval_expr(stmt.cond, rt, functions_table)
        if cond.is_truthy():
            eval_stmt(stmt.then_stmt, rt, functions_table)
        elif stmt.else_stmt:
            eval_stmt(stmt.else_stmt, rt, functions_table)
        return

    if isinstance(stmt, ast.While):
        while eval_expr(stmt.cond, rt, functions_table).is_truthy():
            try:
                eval_stmt(stmt.body, rt, functions_table)
            except BreakException:
                break
            except ContinueException:
                continue
        return

    if isinstance(stmt, ast.DoWhile):
        while True:
            try:
                eval_stmt(stmt.body, rt, functions_table)
            except BreakException:
                break
            except ContinueException:
                pass
            if not eval_expr(stmt.cond, rt, functions_table).is_truthy():
                break
        return

    if isinstance(stmt, ast.For):
        if stmt.init:
            eval_expr(stmt.init, rt, functions_table)
        while stmt.cond is None or eval_expr(stmt.cond, rt, functions_table).is_truthy():
            try:
                eval_stmt(stmt.body, rt, functions_table)
            except BreakException:
                break
            except ContinueException:
                pass
            if stmt.post:
                eval_expr(stmt.post, rt, functions_table)
        return

    if isinstance(stmt, ast.ForIn):
        arr = rt.get_array(stmt.array)
        keys = arr.keys()
        for k in keys:
            if not arr.has_key(k):
                continue
            rt.set_var(stmt.var, AwkValue.from_str(k))
            try:
                eval_stmt(stmt.body, rt, functions_table)
            except BreakException:
                break
            except ContinueException:
                continue
        return

    if isinstance(stmt, ast.Break):
        raise BreakException()

    if isinstance(stmt, ast.Continue):
        raise ContinueException()

    if isinstance(stmt, ast.Next):
        raise NextException()

    if isinstance(stmt, ast.NextFile):
        raise NextFileException()

    if isinstance(stmt, ast.Exit):
        code = 0
        if stmt.code_expr:
            code = int(eval_expr(stmt.code_expr, rt, functions_table).to_num())
        raise ExitException(code)

    if isinstance(stmt, ast.Return):
        val = AwkValue.null()
        if stmt.expr:
            val = eval_expr(stmt.expr, rt, functions_table)
        raise ReturnException(val)

    if isinstance(stmt, ast.Delete):
        arr = rt.get_array(stmt.array)
        if stmt.index_exprs is None:
            arr.delete()
        else:
            subsep = rt.globals.get('SUBSEP', AwkValue.from_str("\034")).to_str()
            key = subsep.join(eval_expr(idx, rt, functions_table).to_str() for idx in stmt.index_exprs)
            arr.delete(key)
        return

    if isinstance(stmt, ast.Print):
        if not stmt.exprs:
            out_str = rt.get_field(0).to_str() + rt.globals.get('ORS', AwkValue.from_str("\n")).to_str()
        else:
            ofs = rt.globals.get('OFS', AwkValue.from_str(" ")).to_str()
            ofmt = rt.globals.get('OFMT', AwkValue.from_str("%.6g")).to_str()
            parts = [eval_expr(e, rt, functions_table).to_str(fmt=ofmt) for e in stmt.exprs]
            out_str = ofs.join(parts) + rt.globals.get('ORS', AwkValue.from_str("\n")).to_str()

        target = eval_expr(stmt.redirect_target, rt, functions_table).to_str() if stmt.redirect_target else None
        rt.write_output(out_str, stmt.redirect_op, target)
        return

    if isinstance(stmt, ast.Printf):
        if stmt.format_expr is None:
            return
        fmt = eval_expr(stmt.format_expr, rt, functions_table).to_str()
        vals = [eval_expr(e, rt, functions_table) for e in stmt.exprs]
        formatted = awk_sprintf(fmt, vals, rt, stmt.lineno)
        target = eval_expr(stmt.redirect_target, rt, functions_table).to_str() if stmt.redirect_target else None
        rt.write_output(formatted, stmt.redirect_op, target)
        return

    raise AwkFatalError(f"unknown statement type {type(stmt)}", stmt.lineno)

def eval_expr(expr: ast.Node, rt, functions_table=None) -> AwkValue:
    if isinstance(expr, ast.Literal):
        return expr.value

    if isinstance(expr, ast.Var):
        return rt.get_var(expr.name)

    if isinstance(expr, ast.Field):
        idx = int(eval_expr(expr.expr, rt, functions_table).to_num())
        return rt.get_field(idx, expr.lineno)

    if isinstance(expr, ast.ArrayRef):
        arr = rt.get_array(expr.name)
        subsep = rt.globals.get('SUBSEP', AwkValue.from_str("\034")).to_str()
        key = subsep.join(eval_expr(idx, rt, functions_table).to_str() for idx in expr.index_exprs)
        return arr.get(key)

    if isinstance(expr, ast.Assign):
        val = eval_expr(expr.value, rt, functions_table)
        op = expr.op
        if op != '=':
            old_val = eval_target_val(expr.target, rt)
            base_op = op[0]
            if base_op == '+': val = awk_add(old_val, val)
            elif base_op == '-': val = awk_sub_op(old_val, val)
            elif base_op == '*': val = awk_mul(old_val, val)
            elif base_op == '/': val = awk_div(old_val, val, expr.lineno)
            elif base_op == '%': val = awk_mod(old_val, val, expr.lineno)
            elif base_op == '^': val = awk_pow(old_val, val, expr.lineno, rt.warn_fn)
        set_target_val(expr.target, val, rt, expr.lineno)
        return val

    if isinstance(expr, ast.Unary):
        v = eval_expr(expr.expr, rt, functions_table)
        if expr.op == '+': return AwkValue.from_num(v.to_num())
        elif expr.op == '-': return AwkValue.from_num(-v.to_num())
        elif expr.op == '!': return AwkValue.from_num(0.0 if v.is_truthy() else 1.0)

    if isinstance(expr, ast.IncDec):
        old_val = eval_target_val(expr.target, rt)
        delta = 1.0 if expr.op in ('INC', '++') else -1.0
        new_val = AwkValue.from_num(old_val.to_num() + delta)
        set_target_val(expr.target, new_val, rt, expr.lineno)
        return old_val if expr.is_postfix else new_val

    if isinstance(expr, ast.Binary):
        left = eval_expr(expr.left, rt, functions_table)
        right = eval_expr(expr.right, rt, functions_table)
        if expr.op == '+': return awk_add(left, right)
        elif expr.op == '-': return awk_sub_op(left, right)
        elif expr.op == '*': return awk_mul(left, right)
        elif expr.op == '/': return awk_div(left, right, expr.lineno)
        elif expr.op == '%': return awk_mod(left, right, expr.lineno)
        elif expr.op == '^': return awk_pow(left, right, expr.lineno, rt.warn_fn)

    if isinstance(expr, ast.Concat):
        convfmt = rt.globals.get("CONVFMT", AwkValue.from_str("%.6g")).to_str()
        parts = [eval_expr(e, rt, functions_table).to_str(fmt=convfmt) for e in expr.exprs]
        return AwkValue.from_str("".join(parts))

    if isinstance(expr, ast.Compare):
        left = eval_expr(expr.left, rt, functions_table)
        right = eval_expr(expr.right, rt, functions_table)
        res = False
        if expr.op == '==': res = awk_eq(left, right)
        elif expr.op == '!=': res = awk_ne(left, right)
        elif expr.op == '<': res = awk_lt(left, right)
        elif expr.op == '<=': res = awk_le(left, right)
        elif expr.op == '>': res = awk_gt(left, right)
        elif expr.op == '>=': res = awk_ge(left, right)
        return AwkValue.from_num(1.0 if res else 0.0)

    if isinstance(expr, ast.Match):
        left = eval_expr(expr.left, rt, functions_table).to_str()
        if isinstance(expr.right, ast.RegexLit):
            pat = expr.right.pattern
        else:
            pat = eval_expr(expr.right, rt, functions_table).to_str()
        try:
            rx = get_regex(pat)
            m = rx.search(left)
            matched = (m is not None)
        except Exception:
            matched = False
        if expr.op == '!~':
            matched = not matched
        return AwkValue.from_num(1.0 if matched else 0.0)

    if isinstance(expr, ast.LogicalAnd):
        left = eval_expr(expr.left, rt, functions_table)
        if not left.is_truthy():
            return AwkValue.from_num(0.0)
        right = eval_expr(expr.right, rt, functions_table)
        return AwkValue.from_num(1.0 if right.is_truthy() else 0.0)

    if isinstance(expr, ast.LogicalOr):
        left = eval_expr(expr.left, rt, functions_table)
        if left.is_truthy():
            return AwkValue.from_num(1.0)
        right = eval_expr(expr.right, rt, functions_table)
        return AwkValue.from_num(1.0 if right.is_truthy() else 0.0)

    if isinstance(expr, ast.Ternary):
        cond = eval_expr(expr.cond, rt, functions_table)
        if cond.is_truthy():
            return eval_expr(expr.true_expr, rt, functions_table)
        else:
            return eval_expr(expr.false_expr, rt, functions_table)

    if isinstance(expr, ast.In):
        arr = rt.get_array(expr.array)
        subsep = rt.globals.get('SUBSEP', AwkValue.from_str("\034")).to_str()
        key = subsep.join(eval_expr(idx, rt, functions_table).to_str() for idx in expr.index_exprs)
        return AwkValue.from_num(1.0 if arr.has_key(key) else 0.0)

    if isinstance(expr, ast.RegexLit):
        left = rt.get_field(0).to_str()
        rx = get_regex(expr.pattern)
        m = rx.search(left)
        return AwkValue.from_num(1.0 if m is not None else 0.0)

    if isinstance(expr, ast.Getline):
        return eval_getline(expr, rt, functions_table)

    if isinstance(expr, ast.Call):
        return eval_call(expr, rt, functions_table)

    raise AwkFatalError(f"unknown expr type {type(expr)}", getattr(expr, 'lineno', 1))

def eval_getline(expr: ast.Getline, rt, functions_table) -> AwkValue:
    line = None
    target_stream = None

    if expr.redirect_op == '<':
        target_stream = eval_expr(expr.redirect_target, rt, functions_table).to_str()
        if not target_stream:
            raise AwkFatalError("null file name in print or getline", expr.lineno)
        if target_stream not in rt.input_files:
            try:
                f = open(target_stream, 'r', encoding="utf-8", errors="surrogateescape")
                rt.input_files[target_stream] = f
            except Exception:
                return AwkValue.from_num(-1)
        f = rt.input_files[target_stream]
        line = f.readline()
        if not line:
            return AwkValue.from_num(0)
        if line.endswith('\n'):
            line = line[:-1]
    elif expr.redirect_op == '|':
        target_stream = eval_expr(expr.redirect_target, rt, functions_table).to_str()
        if not target_stream:
            raise AwkFatalError("null file name in print or getline", expr.lineno)
        if target_stream not in rt.input_pipes:
            try:
                p = subprocess.Popen(target_stream, shell=True, stdout=subprocess.PIPE,
                                     text=True, encoding="utf-8", errors="surrogateescape")
                rt.input_pipes[target_stream] = p
            except Exception:
                return AwkValue.from_num(-1)
        p = rt.input_pipes[target_stream]
        line = p.stdout.readline()
        if not line:
            return AwkValue.from_num(0)
        if line.endswith('\n'):
            line = line[:-1]
    else:
        # Main input stream
        rec_data = rt.get_next_main_record()
        if rec_data is None:
            return AwkValue.from_num(0)
        raw_rec, fields = rec_data
        rt.globals['NR'] = AwkValue.from_num(rt.globals['NR'].to_num() + 1)
        rt.globals['FNR'] = AwkValue.from_num(rt.globals['FNR'].to_num() + 1)
        if expr.target_var:
            rt.set_var(expr.target_var, AwkValue.from_field(raw_rec))
        else:
            rt.set_record(raw_rec, fields=fields)
        return AwkValue.from_num(1)

    # Assign line
    if expr.target_var:
        rt.set_var(expr.target_var, AwkValue.from_field(line))
    else:
        rt.set_record(line)

    return AwkValue.from_num(1)

def eval_call(expr: ast.Call, rt, functions_table) -> AwkValue:
    name = expr.name

    # Check builtins
    if name == 'length':
        if not expr.args:
            return AwkValue.from_num(len(rt.get_field(0).to_str()))
        arg_node = expr.args[0]
        # Check if argument is array name
        if isinstance(arg_node, ast.Var) and arg_node.name in rt.arrays:
            return AwkValue.from_num(len(rt.arrays[arg_node.name]))
        val = eval_expr(arg_node, rt, functions_table)
        return AwkValue.from_num(len(val.to_str()))

    if name == 'substr':
        s = eval_expr(expr.args[0], rt, functions_table).to_str() if len(expr.args) > 0 else ""
        m = int(eval_expr(expr.args[1], rt, functions_table).to_num()) if len(expr.args) > 1 else 1
        n = None
        if len(expr.args) > 2:
            n = int(eval_expr(expr.args[2], rt, functions_table).to_num())
            if n <= 0:
                return AwkValue.from_str("")
        if m < 1:
            m = 1
        start_idx = m - 1
        if start_idx >= len(s):
            return AwkValue.from_str("")
        if n is None:
            return AwkValue.from_str(s[start_idx:])
        return AwkValue.from_str(s[start_idx:start_idx + n])

    if name == 'index':
        s = eval_expr(expr.args[0], rt, functions_table).to_str() if len(expr.args) > 0 else ""
        t = eval_expr(expr.args[1], rt, functions_table).to_str() if len(expr.args) > 1 else ""
        if not t:
            return AwkValue.from_num(1)
        pos = s.find(t)
        return AwkValue.from_num(pos + 1 if pos >= 0 else 0)

    if name == 'match':
        s = eval_expr(expr.args[0], rt, functions_table).to_str() if len(expr.args) > 0 else ""
        if isinstance(expr.args[1], ast.RegexLit):
            pat = expr.args[1].pattern
        else:
            pat = eval_expr(expr.args[1], rt, functions_table).to_str()
        rx = get_regex(pat)
        m = rx.search(s)
        if m is not None:
            so, eo, matched_s = m
            rstart = so + 1
            rlength = eo - so
            rt.globals['RSTART'] = AwkValue.from_num(rstart)
            rt.globals['RLENGTH'] = AwkValue.from_num(rlength)
            return AwkValue.from_num(rstart)
        else:
            rt.globals['RSTART'] = AwkValue.from_num(0)
            rt.globals['RLENGTH'] = AwkValue.from_num(-1)
            return AwkValue.from_num(0)

    if name == 'split':
        s = eval_expr(expr.args[0], rt, functions_table).to_str() if len(expr.args) > 0 else ""
        arr_node = expr.args[1]
        if not isinstance(arr_node, ast.Var):
            raise AwkFatalError("split requires array", expr.lineno)
        arr = rt.get_array(arr_node.name)
        arr.delete()
        if not s:
            return AwkValue.from_num(0)

        if len(expr.args) > 2:
            if isinstance(expr.args[2], ast.RegexLit):
                fs = expr.args[2].pattern
            else:
                fs = eval_expr(expr.args[2], rt, functions_table).to_str()
        else:
            fs = rt.globals.get('FS', AwkValue.from_str(" ")).to_str()

        if fs == " ":
            stripped = s.strip(' \t\r\n\f\v')
            if not stripped:
                return AwkValue.from_num(0)
            parts = re.split(r'[ \t]+', stripped)
        elif fs == "":
            parts = list(s)
        elif len(fs) == 1:
            parts = s.split(fs)
        else:
            rx = get_regex(fs)
            raw = s.encode("utf-8", "surrogateescape")
            offset = 0
            parts = []
            while offset <= len(raw):
                res = rx.search_raw(raw, offset, notbol=(offset > 0))
                if res is None:
                    break
                so, eo = res
                chunk = raw[offset:so].decode("utf-8", "surrogateescape")
                parts.append(chunk)
                if eo == so:
                    offset += 1
                else:
                    offset = eo
            parts.append(raw[offset:].decode("utf-8", "surrogateescape"))

        for i, p in enumerate(parts, 1):
            arr.set(str(i), AwkValue.from_field(p))
        return AwkValue.from_num(len(parts))

    if name in ('sub', 'gsub'):
        is_global = (name == 'gsub')
        if isinstance(expr.args[0], ast.RegexLit):
            pat = expr.args[0].pattern
        else:
            pat = eval_expr(expr.args[0], rt, functions_table).to_str()
        repl = eval_expr(expr.args[1], rt, functions_table).to_str()

        if len(expr.args) > 2:
            target_node = expr.args[2]
            target_str = eval_target_val(target_node, rt).to_str()
            new_s, count = awk_sub(pat, repl, target_str, global_sub=is_global)
            if count > 0:
                set_target_val(target_node, AwkValue.from_str(new_s), rt, expr.lineno)
            return AwkValue.from_num(count)
        else:
            # Default target $0
            target_str = rt.get_field(0).to_str()
            new_s, count = awk_sub(pat, repl, target_str, global_sub=is_global)
            if count > 0:
                rt.set_field(0, AwkValue.from_str(new_s), expr.lineno)
            return AwkValue.from_num(count)

    if name == 'sprintf':
        fmt = eval_expr(expr.args[0], rt, functions_table).to_str() if len(expr.args) > 0 else ""
        vals = [eval_expr(a, rt, functions_table) for a in expr.args[1:]]
        return AwkValue.from_str(awk_sprintf(fmt, vals, rt, expr.lineno))

    if name == 'tolower':
        s = eval_expr(expr.args[0], rt, functions_table).to_str() if expr.args else ""
        return AwkValue.from_str("".join(ch.lower() if len(ch.lower()) == 1 else ch for ch in s))

    if name == 'toupper':
        s = eval_expr(expr.args[0], rt, functions_table).to_str() if expr.args else ""
        return AwkValue.from_str("".join(ch.upper() if len(ch.upper()) == 1 else ch for ch in s))

    if name == 'system':
        cmd = eval_expr(expr.args[0], rt, functions_table).to_str() if expr.args else ""
        if rt.safe_mode:
            return AwkValue.from_num(0)
        res = subprocess.run(cmd, shell=True)
        return AwkValue.from_num(res.returncode)

    if name == 'atan2':
        y = eval_expr(expr.args[0], rt, functions_table).to_num() if len(expr.args) > 0 else 0.0
        x = eval_expr(expr.args[1], rt, functions_table).to_num() if len(expr.args) > 1 else 0.0
        return AwkValue.from_num(math.atan2(y, x))

    if name == 'cos':
        x = eval_expr(expr.args[0], rt, functions_table).to_num() if expr.args else 0.0
        return AwkValue.from_num(math.cos(x))

    if name == 'sin':
        x = eval_expr(expr.args[0], rt, functions_table).to_num() if expr.args else 0.0
        return AwkValue.from_num(math.sin(x))

    if name == 'exp':
        x = eval_expr(expr.args[0], rt, functions_table).to_num() if expr.args else 0.0
        try:
            res = math.exp(x)
            if math.isinf(res):
                rt.warn_fn("exp result out of range", expr.lineno)
                return AwkValue.from_num(1.0)
            return AwkValue.from_num(res)
        except OverflowError:
            rt.warn_fn("exp result out of range", expr.lineno)
            return AwkValue.from_num(1.0)

    if name == 'log':
        x = eval_expr(expr.args[0], rt, functions_table).to_num() if expr.args else 0.0
        if x <= 0:
            rt.warn_fn("log argument out of domain", expr.lineno)
            return AwkValue.from_num(1.0)
        return AwkValue.from_num(math.log(x))

    if name == 'sqrt':
        x = eval_expr(expr.args[0], rt, functions_table).to_num() if expr.args else 0.0
        if x < 0:
            rt.warn_fn("sqrt argument out of domain", expr.lineno)
            return AwkValue.from_num(1.0)
        return AwkValue.from_num(math.sqrt(x))

    if name == 'int':
        x = eval_expr(expr.args[0], rt, functions_table).to_num() if expr.args else 0.0
        return AwkValue.from_num(float(int(x)))

    if name == 'rand':
        return AwkValue.from_num(random.random())

    if name == 'srand':
        seed = int(eval_expr(expr.args[0], rt, functions_table).to_num()) if expr.args else 1
        random.seed(seed)
        return AwkValue.from_num(1.0)

    if name == 'close':
        target = eval_expr(expr.args[0], rt, functions_table).to_str() if expr.args else ""
        rc = rt.close_stream(target)
        return AwkValue.from_num(rc)

    if name == 'fflush':
        target = eval_expr(expr.args[0], rt, functions_table).to_str() if expr.args else None
        rt.flush_stream(target)
        return AwkValue.from_num(0)

    # User defined function
    if functions_table and name in functions_table:
        fn_def = functions_table[name]
        return call_user_function(fn_def, expr.args, rt, functions_table, expr.lineno)

    raise AwkFatalError(f"calling undefined function {name}", expr.lineno)

def call_user_function(fn_def: ast.FunctionDef, arg_nodes, rt, functions_table, lineno: int) -> AwkValue:
    if len(arg_nodes) > len(fn_def.params):
        rt.warn_fn(f"function {fn_def.name} called with {len(arg_nodes)} args, uses only {len(fn_def.params)}", lineno)

    new_locals = {}
    for i, param_name in enumerate(fn_def.params):
        if i < len(arg_nodes):
            anode = arg_nodes[i]
            # Check if passing array
            if isinstance(anode, ast.Var) and (anode.name in rt.arrays or (rt.call_stack and anode.name in rt.call_stack[-1] and isinstance(rt.call_stack[-1][anode.name], AwkArray))):
                new_locals[param_name] = rt.get_array(anode.name)
            else:
                new_locals[param_name] = eval_expr(anode, rt, functions_table).copy()
        else:
            new_locals[param_name] = AwkValue.null()

    rt.call_stack.append(new_locals)
    try:
        eval_stmt(fn_def.body, rt, functions_table)
        ret_val = AwkValue.null()
    except ReturnException as rx:
        ret_val = rx.val
    finally:
        rt.call_stack.pop()

    return ret_val

def awk_sprintf(fmt: str, vals: list, rt, lineno: int) -> str:
    # Formats fmt with vals according to printf/sprintf rules
    i = 0
    n = len(fmt)
    arg_idx = 0
    num_args = len(vals)
    res = []

    while i < n:
        c = fmt[i]
        if c != '%':
            res.append(c)
            i += 1
            continue

        if i + 1 < n and fmt[i + 1] == '%':
            res.append('%')
            i += 2
            continue

        # Parse format specifier: %[flags][width][.precision]spec
        start_i = i
        i += 1
        flags = ""
        while i < n and fmt[i] in "-+ 0#":
            flags += fmt[i]
            i += 1

        width_str = ""
        if i < n and fmt[i] == '*':
            if arg_idx >= num_args:
                raise AwkFatalError(f"not enough args in printf({fmt})", lineno)
            w_val = int(vals[arg_idx].to_num())
            arg_idx += 1
            width_str = str(w_val)
            i += 1
        else:
            while i < n and fmt[i].isdigit():
                width_str += fmt[i]
                i += 1

        prec_str = ""
        if i < n and fmt[i] == '.':
            i += 1
            if i < n and fmt[i] == '*':
                if arg_idx >= num_args:
                    raise AwkFatalError(f"not enough args in printf({fmt})", lineno)
                p_val = int(vals[arg_idx].to_num())
                arg_idx += 1
                prec_str = "." + str(p_val)
                i += 1
            else:
                p_digits = ""
                while i < n and fmt[i].isdigit():
                    p_digits += fmt[i]
                    i += 1
                prec_str = "." + p_digits

        if i >= n:
            res.append(fmt[start_i:])
            break

        spec = fmt[i]
        i += 1

        if spec not in "cdiouxXeEfgGs":
            # Invalid specifier: emit as is
            res.append(fmt[start_i:i])
            continue

        if arg_idx >= num_args:
            raise AwkFatalError(f"not enough args in printf({fmt})", lineno)

        arg = vals[arg_idx]
        arg_idx += 1

        sub_fmt = "%" + flags + width_str + prec_str + spec

        if spec == 'c':
            if arg.is_num or arg.is_num_str:
                ch = chr(int(arg.to_num()) & 0xFF)
            else:
                s = arg.to_str()
                ch = s[0] if s else ""
            res.append(sub_fmt[:-1] + "s" % ch if (width_str or flags) else ch)
        elif spec in ('d', 'i'):
            v = int(arg.to_num())
            res.append(sub_fmt % v)
        elif spec in ('o', 'x', 'X'):
            v = int(arg.to_num())
            if v < 0:
                v = 0 # in awk printf "%x", -1 prints 0
            res.append(sub_fmt % v)
        elif spec == 'u':
            v = int(arg.to_num())
            if v < 0:
                v = 0
            res.append(("%" + flags + width_str + prec_str + "d") % v)
        elif spec in ('f', 'e', 'E', 'g', 'G'):
            v = arg.to_num()
            res.append(sub_fmt % v)
        elif spec == 's':
            v = arg.to_str()
            res.append(sub_fmt % v)

    return "".join(res)
