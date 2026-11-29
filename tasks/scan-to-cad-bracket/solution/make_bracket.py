"""Oracle build script for scan-to-cad-bracket (identical copy of tests/reference_bracket.py).

Builds the motor-mount bracket from a parameter dict, following exactly the
design rules stated in instruction.md. Used to:
  * generate environment/scan/bracket.stl (see build_scan.py),
  * build the verifier's reference solids (verify.py),
  * serve as the oracle's make_bracket.py (solution/solve.sh).

Usage (same contract the agent must implement):
    python3 reference_bracket.py <params.json> <out.step>

Coordinate frame: X along plate_length, Y along plate_width (front -> back,
flange at the back), Z up. The plate occupies [0, L] x [0, W] x [0, T].
"""

from __future__ import annotations

import json
import math
import sys

import FreeCAD
import Part

V = FreeCAD.Vector

PARAM_NAMES = [
    "plate_length",
    "plate_width",
    "plate_thickness",
    "corner_radius",
    "hole_diameter",
    "cbore_diameter",
    "cbore_depth",
    "hole_inset",
    "slot_length",
    "slot_width",
    "flange_height",
    "flange_thickness",
    "bore_diameter",
    "bore_height",
    "bore_chamfer",
    "bolt_circle_diameter",
    "flange_hole_diameter",
    "rib_thickness",
    "rib_inset",
    "rib_length",
    "rib_height",
]


def _plate(L: float, W: float, T: float, r: float) -> Part.Shape:
    """Base plate with the two FRONT vertical corners (y = 0) rounded."""
    edges = [
        Part.LineSegment(V(r, 0, 0), V(L - r, 0, 0)).toShape(),
        Part.Arc(Part.Circle(V(L - r, r, 0), V(0, 0, 1), r), -1.5707963267948966, 0).toShape(),
        Part.LineSegment(V(L, r, 0), V(L, W, 0)).toShape(),
        Part.LineSegment(V(L, W, 0), V(0, W, 0)).toShape(),
        Part.LineSegment(V(0, W, 0), V(0, r, 0)).toShape(),
        Part.Arc(Part.Circle(V(r, r, 0), V(0, 0, 1), r), 3.141592653589793, 4.71238898038469).toShape(),
    ]
    face =Part.Face(Part.Wire(Part.__sortEdges__(edges)))
    return face.extrude(V(0, 0, T))


def _slot(cx: float, cy: float, length: float, width: float, z0: float, h: float) -> Part.Shape:
    """Obround (stadium) prism, long axis along X, overall length tip to tip."""
    r = width / 2
    half = length / 2 - r
    body = Part.makeBox(2 * half, width, h, V(cx - half, cy - r, z0))
    left = Part.makeCylinder(r, h, V(cx - half, cy, z0))
    right = Part.makeCylinder(r, h, V(cx + half, cy, z0))
    return body.fuse([left, right]).removeSplitter()


def build(p: dict) -> Part.Shape:
    L, W, T = p["plate_length"], p["plate_width"], p["plate_thickness"]
    Ft, H = p["flange_thickness"], p["flange_height"]
    front_of_flange = W - Ft

    solid = _plate(L, W, T, p["corner_radius"])

    # Flange: full plate length, at the back edge, from z = 0 to z = flange_height.
    solid = solid.fuse(Part.makeBox(L, Ft, H, V(0, front_of_flange, 0)))

    # Two triangular gusset ribs in the YZ plane, against the flange front face
    # and the plate top, outer faces rib_inset from the plate's side edges.
    tri = Part.Face(
        Part.makePolygon(
            [
                V(0, front_of_flange, T),
                V(0, front_of_flange - p["rib_length"], T),
                V(0, front_of_flange, T + p["rib_height"]),
                V(0, front_of_flange, T),
            ]
        )
    )
    rt, ri = p["rib_thickness"], p["rib_inset"]
    for x0 in (ri, L - ri - rt):
        rib = tri.extrude(V(rt, 0, 0))
        rib.translate(V(x0, 0, 0))
        solid = solid.fuse(rib)

    # Bearing bore through the flange along Y, centred in X, axis at bore_height,
    # with a 45-degree chamfer of size bore_chamfer on both ends.
    bx, bz, br, c = L / 2, p["bore_height"], p["bore_diameter"] / 2, p["bore_chamfer"]
    bore = Part.makeCylinder(br, Ft + 2, V(bx, front_of_flange - 1, bz), V(0, 1, 0))
    e = 1.0  # extend the cones outside the part so no faces coincide
    front_cone = Part.makeCone(br + c + e, br, c + e, V(bx, front_of_flange - e, bz), V(0, 1, 0))
    back_cone = Part.makeCone(br + c + e, br, c + e, V(bx, W + e, bz), V(0, -1, 0))
    solid = solid.cut(bore.fuse([front_cone, back_cone]))

    # Four flange bolt holes through the flange along Y, on a circle of diameter
    # bolt_circle_diameter concentric with the bore, at 45, 135, 225, 315 degrees.
    off = p["bolt_circle_diameter"] / 2 / math.sqrt(2)
    for dx in (-off, off):
        for dz in (-off, off):
            hole = Part.makeCylinder(
                p["flange_hole_diameter"] / 2, Ft + 2, V(bx + dx, front_of_flange - 1, bz + dz), V(0, 1, 0)
            )
            solid = solid.cut(hole)

    # Four counterbored holes from the plate top. Front row inset from the front
    # edge; back row inset from the flange front face; both inset from the sides.
    a = p["hole_inset"]
    for x in (a, L - a):
        for y in (a, front_of_flange - a):
            thru = Part.makeCylinder(p["hole_diameter"] / 2, T + 2, V(x, y, -1))
            cb = Part.makeCylinder(
                p["cbore_diameter"] / 2, p["cbore_depth"] + 1, V(x, y, T - p["cbore_depth"])
            )
            solid = solid.cut(thru.fuse(cb))

    # Through slot, centred in X and centred in Y on the exposed plate (front edge
    # to flange front face).
    solid = solid.cut(_slot(L / 2, front_of_flange / 2, p["slot_length"], p["slot_width"], -1, T + 2))

    solid = solid.removeSplitter()
    if len(solid.Solids) != 1 or not solid.isValid():
        raise RuntimeError("reference construction produced an invalid solid")
    return solid.Solids[0]


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    params = json.loads(open(argv[1]).read())
    build(params).exportStep(argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
