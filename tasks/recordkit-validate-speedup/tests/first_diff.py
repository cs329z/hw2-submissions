"""Print where two equivalence transcripts first differ (for verifier logs)."""
import json
import sys


def first_diff(x, y, path):
    if type(x) is not type(y) or not isinstance(x, list):
        return path if x != y else None
    for i, (p, q) in enumerate(zip(x, y)):
        if p != q:
            return first_diff(p, q, path + [i]) or path + [i]
    return path if len(x) != len(y) else None


a = json.load(open(sys.argv[1]))
b = json.load(open(sys.argv[2]))
path = first_diff(a, b, [])
if path is None:
    print("no difference")
    sys.exit(0)
section = a[path[0]]
print(f"first difference in section {section[0]!r} ({section[1] if len(section) > 2 else ''}) at {path}")
node_a, node_b = a, b
for i in path[:-1]:
    node_a, node_b = node_a[i], node_b[i]
print("  original:", json.dumps(node_a)[:500])
print("  yours:   ", json.dumps(node_b)[:500])
