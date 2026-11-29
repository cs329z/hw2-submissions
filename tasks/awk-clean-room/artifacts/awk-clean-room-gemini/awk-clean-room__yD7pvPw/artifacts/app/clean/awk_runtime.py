import os
import sys
import math
import subprocess
from awk_types import AwkFatalError, AwkValue, format_awk_number
from awk_regex import get_regex, awk_sub

class AwkArray:
    def __init__(self, name=""):
        self.name = name
        self.data = {} # key (str) -> AwkValue

    def get(self, key: str) -> AwkValue:
        if key not in self.data:
            val = AwkValue.null()
            self.data[key] = val
            return val
        return self.data[key]

    def set(self, key: str, val: AwkValue):
        self.data[key] = val

    def delete(self, key: str = None):
        if key is None:
            self.data.clear()
        else:
            self.data.pop(key, None)

    def has_key(self, key: str) -> bool:
        return key in self.data

    def keys(self):
        return list(self.data.keys())

    def __len__(self):
        return len(self.data)

class Runtime:
    def __init__(self, csv_mode: bool = False, safe_mode: bool = False):
        self.csv_mode = csv_mode
        self.safe_mode = safe_mode
        self.globals = {}
        self.arrays = {}
        self.call_stack = []

        # Built-in variables
        self.globals['FS'] = AwkValue.from_str(" ")
        self.globals['RS'] = AwkValue.from_str("\n")
        self.globals['OFS'] = AwkValue.from_str(" ")
        self.globals['ORS'] = AwkValue.from_str("\n")
        self.globals['OFMT'] = AwkValue.from_str("%.6g")
        self.globals['CONVFMT'] = AwkValue.from_str("%.6g")
        self.globals['FILENAME'] = AwkValue.from_str("")
        self.globals['SUBSEP'] = AwkValue.from_str("\034")
        self.globals['RSTART'] = AwkValue.from_num(0)
        self.globals['RLENGTH'] = AwkValue.from_num(0)
        self.globals['NR'] = AwkValue.from_num(0)
        self.globals['FNR'] = AwkValue.from_num(0)
        self.globals['NF'] = AwkValue.from_num(0)

        # Built-in arrays
        self.arrays['ARGV'] = AwkArray('ARGV')
        self.arrays['ENVIRON'] = AwkArray('ENVIRON')
        for k, v in os.environ.items():
            self.arrays['ENVIRON'].set(k, AwkValue.from_field(v))

        # Fields and current record
        self.raw_record = ""
        self.fields = []
        self.fields_dirty = False

        # Open streams
        self.output_files = {}   # filename -> file object
        self.output_pipes = {}   # cmd -> subprocess.Popen
        self.input_files = {}    # filename -> file object
        self.input_pipes = {}    # cmd -> subprocess.Popen

        # Warnings callback
        self.warn_fn = self._default_warn

    def _default_warn(self, msg: str, lineno: int = 1):
        sys.stderr.write(f"awk: {msg}\n source line number {lineno}\n")

    def get_var(self, name: str) -> AwkValue:
        # Check locals first
        if self.call_stack:
            locals_dict = self.call_stack[-1]
            if name in locals_dict:
                val = locals_dict[name]
                if isinstance(val, AwkArray):
                    raise AwkFatalError(f"can't read value of {name}; it's an array name.")
                return val

        if name in self.arrays:
            raise AwkFatalError(f"can't read value of {name}; it's an array name.")

        if name not in self.globals:
            val = AwkValue.null()
            self.globals[name] = val
            return val
        return self.globals[name]

    def set_var(self, name: str, val: AwkValue):
        # Check locals first
        if self.call_stack:
            locals_dict = self.call_stack[-1]
            if name in locals_dict:
                existing = locals_dict[name]
                if isinstance(existing, AwkArray):
                    raise AwkFatalError(f"can't assign to {name}; it's an array name.")
                locals_dict[name] = val
                return

        if name in self.arrays:
            raise AwkFatalError(f"can't assign to {name}; it's an array name.")

        # Special builtins handling
        if name == 'NF':
            new_nf = int(val.to_num())
            self.set_nf(new_nf)
            return

        if self.csv_mode and name in ('FS', 'RS'):
            self._default_warn(f"danger: don't set {name} when --csv is in effect", 1)

        self.globals[name] = val

    def get_array(self, name: str) -> AwkArray:
        # Check locals first
        if self.call_stack:
            locals_dict = self.call_stack[-1]
            if name in locals_dict:
                existing = locals_dict[name]
                if isinstance(existing, AwkArray):
                    return existing
                elif isinstance(existing, AwkValue) and existing.is_null:
                    # Upgrade null scalar to array
                    arr = AwkArray(name)
                    locals_dict[name] = arr
                    return arr
                else:
                    raise AwkFatalError(f"can't assign to {name}; it's an array name.")

        if name in self.globals:
            existing = self.globals[name]
            if isinstance(existing, AwkValue) and existing.is_null:
                # Upgrade null scalar to array
                del self.globals[name]
                arr = AwkArray(name)
                self.arrays[name] = arr
                return arr
            raise AwkFatalError(f"can't assign to {name}; it's an array name.")

        if name not in self.arrays:
            arr = AwkArray(name)
            self.arrays[name] = arr
            return arr
        return self.arrays[name]

    def get_field(self, idx: int, lineno: int = 1) -> AwkValue:
        if idx < 0:
            raise AwkFatalError(f"trying to access out of range field {idx}", lineno)
        if idx == 0:
            if self.fields_dirty:
                ofs = self.globals.get('OFS', AwkValue.from_str(" ")).to_str()
                self.raw_record = ofs.join(f.to_str() for f in self.fields)
                self.fields_dirty = False
            return AwkValue.from_field(self.raw_record)
        if 1 <= idx <= len(self.fields):
            return self.fields[idx - 1]
        return AwkValue.null()

    def set_field(self, idx: int, val: AwkValue, lineno: int = 1):
        if idx < 0:
            raise AwkFatalError(f"trying to access out of range field {idx}", lineno)
        if idx == 0:
            self.raw_record = val.to_str()
            self.split_current_record()
            self.fields_dirty = False
            return

        # Ensure fields has enough elements
        while len(self.fields) < idx:
            self.fields.append(AwkValue.null())
        self.fields[idx - 1] = val
        self.fields_dirty = True
        self.globals['NF'] = AwkValue.from_num(len(self.fields))

    def set_nf(self, new_nf: int):
        if new_nf < 0:
            new_nf = 0
        if new_nf < len(self.fields):
            self.fields = self.fields[:new_nf]
        else:
            while len(self.fields) < new_nf:
                self.fields.append(AwkValue.null())
        self.fields_dirty = True
        self.globals['NF'] = AwkValue.from_num(new_nf)

    def set_record(self, record_str: str, fields=None):
        self.raw_record = record_str
        if fields is not None:
            self.fields = [AwkValue.from_field(f) for f in fields]
            self.fields_dirty = False
            self.globals['NF'] = AwkValue.from_num(len(self.fields))
        else:
            self.split_current_record()

    def split_current_record(self):
        fs = self.globals.get('FS', AwkValue.from_str(" ")).to_str()
        s = self.raw_record

        if fs == " ":
            # Default whitespace splitting
            stripped = s.strip(' \t\r\n\f\v')
            if not stripped:
                self.fields = []
            else:
                rs = self.globals.get('RS', AwkValue.from_str("\n")).to_str()
                import re
                if rs == "":
                    parts = re.split(r'[ \t\n\r\f\v]+', stripped)
                else:
                    parts = re.split(r'[ \t]+', stripped)
                self.fields = [AwkValue.from_field(p) for p in parts]
        elif fs == "":
            # Split per character
            self.fields = [AwkValue.from_field(ch) for ch in s]
        elif len(fs) == 1:
            parts = s.split(fs)
            self.fields = [AwkValue.from_field(p) for p in parts]
        else:
            # Regex split
            try:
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
                self.fields = [AwkValue.from_field(p) for p in parts]
            except Exception:
                parts = s.split(fs)
                self.fields = [AwkValue.from_field(p) for p in parts]

        self.fields_dirty = False
        self.globals['NF'] = AwkValue.from_num(len(self.fields))

    def write_output(self, text: str, op: str = None, target: str = None):
        if op is None or target is None:
            sys.stdout.write(text)
            return

        if not target:
            raise AwkFatalError("null file name in print or getline", 1)

        if op in ('>', '>>'):
            if target not in self.output_files:
                try:
                    mode = 'w' if op == '>' else 'a'
                    f = open(target, mode, encoding="utf-8", errors="surrogateescape")
                    self.output_files[target] = f
                except Exception as e:
                    raise AwkFatalError(f"can't open file {target}", 1)
            self.output_files[target].write(text)
        elif op == '|':
            if target not in self.output_pipes:
                try:
                    p = subprocess.Popen(target, shell=True, stdin=subprocess.PIPE, text=True,
                                         encoding="utf-8", errors="surrogateescape")
                    self.output_pipes[target] = p
                except Exception as e:
                    raise AwkFatalError(f"can't open pipe {target}", 1)
            try:
                self.output_pipes[target].stdin.write(text)
            except BrokenPipeError:
                pass

    def close_stream(self, target: str) -> int:
        found = False
        if target in self.output_files:
            try:
                self.output_files[target].close()
            except Exception:
                pass
            del self.output_files[target]
            found = True
        if target in self.output_pipes:
            p = self.output_pipes[target]
            try:
                p.stdin.close()
                p.wait()
            except Exception:
                pass
            del self.output_pipes[target]
            found = True
        if target in self.input_files:
            try:
                self.input_files[target].close()
            except Exception:
                pass
            del self.input_files[target]
            found = True
        if target in self.input_pipes:
            p = self.input_pipes[target]
            try:
                p.stdout.close()
                p.wait()
            except Exception:
                pass
            del self.input_pipes[target]
            found = True

        return 0 if found else -1

    def flush_stream(self, target: str = None):
        if not target:
            sys.stdout.flush()
            for f in self.output_files.values():
                try: f.flush()
                except Exception: pass
            for p in self.output_pipes.values():
                try: p.stdin.flush()
                except Exception: pass
        else:
            if target in self.output_files:
                try: self.output_files[target].flush()
                except Exception: pass
            if target in self.output_pipes:
                try: self.output_pipes[target].stdin.flush()
                except Exception: pass

    def cleanup(self):
        for f in list(self.output_files.values()):
            try: f.close()
            except Exception: pass
        self.output_files.clear()
        for p in list(self.output_pipes.values()):
            try:
                p.stdin.close()
                p.wait()
            except Exception: pass
        self.output_pipes.clear()
        for f in list(self.input_files.values()):
            try: f.close()
            except Exception: pass
        self.input_files.clear()
        for p in list(self.input_pipes.values()):
            try:
                p.stdout.close()
                p.wait()
            except Exception: pass
        self.input_pipes.clear()

def parse_csv_records(stream):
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
    rs = rt.globals.get('RS', AwkValue.from_str("\n")).to_str()

    if rs == "\n":
        for line in stream:
            if line.endswith('\n'):
                line = line[:-1]
            if line.endswith('\r'):
                line = line[:-1]
            yield line
    elif rs == "":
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
        content = stream.read()
        if not content:
            return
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

def _init_main_stream(self):
    self.main_arg_idx = 1
    self.current_main_stream = None
    self.current_main_gen = None
    self.has_read_from_main = False
    self.all_main_done = False
    self.skip_current_file = False

def get_next_main_record(self):
    if not hasattr(self, "main_arg_idx"):
        self._init_main_stream()

    if self.all_main_done:
        return None

    while True:
        if self.current_main_gen is None:
            argc = int(self.globals.get('ARGC', AwkValue.from_num(0)).to_num())
            found_file = False
            while self.main_arg_idx < argc:
                idx = self.main_arg_idx
                self.main_arg_idx += 1
                if not self.arrays['ARGV'].has_key(str(idx)):
                    continue
                arg_val = self.arrays['ARGV'].get(str(idx)).to_str()
                if not arg_val:
                    continue
                if '=' in arg_val and not os.path.exists(arg_val):
                    var_name, var_val = arg_val.split('=', 1)
                    self.set_var(var_name, AwkValue.from_field(var_val))
                    continue

                found_file = True
                self.globals['FILENAME'] = AwkValue.from_str(arg_val)
                self.globals['FNR'] = AwkValue.from_num(0)
                self.has_read_from_main = True

                if arg_val == '-':
                    self.current_main_stream = sys.stdin
                else:
                    try:
                        self.current_main_stream = open(arg_val, 'r', encoding="utf-8", errors="surrogateescape")
                    except Exception:
                        sys.stderr.write(f"awk: can't open file {arg_val}\n source line number {int(self.globals.get('NR', AwkValue.from_num(1)).to_num()) + 1}\n")
                        raise AwkFatalError("file open error")

                if self.csv_mode:
                    self.current_main_gen = parse_csv_records(self.current_main_stream)
                else:
                    self.current_main_gen = ((r, None) for r in read_normal_records(self.current_main_stream, self))
                break

            if not found_file:
                if not self.has_read_from_main:
                    self.globals['FILENAME'] = AwkValue.from_str("")
                    self.globals['FNR'] = AwkValue.from_num(0)
                    self.has_read_from_main = True
                    self.current_main_stream = sys.stdin
                    if self.csv_mode:
                        self.current_main_gen = parse_csv_records(self.current_main_stream)
                    else:
                        self.current_main_gen = ((r, None) for r in read_normal_records(self.current_main_stream, self))
                else:
                    self.all_main_done = True
                    return None

        # Read next record from current generator
        try:
            raw_rec, fields = next(self.current_main_gen)
            if self.skip_current_file:
                self.skip_current_file = False
                if self.current_main_stream != sys.stdin:
                    try: self.current_main_stream.close()
                    except Exception: pass
                self.current_main_gen = None
                continue
            return (raw_rec, fields)
        except StopIteration:
            if self.current_main_stream != sys.stdin:
                try: self.current_main_stream.close()
                except Exception: pass
            self.current_main_gen = None
            continue

Runtime._init_main_stream = _init_main_stream
Runtime.get_next_main_record = get_next_main_record
