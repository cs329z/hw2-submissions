import os
import sys
import re
from awk_types import AwkFatalError, AwkValue, parse_awk_number
from awk_lexer import Lexer
from awk_parser import Parser
import awk_ast as ast
from awk_runtime import Runtime
from awk_eval import eval_stmt, eval_expr, ExitException, NextException, NextFileException

def unescape_c_string(s: str) -> str:
    res = []
    i = 0
    n = len(s)
    while i < n:
        if s[i] == '\\' and i + 1 < n:
            c = s[i + 1]
            if c == 'n': res.append('\n'); i += 2
            elif c == 't': res.append('\t'); i += 2
            elif c == 'r': res.append('\r'); i += 2
            elif c == 'b': res.append('\x08'); i += 2
            elif c == 'f': res.append('\x0c'); i += 2
            elif c == 'v': res.append('\x0b'); i += 2
            elif c == 'a': res.append('\x07'); i += 2
            elif c == '\\': res.append('\\'); i += 2
            elif '0' <= c <= '7':
                oct_digits = [c]
                j = i + 2
                while j < n and len(oct_digits) < 3 and '0' <= s[j] <= '7':
                    oct_digits.append(s[j])
                    j += 1
                res.append(chr(int("".join(oct_digits), 8) & 0xFF))
                i = j
            else:
                res.append(c)
                i += 2
        else:
            res.append(s[i])
            i += 1
    return "".join(res)

def parse_csv_records(stream):
    # Generator yielding (raw_record, list_of_fields)
    curr_field = []
    fields = []
    raw = []
    state = "START_FIELD"

    while True:
        ch = stream.read(1)
        if not ch:
            if state == "IN_QUOTES":
                fields.append("".join(curr_field))
            elif state == "START_FIELD":
                if fields:
                    fields.append("")
            elif state == "UNQUOTED":
                fields.append("".join(curr_field))
            if raw:
                yield ("".join(raw).rstrip('\r\n'), fields)
            break

        raw.append(ch)

        if state == "START_FIELD":
            if ch == '\r':
                continue
            elif ch == '\n':
                if fields:
                    fields.append("")
                yield ("".join(raw)[:-1], fields)
                raw = []
                fields = []
                curr_field = []
                state = "START_FIELD"
            elif ch == ',':
                fields.append("")
                state = "START_FIELD"
            elif ch == '"':
                state = "IN_QUOTES"
            else:
                curr_field.append(ch)
                state = "UNQUOTED"
        elif state == "UNQUOTED":
            if ch == ',':
                fields.append("".join(curr_field))
                curr_field = []
                state = "START_FIELD"
            elif ch == '\n':
                fields.append("".join(curr_field))
                raw_str = "".join(raw)[:-1]
                if raw_str.endswith('\r'): raw_str = raw_str[:-1]
                yield (raw_str, fields)
                raw = []
                fields = []
                curr_field = []
                state = "START_FIELD"
            elif ch == '\r':
                continue
            else:
                curr_field.append(ch)
        elif state == "IN_QUOTES":
            if ch == '"':
                next_ch = stream.read(1)
                if not next_ch:
                    fields.append("".join(curr_field))
                    yield ("".join(raw), fields)
                    break
                raw.append(next_ch)
                if next_ch == '"':
                    curr_field.append('"')
                elif next_ch == ',':
                    fields.append("".join(curr_field))
                    curr_field = []
                    state = "START_FIELD"
                elif next_ch == '\n':
                    fields.append("".join(curr_field))
                    raw_str = "".join(raw)[:-1]
                    if raw_str.endswith('\r'): raw_str = raw_str[:-1]
                    yield (raw_str, fields)
                    raw = []
                    fields = []
                    curr_field = []
                    state = "START_FIELD"
                elif next_ch == '\r':
                    next_next = stream.read(1)
                    if next_next == '\n':
                        raw.append(next_next)
                    fields.append("".join(curr_field))
                    yield ("".join(raw).rstrip('\r\n'), fields)
                    raw = []
                    fields = []
                    curr_field = []
                    state = "START_FIELD"
                else:
                    curr_field.append('"' + next_ch)
            else:
                curr_field.append(ch)

def read_normal_records(stream, rt):
    # Yields record string
    rs = rt.globals.get('RS', AwkValue.from_str("\n")).to_str()

    if rs == "\n":
        for line in stream:
            if line.endswith('\n'):
                line = line[:-1]
            if line.endswith('\r'):
                line = line[:-1]
            yield line
    elif rs == "":
        # Paragraph mode: records separated by one or more blank lines
        buf = []
        in_record = False
        for line in stream:
            if line.endswith('\n'): line = line[:-1]
            if line.endswith('\r'): line = line[:-1]
            if not line:
                if in_record:
                    yield "\n".join(buf)
                    buf = []
                    in_record = False
            else:
                in_record = True
                buf.append(line)
        if in_record:
            yield "\n".join(buf)
    elif len(rs) == 1:
        # Single char delimiter
        buf = []
        while True:
            ch = stream.read(1)
            if not ch:
                if buf:
                    yield "".join(buf)
                break
            if ch == rs:
                yield "".join(buf)
                buf = []
            else:
                buf.append(ch)
    else:
        # Regex RS
        content = stream.read()
        if not content:
            return
        from awk_regex import get_regex
        rx = get_regex(rs)
        raw = content.encode("utf-8", "surrogateescape")
        offset = 0
        while offset <= len(raw):
            res = rx.search_raw(raw, offset, notbol=(offset > 0))
            if res is None:
                break
            so, eo = res
            chunk = raw[offset:so].decode("utf-8", "surrogateescape")
            yield chunk
            if eo == so:
                offset += 1
            else:
                offset = eo
        if offset < len(raw):
            yield raw[offset:].decode("utf-8", "surrogateescape")

def main():
    args = sys.argv[1:]

    if not args:
        sys.stderr.write("usage: awk [-F fs | --csv] [-v var=value] [-f progfile | 'prog'] [file ...]\n")
        return 1

    fs_val = None
    csv_mode = False
    safe_mode = False
    v_assignments = []
    prog_files = []
    program_str = None

    i = 0
    while i < len(args):
        arg = args[i]
        if arg == '--':
            i += 1
            break
        elif arg == '--version' or arg == '-version':
            sys.stdout.write("awk version 20231127\n")
            return 0
        elif arg == '--csv':
            csv_mode = True
            i += 1
        elif arg == '-d':
            # debug flag ignored
            i += 1
        elif arg in ('-safe', '-s'):
            safe_mode = True
            i += 1
        elif arg.startswith('-F'):
            if len(arg) > 2:
                fs_val = unescape_c_string(arg[2:])
                i += 1
            else:
                if i + 1 >= len(args):
                    sys.stderr.write("awk: no field separator\n")
                    return 2
                fs_val = unescape_c_string(args[i + 1])
                i += 2
        elif arg.startswith('-v'):
            if len(arg) > 2:
                v_arg = arg[2:]
                i += 1
            else:
                if i + 1 >= len(args):
                    sys.stderr.write("awk: no variable name\n")
                    return 2
                v_arg = args[i + 1]
                i += 2
            if '=' not in v_arg or not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*=', v_arg):
                sys.stderr.write(f"awk: invalid -v option argument: {v_arg}\n")
                return 2
            v_assignments.append(v_arg)
        elif arg.startswith('-f'):
            if len(arg) > 2:
                f_name = arg[2:]
                i += 1
            else:
                if i + 1 >= len(args):
                    sys.stderr.write("awk: no program filename\n")
                    return 2
                f_name = args[i + 1]
                i += 2
            prog_files.append(f_name)
        elif arg.startswith('-') and len(arg) > 1 and arg != '-':
            sys.stderr.write(f"awk: unknown option {arg} ignored\n")
            i += 1
        else:
            break

    # Read program
    full_program = []
    if prog_files:
        for pf in prog_files:
            try:
                with open(pf, 'r', encoding="utf-8", errors="surrogateescape") as f:
                    full_program.append(f.read())
            except Exception:
                sys.stderr.write(f"awk: can't open file {pf}\n source line number 1 source file {pf}\n")
                return 2
    else:
        if i >= len(args):
            sys.stderr.write("awk: no program given\n")
            return 2
        program_str = args[i]
        i += 1
        full_program.append(program_str)

    code = "\n".join(full_program)

    # Remaining args are file args or var=val assignments
    file_args = args[i:]

    # Parse program
    try:
        tokens = Lexer(code).tokenize()
        prog = Parser(tokens, source_text=code).parse_program()
    except AwkFatalError as e:
        sys.stderr.write(f"awk: {e.msg}\n source line number {e.lineno}\n")
        return 2

    # Initialize runtime
    rt = Runtime(csv_mode=csv_mode, safe_mode=safe_mode)

    if fs_val is not None:
        rt.globals['FS'] = AwkValue.from_str(fs_val)
        if csv_mode:
            rt.warn_fn("danger: don't set FS when --csv is in effect", 1)

    # Process -v assignments
    for v_str in v_assignments:
        var_name, var_val = v_str.split('=', 1)
        rt.globals[var_name] = AwkValue.from_field(unescape_c_string(var_val))

    # Populate ARGV and ARGC
    argv_list = ["awk"] + file_args
    rt.globals['ARGC'] = AwkValue.from_num(len(argv_list))
    for idx, a in enumerate(argv_list):
        rt.arrays['ARGV'].set(str(idx), AwkValue.from_str(a))

    # Organize functions and rules
    functions_table = {}
    for fn in prog.functions:
        functions_table[fn.name] = fn

    begin_actions = []
    normal_rules = []
    end_actions = []

    for pa in prog.pattern_actions:
        if isinstance(pa.pattern, ast.Var) and pa.pattern.name == 'BEGIN':
            begin_actions.append(pa.action)
        elif isinstance(pa.pattern, ast.Var) and pa.pattern.name == 'END':
            end_actions.append(pa.action)
        else:
            normal_rules.append(pa)

    exit_code = 0

    # Run BEGIN actions
    try:
        for b_act in begin_actions:
            eval_stmt(b_act, rt, functions_table)
    except ExitException as ex:
        exit_code = ex.code
        # Skip straight to END blocks
        try:
            for e_act in end_actions:
                eval_stmt(e_act, rt, functions_table)
        except ExitException as ex2:
            exit_code = ex2.code
        except AwkFatalError as e:
            sys.stderr.write(f"awk: {e.msg}\n source line number {e.lineno}\n")
            return 2
        rt.cleanup()
        return exit_code
    except AwkFatalError as e:
        sys.stderr.write(f"awk: {e.msg}\n source line number {e.lineno}\n")
        return 2

    # If no normal rules and no END actions, do not process input
    if not normal_rules and not end_actions:
        rt.cleanup()
        return exit_code

    try:
        while True:
            rec_data = rt.get_next_main_record()
            if rec_data is None:
                break
            raw_rec, fields = rec_data
            nr = int(rt.globals['NR'].to_num()) + 1
            fnr = int(rt.globals['FNR'].to_num()) + 1
            rt.globals['NR'] = AwkValue.from_num(nr)
            rt.globals['FNR'] = AwkValue.from_num(fnr)
            rt.set_record(raw_rec, fields=fields)

            for rule in normal_rules:
                pat = rule.pattern
                matches = False
                if pat is None:
                    matches = True
                elif isinstance(pat, ast.PatternSingle):
                    matches = eval_expr(pat.expr, rt, functions_table).is_truthy()
                elif isinstance(pat, ast.PatternRange):
                    if not pat.active:
                        if eval_expr(pat.start, rt, functions_table).is_truthy():
                            pat.active = True
                            matches = True
                            if eval_expr(pat.stop, rt, functions_table).is_truthy():
                                pat.active = False
                    else:
                        matches = True
                        if eval_expr(pat.stop, rt, functions_table).is_truthy():
                            pat.active = False

                if matches:
                    try:
                        eval_stmt(rule.action, rt, functions_table)
                    except NextException:
                        break
                    except NextFileException:
                        rt.skip_current_file = True
                        break
    except ExitException as ex:
        exit_code = ex.code
    except AwkFatalError as e:
        if e.msg != "file open error":
            sys.stderr.write(f"awk: {e.msg}\n source line number {e.lineno}\n")
        return 2

    # Run END actions
    try:
        for e_act in end_actions:
            eval_stmt(e_act, rt, functions_table)
    except ExitException as ex:
        exit_code = ex.code
    except AwkFatalError as e:
        sys.stderr.write(f"awk: {e.msg}\n source line number {e.lineno}\n")
        return 2

    rt.cleanup()
    return exit_code

if __name__ == '__main__':
    sys.exit(main())
