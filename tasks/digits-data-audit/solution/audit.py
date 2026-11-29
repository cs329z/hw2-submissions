"""Reference auditor: find leaked test images and systematic annotator label swaps from the data alone.

    python audit.py --train TRAIN.npz --test TEST.npz --out AUDIT.json
"""

import argparse
import json
from collections import Counter, defaultdict

import numpy as np

SHIFTS = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
# Leak and source carry independent N(0, 0.5^2) noise, so their pixel difference has std 0.5*sqrt(2)
# and their distance is about 0.707 * sqrt(64) = 5.7. Genuine images are much farther apart.
LEAK_THRESHOLD = 8.0
K = 7


def translate(img, dy, dx):
    out = np.zeros_like(img)
    h, w = img.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = img[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


def load(path):
    d = np.load(path)
    return d["ids"], d["X"].astype(np.float64), d["y"], d["annotator"]


def find_leaks(train_ids, train_X, test_ids, test_X):
    """Compare each test image with every training image under each of the 9 translations."""
    moved = [np.stack([translate(t, dy, dx) for t in train_X]).reshape(len(train_X), -1) for dy, dx in SHIFTS]
    leaks = []
    for tid, img in zip(test_ids, test_X):
        v = img.reshape(-1)
        dist = np.min([np.sqrt(((m - v) ** 2).sum(axis=1)) for m in moved], axis=0)
        j = int(dist.argmin())
        if dist[j] < LEAK_THRESHOLD:
            leaks.append({"test_id": str(tid), "train_id": str(train_ids[j])})
    return leaks


def find_swaps(ids, X, y, ann):
    """Leave-one-out k-NN predictions, then look for symmetric label confusions within one annotator."""
    flat = X.reshape(len(X), -1)
    sq = (flat**2).sum(axis=1)
    d2 = sq[:, None] + sq[None, :] - 2 * flat @ flat.T
    np.fill_diagonal(d2, np.inf)
    nn = np.argsort(d2, axis=1)[:, :K]
    pred = np.array([Counter(y[row]).most_common(1)[0][0] for row in nn])

    by_ann = defaultdict(list)
    for i, a in enumerate(ann):
        by_ann[a].append(i)
    mislabeled = []
    for a, rows in sorted(by_ann.items()):
        rows = np.array(rows)
        for lab_a in range(10):
            for lab_b in range(lab_a + 1, 10):
                ra, rb = rows[y[rows] == lab_a], rows[y[rows] == lab_b]
                if len(ra) < 3 or len(rb) < 3:
                    continue
                # A swap: most of label a looks like b AND most of label b looks like a.
                if (pred[ra] == lab_b).mean() > 0.5 and (pred[rb] == lab_a).mean() > 0.5:
                    mislabeled += [{"id": str(ids[i]), "correct_label": lab_b} for i in ra]
                    mislabeled += [{"id": str(ids[i]), "correct_label": lab_a} for i in rb]
                    print(f"swap: {a} {lab_a}<->{lab_b} ({len(ra)} + {len(rb)} rows)")
    return mislabeled


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True)
    ap.add_argument("--test", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    tr_ids, tr_X, tr_y, tr_ann = load(args.train)
    te_ids, te_X, te_y, te_ann = load(args.test)
    leaks = find_leaks(tr_ids, tr_X, te_ids, te_X)
    print(f"leaks: {len(leaks)}")
    mislabeled = find_swaps(
        np.concatenate([tr_ids, te_ids]), np.concatenate([tr_X, te_X]),
        np.concatenate([tr_y, te_y]), np.concatenate([tr_ann, te_ann]),
    )
    with open(args.out, "w") as f:
        json.dump({"leaks": leaks, "mislabeled": mislabeled}, f, indent=1)
    print(f"mislabeled: {len(mislabeled)}")


if __name__ == "__main__":
    main()
