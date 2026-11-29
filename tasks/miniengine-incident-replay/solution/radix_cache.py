"""Radix-tree prefix cache — Milestone 3, Part B.

Stores already-computed KV pages keyed by token prefix so a new request whose
prompt starts with a cached prefix can reuse those pages instead of
recomputing them.  This file is the **skeleton** — fill in the methods marked
``TODO``.

The data structure is a radix tree whose nodes own KV pages from the
``KVMemoryPool``.  Pages held by the cache are *not* in the pool's free list;
they return there only when the cache evicts them (LRU) or when an in-flight
insert chooses to free a redundant duplicate.

Performance counters in ``CacheMetrics`` are read by the ``/cache_stats``
endpoint and by the scheduler's per-prefill-batch INFO log line.  Update them
inside your implementation so those observability hooks light up.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from miniengine.kv_memory_pool import KVMemoryPool

logger = logging.getLogger(__name__)


@dataclass
class CacheMetrics:
    """Aggregate cache statistics — surfaced via ``/cache_stats``."""

    total_lookups: int = 0
    total_query_tokens: int = 0
    total_hit_tokens: int = 0
    total_inserted_pages: int = 0
    total_evicted_pages: int = 0

    @property
    def hit_rate(self) -> float:
        if self.total_query_tokens == 0:
            return 0.0
        return self.total_hit_tokens / self.total_query_tokens


class RadixNode:
    """A radix-tree node.  Design hints — adjust to fit your implementation:

    * ``parent`` / ``children`` form the tree.
    * ``key`` carries the tokens on the edge from the parent.
    * ``pages`` are the KV pages corresponding to those tokens; for safety
      against partial-page sharing, keep ``len(key)`` a multiple of
      ``page_size`` and ``len(pages) == len(key) // page_size``.
    * ``ref_count`` should reflect "number of locked leaves in this
      subtree" so eviction can check a single field.  Manipulated by
      ``inc_lock_ref`` / ``dec_lock_ref``.
    * ``last_access`` drives LRU.
    """

    __slots__ = ("parent", "children", "key", "pages", "ref_count", "last_access")

    def __init__(self) -> None:
        self.parent: RadixNode | None = None
        # Bucket by first token.  Each bucket may hold multiple edges when
        # prefixes diverge within a page (common-prefix length < page_size).
        self.children: dict[int, list[RadixNode]] = {}
        self.key: list[int] = []
        self.pages: list[int] = []
        self.ref_count: int = 0
        self.last_access: float = time.monotonic()


@dataclass
class MatchResult:
    """Result of a prefix lookup.

    ``matched_tokens`` is page-aligned (multiple of ``page_size``);
    ``matched_pages`` carries the KV pages for those tokens.
    ``last_node`` is the deepest node the walk reached — callers lock it
    (``inc_lock_ref``) for the lifetime of the borrowing request.
    """

    matched_pages: list[int] = field(default_factory=list)
    matched_tokens: int = 0
    last_node: RadixNode | None = None


class RadixCache:
    """Token-prefix → KV-pages cache backed by a radix tree.

    Required behaviours (see milestone 3 doc):
      * page-aligned matching — never return a partial-page result
      * LRU eviction of unlocked subtrees
      * eviction-on-allocate: ``KVMemoryPool.allocate`` should call
        ``cache.evict(n)`` when the free list is short
      * ``inc_lock_ref`` / ``dec_lock_ref`` protect in-flight requests
        (same names as sglang's radix cache).
    """

    def __init__(self, pool: "KVMemoryPool") -> None:
        self.pool = pool
        self.page_size = pool.page_size
        self.root = RadixNode()
        self.metrics = CacheMetrics()
        self._num_cached_pages: int = 0

    def _iter_nodes(self, root: RadixNode | None = None) -> list[RadixNode]:
        stack = [self.root if root is None else root]
        out: list[RadixNode] = []
        while stack:
            n = stack.pop()
            out.append(n)
            for bucket in n.children.values():
                stack.extend(bucket)
        return out

    def _iter_leaves(self) -> list[RadixNode]:
        return [n for n in self._iter_nodes() if n is not self.root and not n.children]

    def _path_tokens_pages(self, leaf: RadixNode) -> tuple[list[int], list[int]]:
        toks: list[int] = []
        pgs: list[int] = []
        cur: RadixNode | None = leaf
        chunks_t: list[list[int]] = []
        chunks_p: list[list[int]] = []
        while cur is not None and cur is not self.root:
            chunks_t.append(cur.key)
            chunks_p.append(cur.pages)
            cur = cur.parent
        for ch in reversed(chunks_t):
            toks.extend(ch)
        for ch in reversed(chunks_p):
            pgs.extend(ch)
        return toks, pgs

    @staticmethod
    def _common_prefix_len(a: list[int], b: list[int]) -> int:
        n = min(len(a), len(b))
        i = 0
        while i < n and a[i] == b[i]:
            i += 1
        return i

    def _add_child(self, parent: RadixNode, child: RadixNode) -> None:
        if not child.key:
            raise ValueError("child.key must be non-empty")
        first = child.key[0]
        parent.children.setdefault(first, []).append(child)

    def _remove_child(self, parent: RadixNode, child: RadixNode) -> None:
        if not child.key:
            return
        first = child.key[0]
        bucket = parent.children.get(first)
        if not bucket:
            return
        parent.children[first] = [c for c in bucket if c is not child]
        if not parent.children[first]:
            del parent.children[first]

    def _replace_child(
        self, parent: RadixNode, old_child: RadixNode, new_child: RadixNode
    ) -> None:
        self._remove_child(parent, old_child)
        self._add_child(parent, new_child)

    def _best_child_match(
        self, parent: RadixNode, query_tokens: list[int]
    ) -> tuple[RadixNode | None, int]:
        """Return (child, page-aligned common-prefix tokens) best matching query."""
        if not query_tokens:
            return None, 0
        bucket = parent.children.get(query_tokens[0], [])
        best_child: RadixNode | None = None
        best_take = 0
        for child in bucket:
            common = self._common_prefix_len(child.key, query_tokens)
            take = (common // self.page_size) * self.page_size
            if take > best_take:
                best_take = take
                best_child = child
        return best_child, best_take

    @property
    def num_cached_pages(self) -> int:
        """Total pages currently held by the tree."""
        return self._num_cached_pages

    def num_evictable_pages(self) -> int:
        """Pages that an LRU sweep could free right now."""
        return sum(len(n.pages) for n in self._iter_nodes() if n.ref_count == 0)

    # ── Lookup ─────────────────────────────────────────────────────────

    def _split_edge(self, child: RadixNode, tokens: int) -> RadixNode:
        parent = child.parent
        prefix = RadixNode()
        prefix.parent = parent
        prefix.key = child.key[:tokens]
        prefix.pages = child.pages[:tokens // self.page_size]
        prefix.ref_count = child.ref_count
        prefix.last_access = time.monotonic()
        self._replace_child(parent, child, prefix)
        child.key = child.key[tokens:]
        child.pages = child.pages[tokens // self.page_size:]
        child.parent = prefix
        self._add_child(prefix, child)
        return prefix

    def match_prefix(self, tokens: list[int]) -> MatchResult:
        """Find the longest page-aligned prefix of ``tokens`` in the tree.

        Update ``metrics.total_lookups`` / ``total_query_tokens`` /
        ``total_hit_tokens`` so the perf counters are accurate.
        """
        self.metrics.total_lookups += 1
        self.metrics.total_query_tokens += len(tokens)

        # Cache granularity is full pages only.
        q_aligned = (len(tokens) // self.page_size) * self.page_size
        if q_aligned == 0:
            return MatchResult()

        cur = self.root
        last_node: RadixNode | None = None
        matched_tokens = 0
        matched_pages: list[int] = []

        while matched_tokens < q_aligned:
            next_tok = tokens[matched_tokens]
            child, take = self._best_child_match(cur, tokens[matched_tokens:q_aligned])
            if child is None:
                break
            if take == 0:
                break

            matched_tokens += take
            take_pages = take // self.page_size
            matched_pages.extend(child.pages[:take_pages])
            child.last_access = time.monotonic()
            last_node = child

            if take < len(child.key):
                last_node = self._split_edge(child, take)
                break
            cur = child

        matched_tokens = (matched_tokens // self.page_size) * self.page_size
        matched_pages = matched_pages[: matched_tokens // self.page_size]
        self.metrics.total_hit_tokens += matched_tokens
        return MatchResult(
            matched_pages=matched_pages,
            matched_tokens=matched_tokens,
            last_node=last_node,
        )

    # ── Lock ref counting (sglang-style) ───────────────────────────────

    def inc_lock_ref(self, node: RadixNode | None) -> None:
        """Lock ``node`` (and the path to root) against eviction."""
        cur = node
        while cur is not None:
            cur.ref_count += 1
            cur = cur.parent

    def dec_lock_ref(self, node: RadixNode | None) -> None:
        """Release a lock.  Refresh ``last_access`` while walking."""
        now = time.monotonic()
        cur = node
        while cur is not None:
            cur.ref_count = max(0, cur.ref_count - 1)
            cur.last_access = now
            cur = cur.parent

    # ── Insertion ──────────────────────────────────────────────────────

    def insert_and_return(
        self, tokens: list[int], pages: list[int]
    ) -> tuple[RadixNode, list[int]]:
        """Insert (tokens, pages) into the tree.

        Returns ``(leaf_node, redundant_pages)``: ``redundant_pages`` are
        pages the caller handed in that were duplicates of pages already
        cached at the same prefix — the caller should return them to the
        pool.  Update ``metrics.total_inserted_pages`` to reflect what
        actually got added.
        """
        if not tokens:
            return self.root, []
        if len(tokens) % self.page_size != 0:
            raise ValueError("insert tokens must be page-aligned")
        if len(pages) != len(tokens) // self.page_size:
            raise ValueError("pages length must match page-aligned token length")

        cur = self.root
        i = 0
        redundant_pages: list[int] = []
        inserted = 0

        while i < len(tokens):
            child, common = self._best_child_match(cur, tokens[i:])
            if child is None:
                break
            if common == 0:
                break
            offset = i // self.page_size
            count = common // self.page_size
            redundant_pages.extend(incoming for incoming, canonical in
                                   zip(pages[offset:offset + count], child.pages[:count])
                                   if incoming != canonical)
            if common < len(child.key):
                cur = self._split_edge(child, common)
                i += common
                break
            cur = child
            i += common

        if i == len(tokens):
            return cur, redundant_pages

        # New tail.
        tail_tokens = tokens[i:]
        tail_pages = pages[i // self.page_size :]
        leaf = RadixNode()
        leaf.parent = cur
        leaf.key = tail_tokens
        leaf.pages = tail_pages
        leaf.last_access = time.monotonic()
        self._add_child(cur, leaf)

        inserted = len(tail_pages)
        self._num_cached_pages += inserted
        self.metrics.total_inserted_pages += inserted
        return leaf, redundant_pages

    # ── Eviction ───────────────────────────────────────────────────────

    def evict(self, n_pages_needed: int) -> int:
        """LRU-evict at least ``n_pages_needed`` pages (best effort).

        Return the number actually freed.  Bump
        ``metrics.total_evicted_pages``.  Never touch a locked node.
        """
        if n_pages_needed <= 0:
            return 0
        freed = 0
        while freed < n_pages_needed:
            leaves = [n for n in self._iter_leaves() if n.ref_count == 0]
            if not leaves:
                break
            leaf = min(leaves, key=lambda n: n.last_access)
            if leaf.ref_count > 0:
                break
            parent = leaf.parent
            if parent is not None:
                self._remove_child(parent, leaf)
            pages = leaf.pages
            if pages:
                self.pool.free(pages)
                n = len(pages)
                freed += n
                self._num_cached_pages -= n
                leaf.pages = []
                leaf.key = []
        self.metrics.total_evicted_pages += freed
        return freed

    # ── Maintenance ────────────────────────────────────────────────────

    def reset(self) -> None:
        """Drop the whole tree, return every page to the pool."""
        pages: list[int] = []
        for n in self._iter_nodes():
            if n is self.root:
                continue
            pages.extend(n.pages)
        if pages:
            self.pool.free(pages)
        self.root = RadixNode()
        self._num_cached_pages = 0
