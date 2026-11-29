import sys
import os
import re
from awk_lexer import Lexer, decode_string_escapes
from awk_parser import Parser, ProgramNode, RangePatternNode
from awk_runtime import Runtime, ExitException, NextException, NextfileException
from awk_val import AwkVal

def decode_escape_arg(s):
    return decode_string_escapes(s)

def is_valid_ident(s):
    return bool(re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', s))

def usage_and_exit():
    sys.stderr.write("usage: awk [-F fs | --csv] [-v var=value] [-f progfile | 'prog'] [file ...]\n")
    sys.exit(1)

def main():
    argv = sys.argv[1:]

    if not argv:
        usage_and_exit()

    initial_fs = None
    csv_mode = False
    v_assignments = []
    prog_files = []
    prog_str = None

    i = 0
    n = len(argv)

    # Option parsing
    while i < n:
        arg = argv[i]
        if arg == "--":
            i += 1
            break
        elif arg == "--version":
            sys.stdout.write("awk version 20231127\n")
            sys.exit(0)
        elif arg == "--csv":
            csv_mode = True
            i += 1
        elif arg == "-F":
            i += 1
            if i >= n:
                sys.stderr.write("awk: no field separator\n")
                sys.exit(2)
            initial_fs = decode_escape_arg(argv[i])
            i += 1
        elif arg.startswith("-F"):
            initial_fs = decode_escape_arg(arg[2:])
            i += 1
        elif arg == "-v":
            i += 1
            if i >= n:
                sys.stderr.write("awk: no variable name\n")
                sys.exit(2)
            var_arg = argv[i]
            if "=" not in var_arg:
                sys.stderr.write(f"awk: invalid -v option argument: {var_arg}\n")
                sys.exit(2)
            var, val = var_arg.split("=", 1)
            if not is_valid_ident(var):
                sys.stderr.write(f"awk: invalid -v option argument: {var_arg}\n")
                sys.exit(2)
            v_assignments.append((var, decode_escape_arg(val)))
            i += 1
        elif arg.startswith("-v"):
            var_arg = arg[2:]
            if "=" not in var_arg:
                sys.stderr.write(f"awk: invalid -v option argument: {var_arg}\n")
                sys.exit(2)
            var, val = var_arg.split("=", 1)
            if not is_valid_ident(var):
                sys.stderr.write(f"awk: invalid -v option argument: {var_arg}\n")
                sys.exit(2)
            v_assignments.append((var, decode_escape_arg(val)))
            i += 1
        elif arg == "-f":
            i += 1
            if i >= n:
                sys.stderr.write("awk: no program filename\n")
                sys.exit(2)
            prog_files.append(argv[i])
            i += 1
        elif arg.startswith("-f"):
            prog_files.append(arg[2:])
            i += 1
        elif arg in ("-safe", "-d"):
            i += 1
        elif arg.startswith("-") and len(arg) > 1 and arg != "-":
            sys.stderr.write(f"awk: unknown option {arg} ignored\n")
            i += 1
        else:
            # First positional arg
            break

    # If no -f files, first remaining arg is the program
    if not prog_files:
        if i >= n:
            sys.stderr.write("awk: no program given\n")
            sys.exit(2)
        prog_str = argv[i]
        i += 1

    input_file_args = argv[i:]

    # Collect program source
    source_texts = []
    if prog_files:
        for pf in prog_files:
            try:
                with open(pf, "r", encoding="utf-8", errors="surrogateescape") as f:
                    source_texts.append(f.read())
            except OSError:
                sys.stderr.write(f"awk: can't open file {pf}\n")
                sys.stderr.write(f" source line number 1 source file {pf}\n")
                sys.exit(2)
    elif prog_str is not None:
        source_texts.append(prog_str)

    full_source = "\n".join(source_texts)

    # Parse program
    lexer = Lexer(full_source)
    parser = Parser(lexer)
    program = parser.parse_program()

    # Create runtime
    runtime = Runtime(csv_mode=csv_mode)
    runtime.functions = program.functions

    # Setup ARGV and ARGC
    argv_arr = runtime.globals["ARGV"]
    d = argv_arr.array_dict()
    d["0"] = AwkVal.from_str("awk")
    for idx, arg_val in enumerate(input_file_args, 1):
        d[str(idx)] = AwkVal.from_str(arg_val)
    runtime.set_var("ARGC", AwkVal.from_num(len(input_file_args) + 1))

    # Apply -F if specified
    if initial_fs is not None:
        runtime.set_var("FS", AwkVal.from_str(initial_fs), line=0)

    # Apply -v assignments
    for var, val in v_assignments:
        runtime.set_var(var, AwkVal.from_input(val))

    # Execute BEGIN blocks
    skip_records = False
    try:
        for block in program.begins:
            runtime.execute_block(block)
    except ExitException:
        skip_records = True

    # If only BEGIN blocks and no rules and no END blocks, we are done
    has_rules = bool(program.rules)
    has_ends = bool(program.ends)

    if not skip_records and (has_rules or has_ends):
        # Process input files from ARGV
        argc = int(runtime.get_var("ARGC").to_num())
        processed_any_file = False

        try:
            arg_idx = 1
            while arg_idx < argc:
                # Re-fetch ARGC and current ARGV element in case program modified them
                argc = int(runtime.get_var("ARGC").to_num())
                if arg_idx >= argc:
                    break

                arg_val_obj = runtime.get_array("ARGV").get(str(arg_idx), None)
                arg_idx += 1
                if arg_val_obj is None or arg_val_obj.is_uninit:
                    continue
                arg_str = arg_val_obj.to_str()
                if not arg_str:
                    continue

                # Check if var=value assignment
                if "=" in arg_str:
                    v_name, v_val = arg_str.split("=", 1)
                    if is_valid_ident(v_name):
                        runtime.set_var(v_name, AwkVal.from_input(decode_escape_arg(v_val)))
                        continue

                processed_any_file = True
                process_file(runtime, program, arg_str)

            if not processed_any_file:
                # Read from stdin
                process_file(runtime, program, "-", is_default_stdin=True)

        except ExitException:
            pass

    # Execute END blocks
    runtime.in_end = True
    try:
        for block in program.ends:
            runtime.execute_block(block)
    except ExitException:
        pass

    runtime.cleanup()
    sys.exit(runtime.exit_code)

def process_file(runtime, program, filename, is_default_stdin=False):
    fn_val = "" if is_default_stdin else filename
    runtime.set_var("FILENAME", AwkVal.from_str(fn_val))
    runtime.FNR_val = 0

    if filename == "-":
        stream = sys.stdin
    else:
        try:
            stream = open(filename, "r", encoding="utf-8", errors="surrogateescape")
        except OSError:
            runtime.runtime_error(f"can't open file {filename}", 1)

    runtime._current_input_stream = stream

    try:
        while True:
            record, eof = runtime.read_record_from_stream(stream)
            if eof:
                break
            runtime.NR_val += 1
            runtime.FNR_val += 1
            runtime.set_record(record)

            # Process rules
            try:
                for rule in program.rules:
                    pat = rule.pattern
                    matched = False
                    if pat is None:
                        matched = True
                    elif isinstance(pat, RangePatternNode):
                        if not pat.state:
                            if runtime.eval_expr(pat.pat1).is_true():
                                pat.state = True
                                matched = True
                                if runtime.eval_expr(pat.pat2).is_true():
                                    pat.state = False
                        else:
                            matched = True
                            if runtime.eval_expr(pat.pat2).is_true():
                                pat.state = False
                    else:
                        matched = runtime.eval_expr(pat).is_true()

                    if matched:
                        runtime.execute_statement(rule.action)

            except NextException:
                continue

    except NextfileException:
        pass
    finally:
        runtime._current_input_stream = None
        if filename != "-":
            try:
                stream.close()
            except OSError:
                pass

if __name__ == "__main__":
    main()
