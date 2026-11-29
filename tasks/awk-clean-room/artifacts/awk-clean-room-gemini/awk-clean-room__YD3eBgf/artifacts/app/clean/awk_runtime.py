import sys
import os
import math
import re
import subprocess
import csv
import io
from awk_val import Val, compare_vals, format_number, parse_num, is_numeric_string
from awk_parser import *

class FlowBreak(Exception): pass
class FlowContinue(Exception): pass
class FlowNext(Exception): pass
class FlowNextFile(Exception): pass
class FlowReturn(Exception):
    def __init__(self, val):
        self.val = val
class FlowExit(Exception):
    def __init__(self, status):
        self.status = status

class RuntimeError(Exception):
    def __init__(self, msg, line=0):
        super().__init__(msg)
        self.msg = msg
        self.line = line

def awk_regex_to_python(pattern):
    # Convert POSIX character classes [:alnum:] etc.
    replacements = {
        '[:alnum:]': r'a-zA-Z0-9',
        '[:alpha:]': r'a-zA-Z',
        '[:blank:]': r' \t',
        '[:cntrl:]': r'\x00-\x1f\x7f',
        '[:digit:]': r'0-9',
        '[:graph:]': r'!-~',
        '[:lower:]': r'a-z',
        '[:print:]': r' -~',
        '[:punct:]': r'!"#$%&\'()*+,-./:;<=>?@[\\\]^_`{|}~',
        '[:space:]': r' \t\r\n\v\f',
        '[:upper:]': r'A-Z',
        '[:xdigit:]': r'0-9a-fA-F',
    }
    for k, v in replacements.items():
        if k in pattern:
            pattern = pattern.replace(k, v)
    return pattern

def compile_awk_regex(pat):
    py_pat = awk_regex_to_python(pat)
    try:
        return re.compile(py_pat)
    except re.error:
        # fallback
        return re.compile(re.escape(pat))

def split_fields(record, fs):
    if fs == " ":
        # Trim leading/trailing whitespace, split on runs of whitespace
        s = record.strip(" \t\n\r\v\f")
        if not s:
            return []
        parts = re.split(r'[ \t\n\r\v\f]+', s)
        return parts
    elif fs == "":
        # Split into characters
        return list(record)
    elif len(fs) == 1:
        if not record:
            return []
        return record.split(fs)
    else:
        # Multi-char FS is regex
        if not record:
            return []
        rx = compile_awk_regex(fs)
        return rx.split(record)

class Runtime:
    def __init__(self, cmdname="awk", csv_mode=False):
        self.cmdname = cmdname
        self.csv_mode = csv_mode

        # Special variables
        self.globals = {}
        self.arrays = {}

        # Special vars defaults
        self.convfmt = "%.6g"
        self.ofmt = "%.6g"
        self.fs = " "
        self.rs = "\n"
        self.ofs = " "
        self.ors = "\n"
        self.subsep = "\034"
        self.nr = 0
        self.fnr = 0
        self.filename = ""
        self.rstart = 0
        self.rlength = 0

        # Current record fields: fields[0] is $0, fields[1..NF]
        self.fields = [Val.from_str("")]
        self.nf = 0

        # Functions
        self.functions = {} # name -> FuncDef

        # Scope stack: list of dicts for local variables
        self.call_stack = []

        # Open streams
        self.open_files = {}       # filename -> file object (write/append)
        self.open_pipes = {}       # cmd -> Popen object (write)
        self.open_read_files = {}  # filename -> file object (read)
        self.open_read_pipes = {}  # cmd -> Popen object (read)

        # Range pattern states: pat_node -> bool
        self.range_states = {}

        # Exit code
        self.exit_code = 0
        self.has_exited = False

        # Initialize special arrays
        self.arrays["ARGV"] = {}
        self.arrays["ENVIRON"] = {}
        for k, v in os.environ.items():
            self.arrays["ENVIRON"][k] = Val.from_str(v)

    def set_var(self, name, val):
        if self.call_stack and name in self.call_stack[-1]:
            self.call_stack[-1][name] = val
            return

        # Special variables hooks
        if name == "FS":
            if self.csv_mode:
                sys.stderr.write(f"{self.cmdname}: danger: don't set FS when --csv is in effect\n")
            self.fs = val.to_str(self.convfmt)
        elif name == "RS":
            self.rs = val.to_str(self.convfmt)
        elif name == "OFS":
            self.ofs = val.to_str(self.convfmt)
        elif name == "ORS":
            self.ors = val.to_str(self.convfmt)
        elif name == "CONVFMT":
            self.convfmt = val.to_str(self.convfmt)
        elif name == "OFMT":
            self.ofmt = val.to_str(self.convfmt)
        elif name == "SUBSEP":
            self.subsep = val.to_str(self.convfmt)
        elif name == "NR":
            self.nr = int(val.to_num())
        elif name == "FNR":
            self.fnr = int(val.to_num())
        elif name == "NF":
            new_nf = int(val.to_num())
            self.set_nf(new_nf)
            return

        self.globals[name] = val

    def get_var(self, name):
        if self.call_stack and name in self.call_stack[-1]:
            return self.call_stack[-1][name]

        # Special variables hooks
        if name == "FS":
            return Val.from_str(self.fs)
        elif name == "RS":
            return Val.from_str(self.rs)
        elif name == "OFS":
            return Val.from_str(self.ofs)
        elif name == "ORS":
            return Val.from_str(self.ors)
        elif name == "CONVFMT":
            return Val.from_str(self.convfmt)
        elif name == "OFMT":
            return Val.from_str(self.ofmt)
        elif name == "SUBSEP":
            return Val.from_str(self.subsep)
        elif name == "NR":
            return Val.from_num(self.nr)
        elif name == "FNR":
            return Val.from_num(self.fnr)
        elif name == "NF":
            return Val.from_num(self.nf)
        elif name == "FILENAME":
            return Val.from_str(self.filename)
        elif name == "RSTART":
            return Val.from_num(self.rstart)
        elif name == "RLENGTH":
            return Val.from_num(self.rlength)
        elif name == "ARGC":
            return self.globals.get("ARGC", Val.from_num(0))

        if name not in self.globals:
            self.globals[name] = Val.uninit()
        return self.globals[name]

    def get_array(self, name):
        if self.call_stack and name in self.call_stack[-1]:
            val = self.call_stack[-1][name]
            if isinstance(val, dict):
                return val
            # If a local parameter was passed an array name
        if name not in self.arrays:
            self.arrays[name] = {}
        return self.arrays[name]

    def set_nf(self, new_nf):
        if new_nf < 0:
            raise RuntimeError(f"negative NF: {new_nf}")
        if new_nf < self.nf:
            self.fields = self.fields[:new_nf + 1]
        elif new_nf > self.nf:
            while len(self.fields) <= new_nf:
                self.fields.append(Val.from_str(""))
        self.nf = new_nf
        # Reconstruct $0
        raw_parts = [self.fields[i].to_str(self.convfmt) for i in range(1, self.nf + 1)]
        self.fields[0] = Val.from_str(self.ofs.join(raw_parts))

    def set_record(self, record_text, fields_list=None):
        self.fields = [Val.from_str(record_text)]
        if fields_list is not None:
            parts = fields_list
        else:
            parts = split_fields(record_text, self.fs)
        self.nf = len(parts)
        for p in parts:
            self.fields.append(Val.from_field(p))

    def get_field(self, idx, line=0):
        if idx < 0:
            raise RuntimeError(f"trying to access out of range field {idx}", line)
        if idx == 0:
            return self.fields[0]
        if idx <= self.nf:
            return self.fields[idx]
        return Val.uninit()

    def set_field(self, idx, val, line=0):
        if idx < 0:
            raise RuntimeError(f"trying to access out of range field {idx}", line)
        if idx == 0:
            s = val.to_str(self.convfmt)
            self.set_record(s)
            return

        while len(self.fields) <= idx:
            self.fields.append(Val.from_str(""))
        self.fields[idx] = val
        if idx > self.nf:
            self.nf = idx
        # Reconstruct $0
        raw_parts = [self.fields[i].to_str(self.convfmt) for i in range(1, self.nf + 1)]
        self.fields[0] = Val.from_str(self.ofs.join(raw_parts))

    def eval_expr(self, node):
        if isinstance(node, Number):
            return Val.from_num(node.val)
        if isinstance(node, String):
            return Val.from_str(node.val)
        if isinstance(node, Regex):
            # When regex appears as an expression, it matches against $0!
            rx = compile_awk_regex(node.val)
            s0 = self.fields[0].to_str(self.convfmt)
            m = rx.search(s0)
            return Val.from_num(1 if m else 0)
        if isinstance(node, Var):
            return self.get_var(node.name)
        if isinstance(node, Field):
            idx = int(self.eval_expr(node.expr).to_num())
            return self.get_field(idx, node.line)
        if isinstance(node, ArraySubscript):
            arr = self.get_array(node.name)
            sub_strs = [self.eval_expr(e).to_str(self.convfmt) for e in node.subs]
            key = self.subsep.join(sub_strs)
            if key not in arr:
                arr[key] = Val.uninit()
            return arr[key]
        if isinstance(node, InArray):
            arr = self.get_array(node.array_name)
            sub_strs = [self.eval_expr(e).to_str(self.convfmt) for e in node.subs]
            key = self.subsep.join(sub_strs)
            return Val.from_num(1 if key in arr else 0)
        if isinstance(node, Unary):
            return self.eval_unary(node)
        if isinstance(node, Postfix):
            return self.eval_postfix(node)
        if isinstance(node, Binary):
            return self.eval_binary(node)
        if isinstance(node, Concat):
            s1 = self.eval_expr(node.left).to_str(self.convfmt)
            s2 = self.eval_expr(node.right).to_str(self.convfmt)
            return Val.from_str(s1 + s2)
        if isinstance(node, Assign):
            return self.eval_assign(node)
        if isinstance(node, Ternary):
            cond = self.eval_expr(node.cond)
            if cond.is_true():
                return self.eval_expr(node.true_expr)
            else:
                return self.eval_expr(node.false_expr)
        if isinstance(node, FuncCall):
            return self.eval_func_call(node)
        if isinstance(node, BuiltinCall):
            return self.eval_builtin_call(node)
        if isinstance(node, Getline):
            return self.eval_getline(node)
        raise RuntimeError(f"Unknown expression node: {node}")

    def eval_unary(self, node):
        op = node.op
        line = node.line
        if op == '+':
            return Val.from_num(self.eval_expr(node.expr).to_num())
        if op == '-':
            return Val.from_num(-self.eval_expr(node.expr).to_num())
        if op == '!':
            return Val.from_num(0 if self.eval_expr(node.expr).is_true() else 1)
        if op in ('++', '--'):
            # Prefix increment / decrement
            delta = 1.0 if op == '++' else -1.0
            cur_val = self.eval_expr(node.expr).to_num()
            new_val = Val.from_num(cur_val + delta)
            self.assign_target(node.expr, new_val, line)
            return new_val
        raise RuntimeError(f"Unknown unary operator: {op}", line)

    def eval_postfix(self, node):
        op = node.op
        line = node.line
        delta = 1.0 if op == '++' else -1.0
        cur_num = self.eval_expr(node.expr).to_num()
        old_val = Val.from_num(cur_num)
        new_val = Val.from_num(cur_num + delta)
        self.assign_target(node.expr, new_val, line)
        return old_val

    def eval_binary(self, node):
        op = node.op
        line = node.line

        # Short-circuit logical operators
        if op == '&&':
            v1 = self.eval_expr(node.left)
            if not v1.is_true():
                return Val.from_num(0)
            v2 = self.eval_expr(node.right)
            return Val.from_num(1 if v2.is_true() else 0)
        if op == '||':
            v1 = self.eval_expr(node.left)
            if v1.is_true():
                return Val.from_num(1)
            v2 = self.eval_expr(node.right)
            return Val.from_num(1 if v2.is_true() else 0)

        # Matching operators
        if op in ('~', '!~'):
            s = self.eval_expr(node.left).to_str(self.convfmt)
            if isinstance(node.right, Regex):
                rx = compile_awk_regex(node.right.val)
            else:
                pat_str = self.eval_expr(node.right).to_str(self.convfmt)
                rx = compile_awk_regex(pat_str)
            m = rx.search(s)
            matched = (m is not None)
            if op == '~':
                return Val.from_num(1 if matched else 0)
            else:
                return Val.from_num(0 if matched else 1)

        # Relational operators
        if op in ('==', '!=', '<', '<=', '>', '>='):
            v1 = self.eval_expr(node.left)
            v2 = self.eval_expr(node.right)
            cmp = compare_vals(v1, v2, self.convfmt)
            if op == '==': res = (cmp == 0)
            elif op == '!=': res = (cmp != 0)
            elif op == '<': res = (cmp < 0)
            elif op == '<=': res = (cmp <= 0)
            elif op == '>': res = (cmp > 0)
            elif op == '>=': res = (cmp >= 0)
            return Val.from_num(1 if res else 0)

        # Arithmetic operators
        n1 = self.eval_expr(node.left).to_num()
        n2 = self.eval_expr(node.right).to_num()

        if op == '+':
            return Val.from_num(n1 + n2)
        if op == '-':
            return Val.from_num(n1 - n2)
        if op == '*':
            return Val.from_num(n1 * n2)
        if op == '/':
            if n2 == 0.0:
                raise RuntimeError("division by zero", line)
            return Val.from_num(n1 / n2)
        if op == '%':
            if n2 == 0.0:
                raise RuntimeError("division by zero in mod", line)
            return Val.from_num(math.fmod(n1, n2))
        if op == '^':
            if n1 == 0.0 and n2 == 0.0:
                return Val.from_num(1.0)
            if n1 < 0.0 and math.fmod(n2, 1.0) != 0.0:
                sys.stderr.write(f"{self.cmdname}: pow argument out of domain\n source line number {line}\n")
                return Val.from_num(1.0)
            try:
                res = math.pow(n1, n2)
                return Val.from_num(res)
            except OverflowError:
                sys.stderr.write(f"{self.cmdname}: exp result out of range\n source line number {line}\n")
                return Val.from_num(float('inf'))
            except ValueError:
                sys.stderr.write(f"{self.cmdname}: pow argument out of domain\n source line number {line}\n")
                return Val.from_num(1.0)

        raise RuntimeError(f"Unknown binary operator: {op}", line)

    def eval_assign(self, node):
        target = node.target
        op = node.op
        line = node.line
        rhs = self.eval_expr(node.expr)

        if op == '=':
            val = rhs.copy()
            self.assign_target(target, val, line)
            return val

        cur_num = self.eval_expr(target).to_num()
        rhs_num = rhs.to_num()

        if op == '+=': new_num = cur_num + rhs_num
        elif op == '-=': new_num = cur_num - rhs_num
        elif op == '*=': new_num = cur_num * rhs_num
        elif op == '/=':
            if rhs_num == 0.0:
                raise RuntimeError("division by zero", line)
            new_num = cur_num / rhs_num
        elif op == '%=':
            if rhs_num == 0.0:
                raise RuntimeError("division by zero in mod", line)
            new_num = math.fmod(cur_num, rhs_num)
        elif op == '^=':
            try:
                new_num = math.pow(cur_num, rhs_num)
            except Exception:
                new_num = 1.0
        else:
            raise RuntimeError(f"Unknown assignment op: {op}", line)

        res = Val.from_num(new_num)
        self.assign_target(target, res, line)
        return res

    def assign_target(self, target, val, line):
        if isinstance(target, Var):
            self.set_var(target.name, val)
        elif isinstance(target, Field):
            idx = int(self.eval_expr(target.expr).to_num())
            self.set_field(idx, val, line)
        elif isinstance(target, ArraySubscript):
            arr = self.get_array(target.name)
            sub_strs = [self.eval_expr(e).to_str(self.convfmt) for e in target.subs]
            key = self.subsep.join(sub_strs)
            arr[key] = val
        else:
            raise RuntimeError(f"Invalid assignment target at line {line}")

    def eval_func_call(self, node):
        name = node.name
        if name not in self.functions:
            raise RuntimeError(f"calling undefined function {name}", node.line)
        fdef = self.functions[name]

        # Evaluate arguments
        eval_args = []
        for i, a in enumerate(node.args):
            if isinstance(a, Var) and a.name in self.arrays:
                # Passing array by reference
                eval_args.append(self.get_array(a.name))
            elif isinstance(a, Var) and self.call_stack and a.name in self.call_stack[-1] and isinstance(self.call_stack[-1][a.name], dict):
                eval_args.append(self.call_stack[-1][a.name])
            else:
                eval_args.append(self.eval_expr(a).copy())

        # Bind parameters
        local_scope = {}
        for i, param in enumerate(fdef.params):
            if i < len(eval_args):
                local_scope[param] = eval_args[i]
            else:
                # Excess parameters are local variables initialized to uninit
                local_scope[param] = Val.uninit()

        self.call_stack.append(local_scope)
        ret_val = Val.uninit()
        try:
            self.execute_block(fdef.body)
        except FlowReturn as fr:
            ret_val = fr.val
        finally:
            self.call_stack.pop()

        return ret_val

    def eval_builtin_call(self, node):
        name = node.name
        args = node.args
        line = node.line

        if name == 'length':
            if len(args) == 0:
                s0 = self.fields[0].to_str(self.convfmt)
                return Val.from_num(len(s0))
            if isinstance(args[0], Var) and (args[0].name in self.arrays or (self.call_stack and isinstance(self.call_stack[-1].get(args[0].name), dict))):
                arr = self.get_array(args[0].name)
                return Val.from_num(len(arr))
            v = self.eval_expr(args[0])
            s = v.to_str(self.convfmt)
            return Val.from_num(len(s))

        if name == 'int':
            v = self.eval_expr(args[0]) if args else Val.from_num(0)
            n = v.to_num()
            return Val.from_num(math.trunc(n))

        if name == 'sqrt':
            n = self.eval_expr(args[0]).to_num()
            if n < 0.0:
                sys.stderr.write(f"{self.cmdname}: sqrt argument out of domain\n source line number {line}\n")
                return Val.from_num(1.0)
            return Val.from_num(math.sqrt(n))

        if name == 'log':
            n = self.eval_expr(args[0]).to_num()
            if n <= 0.0:
                sys.stderr.write(f"{self.cmdname}: log argument out of domain\n source line number {line}\n")
                return Val.from_num(1.0)
            return Val.from_num(math.log(n))

        if name == 'exp':
            n = self.eval_expr(args[0]).to_num()
            try:
                return Val.from_num(math.exp(n))
            except OverflowError:
                sys.stderr.write(f"{self.cmdname}: exp result out of range\n source line number {line}\n")
                return Val.from_num(float('inf'))

        if name == 'sin':
            n = self.eval_expr(args[0]).to_num()
            return Val.from_num(math.sin(n))

        if name == 'cos':
            n = self.eval_expr(args[0]).to_num()
            return Val.from_num(math.cos(n))

        if name == 'atan2':
            y = self.eval_expr(args[0]).to_num()
            x = self.eval_expr(args[1]).to_num()
            return Val.from_num(math.atan2(y, x))

        if name == 'rand':
            import random
            return Val.from_num(random.random())

        if name == 'srand':
            import random
            s = self.eval_expr(args[0]).to_num() if args else 1
            random.seed(int(s))
            return Val.from_num(1)

        if name == 'substr':
            s = self.eval_expr(args[0]).to_str(self.convfmt)
            m = int(self.eval_expr(args[1]).to_num())
            if m <= 0:
                m = 1
            start = m - 1
            if len(args) >= 3:
                n = int(self.eval_expr(args[2]).to_num())
                if n < 0:
                    return Val.from_str("")
                return Val.from_str(s[start:start+n])
            return Val.from_str(s[start:])

        if name == 'index':
            s = self.eval_expr(args[0]).to_str(self.convfmt)
            t = self.eval_expr(args[1]).to_str(self.convfmt)
            pos = s.find(t)
            return Val.from_num(pos + 1 if pos >= 0 else 0)

        if name == 'match':
            s = self.eval_expr(args[0]).to_str(self.convfmt)
            if isinstance(args[1], Regex):
                rx = compile_awk_regex(args[1].val)
            else:
                pat_str = self.eval_expr(args[1]).to_str(self.convfmt)
                rx = compile_awk_regex(pat_str)
            m = rx.search(s)
            if m:
                self.rstart = m.start() + 1
                self.rlength = len(m.group(0))
                return Val.from_num(self.rstart)
            else:
                self.rstart = 0
                self.rlength = -1
                return Val.from_num(0)

        if name == 'split':
            s = self.eval_expr(args[0]).to_str(self.convfmt)
            arr_node = args[1]
            if not isinstance(arr_node, Var):
                raise RuntimeError(f"2nd argument of split must be array at line {line}")
            arr = self.get_array(arr_node.name)
            arr.clear()
            if len(args) >= 3:
                if isinstance(args[2], Regex):
                    fs_val = args[2].val
                else:
                    fs_val = self.eval_expr(args[2]).to_str(self.convfmt)
            else:
                fs_val = self.fs
            parts = split_fields(s, fs_val)
            for idx, p in enumerate(parts, 1):
                arr[str(idx)] = Val.from_field(p)
            return Val.from_num(len(parts))

        if name in ('sub', 'gsub'):
            is_global = (name == 'gsub')
            if isinstance(args[0], Regex):
                rx = compile_awk_regex(args[0].val)
            else:
                rx = compile_awk_regex(self.eval_expr(args[0]).to_str(self.convfmt))
            repl_template = self.eval_expr(args[1]).to_str(self.convfmt)
            target_node = args[2] if len(args) >= 3 else None

            if target_node is None:
                src_str = self.fields[0].to_str(self.convfmt)
            else:
                src_str = self.eval_expr(target_node).to_str(self.convfmt)

            # Perform substitution
            posixly_correct = ("POSIXLY_CORRECT" in os.environ)
            count = 0
            res = []
            last_end = 0

            for m in rx.finditer(src_str):
                count += 1
                start, end = m.span()
                res.append(src_str[last_end:start])
                match_text = m.group(0)

                # Process replacement string
                repl_out = []
                idx = 0
                r_len = len(repl_template)
                while idx < r_len:
                    rc = repl_template[idx]
                    if rc == '\\' and idx + 1 < r_len:
                        c2 = repl_template[idx + 1]
                        if c2 == '&':
                            repl_out.append('&')
                            idx += 2
                        elif c2 == '\\':
                            if posixly_correct:
                                repl_out.append('\\')
                                idx += 2
                            else:
                                if idx + 2 < r_len and repl_template[idx + 2] == '&':
                                    repl_out.append('\\')
                                    repl_out.append(match_text)
                                    idx += 3
                                else:
                                    repl_out.append('\\\\')
                                    idx += 2
                        else:
                            repl_out.append('\\' + c2)
                            idx += 2
                    elif rc == '&':
                        repl_out.append(match_text)
                        idx += 1
                    else:
                        repl_out.append(rc)
                        idx += 1

                res.append(''.join(repl_out))
                last_end = end
                if not is_global:
                    break

            res.append(src_str[last_end:])
            new_str = ''.join(res)

            if count > 0:
                if target_node is None:
                    self.set_record(new_str)
                else:
                    self.assign_target(target_node, Val.from_str(new_str), line)

            return Val.from_num(count)

        if name == 'sprintf':
            return Val.from_str(self.do_sprintf(args, line))

        if name == 'tolower':
            s = self.eval_expr(args[0]).to_str(self.convfmt)
            return Val.from_str(s.lower())

        if name == 'toupper':
            s = self.eval_expr(args[0]).to_str(self.convfmt)
            return Val.from_str(s.upper())

        if name == 'system':
            cmd_str = self.eval_expr(args[0]).to_str(self.convfmt)
            self.flush_all_output()
            status = subprocess.call(cmd_str, shell=True)
            return Val.from_num(status)

        if name == 'close':
            target_str = self.eval_expr(args[0]).to_str(self.convfmt)
            ret = self.close_stream(target_str)
            return Val.from_num(ret)

        if name == 'fflush':
            if args:
                target_str = self.eval_expr(args[0]).to_str(self.convfmt)
                self.flush_stream(target_str)
            else:
                self.flush_all_output()
            return Val.from_num(0)

        raise RuntimeError(f"Unknown builtin: {name}", line)

    def do_sprintf(self, args, line):
        if not args:
            return ""
        fmt = self.eval_expr(args[0]).to_str(self.convfmt)
        arg_idx = 1
        out = []
        i = 0
        n = len(fmt)

        while i < n:
            if fmt[i] != '%':
                out.append(fmt[i])
                i += 1
                continue

            if i + 1 < n and fmt[i + 1] == '%':
                out.append('%')
                i += 2
                continue

            # Parse format specifier: %[-+ #0]*[0-9*]*(\.[0-9*]*)?[cdieEfgGosuxX]
            start_i = i
            i += 1
            # flags
            while i < n and fmt[i] in '-+ #0':
                i += 1
            # width
            has_star_width = False
            if i < n and fmt[i] == '*':
                has_star_width = True
                i += 1
            else:
                while i < n and fmt[i].isdigit():
                    i += 1
            # precision
            has_star_prec = False
            if i < n and fmt[i] == '.':
                i += 1
                if i < n and fmt[i] == '*':
                    has_star_prec = True
                    i += 1
                else:
                    while i < n and fmt[i].isdigit():
                        i += 1

            if i >= n:
                out.append(fmt[start_i:])
                break

            spec = fmt[i]
            i += 1
            directive = fmt[start_i:i]

            # Dynamic width/prec from args
            py_args = []
            if has_star_width:
                if arg_idx >= len(args):
                    raise RuntimeError(f"not enough args in printf({fmt})\n", line)
                w = int(self.eval_expr(args[arg_idx]).to_num())
                arg_idx += 1
                py_args.append(w)
            if has_star_prec:
                if arg_idx >= len(args):
                    raise RuntimeError(f"not enough args in printf({fmt})\n", line)
                p = int(self.eval_expr(args[arg_idx]).to_num())
                arg_idx += 1
                py_args.append(p)

            if spec in 'cdieEfgGosuxX':
                if arg_idx >= len(args):
                    raise RuntimeError(f"not enough args in printf({fmt})\n", line)
                raw_arg = self.eval_expr(args[arg_idx])
                arg_idx += 1

                if spec == 's':
                    py_args.append(raw_arg.to_str(self.convfmt))
                elif spec == 'c':
                    if raw_arg.has_num and not raw_arg.has_str:
                        ch = chr(int(raw_arg.to_num()) % 256)
                    else:
                        s = raw_arg.to_str(self.convfmt)
                        ch = s[0] if s else '\0'
                    py_args.append(ch)
                elif spec in 'di':
                    py_args.append(int(raw_arg.to_num()))
                elif spec in 'oxX':
                    num_val = int(raw_arg.to_num())
                    py_args.append(num_val if num_val >= 0 else (num_val & 0xffffffff))
                elif spec == 'u':
                    num_val = int(raw_arg.to_num())
                    py_args.append(max(0, num_val))
                elif spec in 'feEgG':
                    py_args.append(raw_arg.to_num())

                try:
                    out.append(directive % tuple(py_args))
                except Exception:
                    out.append(directive)
            else:
                sys.stderr.write(f"{self.cmdname}: weird printf conversion {directive}\n source line number {line}\n")
                out.append(directive)

        return ''.join(out)

    def eval_getline(self, node):
        line = node.line
        # Determine source
        if node.redirect_op == '<':
            src_name = self.eval_expr(node.redirect_dest).to_str(self.convfmt)
            line_text = self.read_from_file(src_name)
        elif node.redirect_op == '|':
            cmd_name = self.eval_expr(node.redirect_dest).to_str(self.convfmt)
            line_text = self.read_from_pipe(cmd_name)
        else:
            # From current input stream
            line_text = self.read_from_current_input()

        if line_text is None:
            return Val.from_num(0) # EOF

        # Assign to target
        if node.var is None:
            self.set_record(line_text)
            if node.redirect_op is None:
                self.nr += 1
                self.fnr += 1
        else:
            val = Val.from_field(line_text)
            self.assign_target(node.var, val, line)
            if node.redirect_op is None:
                self.nr += 1
                self.fnr += 1

        return Val.from_num(1)

    def read_from_file(self, filename):
        if filename not in self.open_read_files:
            try:
                self.open_read_files[filename] = open(filename, 'r', encoding='utf-8', errors='surrogateescape')
            except Exception:
                return None
        f = self.open_read_files[filename]
        line = f.readline()
        if not line:
            return None
        return line.rstrip('\r\n')

    def read_from_pipe(self, cmd):
        if cmd not in self.open_read_pipes:
            try:
                self.open_read_pipes[cmd] = subprocess.Popen(
                    cmd, shell=True, stdout=subprocess.PIPE, text=True, errors='surrogateescape'
                )
            except Exception:
                return None
        proc = self.open_read_pipes[cmd]
        line = proc.stdout.readline()
        if not line:
            return None
        return line.rstrip('\r\n')

    def read_from_current_input(self):
        # Set by main loop when reading from current file/stdin
        if hasattr(self, '_input_source') and self._input_source:
            return self._input_source.read_record()
        return None

    def execute_block(self, block):
        if not block:
            return
        for stmt in block.stmts:
            self.execute_stmt(stmt)

    def execute_stmt(self, stmt):
        if self.has_exited:
            return

        if isinstance(stmt, EmptyStmt):
            return

        if isinstance(stmt, Block):
            self.execute_block(stmt)
            return

        if isinstance(stmt, ExprStmt):
            self.eval_expr(stmt.expr)
            return

        if isinstance(stmt, If):
            cond = self.eval_expr(stmt.cond)
            if cond.is_true():
                self.execute_stmt(stmt.then_b)
            elif stmt.else_b:
                self.execute_stmt(stmt.else_b)
            return

        if isinstance(stmt, While):
            while self.eval_expr(stmt.cond).is_true():
                try:
                    self.execute_stmt(stmt.body)
                except FlowBreak:
                    break
                except FlowContinue:
                    continue
            return

        if isinstance(stmt, DoWhile):
            while True:
                try:
                    self.execute_stmt(stmt.body)
                except FlowBreak:
                    break
                except FlowContinue:
                    pass
                if not self.eval_expr(stmt.cond).is_true():
                    break
            return

        if isinstance(stmt, For):
            if stmt.init:
                self.eval_expr(stmt.init)
            while True:
                if stmt.cond and not self.eval_expr(stmt.cond).is_true():
                    break
                try:
                    self.execute_stmt(stmt.body)
                except FlowBreak:
                    break
                except FlowContinue:
                    pass
                if stmt.step:
                    self.eval_expr(stmt.step)
            return

        if isinstance(stmt, ForIn):
            arr = self.get_array(stmt.array)
            keys = list(arr.keys())
            for k in keys:
                self.set_var(stmt.var, Val.from_str(k))
                try:
                    self.execute_stmt(stmt.body)
                except FlowBreak:
                    break
                except FlowContinue:
                    continue
            return

        if isinstance(stmt, Break):
            raise FlowBreak()

        if isinstance(stmt, Continue):
            raise FlowContinue()

        if isinstance(stmt, Next):
            raise FlowNext()

        if isinstance(stmt, NextFile):
            raise FlowNextFile()

        if isinstance(stmt, Exit):
            code = 0
            if stmt.expr:
                code = int(self.eval_expr(stmt.expr).to_num())
            raise FlowExit(code)

        if isinstance(stmt, Return):
            val = Val.uninit()
            if stmt.expr:
                val = self.eval_expr(stmt.expr)
            raise FlowReturn(val)

        if isinstance(stmt, Delete):
            arr = self.get_array(stmt.array)
            if not stmt.subs:
                arr.clear()
            else:
                sub_strs = [self.eval_expr(e).to_str(self.convfmt) for e in stmt.subs]
                key = self.subsep.join(sub_strs)
                arr.pop(key, None)
            return

        if isinstance(stmt, Print):
            self.execute_print(stmt)
            return

        if isinstance(stmt, Printf):
            self.execute_printf(stmt)
            return

        raise RuntimeError(f"Unknown statement: {stmt}")

    def execute_print(self, stmt):
        if not stmt.exprs:
            out_str = self.fields[0].to_str(self.convfmt)
        else:
            parts = [self.eval_expr(e).to_print_str(self.ofmt) for e in stmt.exprs]
            out_str = self.ofs.join(parts)
        out_str += self.ors
        self.write_output(out_str, stmt.redirect_op, stmt.redirect_dest)

    def execute_printf(self, stmt):
        out_str = self.do_sprintf(stmt.exprs, stmt.line)
        self.write_output(out_str, stmt.redirect_op, stmt.redirect_dest)

    def write_output(self, text, redirect_op, redirect_dest):
        if not redirect_op:
            sys.stdout.write(text)
            return

        dest = self.eval_expr(redirect_dest).to_str(self.convfmt)
        if redirect_op in ('>', '>>'):
            if dest not in self.open_files:
                mode = 'a' if redirect_op == '>>' else 'w'
                self.open_files[dest] = open(dest, mode, encoding='utf-8', errors='surrogateescape')
            self.open_files[dest].write(text)
        elif redirect_op == '|':
            if dest not in self.open_pipes:
                self.open_pipes[dest] = subprocess.Popen(
                    dest, shell=True, stdin=subprocess.PIPE, text=True, errors='surrogateescape'
                )
            self.open_pipes[dest].stdin.write(text)

    def close_stream(self, target):
        closed = False
        if target in self.open_files:
            self.open_files[target].close()
            del self.open_files[target]
            closed = True
        if target in self.open_pipes:
            p = self.open_pipes[target]
            p.stdin.close()
            p.wait()
            del self.open_pipes[target]
            closed = True
        if target in self.open_read_files:
            self.open_read_files[target].close()
            del self.open_read_files[target]
            closed = True
        if target in self.open_read_pipes:
            p = self.open_read_pipes[target]
            p.stdout.close()
            p.wait()
            del self.open_read_pipes[target]
            closed = True
        return 0 if closed else -1

    def flush_stream(self, target):
        if target in self.open_files:
            self.open_files[target].flush()
        if target in self.open_pipes:
            self.open_pipes[target].stdin.flush()

    def flush_all_output(self):
        sys.stdout.flush()
        for f in self.open_files.values():
            try: f.flush()
            except Exception: pass
        for p in self.open_pipes.values():
            try: p.stdin.flush()
            except Exception: pass

    def cleanup(self):
        self.flush_all_output()
        for f in self.open_files.values():
            try: f.close()
            except Exception: pass
        self.open_files.clear()
        for p in self.open_pipes.values():
            try:
                p.stdin.close()
                p.wait()
            except Exception: pass
        self.open_pipes.clear()
        for f in self.open_read_files.values():
            try: f.close()
            except Exception: pass
        self.open_read_files.clear()
        for p in self.open_read_pipes.values():
            try:
                p.stdout.close()
                p.wait()
            except Exception: pass
        self.open_read_pipes.clear()
