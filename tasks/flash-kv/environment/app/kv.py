"""Power-loss-safe key-value store on raw NOR flash. See SPEC.md."""

from __future__ import annotations

from typing import Optional

from flash import FlashDevice


class KV:
    def __init__(self, dev: FlashDevice):
        self.dev = dev
        raise NotImplementedError("TODO: format or recover the store")

    def put(self, key: bytes, value: bytes) -> None:
        raise NotImplementedError

    def delete(self, key: bytes) -> None:
        raise NotImplementedError

    def get(self, key: bytes) -> Optional[bytes]:
        raise NotImplementedError

    def items(self) -> dict[bytes, bytes]:
        raise NotImplementedError

    def commit(self) -> None:
        raise NotImplementedError
