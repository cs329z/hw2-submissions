from __future__ import annotations

from collections.abc import Callable
from typing import Any


def _aten_lowering_pass(
    function: Callable[..., Any] | None = None,
    **metadata: Any,
) -> Callable[..., Any]:
    """Mark a callable as a registered ATen lowering pass."""

    def register(candidate: Callable[..., Any]) -> Callable[..., Any]:
        candidate._lowering_pass_config = metadata
        return candidate

    return register(function) if function is not None else register
