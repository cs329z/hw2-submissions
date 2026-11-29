# Build an auditor for vendor-labelled digits datasets

A labelling vendor delivers handwritten-digit datasets that we use as benchmarks. Models score
suspiciously well on them, and we have found two kinds of problems in their deliveries. Write a
reusable auditor, `/app/audit.py`, that finds both problems in any delivery. We will run it on the
delivery in `/app/data/` and on other deliveries produced the same way.

```
python /app/audit.py --train TRAIN.npz --test TEST.npz --out AUDIT.json
```

## What a delivery looks like

`train.npz` and `test.npz` each contain:

- `ids`: a unique string id per image (unique across both files)
- `X`: images, shape `(n, 8, 8)`, float32, ink intensity on a 0–16 scale
- `y`: the delivered digit label, 0–9
- `annotator`: who labelled the image, one of `ann_01` … `ann_12`

A delivery has about 1,800 images, about a quarter of them in the test file. Every pixel carries
independent Gaussian sensor noise with standard deviation 0.5. Each annotator either labels
correctly, or swaps one pair of digits (Problem 2), or scans at low contrast. Up to two annotators
per delivery scan at low contrast: their ink is recorded at 25–50% of normal intensity, and their
labels are correct.

## Problem 1: test images leaked from the training set

A delivery contains between 0 and 40 leaked test images. A leaked test image was made from one
training image by translating it by at most one pixel vertically and at most one pixel
horizontally (pixels moved off the 8x8 grid are dropped, vacated pixels are 0) and adding fresh
sensor noise. It keeps its source's label, and its source was labelled by a correct, normal-contrast
annotator. Measured as the Euclidean distance over the 64 pixels between a test image and a
training image translated as above (best of the nine translations), every leaked image is within
7.5 of its source, while every genuine test image is at least 9.0 from every training image and
every leaked image is at least 9.0 from every training image other than its source.

## Problem 2: systematic label swaps

Between 0 and 3 annotators per delivery confused one pair of different digits each. On every image
they labelled of either digit in their pair, in both files, they wrote the other digit. There are
no other label errors.

## Output

`audit.py` writes the `--out` file as:

```json
{
  "leaks": [{"test_id": "img_123456", "train_id": "img_654321"}],
  "mislabeled": [{"id": "img_111111", "correct_label": 4}]
}
```

- `leaks`: one entry for every leaked test image, with the id of its training source.
- `mislabeled`: one entry for every image (train or test) whose label is wrong because of a swap,
  with its correct label as an integer.

Order does not matter. A delivery passes only if both lists are exactly right for it, and your
auditor passes only if it is exactly right on every delivery we run it on. It must finish within
five minutes per delivery using Python 3.12 and NumPy, which are installed.
