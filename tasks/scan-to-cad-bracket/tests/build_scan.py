"""Regenerate environment/scan/bracket.stl from the reference (task-author tool).

    python3 build_scan.py true_params.json ../environment/scan/bracket.stl

The mesh is the reference solid, tessellated finely. As in a real turntable
scan, the part rested on its base, so the bottom face (z = 0) is not captured
and the mesh is open there. Every vertex is jittered by Gaussian noise
(sigma 0.03 mm, clipped at 0.08 mm) and the mesh is placed in an arbitrary rigid
pose (rotation + translation). The
binary STL header is blank so the file carries no metadata. Deterministic (fixed
seed), so re-running reproduces the committed file.
"""

from __future__ import annotations

import json
import struct
import sys

import numpy as np

import reference_bracket as rb

SEED = 329
NOISE_SIGMA = 0.03
NOISE_CLIP = 0.08
LINEAR_DEFLECTION = 0.02


def random_rotation(rng: np.random.Generator) -> np.ndarray:
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    w, x, y, z = q
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def write_binary_stl(path: str, vertices: np.ndarray, facets: np.ndarray) -> None:
    tris = vertices[facets]
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True) + 1e-300
    with open(path, "wb") as fh:
        fh.write(b"\0" * 80)
        fh.write(struct.pack("<I", len(facets)))
        for n, t in zip(normals.astype("<f4"), tris.astype("<f4")):
            fh.write(n.tobytes() + t.tobytes() + b"\0\0")


def main(argv: list[str]) -> int:
    params = json.loads(open(argv[1]).read())
    solid = rb.build(params)
    points, facets = solid.tessellate(LINEAR_DEFLECTION)
    vertices = np.array([[p.x, p.y, p.z] for p in points], dtype=float)
    facets = np.array(facets, dtype=np.int64)
    # FreeCAD tessellates face by face, duplicating vertices on shared edges.
    # Merge them so the noisy mesh stays watertight like a real scan.
    _, first, inverse = np.unique(np.round(vertices, 6), axis=0, return_index=True, return_inverse=True)
    vertices, facets = vertices[first], inverse.reshape(-1)[facets]
    facets = facets[(facets[:, 0] != facets[:, 1]) & (facets[:, 1] != facets[:, 2]) & (facets[:, 0] != facets[:, 2])]
    # The part sat on its base during scanning: drop the bottom face (z = 0).
    on_base = np.all(np.abs(vertices[facets][:, :, 2]) < 1e-6, axis=1)
    facets = facets[~on_base]
    # OCC may emit triangles in a different order on each run: canonicalize
    # (rotate each triangle to start at its smallest index, keeping winding,
    # then sort the rows) so the written file is byte-identical every time.
    shift = np.argmin(facets, axis=1)
    facets = np.array([np.roll(f, -k) for f, k in zip(facets, shift)])
    facets = facets[np.lexsort(facets.T[::-1])]

    rng = np.random.default_rng(SEED)
    noise = np.clip(rng.normal(scale=NOISE_SIGMA, size=vertices.shape), -NOISE_CLIP, NOISE_CLIP)
    rotation = random_rotation(rng)
    translation = rng.uniform(-150, 150, size=3)
    vertices = (vertices + noise) @ rotation.T + translation

    write_binary_stl(argv[2], vertices, facets)
    print(f"wrote {argv[2]}: {len(facets)} triangles, {len(vertices)} vertices")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
