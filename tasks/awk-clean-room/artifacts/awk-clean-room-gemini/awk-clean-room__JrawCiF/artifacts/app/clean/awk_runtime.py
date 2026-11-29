import sys
import os
import math
import re
import random
import subprocess
from awk_val import AwkVal, compare_awk_vals, is_numeric_str, fmt_num
from awk_csv import parse_csv_record, read_csv_record
from awk_parser import (
    Node, ProgramNode, FunctionDefNode, RuleNode, RangePatternNode, BlockNode,
    ExprStmtNode, IfNode, WhileNode, DoWhileNode, ForNode, ForInNode,
    BreakNode, ContinueNode, NextNode, NextfileNode, ExitNode, ReturnNode,
    DeleteNode, PrintNode, PrintfNode,
    NumLitNode, StrLitNode, RegexLitNode, VarNode, ArrayRefNode, FieldNode,
    AssignNode, UnaryOpNode, BinaryOpNode, CondExprNode, InNode, CallNode,
    GetlineNode
)

class BreakException(Exception): pass
class ContinueException(Exception): pass
class NextException(Exception): pass
class NextfileException(Exception): pass
class ReturnException(Exception):
    def __init__(self, val):
        self.val = val
class ExitException(Exception):
    def __init__(self, code):
        self.code = code

POSIX_CLASS_MAP = {
    "[:alnum:]": "a-zA-Z0-9",
    "[:alpha:]": "a-zA-Z",
    "[:blank:]": " \\t",
    "[:cntrl:]": "\\x00-\\x1f\\x7f",
    "[:digit:]": "0-9",
    "[:graph:]": "!-~",
    "[:lower:]": "a-z",
    "[:print:]": " -~",
    "[:punct:]": "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~",
    "[:space:]": " \\t\\r\\n\\v\\f",
    "[:upper:]": "A-Z",
    "[:xdigit:]": "0-9a-fA-F",
}

def translate_regex(pat):
    # Translate POSIX character classes inside brackets
    for k, v in POSIX_CLASS_MAP.items():
        if k in pat:
            pat = pat.replace(k, v)
    return pat

PRINTF_RE = re.compile(r"%([+\-0 #]*)(?:(\d+)|\*)?(?:\.(?:(\d+)|\*))?([hlLzjt]*)([diuoxXfeEgGcs%])")

class Frame:
    def __init__(self, fn_name, locals_dict):
        self.fn_name = fn_name
        self.locals = locals_dict

class Runtime:
    def __init__(self, csv_mode=False):
        self.csv_mode = csv_mode
        self.globals = {}
        self.call_stack = []
        self.functions = {}
        self.range_states = {}

        # Files and pipes
        self.in_files = {}   # path -> file object
        self.in_pipes = {}   # cmd -> Popen object
        self.out_files = {}  # path -> file object
        self.out_pipes = {}  # cmd -> Popen object

        # Fields: index 0 is $0, 1..NF are $1..$NF
        self.fields = [AwkVal.from_str("")]
        self.NF_val = 0
        self.NR_val = 0
        self.FNR_val = 0
        self.FILENAME_val = ""

        # Default special vars
        self.FS_val = " "
        self.RS_val = "\n"
        self.OFS_val = " "
        self.ORS_val = "\n"
        self.OFMT_val = "%.6g"
        self.CONVFMT_val = "%.6g"
        self.SUBSEP_val = "\034"
        self.RSTART_val = 0
        self.RLENGTH_val = -1

        # ARGV, ARGC, ENVIRON
        self.init_environ()
        self.init_argv()

        self.exit_code = 0
        self.in_end = False
        self.rand_state = random.Random()
        self.last_seed = 1

    def init_environ(self):
        env_arr = AwkVal.new_array()
        d = env_arr.array_dict()
        for k, v in os.environ.items():
            d[k] = AwkVal.from_str(v)
        self.globals["ENVIRON"] = env_arr

    def init_argv(self):
        argv_arr = AwkVal.new_array()
        d = argv_arr.array_dict()
        d["0"] = AwkVal.from_str("awk")
        self.globals["ARGV"] = argv_arr
        self.globals["ARGC"] = AwkVal.from_num(1)

    def runtime_error(self, msg, line=1):
        sys.stderr.write(f"awk: {msg}\n")
        sys.stderr.write(f" source line number {line}\n")
        sys.exit(2)

    def get_var(self, name, line=1):
        if self.call_stack:
            frame = self.call_stack[-1]
            if name in frame.locals:
                return frame.locals[name]

        if name == "FS": return AwkVal.from_str(self.FS_val)
        if name == "RS": return AwkVal.from_str(self.RS_val)
        if name == "OFS": return AwkVal.from_str(self.OFS_val)
        if name == "ORS": return AwkVal.from_str(self.ORS_val)
        if name == "OFMT": return AwkVal.from_str(self.OFMT_val)
        if name == "CONVFMT": return AwkVal.from_str(self.CONVFMT_val)
        if name == "SUBSEP": return AwkVal.from_str(self.SUBSEP_val)
        if name == "FILENAME": return AwkVal.from_str(self.FILENAME_val)
        if name == "NF": return AwkVal.from_num(self.NF_val)
        if name == "NR": return AwkVal.from_num(self.NR_val)
        if name == "FNR": return AwkVal.from_num(self.FNR_val)
        if name == "RSTART": return AwkVal.from_num(self.RSTART_val)
        if name == "RLENGTH": return AwkVal.from_num(self.RLENGTH_val)

        if name not in self.globals:
            self.globals[name] = AwkVal.uninit()
        return self.globals[name]

    def set_var(self, name, val: AwkVal, line=1):
        if self.call_stack:
            frame = self.call_stack[-1]
            if name in frame.locals:
                old = frame.locals[name]
                if old.is_array:
                    self.runtime_error(f"can't assign to {name}; it's an array name.", line)
                frame.locals[name] = val.copy()
                return val

        if name == "FS":
            if self.csv_mode:
                sys.stderr.write("awk: danger: don't set FS when --csv is in effect\n")
                if line:
                    sys.stderr.write(f" source line number {line}\n")
            self.FS_val = val.to_str()
            return val
        if name == "RS":
            self.RS_val = val.to_str()
            return val
        if name == "OFS":
            self.OFS_val = val.to_str()
            return val
        if name == "ORS":
            self.ORS_val = val.to_str()
            return val
        if name == "OFMT":
            self.OFMT_val = val.to_str()
            return val
        if name == "CONVFMT":
            self.CONVFMT_val = val.to_str()
            return val
        if name == "SUBSEP":
            self.SUBSEP_val = val.to_str()
            return val
        if name == "FILENAME":
            self.FILENAME_val = val.to_str()
            return val
        if name == "NF":
            n = int(val.to_num())
            if n < 0:
                self.runtime_error(f"negative field number {n}", line)
            self.rebuild_fields_to_nf(n)
            return val
        if name == "NR":
            self.NR_val = int(val.to_num())
            return val
        if name == "FNR":
            self.FNR_val = int(val.to_num())
            return val
        if name == "RSTART":
            self.RSTART_val = int(val.to_num())
            return val
        if name == "RLENGTH":
            self.RLENGTH_val = int(val.to_num())
            return val

        if name in self.globals and self.globals[name].is_array:
            self.runtime_error(f"can't assign to {name}; it's an array name.", line)

        self.globals[name] = val.copy()
        return val

    def get_array(self, name, line=1):
        if self.call_stack:
            frame = self.call_stack[-1]
            if name in frame.locals:
                v = frame.locals[name]
                if not v.is_array and not v.is_uninit:
                    self.runtime_error(f"can't assign to {name}; it's an array name.", line)
                return v.array_dict()

        if name not in self.globals:
            self.globals[name] = AwkVal.new_array()
        v = self.globals[name]
        if not v.is_array and not v.is_uninit:
            self.runtime_error(f"can't assign to {name}; it's an array name.", line)
        return v.array_dict()

    def get_field(self, idx, line=1):
        if idx < 0:
            self.runtime_error(f"trying to access out of range field {idx}", line)
        if idx == 0:
            return self.fields[0]
        if 1 <= idx <= self.NF_val and idx < len(self.fields):
            return self.fields[idx]
        return AwkVal.uninit()

    def set_field(self, idx, val: AwkVal, line=1):
        if idx < 0:
            self.runtime_error(f"trying to access out of range field {idx}", line)
        if idx == 0:
            self.set_record(val.to_str())
            return val

        # Ensure fields list is large enough
        while len(self.fields) <= idx:
            self.fields.append(AwkVal.uninit())

        self.fields[idx] = val.copy()
        if idx > self.NF_val:
            self.NF_val = idx

        # Rebuild $0 using OFS
        parts = [self.fields[i].to_str(self.CONVFMT_val) for i in range(1, self.NF_val + 1)]
        self.fields[0] = AwkVal.from_str(self.OFS_val.join(parts))
        return val

    def rebuild_fields_to_nf(self, new_nf):
        if new_nf < self.NF_val:
            self.fields = self.fields[:new_nf + 1]
            self.NF_val = new_nf
        elif new_nf > self.NF_val:
            while len(self.fields) <= new_nf:
                self.fields.append(AwkVal.from_str(""))
            self.NF_val = new_nf
        parts = [self.fields[i].to_str(self.CONVFMT_val) for i in range(1, self.NF_val + 1)]
        self.fields[0] = AwkVal.from_str(self.OFS_val.join(parts))

    def set_record(self, raw_record):
        self.fields = [AwkVal.from_str(raw_record)]
        if self.csv_mode:
            f_strs = parse_csv_record(raw_record)
        else:
            f_strs = self.split_record(raw_record, self.FS_val)

        self.NF_val = len(f_strs)
        for s in f_strs:
            self.fields.append(AwkVal.from_input(s))

    def split_record_fs(self, s, fs):
        if not s:
            return []
        if fs == " ":
            s_stripped = s.strip(" \t\n\r")
            if not s_stripped:
                return []
            return re.split(r'[ \t\n\r]+', s_stripped)
        elif fs == "":
            return list(s)
        elif len(fs) == 1:
            return s.split(fs)
        else:
            pat = translate_regex(fs)
            try:
                return re.split(pat, s)
            except re.error:
                return [s]

    def split_record(self, s, fs):
        if not s:
            return []
        if self.RS_val == "":
            lines = s.split("\n")
            parts = []
            for line in lines:
                if line:
                    parts.extend(self.split_record_fs(line, fs))
            return parts
        return self.split_record_fs(s, fs)

    def execute_block(self, block_node):
        for stmt in block_node.stmts:
            self.execute_statement(stmt)

    def execute_statement(self, stmt):
        if stmt is None: return

        if isinstance(stmt, BlockNode):
            self.execute_block(stmt)
        elif isinstance(stmt, ExprStmtNode):
            self.eval_expr(stmt.expr)
        elif isinstance(stmt, IfNode):
            cond = self.eval_expr(stmt.cond)
            if cond.is_true():
                self.execute_statement(stmt.then_stmt)
            elif stmt.else_stmt:
                self.execute_statement(stmt.else_stmt)
        elif isinstance(stmt, WhileNode):
            while self.eval_expr(stmt.cond).is_true():
                try:
                    self.execute_statement(stmt.body)
                except BreakException:
                    break
                except ContinueException:
                    continue
        elif isinstance(stmt, DoWhileNode):
            while True:
                try:
                    self.execute_statement(stmt.body)
                except BreakException:
                    break
                except ContinueException:
                    pass
                if not self.eval_expr(stmt.cond).is_true():
                    break
        elif isinstance(stmt, ForNode):
            if stmt.init:
                self.eval_expr(stmt.init)
            while True:
                if stmt.cond:
                    if not self.eval_expr(stmt.cond).is_true():
                        break
                try:
                    self.execute_statement(stmt.body)
                except BreakException:
                    break
                except ContinueException:
                    pass
                if stmt.step:
                    self.eval_expr(stmt.step)
        elif isinstance(stmt, ForInNode):
            arr = self.get_array(stmt.array_name, stmt.line)
            # Iterate over snapshot of keys
            for k in list(arr.keys()):
                self.set_var(stmt.var_name, AwkVal.from_str(k), stmt.line)
                try:
                    self.execute_statement(stmt.body)
                except BreakException:
                    break
                except ContinueException:
                    continue
        elif isinstance(stmt, BreakNode):
            raise BreakException()
        elif isinstance(stmt, ContinueNode):
            raise ContinueException()
        elif isinstance(stmt, NextNode):
            if not self.call_stack and not self.in_end:
                raise NextException()
            if self.call_stack:
                self.runtime_error("next is illegal inside a function", stmt.line)
            if self.in_end:
                self.runtime_error("illegal break, continue, next or nextfile from END", stmt.line)
        elif isinstance(stmt, NextfileNode):
            if not self.call_stack and not self.in_end:
                raise NextfileException()
            if self.call_stack:
                self.runtime_error("nextfile is illegal inside a function", stmt.line)
            if self.in_end:
                self.runtime_error("illegal break, continue, next or nextfile from END", stmt.line)
        elif isinstance(stmt, ExitNode):
            code = self.exit_code
            if stmt.expr:
                code = int(self.eval_expr(stmt.expr).to_num())
            self.exit_code = code
            raise ExitException(code)
        elif isinstance(stmt, ReturnNode):
            val = AwkVal.uninit()
            if stmt.expr:
                val = self.eval_expr(stmt.expr)
            raise ReturnException(val)
        elif isinstance(stmt, DeleteNode):
            arr = self.get_array(stmt.array_name, stmt.line)
            if stmt.subscripts is None:
                arr.clear()
            else:
                k = self.build_subscript(stmt.subscripts)
                arr.pop(k, None)
        elif isinstance(stmt, PrintNode):
            self.execute_print(stmt)
        elif isinstance(stmt, PrintfNode):
            self.execute_printf(stmt)

    def execute_print(self, node: PrintNode):
        if not node.args:
            out_str = self.fields[0].to_str(self.CONVFMT_val) + self.ORS_val
        else:
            strs = [self.eval_expr(a).to_print_str(self.OFMT_val) for a in node.args]
            out_str = self.OFS_val.join(strs) + self.ORS_val

        self.write_output(out_str, node.redirect_type, node.redirect_dest, node.line)

    def execute_printf(self, node: PrintfNode):
        if not node.args:
            return
        fmt = self.eval_expr(node.args[0]).to_str(self.CONVFMT_val)
        eval_args = [self.eval_expr(a) for a in node.args[1:]]
        out_str = self.sprintf_format(fmt, eval_args, node.line)
        self.write_output(out_str, node.redirect_type, node.redirect_dest, node.line)

    def write_output(self, s, redir_type, redir_dest_node, line):
        if redir_type is None:
            sys.stdout.write(s)
            return

        dest = self.eval_expr(redir_dest_node).to_str(self.CONVFMT_val)
        if redir_type == ">":
            if dest not in self.out_files:
                try:
                    self.out_files[dest] = open(dest, "w", encoding="utf-8", errors="surrogateescape")
                except OSError as e:
                    self.runtime_error(f"can't open file {dest}: {e.strerror}", line)
            self.out_files[dest].write(s)
        elif redir_type == ">>":
            if dest not in self.out_files:
                try:
                    self.out_files[dest] = open(dest, "a", encoding="utf-8", errors="surrogateescape")
                except OSError as e:
                    self.runtime_error(f"can't open file {dest}: {e.strerror}", line)
            self.out_files[dest].write(s)
        elif redir_type == "|":
            if dest not in self.out_pipes:
                try:
                    self.out_pipes[dest] = subprocess.Popen(
                        dest, shell=True, stdin=subprocess.PIPE,
                        text=True, encoding="utf-8", errors="surrogateescape"
                    )
                except OSError as e:
                    self.runtime_error(f"can't open pipe {dest}: {e.strerror}", line)
            p = self.out_pipes[dest]
            p.stdin.write(s)

    def sprintf_format(self, fmt, args, line):
        res = []
        arg_idx = 0
        last_end = 0
        for m in PRINTF_RE.finditer(fmt):
            res.append(fmt[last_end:m.start()])
            last_end = m.end()
            flags = m.group(1) or ""
            w_str = m.group(2)
            p_str = m.group(3)
            typ = m.group(5)
            if typ == "%":
                res.append("%")
                continue

            width = None
            if w_str is not None:
                width = int(w_str)
            elif m.group(0).count("*") > (1 if p_str is not None or ".*" in m.group(0) else 0):
                if arg_idx >= len(args):
                    self.runtime_error(f"not enough args in printf({fmt})", line)
                width = int(args[arg_idx].to_num())
                arg_idx += 1

            prec = None
            if p_str is not None:
                prec = int(p_str)
            elif ".*" in m.group(0):
                if arg_idx >= len(args):
                    self.runtime_error(f"not enough args in printf({fmt})", line)
                prec = int(args[arg_idx].to_num())
                arg_idx += 1

            if arg_idx >= len(args):
                self.runtime_error(f"not enough args in printf({fmt})", line)
            val = args[arg_idx]
            arg_idx += 1

            sub_fmt = "%" + flags
            if width is not None: sub_fmt += str(width)
            if prec is not None: sub_fmt += "." + str(prec)
            sub_fmt += typ

            try:
                if typ == "s":
                    s_val = val.to_str(self.CONVFMT_val)
                    res.append(sub_fmt % s_val)
                elif typ == "c":
                    if val.is_uninit:
                        ch = "\0"
                    elif val.has_num:
                        ch = chr(int(val.to_num()) % 256)
                    else:
                        s = val.to_str()
                        ch = s[0] if s else "\0"
                    res.append(sub_fmt % ch)
                elif typ in ("d", "i"):
                    n = int(val.to_num())
                    res.append(sub_fmt % n)
                elif typ == "u":
                    n = max(0, int(val.to_num()))
                    sub_fmt = sub_fmt[:-1] + "d"
                    res.append(sub_fmt % n)
                elif typ in ("o", "x", "X"):
                    n = int(val.to_num())
                    res.append(sub_fmt % n)
                elif typ in ("f", "e", "E", "g", "G"):
                    n = val.to_num()
                    res.append(sub_fmt % n)
            except Exception:
                res.append(str(val))
        res.append(fmt[last_end:])
        return "".join(res)

    def eval_expr(self, node: Node):
        if isinstance(node, NumLitNode):
            return AwkVal.from_num(node.val)
        if isinstance(node, StrLitNode):
            return AwkVal.from_str(node.val)
        if isinstance(node, RegexLitNode):
            # In expression context, /regex/ tests $0 ~ /regex/
            pat = translate_regex(node.pattern)
            matched = bool(re.search(pat, self.fields[0].to_str()))
            return AwkVal.from_num(1.0 if matched else 0.0)
        if isinstance(node, VarNode):
            return self.get_var(node.name, node.line)
        if isinstance(node, ArrayRefNode):
            arr = self.get_array(node.name, node.line)
            k = self.build_subscript(node.subscripts)
            if k not in arr:
                arr[k] = AwkVal.uninit()
            return arr[k]
        if isinstance(node, FieldNode):
            idx = int(self.eval_expr(node.expr).to_num())
            return self.get_field(idx, node.line)
        if isinstance(node, AssignNode):
            return self.eval_assign(node)
        if isinstance(node, UnaryOpNode):
            return self.eval_unary(node)
        if isinstance(node, BinaryOpNode):
            return self.eval_binary(node)
        if isinstance(node, CondExprNode):
            cond = self.eval_expr(node.cond)
            if cond.is_true():
                return self.eval_expr(node.then_expr)
            return self.eval_expr(node.else_expr)
        if isinstance(node, InNode):
            arr = self.get_array(node.array_name, node.line)
            k = self.build_subscript(node.subscripts)
            return AwkVal.from_num(1.0 if k in arr else 0.0)
        if isinstance(node, CallNode):
            return self.eval_call(node)
        if isinstance(node, GetlineNode):
            return self.eval_getline(node)

        return AwkVal.uninit()

    def build_subscript(self, subs):
        strs = [self.eval_expr(s).to_str(self.CONVFMT_val) for s in subs]
        return self.SUBSEP_val.join(strs)

    def eval_assign(self, node: AssignNode):
        rhs = self.eval_expr(node.expr)
        op = node.op

        if op != "=":
            # Compound assignment
            cur = self.eval_target_val(node.target)
            old_num = cur.to_num()
            rhs_num = rhs.to_num()
            if op == "+=": new_val = AwkVal.from_num(old_num + rhs_num)
            elif op == "-=": new_val = AwkVal.from_num(old_num - rhs_num)
            elif op == "*=": new_val = AwkVal.from_num(old_num * rhs_num)
            elif op == "/=":
                if rhs_num == 0.0:
                    self.runtime_error("division by zero", node.line)
                new_val = AwkVal.from_num(old_num / rhs_num)
            elif op == "%=":
                if rhs_num == 0.0:
                    self.runtime_error("division by zero in mod", node.line)
                new_val = AwkVal.from_num(math.fmod(old_num, rhs_num))
            elif op in ("^=", "**="):
                new_val = AwkVal.from_num(math.pow(old_num, rhs_num))
            else:
                new_val = rhs
        else:
            new_val = rhs

        # Write to target
        if isinstance(node.target, VarNode):
            self.set_var(node.target.name, new_val, node.line)
        elif isinstance(node.target, ArrayRefNode):
            arr = self.get_array(node.target.name, node.line)
            k = self.build_subscript(node.target.subscripts)
            arr[k] = new_val.copy()
        elif isinstance(node.target, FieldNode):
            idx = int(self.eval_expr(node.target.expr).to_num())
            self.set_field(idx, new_val, node.line)

        return new_val

    def eval_target_val(self, target):
        if isinstance(target, VarNode):
            return self.get_var(target.name)
        elif isinstance(target, ArrayRefNode):
            arr = self.get_array(target.name)
            k = self.build_subscript(target.subscripts)
            return arr.get(k, AwkVal.uninit())
        elif isinstance(target, FieldNode):
            idx = int(self.eval_expr(target.expr).to_num())
            return self.get_field(idx)
        return AwkVal.uninit()

    def eval_unary(self, node: UnaryOpNode):
        op = node.op
        if op in ("++", "--"):
            cur = self.eval_target_val(node.expr)
            old_num = cur.to_num()
            delta = 1.0 if op == "++" else -1.0
            new_val = AwkVal.from_num(old_num + delta)
            # Write back
            if isinstance(node.expr, VarNode):
                self.set_var(node.expr.name, new_val, node.line)
            elif isinstance(node.expr, ArrayRefNode):
                arr = self.get_array(node.expr.name, node.line)
                k = self.build_subscript(node.expr.subscripts)
                arr[k] = new_val
            elif isinstance(node.expr, FieldNode):
                idx = int(self.eval_expr(node.expr.expr).to_num())
                self.set_field(idx, new_val, node.line)
            return AwkVal.from_num(old_num) if node.is_postfix else new_val

        v = self.eval_expr(node.expr)
        if op == "+":
            return AwkVal.from_num(+v.to_num())
        elif op == "-":
            return AwkVal.from_num(-v.to_num())
        elif op == "!":
            return AwkVal.from_num(0.0 if v.is_true() else 1.0)

        return AwkVal.uninit()

    def eval_binary(self, node: BinaryOpNode):
        op = node.op

        # Short-circuit logical operators
        if op == "&&":
            left = self.eval_expr(node.left)
            if not left.is_true():
                return AwkVal.from_num(0.0)
            right = self.eval_expr(node.right)
            return AwkVal.from_num(1.0 if right.is_true() else 0.0)
        if op == "||":
            left = self.eval_expr(node.left)
            if left.is_true():
                return AwkVal.from_num(1.0)
            right = self.eval_expr(node.right)
            return AwkVal.from_num(1.0 if right.is_true() else 0.0)

        left = self.eval_expr(node.left)
        right = self.eval_expr(node.right)

        if op == "CONCAT":
            sl = left.to_str(self.CONVFMT_val)
            sr = right.to_str(self.CONVFMT_val)
            return AwkVal.from_str(sl + sr)

        if op in ("+", "-", "*", "/", "%", "^", "**"):
            nl = left.to_num()
            nr = right.to_num()
            if op == "+": return AwkVal.from_num(nl + nr)
            if op == "-": return AwkVal.from_num(nl - nr)
            if op == "*": return AwkVal.from_num(nl * nr)
            if op == "/":
                if nr == 0.0:
                    self.runtime_error("division by zero", node.line)
                return AwkVal.from_num(nl / nr)
            if op == "%":
                if nr == 0.0:
                    self.runtime_error("division by zero in mod", node.line)
                return AwkVal.from_num(math.fmod(nl, nr))
            if op in ("^", "**"):
                return AwkVal.from_num(math.pow(nl, nr))

        if op in ("==", "!=", "<", "<=", ">", ">="):
            cmp = compare_awk_vals(left, right)
            if cmp is None:
                res = False
            elif op == "==": res = (cmp == 0)
            elif op == "!=": res = (cmp != 0)
            elif op == "<": res = (cmp < 0)
            elif op == "<=": res = (cmp <= 0)
            elif op == ">": res = (cmp > 0)
            elif op == ">=": res = (cmp >= 0)
            return AwkVal.from_num(1.0 if res else 0.0)

        if op in ("~", "!~"):
            target_str = left.to_str(self.CONVFMT_val)
            if isinstance(node.right, RegexLitNode):
                pat = translate_regex(node.right.pattern)
            else:
                pat = translate_regex(right.to_str())
            try:
                matched = bool(re.search(pat, target_str))
            except re.error:
                matched = False
            if op == "~":
                return AwkVal.from_num(1.0 if matched else 0.0)
            return AwkVal.from_num(0.0 if matched else 1.0)

        return AwkVal.uninit()

    def eval_call(self, node: CallNode):
        fn_name = node.func_name
        args = node.args

        # Builtin functions
        if fn_name == "length":
            if not args:
                return AwkVal.from_num(len(self.fields[0].to_str()))
            # If argument is array
            arg0 = args[0]
            if isinstance(arg0, VarNode) and arg0.name in self.globals and self.globals[arg0.name].is_array:
                return AwkVal.from_num(len(self.globals[arg0.name].array_dict()))
            if self.call_stack and isinstance(arg0, VarNode) and arg0.name in self.call_stack[-1].locals and self.call_stack[-1].locals[arg0.name].is_array:
                return AwkVal.from_num(len(self.call_stack[-1].locals[arg0.name].array_dict()))
            val = self.eval_expr(arg0)
            if val.is_array:
                return AwkVal.from_num(len(val.array_dict()))
            return AwkVal.from_num(len(val.to_str(self.CONVFMT_val)))

        if fn_name == "int":
            return AwkVal.from_num(int(self.eval_expr(args[0]).to_num()))
        if fn_name == "sqrt":
            x = self.eval_expr(args[0]).to_num()
            if x < 0:
                self.runtime_error("sqrt of negative number", node.line)
            return AwkVal.from_num(math.sqrt(x))
        if fn_name == "exp":
            return AwkVal.from_num(math.exp(self.eval_expr(args[0]).to_num()))
        if fn_name == "log":
            x = self.eval_expr(args[0]).to_num()
            if x <= 0:
                self.runtime_error("log of non-positive number", node.line)
            return AwkVal.from_num(math.log(x))
        if fn_name == "sin":
            return AwkVal.from_num(math.sin(self.eval_expr(args[0]).to_num()))
        if fn_name == "cos":
            return AwkVal.from_num(math.cos(self.eval_expr(args[0]).to_num()))
        if fn_name == "atan2":
            y = self.eval_expr(args[0]).to_num()
            x = self.eval_expr(args[1]).to_num()
            return AwkVal.from_num(math.atan2(y, x))
        if fn_name == "rand":
            return AwkVal.from_num(self.rand_state.random())
        if fn_name == "srand":
            old_seed = self.last_seed
            if args:
                s = int(self.eval_expr(args[0]).to_num())
            else:
                s = int(os.getpid() + random.randint(1, 1000000))
            self.last_seed = s
            self.rand_state.seed(s)
            return AwkVal.from_num(old_seed)

        if fn_name == "tolower":
            return AwkVal.from_str(self.eval_expr(args[0]).to_str(self.CONVFMT_val).lower())
        if fn_name == "toupper":
            return AwkVal.from_str(self.eval_expr(args[0]).to_str(self.CONVFMT_val).upper())

        if fn_name == "index":
            s = self.eval_expr(args[0]).to_str(self.CONVFMT_val)
            t = self.eval_expr(args[1]).to_str(self.CONVFMT_val)
            if not t:
                return AwkVal.from_num(1.0)
            pos = s.find(t)
            return AwkVal.from_num(pos + 1 if pos >= 0 else 0.0)

        if fn_name == "substr":
            s = self.eval_expr(args[0]).to_str(self.CONVFMT_val)
            m = int(self.eval_expr(args[1]).to_num())
            if m < 1: m = 1
            start = m - 1
            if len(args) > 2:
                n = int(self.eval_expr(args[2]).to_num())
                if n <= 0 or start >= len(s):
                    return AwkVal.from_str("")
                return AwkVal.from_str(s[start:start+n])
            if start >= len(s):
                return AwkVal.from_str("")
            return AwkVal.from_str(s[start:])

        if fn_name == "match":
            s = self.eval_expr(args[0]).to_str(self.CONVFMT_val)
            if isinstance(args[1], RegexLitNode):
                pat = translate_regex(args[1].pattern)
            else:
                pat = translate_regex(self.eval_expr(args[1]).to_str())
            try:
                m = re.search(pat, s)
            except re.error:
                m = None
            if m:
                self.RSTART_val = m.start() + 1
                self.RLENGTH_val = len(m.group(0))
                return AwkVal.from_num(self.RSTART_val)
            self.RSTART_val = 0
            self.RLENGTH_val = -1
            return AwkVal.from_num(0.0)

        if fn_name == "split":
            s = self.eval_expr(args[0]).to_str(self.CONVFMT_val)
            # Array parameter
            arr_arg = args[1]
            if not isinstance(arr_arg, VarNode):
                self.runtime_error("second argument to split must be an array", node.line)
            arr = self.get_array(arr_arg.name, node.line)
            arr.clear()

            if len(args) > 2:
                if isinstance(args[2], RegexLitNode):
                    fs = args[2].pattern
                else:
                    fs = self.eval_expr(args[2]).to_str()
                parts = self.split_record(s, fs)
            else:
                if self.csv_mode:
                    parts = parse_csv_record(s)
                else:
                    parts = self.split_record(s, self.FS_val)

            for i, p in enumerate(parts, 1):
                arr[str(i)] = AwkVal.from_input(p)
            return AwkVal.from_num(len(parts))

        if fn_name in ("sub", "gsub"):
            is_gsub = (fn_name == "gsub")
            if isinstance(args[0], RegexLitNode):
                pat = translate_regex(args[0].pattern)
            else:
                pat = translate_regex(self.eval_expr(args[0]).to_str())
            repl = self.eval_expr(args[1]).to_str(self.CONVFMT_val)

            target_node = args[2] if len(args) > 2 else FieldNode(NumLitNode(0, node.line), node.line)
            target_val = self.eval_target_val(target_node).to_str(self.CONVFMT_val)

            count, new_s = self.do_sub(pat, repl, target_val, is_gsub)

            if count > 0:
                new_awk = AwkVal.from_str(new_s)
                if isinstance(target_node, VarNode):
                    self.set_var(target_node.name, new_awk, node.line)
                elif isinstance(target_node, ArrayRefNode):
                    arr = self.get_array(target_node.name, node.line)
                    k = self.build_subscript(target_node.subscripts)
                    arr[k] = new_awk
                elif isinstance(target_node, FieldNode):
                    idx = int(self.eval_expr(target_node.expr).to_num())
                    self.set_field(idx, new_awk, node.line)

            return AwkVal.from_num(count)

        if fn_name == "sprintf":
            if not args:
                return AwkVal.from_str("")
            fmt = self.eval_expr(args[0]).to_str(self.CONVFMT_val)
            eval_args = [self.eval_expr(a) for a in args[1:]]
            return AwkVal.from_str(self.sprintf_format(fmt, eval_args, node.line))

        if fn_name == "system":
            cmd = self.eval_expr(args[0]).to_str(self.CONVFMT_val)
            sys.stdout.flush()
            sys.stderr.flush()
            res = subprocess.run(cmd, shell=True)
            return AwkVal.from_num(res.returncode)

        if fn_name == "close":
            dest = self.eval_expr(args[0]).to_str(self.CONVFMT_val)
            return AwkVal.from_num(self.close_stream(dest))

        if fn_name == "fflush":
            if args:
                dest = self.eval_expr(args[0]).to_str(self.CONVFMT_val)
                self.flush_stream(dest)
            else:
                self.flush_stream(None)
            return AwkVal.from_num(0.0)

        # User-defined function
        if fn_name not in self.functions:
            self.runtime_error(f"calling undefined function {fn_name}", node.line)

        fdef = self.functions[fn_name]
        locals_dict = {}

        # Evaluate arguments
        for i, param_name in enumerate(fdef.params):
            if i < len(args):
                arg_expr = args[i]
                # If argument is array variable, pass by reference!
                is_arr = False
                if isinstance(arg_expr, VarNode):
                    if self.call_stack and arg_expr.name in self.call_stack[-1].locals:
                        v = self.call_stack[-1].locals[arg_expr.name]
                        if v.is_array:
                            locals_dict[param_name] = v
                            is_arr = True
                    elif arg_expr.name in self.globals and self.globals[arg_expr.name].is_array:
                        locals_dict[param_name] = self.globals[arg_expr.name]
                        is_arr = True
                if not is_arr:
                    locals_dict[param_name] = self.eval_expr(arg_expr).copy()
            else:
                locals_dict[param_name] = AwkVal.uninit()

        frame = Frame(fn_name, locals_dict)
        self.call_stack.append(frame)
        try:
            self.execute_block(fdef.body)
            ret_val = AwkVal.uninit()
        except ReturnException as r:
            ret_val = r.val
        finally:
            self.call_stack.pop()

        return ret_val

    def do_sub(self, pat, repl, s, is_gsub):
        try:
            regex = re.compile(pat)
        except re.error:
            return 0, s

        matches = list(regex.finditer(s))
        if not matches:
            return 0, s

        if not is_gsub:
            matches = matches[:1]

        res = []
        last_end = 0
        for m in matches:
            res.append(s[last_end:m.start()])
            matched_text = m.group(0)
            # Expand replacement: & is matched text, \& is literal &
            repl_expanded = []
            j = 0
            rn = len(repl)
            while j < rn:
                if repl[j] == '\\' and j + 1 < rn and repl[j+1] == '&':
                    repl_expanded.append('&')
                    j += 2
                elif repl[j] == '&':
                    repl_expanded.append(matched_text)
                    j += 1
                else:
                    repl_expanded.append(repl[j])
                    j += 1
            res.append("".join(repl_expanded))
            last_end = m.end()

        res.append(s[last_end:])
        return len(matches), "".join(res)

    def eval_getline(self, node: GetlineNode):
        stream_type = node.stream_type
        target = node.var

        if stream_type is None:
            # Read from current input file
            # Wait, this is handled via caller's current file generator or helper
            if not hasattr(self, '_current_input_stream') or self._current_input_stream is None:
                return AwkVal.from_num(0.0)
            line, eof = self.read_record_from_stream(self._current_input_stream)
            if eof:
                return AwkVal.from_num(0.0)
            self.NR_val += 1
            self.FNR_val += 1
            if target is None:
                self.set_record(line)
            else:
                v = AwkVal.from_input(line)
                self.assign_to_node(target, v, node.line)
            return AwkVal.from_num(1.0)

        elif stream_type == "<":
            # Read from file
            path = self.eval_expr(node.stream).to_str(self.CONVFMT_val)
            if path not in self.in_files:
                try:
                    self.in_files[path] = open(path, "r", encoding="utf-8", errors="surrogateescape")
                except OSError:
                    return AwkVal.from_num(-1.0)
            f = self.in_files[path]
            line, eof = self.read_record_from_stream(f)
            if eof:
                return AwkVal.from_num(0.0)
            if target is None:
                self.set_record(line)
            else:
                v = AwkVal.from_input(line)
                self.assign_to_node(target, v, node.line)
            return AwkVal.from_num(1.0)

        elif stream_type == "|":
            # Read from pipe
            cmd = self.eval_expr(node.stream).to_str(self.CONVFMT_val)
            if cmd not in self.in_pipes:
                try:
                    self.in_pipes[cmd] = subprocess.Popen(
                        cmd, shell=True, stdout=subprocess.PIPE,
                        text=True, encoding="utf-8", errors="surrogateescape"
                    )
                except OSError:
                    return AwkVal.from_num(-1.0)
            p = self.in_pipes[cmd]
            line, eof = self.read_record_from_stream(p.stdout)
            if eof:
                return AwkVal.from_num(0.0)
            if target is None:
                self.set_record(line)
            else:
                v = AwkVal.from_input(line)
                self.assign_to_node(target, v, node.line)
            return AwkVal.from_num(1.0)

        return AwkVal.from_num(-1.0)

    def assign_to_node(self, target, val, line):
        if isinstance(target, VarNode):
            self.set_var(target.name, val, line)
        elif isinstance(target, ArrayRefNode):
            arr = self.get_array(target.name, line)
            k = self.build_subscript(target.subscripts)
            arr[k] = val
        elif isinstance(target, FieldNode):
            idx = int(self.eval_expr(target.expr).to_num())
            self.set_field(idx, val, line)

    def read_record_from_stream(self, stream):
        if self.csv_mode:
            rec, eof = read_csv_record(stream)
            if eof and not rec:
                return "", True
            if rec.endswith("\r\n"): rec = rec[:-2]
            elif rec.endswith("\n") or rec.endswith("\r"): rec = rec[:-1]
            return rec, False

        rs = self.RS_val
        if rs == "\n":
            line = stream.readline()
            if not line:
                return "", True
            if line.endswith("\n"): line = line[:-1]
            return line, False

        if rs == "":
            # Paragraph mode: records separated by one or more blank lines
            chars = []
            # Skip initial blank lines
            while True:
                ch = stream.read(1)
                if not ch: return "", True
                if ch != '\n':
                    chars.append(ch)
                    break
            # Read until two newlines
            consec_nl = 0
            while True:
                ch = stream.read(1)
                if not ch: break
                if ch == '\n':
                    consec_nl += 1
                    if consec_nl >= 2:
                        break
                else:
                    if consec_nl == 1:
                        chars.append('\n')
                    consec_nl = 0
                    chars.append(ch)
            return "".join(chars), False

        if len(rs) == 1:
            chars = []
            while True:
                ch = stream.read(1)
                if not ch:
                    if not chars: return "", True
                    break
                if ch == rs:
                    break
                chars.append(ch)
            return "".join(chars), False

        # Multi-character / regex RS
        # Read entire content or buffer and split
        pat = translate_regex(rs)
        buf = getattr(stream, '_rs_buf', None)
        if buf is None:
            buf = stream.read()
        m = re.search(pat, buf)
        if m:
            rec = buf[:m.start()]
            stream._rs_buf = buf[m.end():]
            return rec, False
        else:
            stream._rs_buf = ""
            if not buf:
                return "", True
            return buf, False

    def close_stream(self, dest):
        ret = -1
        if dest in self.out_files:
            try:
                self.out_files[dest].close()
                ret = 0
            except OSError:
                ret = -1
            del self.out_files[dest]
        if dest in self.out_pipes:
            try:
                p = self.out_pipes[dest]
                if p.stdin: p.stdin.close()
                ret = p.wait()
            except OSError:
                ret = -1
            del self.out_pipes[dest]
        if dest in self.in_files:
            try:
                self.in_files[dest].close()
                ret = 0
            except OSError:
                ret = -1
            del self.in_files[dest]
        if dest in self.in_pipes:
            try:
                p = self.in_pipes[dest]
                if p.stdout: p.stdout.close()
                ret = p.wait()
            except OSError:
                ret = -1
            del self.in_pipes[dest]
        return ret

    def flush_stream(self, dest):
        if dest is None:
            sys.stdout.flush()
            sys.stderr.flush()
            for f in self.out_files.values():
                try: f.flush()
                except OSError: pass
            for p in self.out_pipes.values():
                try: p.stdin.flush()
                except OSError: pass
        else:
            if dest in self.out_files:
                try: self.out_files[dest].flush()
                except OSError: pass
            if dest in self.out_pipes:
                try: self.out_pipes[dest].stdin.flush()
                except OSError: pass

    def cleanup(self):
        self.flush_stream(None)
        for f in list(self.out_files.values()):
            try: f.close()
            except OSError: pass
        for p in list(self.out_pipes.values()):
            try:
                if p.stdin: p.stdin.close()
                p.wait()
            except OSError: pass
        for f in list(self.in_files.values()):
            try: f.close()
            except OSError: pass
        for p in list(self.in_pipes.values()):
            try:
                if p.stdout: p.stdout.close()
                p.wait()
            except OSError: pass
