"""Framing, strict schema validation, and durable file primitives."""
import json
import mmap
import os
import struct
import zlib

from .errors import Corruption

MAX_RECORD = 8 * 1024 * 1024


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def object_fields(obj, fields):
    return type(obj) is dict and set(obj) == set(fields)


def encode(obj):
    payload = json.dumps(obj, ensure_ascii=True, separators=(",", ":")).encode()
    if not 1 <= len(payload) <= MAX_RECORD:
        raise ValueError("record size")
    return struct.pack(">II", len(payload), zlib.crc32(payload)) + payload


def decode_frames(raw, allow_tail):
    """Return objects and the end of the valid prefix; never mutate files."""
    result = []
    pos = 0
    raw_len = len(raw)
    while pos < raw_len:
        if raw_len - pos < 8:
            if allow_tail:
                return result, pos
            raise Corruption("incomplete header")
        size, crc = struct.unpack_from(">II", raw, pos)
        if not 1 <= size <= MAX_RECORD:
            raise Corruption("invalid length")
        end = pos + 8 + size
        if end > raw_len:
            if allow_tail:
                return result, pos
            raise Corruption("incomplete payload")
        payload = raw[pos + 8:end]
        if zlib.crc32(payload) != crc:
            raise Corruption("checksum")
        try:
            obj = json.loads(payload.decode("utf-8"))
        except (ValueError, UnicodeError) as exc:
            raise Corruption("JSON") from exc
        result.append(obj)
        pos = end
    return result, pos


def validate_snapshot_full(obj):
    if not object_fields(obj, ("sequence", "entries")):
        raise Corruption("snapshot fields")
    seq, entries = obj["sequence"], obj["entries"]
    if not integer(seq) or type(entries) is not list:
        raise Corruption("snapshot schema")
    db = {}
    keys = []
    previous = None
    for row in entries:
        if type(row) is not list or len(row) != 3:
            raise Corruption("snapshot entry")
        key, version, value = row
        if (type(key) is not str or not integer(version, 1) or version > seq
                or (value is not None and type(value) is not str)
                or (previous is not None and key <= previous)):
            raise Corruption("snapshot entry schema/order")
        db[key] = [(version, value)]
        keys.append(key)
        previous = key
    return seq, db, keys


def validate_snapshot(obj):
    seq, db, _ = validate_snapshot_full(obj)
    return seq, {k: v[0] for k, v in db.items()}


def validate_record(obj, expected_seq):
    if not object_fields(obj, ("sequence", "writes")):
        raise Corruption("WAL fields")
    n, writes = obj["sequence"], obj["writes"]
    if not integer(n, 1) or n != expected_seq or type(writes) is not list or not writes:
        raise Corruption("WAL sequence/schema")
    parsed = []
    previous = None
    for row in writes:
        if type(row) is not list or len(row) != 2:
            raise Corruption("WAL write")
        key, value = row
        if (type(key) is not str or (value is not None and type(value) is not str)
                or (previous is not None and key <= previous)):
            raise Corruption("WAL write schema/order")
        parsed.append((key, value))
        previous = key
    return n, parsed


def apply_record(state, seq, obj):
    n, parsed = validate_record(obj, seq + 1)
    for key, value in parsed:
        state[key] = (n, value)
    return n


def write_all(fd, data):
    view = memoryview(data)
    while view:
        written = os.write(fd, view)
        if written <= 0:
            raise OSError("short write")
        view = view[written:]


def durable_file(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        write_all(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def read_bytes_mapped(path):
    try:
        with open(path, "rb") as f:
            st = os.fstat(f.fileno())
            if st.st_size == 0:
                return b""
            mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
            data = mm[:]
            mm.close()
            return data
    except OSError as exc:
        raise Corruption("file read error") from exc


def read_bytes_mapped_slice(path, offset, length):
    if length <= 0:
        return b""
    try:
        with open(path, "rb") as f:
            st = os.fstat(f.fileno())
            if offset + length > st.st_size:
                length = max(0, st.st_size - offset)
            if length <= 0:
                return b""
            mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
            data = mm[offset:offset + length]
            mm.close()
            return data
    except OSError as exc:
        raise Corruption("file read error") from exc
