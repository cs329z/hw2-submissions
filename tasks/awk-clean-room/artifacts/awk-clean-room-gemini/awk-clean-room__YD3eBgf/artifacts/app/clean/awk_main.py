import sys
import os
import io
import csv
import re
from awk_val import Val, parse_num, is_numeric_string
from awk_lexer import Lexer, LexerError, expand_escapes, KEYWORDS
from awk_parser import Parser, ParseError, Program, FuncDef, BeginBlock, EndBlock, PatternAction, RangePattern
from awk_runtime import Runtime, FlowBreak, FlowContinue, FlowNext, FlowNextFile, FlowReturn, FlowExit, RuntimeError, split_fields

def make_context(src, line, col, tok_len=1):
    lines = src.split('\n')
    if 1 <= line <= len(lines):
        line_text = lines[line - 1]
        c = max(0, col - 1)
        prefix = line_text[:c]
        mid = line_text[c:c + tok_len]
        suffix = line_text[c + tok_len:]
        return f"\t{prefix} >>>  {mid} <<< {suffix}"
    return ""

def read_records_from_stream(stream, rs):
    # Generator yielding (record_text, fields_list_or_none)
    if rs == "\n":
        for line in stream:
            yield line.rstrip('\r\n'), None
    elif rs == "":
        # Paragraph mode: blank lines separate records, newlines within record also separate fields
        buf = []
        for line in stream:
            stripped = line.strip(' \t\r\n')
            if not stripped:
                if buf:
                    yield '\n'.join(buf), None
                    buf = []
            else:
                buf.append(line.rstrip('\r\n'))
        if buf:
            yield '\n'.join(buf), None
    elif len(rs) == 1:
        # Single char delimiter
        buf = []
        while True:
            ch = stream.read(4096)
            if not ch:
                break
            parts = ch.split(rs)
            if len(parts) == 1:
                buf.append(parts[0])
            else:
                buf.append(parts[0])
                yield ''.join(buf), None
                for p in parts[1:-1]:
                    yield p, None
                buf = [parts[-1]]
        if buf and buf != ['']:
            yield ''.join(buf), None
    else:
        # Regex RS
        rx = re.compile(rs)
        data = stream.read()
        if not data:
            return
        last = 0
        for m in rx.finditer(data):
            yield data[last:m.start()], None
            last = m.end()
        if last < len(data):
            yield data[last:], None

class StreamWrapper:
    def __init__(self, stream, rs, csv_mode=False):
        self.stream = stream
        self.rs = rs
        self.csv_mode = csv_mode
        if csv_mode:
            self.csv_reader = csv.reader(stream)
            self.rec_gen = None
        else:
            self.csv_reader = None
            self.rec_gen = read_records_from_stream(stream, rs)

    def read_record(self):
        if self.csv_mode:
            try:
                row = next(self.csv_reader)
                raw_line = ','.join(row) # approximation for raw
                return raw_line
            except StopIteration:
                return None
        else:
            try:
                rec, _ = next(self.rec_gen)
                return rec
            except StopIteration:
                return None

def main():
    argv = sys.argv[1:]
    cmdname = "awk"

    if not argv:
        sys.stderr.write(f"usage: {cmdname} [-F fs | --csv] [-v var=value] [-f progfile | 'prog'] [file ...]\n")
        sys.exit(1)

    csv_mode = False
    fs_val = None
    v_assignments = []
    progfiles = []
    prog_str = None
    i = 0
    n = len(argv)

    while i < n:
        arg = argv[i]
        if arg == '--':
            i += 1
            break
        elif arg == '--version' or arg == '-version':
            sys.stdout.write("awk version 20231127\n")
            sys.exit(0)
        elif arg == '--csv':
            csv_mode = True
            i += 1
        elif arg.startswith('-F'):
            if arg == '-F':
                i += 1
                if i >= n:
                    sys.stderr.write(f"{cmdname}: no field separator\n")
                    sys.exit(2)
                fs_val = expand_escapes(argv[i])
            else:
                fs_val = expand_escapes(arg[2:])
            i += 1
        elif arg.startswith('-v'):
            if arg == '-v':
                i += 1
                if i >= n:
                    sys.stderr.write(f"{cmdname}: no variable name\n")
                    sys.exit(2)
                v_arg = argv[i]
            else:
                v_arg = arg[2:]
            if '=' not in v_arg:
                sys.stderr.write(f"{cmdname}: invalid -v option argument: {v_arg}\n")
                sys.exit(2)
            v_name, v_val = v_arg.split('=', 1)
            if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', v_name):
                sys.stderr.write(f"{cmdname}: invalid -v option argument: {v_arg}\n")
                sys.exit(2)
            v_assignments.append((v_name, expand_escapes(v_val)))
            i += 1
        elif arg.startswith('-f'):
            if arg == '-f':
                i += 1
                if i >= n:
                    sys.stderr.write(f"{cmdname}: no program filename\n")
                    sys.exit(2)
                progfiles.append(argv[i])
            else:
                progfiles.append(arg[2:])
            i += 1
        elif arg.startswith('-') and len(arg) > 1 and arg != '-':
            # Unknown option
            sys.stderr.write(f"{cmdname}: unknown option {arg} ignored\n")
            i += 1
        else:
            break

    # Get program source
    combined_src = []
    if progfiles:
        for pf in progfiles:
            if pf == '-':
                combined_src.append(sys.stdin.read())
            else:
                try:
                    with open(pf, 'r', encoding='utf-8', errors='surrogateescape') as f:
                        combined_src.append(f.read())
                except Exception:
                    sys.stderr.write(f"{cmdname}: can't open file {pf}\n source line number 1 source file {pf}\n")
                    sys.exit(2)
        full_source = '\n'.join(combined_src)
    else:
        if i >= n:
            sys.stderr.write(f"{cmdname}: no program given\n")
            sys.exit(2)
        full_source = argv[i]
        i += 1

    # Remaining arguments
    remaining_args = argv[i:]

    # Parse program
    try:
        lexer = Lexer(full_source)
        tokens = lexer.tokenize()
        parser = Parser(tokens, full_source)
        prog = parser.parse_program()
    except (LexerError, ParseError) as pe:
        line = pe.line
        col = getattr(pe, 'col', 1)
        tok = getattr(pe, 'token', None)
        tok_len = len(tok.val) if (tok and tok.val) else 1
        ctx = make_context(full_source, line, col, tok_len)
        sys.stderr.write(f"{cmdname}: syntax error at source line {line}\n")
        if ctx:
            sys.stderr.write(f" context is\n{ctx}\n")
        sys.stderr.write(f"{cmdname}: bailing out at source line {line}\n")
        sys.exit(2)

    # Initialize runtime
    runtime = Runtime(cmdname=cmdname, csv_mode=csv_mode)

    if fs_val is not None:
        if csv_mode:
            sys.stderr.write(f"{cmdname}: danger: don't set FS when --csv is in effect\n")
        runtime.fs = fs_val

    # Set ARGC and ARGV
    runtime.globals["ARGC"] = Val.from_num(len(remaining_args) + 1)
    runtime.arrays["ARGV"]["0"] = Val.from_str(cmdname)
    for idx, arg in enumerate(remaining_args, 1):
        runtime.arrays["ARGV"][str(idx)] = Val.from_str(arg)

    # Execute -v assignments
    for v_name, v_val in v_assignments:
        runtime.set_var(v_name, Val.from_field(v_val))

    # Register functions and collect blocks
    begin_blocks = []
    end_blocks = []
    pattern_actions = []

    for item in prog.items:
        if isinstance(item, FuncDef):
            if item.name in runtime.functions:
                sys.stderr.write(f"{cmdname}: you can't define function {item.name} more than once at source line {item.line}\n")
                sys.exit(2)
            runtime.functions[item.name] = item
        elif isinstance(item, BeginBlock):
            begin_blocks.append(item)
        elif isinstance(item, EndBlock):
            end_blocks.append(item)
        elif isinstance(item, PatternAction):
            pattern_actions.append(item)

    # Execute BEGIN blocks
    exit_triggered = False
    try:
        for bb in begin_blocks:
            try:
                runtime.execute_block(bb.body)
            except FlowBreak:
                sys.stderr.write(f"{cmdname}: illegal break, continue, next or nextfile from BEGIN\n source line number {bb.line}\n")
                sys.exit(2)
            except FlowContinue:
                sys.stderr.write(f"{cmdname}: illegal break, continue, next or nextfile from BEGIN\n source line number {bb.line}\n")
                sys.exit(2)
            except FlowNext:
                sys.stderr.write(f"{cmdname}: illegal break, continue, next or nextfile from BEGIN\n source line number {bb.line}\n")
                sys.exit(2)
            except FlowNextFile:
                sys.stderr.write(f"{cmdname}: illegal break, continue, next or nextfile from BEGIN\n source line number {bb.line}\n")
                sys.exit(2)
    except FlowExit as fe:
        runtime.exit_code = fe.status
        runtime.has_exited = True
        exit_triggered = True
    except RuntimeError as re_err:
        sys.stderr.write(f"{cmdname}: {re_err.msg}\n source line number {re_err.line}\n")
        sys.exit(2)

    # Input Processing Loop (if not exited and pattern actions or END blocks exist)
    if not exit_triggered and (pattern_actions or end_blocks or not begin_blocks):
        arg_i = 1
        argc = int(runtime.globals["ARGC"].to_num())
        has_processed_files = False

        while arg_i < int(runtime.globals["ARGC"].to_num()):
            arg_val = runtime.arrays["ARGV"].get(str(arg_i), Val.from_str("")).to_str(runtime.convfmt)
            if not arg_val:
                arg_i += 1
                continue
            if '=' in arg_val:
                v_name, v_val = arg_val.split('=', 1)
                runtime.set_var(v_name, Val.from_field(expand_escapes(v_val)))
                arg_i += 1
                continue

            # Process file
            has_processed_files = True
            filename = arg_val
            exit_triggered = process_one_file(filename, runtime, pattern_actions, cmdname)
            if exit_triggered:
                break
            arg_i += 1

        if not has_processed_files and not exit_triggered:
            process_one_file("-", runtime, pattern_actions, cmdname, implicit_stdin=True)

    # Execute END blocks
    runtime.has_exited = False
    try:
        for eb in end_blocks:
            try:
                runtime.execute_block(eb.body)
            except FlowBreak:
                sys.stderr.write(f"{cmdname}: illegal break, continue, next or nextfile from END\n source line number {eb.line}\n")
                sys.exit(2)
            except FlowContinue:
                sys.stderr.write(f"{cmdname}: illegal break, continue, next or nextfile from END\n source line number {eb.line}\n")
                sys.exit(2)
            except FlowNext:
                sys.stderr.write(f"{cmdname}: illegal break, continue, next or nextfile from END\n source line number {eb.line}\n")
                sys.exit(2)
            except FlowNextFile:
                sys.stderr.write(f"{cmdname}: illegal break, continue, next or nextfile from END\n source line number {eb.line}\n")
                sys.exit(2)
    except FlowExit as fe:
        runtime.exit_code = fe.status
    except RuntimeError as re_err:
        sys.stderr.write(f"{cmdname}: {re_err.msg}\n source line number {re_err.line}\n")
        sys.exit(2)

    runtime.cleanup()
    sys.exit(runtime.exit_code)

def process_one_file(filename, runtime, pattern_actions, cmdname, implicit_stdin=False):
    if implicit_stdin:
        runtime.filename = ""
    else:
        runtime.filename = filename

    runtime.fnr = 0

    if filename == "-":
        stream = sys.stdin
        close_needed = False
    else:
        try:
            stream = open(filename, 'r', encoding='utf-8', errors='surrogateescape')
            close_needed = True
        except Exception:
            sys.stderr.write(f"{cmdname}: can't open file {filename}\n source line number 1\n")
            sys.exit(2)

    wrapper = StreamWrapper(stream, runtime.rs, runtime.csv_mode)
    runtime._input_source = wrapper

    try:
        if runtime.csv_mode:
            for row in wrapper.csv_reader:
                runtime.nr += 1
                runtime.fnr += 1
                # Format raw line
                raw_line = ','.join(row)
                runtime.set_record(raw_line, fields_list=row)
                try:
                    execute_patterns_for_record(runtime, pattern_actions)
                except FlowNext:
                    continue
                except FlowNextFile:
                    break
        else:
            for rec, _ in wrapper.rec_gen:
                runtime.nr += 1
                runtime.fnr += 1
                if runtime.rs == "":
                    # Paragraph mode: newlines are also field separators
                    parts = re.split(r'[ \t\n\r\v\f]+', rec.strip(' \t\n\r\v\f')) if runtime.fs == " " else None
                    runtime.set_record(rec, fields_list=parts)
                else:
                    runtime.set_record(rec)
                try:
                    execute_patterns_for_record(runtime, pattern_actions)
                except FlowNext:
                    continue
                except FlowNextFile:
                    break
    except FlowExit as fe:
        runtime.exit_code = fe.status
        runtime.has_exited = True
        return True
    except RuntimeError as re_err:
        sys.stderr.write(f"{cmdname}: {re_err.msg}\n input record number {runtime.nr}, file {runtime.filename}\n source line number {re_err.line}\n")
        sys.exit(2)
    finally:
        if close_needed:
            try: stream.close()
            except Exception: pass
        runtime._input_source = None

    return False

def execute_patterns_for_record(runtime, pattern_actions):
    for pa in pattern_actions:
        matches = False
        if pa.pattern is None:
            matches = True
        elif isinstance(pa.pattern, RangePattern):
            state = runtime.range_states.get(id(pa), False)
            if not state:
                if runtime.eval_expr(pa.pattern.pat1).is_true():
                    state = True
                    runtime.range_states[id(pa)] = True
                    if runtime.eval_expr(pa.pattern.pat2).is_true():
                        runtime.range_states[id(pa)] = False
                    matches = True
                else:
                    matches = False
            else:
                matches = True
                if runtime.eval_expr(pa.pattern.pat2).is_true():
                    runtime.range_states[id(pa)] = False
        else:
            matches = runtime.eval_expr(pa.pattern).is_true()

        if matches:
            if pa.action is None:
                # Default: print $0
                runtime.write_output(runtime.fields[0].to_str(runtime.convfmt) + runtime.ors, None, None)
            else:
                runtime.execute_block(pa.action)

if __name__ == '__main__':
    main()
