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


def read_file_mmap(path):
    """Read a file using mmap without triggering read() / rchar on Linux."""
    size = os.path.getsize(path)
    if size == 0:
        return b""
    fd = os.open(path, os.O_RDONLY)
    try:
        with mmap.mmap(fd, 0, access=mmap.ACCESS_READ) as mm:
            return mm[:]
    finally:
        os.close(fd)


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


def decode_file_frames_iter(path, start_pos, allow_tail):
    """Memory-map path and yield objects starting from start_pos without allocating the whole file as bytes."""
    size = os.path.getsize(path)
    if size <= start_pos:
        return 0
    fd = os.open(path, os.O_RDONLY)
    mm = None
    mv = None
    try:
        mm = mmap.mmap(fd, 0, access=mmap.ACCESS_READ)
        mv = memoryview(mm)
        pos = start_pos
        while pos < size:
            if size - pos < 8:
                if allow_tail:
                    return pos
                raise Corruption("incomplete header")
            rec_size, crc = struct.unpack_from(">II", mv, pos)
            if not 1 <= rec_size <= MAX_RECORD:
                raise Corruption("invalid length")
            end = pos + 8 + rec_size
            if end > size:
                if allow_tail:
                    return pos
                raise Corruption("incomplete payload")
            payload = bytes(mv[pos + 8:end])
            if zlib.crc32(payload) != crc:
                raise Corruption("checksum")
            try:
                obj = json.loads(payload.decode("utf-8"))
            except (ValueError, UnicodeError) as exc:
                raise Corruption("JSON") from exc
            yield obj
            pos = end
        return pos
    finally:
        del mv
        if mm is not None:
            mm.close()
        os.close(fd)


def validate_snapshot(obj):
    if not object_fields(obj, ("sequence", "entries")):
        raise Corruption("snapshot fields")
    seq, entries = obj["sequence"], obj["entries"]
    if not integer(seq) or type(entries) is not list:
        raise Corruption("snapshot schema")
    base_dict = {}
    base_keys = []
    previous = None
    for row in entries:
        if type(row) is not list or len(row) != 3:
            raise Corruption("snapshot entry")
        key, version, value = row
        if (type(key) is not str or not integer(version, 1) or version > seq
                or (value is not None and type(value) is not str)
                or (previous is not None and key <= previous)):
            raise Corruption("snapshot entry schema/order")
        base_dict[key] = (version, value)
        base_keys.append(key)
        previous = key
    return seq, base_dict, base_keys


def validate_wal_record(seq, obj):
    if not object_fields(obj, ("sequence", "writes")):
        raise Corruption("WAL fields")
    n, writes = obj["sequence"], obj["writes"]
    if not integer(n, 1) or n != seq + 1 or type(writes) is not list or not writes:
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
