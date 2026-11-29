"""Refresh immutable committed views under the stable interprocess lock."""
import json
import os

from . import journal
from .codec import apply_record, decode_frames, integer, object_fields
from .errors import Corruption
from .index import Index


def token(path):
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


class Reader:
    def __init__(self, directory):
        self.path = directory
        self.generation = None
        self.sequence = 0
        self.index = Index()
        self.snapshot_token = None
        self.wal_token = None
        self.offset = 0

    def _full(self):
        generation, seq, state = journal.load(self.path)
        new_index = self.index.reconcile(state)
        snap_token = token(self.path / f"snapshot.{generation}")
        wal_token = token(self.path / f"wal.{generation}")
        self.generation, self.sequence, self.index = generation, seq, new_index
        self.snapshot_token, self.wal_token = snap_token, wal_token
        self.offset = wal_token[2]

    def refresh(self):
        try:
            manifest = json.loads((self.path / "MANIFEST").read_text(encoding="utf-8"))
            if not object_fields(manifest, ("generation",)) or not integer(manifest["generation"]):
                raise Corruption("manifest schema")
            generation = manifest["generation"]
            snap = token(self.path / f"snapshot.{generation}")
            wal_path = self.path / f"wal.{generation}"
            wal = token(wal_path)
            if (generation != self.generation or snap != self.snapshot_token
                    or self.wal_token is None or wal[:2] != self.wal_token[:2]
                    or wal[2] < self.offset
                    or (wal[2] == self.offset and wal != self.wal_token)):
                self._full()
                return
            if wal[2] == self.offset:
                return
            with wal_path.open("rb") as stream:
                stream.seek(self.offset)
                raw = stream.read()
            records, valid = decode_frames(raw, True)
            # Validate the entire new suffix before publishing any cached state
            # or truncating its tail. Prior frames are immutable by contract.
            seq = self.sequence
            changed = {}
            for record in records:
                seq = apply_record(changed, seq, record)
            view = self.index
            for key, (version, value) in changed.items():
                view = view.set(key, version, value)
            if valid != len(raw):
                with wal_path.open("r+b") as stream:
                    stream.truncate(self.offset + valid)
                    stream.flush()
                    os.fsync(stream.fileno())
            self.offset += valid
            self.sequence, self.index = seq, view
            self.wal_token = token(wal_path)
        except (OSError, ValueError, UnicodeError) as exc:
            raise Corruption("unreadable published state") from exc

    def committed(self, seq, writes, frame_bytes):
        view = self.index
        for key, value in writes.items():
            view = view.set(key, seq, value)
        self.sequence, self.index = seq, view
        self.offset += frame_bytes
        self.wal_token = token(self.path / f"wal.{self.generation}")

    def compacted(self, generation):
        self.generation = generation
        self.offset = 0
        self.snapshot_token = token(self.path / f"snapshot.{generation}")
        self.wal_token = token(self.path / f"wal.{generation}")
