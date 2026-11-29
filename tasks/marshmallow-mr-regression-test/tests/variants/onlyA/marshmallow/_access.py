"""Helpers for reading and writing values on objects by key or dotted path.

``get_value`` and ``set_value`` used to live in :mod:`marshmallow.utils`,
which still re-exports them.
"""

from __future__ import annotations

import typing
from collections.abc import Mapping, Sequence

from marshmallow.constants import missing


def get_value(obj, key: int | str, default=missing):
    """Helper for pulling a keyed value off various types of objects. Fields use
    this method by default to access attributes of the source object. For object `x`
    and attribute `i`, this method first tries to access `x[i]`, and then falls back to
    `x.i` if an exception is raised.

    .. warning::
        If an object `x` does not raise an exception when `x[i]` does not exist,
        `get_value` will never check the value `x.i`. Consider overriding
        `marshmallow.fields.Field.get_value` in this case.
    """
    if not isinstance(key, int) and "." in key:
        return _get_value_for_keys(obj, key.split("."), default)
    return _get_value_for_key(obj, key, default)


def _get_value_for_keys(obj, keys, default):
    if len(keys) == 1:
        return _get_value_for_key(obj, keys[0], default)
    return _get_value_for_keys(
        _get_value_for_key(obj, keys[0], default), keys[1:], default
    )


def _is_list_like(obj) -> bool:
    return isinstance(obj, Sequence) and not isinstance(obj, (str, bytes))


def _get_value_for_key(obj, key, default):
    if isinstance(key, str) and key.isdigit() and _is_list_like(obj):
        # Dotted paths can index into lists and tuples, e.g. "items.0.name".
        try:
            return obj[int(key)]
        except IndexError:
            return default
    if isinstance(obj, Mapping) or (isinstance(key, int) and hasattr(obj, "__getitem__")):
        try:
            return obj[key]
        except (KeyError, IndexError, TypeError, AttributeError):
            pass
    return getattr(obj, key, default)


def set_value(dct: dict[str, typing.Any], key: str, value: typing.Any):
    """Set a value in a dict. If `key` contains a '.', it is assumed
    be a path (i.e. dot-delimited string) to the value's location.

    ::

        >>> d = {}
        >>> set_value(d, 'foo.bar', 42)
        >>> d
        {'foo': {'bar': 42}}
    """
    if "." in key:
        head, rest = key.split(".", 1)
        target = dct.setdefault(head, {})
        if not isinstance(target, dict):
            raise ValueError(
                f"Cannot set {key} in {head} due to existing value: {target}"
            )
        set_value(target, rest, value)
    else:
        dct[key] = value
