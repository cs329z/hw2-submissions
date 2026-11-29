"""Wildcard patterns for the `~` operator (spec v1)."""

from __future__ import annotations

import re
from functools import lru_cache


@lru_cache(maxsize=256)
def compile_pattern(pattern: str) -> re.Pattern:
    return re.compile(pattern.replace("*", ".*"))


def glob_match(pattern: str, text: str) -> bool:
    """True if `pattern` matches anywhere in `text`; `*` matches any run of characters."""
    return compile_pattern(pattern).search(text) is not None
