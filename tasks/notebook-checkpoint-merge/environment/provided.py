"""Local retrieval utilities shared by the two notebook forks."""

import hashlib
import json
import math
import os
import re
from pathlib import Path


ENCODER_VERSION = "campus-bow-v1"
VECTOR_SIZE = 256


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def text_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def vector_hash(vector):
    return text_hash(json.dumps(vector, separators=(",", ":")))


def _encode(text):
    counts = [0] * VECTOR_SIZE
    for token in re.findall(r"[a-z0-9]+", text.lower()):
        bucket = int(text_hash(token)[:8], 16) % VECTOR_SIZE
        counts[bucket] += 1
    return counts


def encode_document(doc_id, text):
    log_path = os.environ.get("DOCUMENT_ENCODER_LOG")
    if log_path:
        with Path(log_path).open("a", encoding="utf-8") as log:
            log.write(json.dumps({"doc_id": doc_id, "text_sha256": text_hash(text)}) + "\n")
    return _encode(text)


def encode_query(text):
    return _encode(text)


def cosine_similarity(left, right):
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(x * x for x in left))
    right_norm = math.sqrt(sum(x * x for x in right))
    return dot / (left_norm * right_norm) if left_norm and right_norm else 0.0
