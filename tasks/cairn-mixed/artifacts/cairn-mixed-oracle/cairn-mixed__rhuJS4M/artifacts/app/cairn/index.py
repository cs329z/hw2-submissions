"""Immutable AVL map, with subtree modification maxima for predicate validation."""


def height(node):
    return node.height if node else 0


class Node:
    __slots__ = ("key", "version", "value", "left", "right", "height", "latest", "count", "live")

    def __init__(self, key, version, value, left=None, right=None):
        self.key, self.version, self.value = key, version, value
        self.left, self.right = left, right
        self.height = 1 + max(height(left), height(right))
        self.latest = max(version, left.latest if left else 0, right.latest if right else 0)
        self.count = 1 + (left.count if left else 0) + (right.count if right else 0)
        self.live = int(value is not None) + (left.live if left else 0) + (right.live if right else 0)


def rotate_left(node):
    r = node.right
    return Node(r.key, r.version, r.value,
                Node(node.key, node.version, node.value, node.left, r.left), r.right)


def rotate_right(node):
    l = node.left
    return Node(l.key, l.version, l.value, l.left,
                Node(node.key, node.version, node.value, l.right, node.right))


def balance(node):
    difference = height(node.left) - height(node.right)
    if difference > 1:
        if height(node.left.left) < height(node.left.right):
            node = Node(node.key, node.version, node.value, rotate_left(node.left), node.right)
        return rotate_right(node)
    if difference < -1:
        if height(node.right.right) < height(node.right.left):
            node = Node(node.key, node.version, node.value, node.left, rotate_right(node.right))
        return rotate_left(node)
    return node


def assign(node, key, version, value):
    if node is None:
        return Node(key, version, value)
    if key == node.key:
        if (version, value) == (node.version, node.value):
            return node
        return Node(key, version, value, node.left, node.right)
    if key < node.key:
        left = assign(node.left, key, version, value)
        return balance(Node(node.key, node.version, node.value, left, node.right))
    right = assign(node.right, key, version, value)
    return balance(Node(node.key, node.version, node.value, node.left, right))


def build(rows, lo, hi):
    if lo >= hi:
        return None
    mid = (lo + hi) // 2
    key, (version, value) = rows[mid]
    return Node(key, version, value, build(rows, lo, mid), build(rows, mid+1, hi))


class Index:
    __slots__ = ("root",)

    def __init__(self, root=None):
        self.root = root

    def __len__(self):
        return self.root.count if self.root else 0

    def get(self, key, default=None):
        node = self.root
        while node is not None:
            if key == node.key:
                return node.version, node.value
            node = node.left if key < node.key else node.right
        return default

    def set(self, key, version, value):
        return Index(assign(self.root, key, version, value))

    @classmethod
    def from_state(cls, state):
        rows = sorted(state.items())
        return cls(build(rows, 0, len(rows)))

    def reconcile(self, state):
        # Published protocol compactions preserve every key, including tombstones.
        # Fall back to a full replacement for independently supplied valid files
        # that remove keys, while active transactions retain their old roots.
        if self.root is None or len(state) < len(self):
            return self.from_state(state)
        result = self
        for key, (version, value) in state.items():
            if result.get(key) != (version, value):
                result = result.set(key, version, value)
        if len(result) != len(state):
            return self.from_state(state)
        return result

    def items(self):
        return self.range_items("", None)

    def range_items(self, start, stop, live_only=False):
        if stop is not None and stop <= start:
            return
        stack = []
        node = self.root
        while node is not None:
            if live_only and node.live == 0:
                break
            if node.key >= start:
                stack.append(node)
                node = node.left
            else:
                node = node.right
        while stack:
            node = stack.pop()
            if stop is not None and node.key >= stop:
                return
            if not live_only or node.value is not None:
                yield node.key, (node.version, node.value)
            node = node.right
            while node is not None:
                if live_only and node.live == 0:
                    break
                stack.append(node)
                node = node.left

    def changed_in_range(self, start, stop, snapshot):
        if stop is not None and stop <= start:
            return False
        stack = [self.root]
        while stack:
            node = stack.pop()
            if node is None or node.latest <= snapshot:
                continue
            if node.key < start:
                stack.append(node.right)
            elif stop is not None and node.key >= stop:
                stack.append(node.left)
            else:
                if node.version > snapshot:
                    return True
                stack.extend((node.left, node.right))
        return False
