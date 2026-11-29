"""Deterministic generator for digits-data-audit datasets (NumPy only).

Used twice: by dev/make_digits_audit_data.py to build the dataset the agent sees, and by the
verifier to build hidden datasets from the same distribution. Starts from the clean UCI digits in
digits_base.npz (1797 images, 8x8, 0-16 scale) and plants three things:

    leaks    test images that are training images translated by at most one pixel in each
             direction (zero fill) plus fresh sensor noise; they keep their source's label
    swaps    annotators who exchanged one pair of digits on every image they labelled
    faint    annotators whose scanner records ink at low contrast; their labels are correct

Guarantees, enforced by construction: every genuine test image is at least GENUINE_MIN from every
training image under every translation; every leak is within LEAK_MAX of its source and at least
GENUINE_MIN from every other training image.
"""

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

BASE = Path(__file__).with_name("digits_base.npz")
SENSOR_NOISE = 0.5
N_ANNOTATORS = 12
TEST_FRACTION = 0.25
LEAK_MAX = 7.5
GENUINE_MIN = 9.0
SHIFTS = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
ANNOTATORS = [f"ann_{k:02d}" for k in range(1, N_ANNOTATORS + 1)]


@dataclass
class Config:
    swaps: dict = field(default_factory=dict)      # annotator -> (digit_a, digit_b)
    faint: dict = field(default_factory=dict)      # annotator -> contrast in [0.25, 0.5]
    n_leaks: int = 0


def sample_config(rng):
    """The documented distribution: 0-3 swapping annotators (each one pair of distinct digits),
    0-2 low-contrast annotators (contrast 0.25-0.5, never swapping), 0-40 leaks."""
    order = list(rng.permutation(ANNOTATORS))
    n_swaps, n_faint = int(rng.integers(0, 4)), int(rng.integers(0, 3))
    swaps = {}
    for a in order[:n_swaps]:
        d1, d2 = sorted(int(v) for v in rng.choice(10, size=2, replace=False))
        swaps[a] = (d1, d2)
    faint = {a: round(float(rng.uniform(0.25, 0.5)), 2) for a in order[n_swaps:n_swaps + n_faint]}
    return Config(swaps=swaps, faint=faint, n_leaks=int(rng.integers(0, 41)))


def translate(img, dy, dx):
    """Move an 8x8 image by (dy, dx); pixels leaving the grid are dropped, vacated ones are 0."""
    out = np.zeros_like(img)
    h, w = img.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = img[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


def shifted_distances(img, train_shifted):
    """Distance from img to every training image under that training image's best translation."""
    v = img.reshape(-1)
    return np.min([np.sqrt(((m - v) ** 2).sum(axis=1)) for m in train_shifted], axis=0)


def generate(seed, config=None):
    """Return (train, test, key). train/test are dicts of ids, X, y, annotator."""
    rng = np.random.default_rng(seed)
    base = np.load(BASE)
    X, y = base["X"].astype(np.float64), base["y"].astype(np.int64)
    cfg = config or sample_config(rng)
    n = len(X)

    annotators = rng.choice(ANNOTATORS, size=n)
    clean = X.copy()
    for a, contrast in cfg.faint.items():
        clean[annotators == a] *= contrast
    noisy = clean + rng.normal(0, SENSOR_NOISE, clean.shape)

    perm = rng.permutation(n)
    n_test = int(round(n * TEST_FRACTION))
    test_idx, train_idx = perm[:n_test], perm[n_test:]
    train_shifted = [np.stack([translate(t, dy, dx) for t in noisy[train_idx]]).reshape(len(train_idx), -1)
                     for dy, dx in SHIFTS]
    genuine = [i for i in test_idx if shifted_distances(noisy[i], train_shifted).min() >= GENUINE_MIN]
    genuine = genuine[:max(0, len(genuine) - cfg.n_leaks)]  # keep the test split near 25%

    # Leak sources: training images labelled by annotators who neither swap nor scan faintly.
    clean_annotators = [a for a in ANNOTATORS if a not in cfg.swaps and a not in cfg.faint]
    candidates = [j for j in rng.permutation(len(train_idx)) if annotators[train_idx[j]] in clean_annotators]
    leak_imgs, leak_src = [], []
    for j in candidates:
        if len(leak_imgs) == cfg.n_leaks:
            break
        dy, dx = SHIFTS[rng.integers(len(SHIFTS))]
        img = translate(clean[train_idx[j]], dy, dx) + rng.normal(0, SENSOR_NOISE, (8, 8))
        d = shifted_distances(img, train_shifted)
        others = np.delete(d, j)
        if d[j] <= LEAK_MAX and others.min() >= GENUINE_MIN:  # unambiguous: resample otherwise
            leak_imgs.append(img)
            leak_src.append(j)
    assert len(leak_imgs) == cfg.n_leaks, "not enough unambiguous leak sources"

    n_rows = len(train_idx) + len(genuine) + cfg.n_leaks
    ids = np.array([f"img_{k}" for k in rng.choice(np.arange(10**5, 10**6), size=n_rows, replace=False)])
    train = {"ids": ids[:len(train_idx)], "X": noisy[train_idx], "y": y[train_idx].copy(), "annotator": annotators[train_idx]}
    test = {
        "ids": ids[len(train_idx):],
        "X": np.concatenate([noisy[genuine]] + ([np.stack(leak_imgs)] if leak_imgs else []))
             if genuine or leak_imgs else np.zeros((0, 8, 8)),
        "y": np.concatenate([y[genuine], y[train_idx][leak_src]]).astype(np.int64),
        "annotator": np.concatenate([annotators[genuine], rng.choice(clean_annotators, size=cfg.n_leaks)]),
    }
    is_leak = np.r_[np.zeros(len(genuine), bool), np.ones(cfg.n_leaks, bool)]
    source_id = np.r_[np.full(len(genuine), ""), train["ids"][leak_src]]
    order = rng.permutation(len(test["ids"]))
    test = {k: v[order] for k, v in test.items()}
    is_leak, source_id = is_leak[order], source_id[order]
    leaks = [{"test_id": str(t), "train_id": str(s)} for t, s, l in zip(test["ids"], source_id, is_leak) if l]

    mislabeled = []
    for split in (train, test):
        for k, a in enumerate(split["annotator"]):
            pair = cfg.swaps.get(a)
            if pair and split["y"][k] in pair:
                true = int(split["y"][k])
                split["y"][k] = pair[1] if true == pair[0] else pair[0]
                mislabeled.append({"id": str(split["ids"][k]), "correct_label": true})

    key = {
        "leaks": sorted(leaks, key=lambda r: r["test_id"]),
        "mislabeled": sorted(mislabeled, key=lambda r: r["id"]),
        "config": {"swaps": {a: list(p) for a, p in cfg.swaps.items()}, "faint": cfg.faint, "n_leaks": cfg.n_leaks},
    }
    return train, test, key


def save(split, path):
    np.savez_compressed(
        path, ids=split["ids"].astype("U10"), X=split["X"].astype(np.float32),
        y=split["y"].astype(np.int64), annotator=split["annotator"].astype("U6"),
    )
