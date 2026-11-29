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
            payload_bytes = payload if isinstance(payload, bytes) else bytes(payload)
            obj = json.loads(payload_bytes.decode("utf-8"))
        except (ValueError, UnicodeError) as exc:
            raise Corruption("JSON") from exc
        result.append(obj)
        pos = end
    return result, pos


def decode_file_mmap(path, allow_tail):
    """Reads frames from path using mmap when possible. Returns (records, valid_end, file_size)."""
    try:
        size = os.path.getsize(path)
        if size == 0:
            return [], 0, 0
        with open(path, "rb") as f:
            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
                objs, valid_end = decode_frames(mm, allow_tail)
                return objs, valid_end, size
    except Corruption:
        raise
    except (OSError, ValueError, UnicodeError) as exc:
        raise Corruption("unreadable frame file") from exc


def decode_file_offset_mmap(path, offset, allow_tail):
    """Decodes new frames from path starting at byte offset."""
    try:
        size = os.path.getsize(path)
        if size < offset:
            # File was truncated or replaced
            return None
        if size == offset:
            return [], offset, size
        with open(path, "rb") as f:
            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
                raw = mm[offset:]
                objs, valid_end = decode_frames(raw, allow_tail)
                return objs, offset + valid_end, size
    except Corruption:
        raise
    except (OSError, ValueError, UnicodeError) as exc:
        raise Corruption("unreadable frame file") from exc


def validate_snapshot_entries(obj):
    if not object_fields(obj, ("sequence", "entries")):
        raise Corruption("snapshot fields")
    seq, entries = obj["sequence"], obj["entries"]
    if not integer(seq) or type(entries) is not list:
        raise Corruption("snapshot schema")
    base_keys = []
    base_versions = []
    base_values = []
    previous = None
    for row in entries:
        if type(row) is not list or len(row) != 3:
            raise Corruption("snapshot entry")
        key, version, value = row
        if (type(key) is not str or not integer(version, 1) or version > seq
                or (value is not None and type(value) is not str)
                or (previous is not None and key <= previous)):
            raise Corruption("snapshot entry schema/order")
        base_keys.append(key)
        base_versions.append(version)
        base_values.append(value)
        previous = key
    return seq, base_keys, base_versions, base_values


def validate_record_writes(seq, obj):
    if not object_fields(obj, ("sequence", "writes")):
        raise Corruption("WAL fields")
    n, writes = obj["sequence"], obj["writes"]
    if not integer(n, 1) or n != seq + 1 or type(writes) is not list or not writes:
        raise Corruption("WAL sequence/schema")
    previous = None
    for row in writes:
        if type(row) is not list or len(row) != 2:
            raise Corruption("WAL write")
        key, value = row
        if (type(key) is not str or (value is not None and type(value) is not str)
                or (previous is not None and key <= previous)):
            raise Corruption("WAL write schema/order")
        previous = key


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
