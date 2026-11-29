# Rebuild a motor-mount bracket from a 3D scan

We need to manufacture variants of an old motor-mount bracket, but its CAD files are lost. All we have is a 3D scan of a physical part: `/app/scan/bracket.stl` (binary STL, units are millimetres). Recover the design as a **parametric CAD model** in FreeCAD.

## The scan

- The scanned part sits in an **arbitrary position and orientation**: it is not aligned with the coordinate axes.
- The part rested on its base while it was scanned, so the **bottom face (`z = 0`) was not captured**: the mesh is open there. Every other surface was scanned.
- Every vertex carries scanner noise (standard deviation about 0.03 mm, never more than 0.08 mm), so single vertices are not reliable measurements.
- The designer used dimensions that are **multiples of 0.1 mm**.

## The design

Model the bracket in this frame: **X** along the plate length, **Y** along the plate width (front to back), **Z** up. The base plate occupies `[0, plate_length] × [0, plate_width] × [0, plate_thickness]`. The part is a single solid made of:

1. **Base plate**: a `plate_length × plate_width × plate_thickness` slab whose two **front** vertical corners (at `y = 0`) are rounded with radius `corner_radius`. The back corners are sharp.
2. **Flange**: a `plate_length × flange_thickness` wall along the **back** edge, spanning `y ∈ [plate_width − flange_thickness, plate_width]` and rising from `z = 0` to `z = flange_height`.
3. **Bearing bore**: a cylindrical hole of diameter `bore_diameter` straight through the flange along Y, centred at `x = plate_length / 2`, with its axis at height `z = bore_height`. Both ends of the bore have a 45° chamfer of size `bore_chamfer`: at each flange face the opening has diameter `bore_diameter + 2·bore_chamfer`, narrowing to `bore_diameter` at a depth of `bore_chamfer`.
   - **Four flange bolt holes**: cylindrical through-holes of diameter `flange_hole_diameter` straight through the flange along Y, on a circle of diameter `bolt_circle_diameter` concentric with the bore, at 45°, 135°, 225° and 315°. Their centres are at `x = plate_length / 2 ± bolt_circle_diameter / (2√2)` and `z = bore_height ± bolt_circle_diameter / (2√2)`.
4. **Two gusset ribs**: right-triangular ribs of thickness `rib_thickness` (along X) that brace the flange. Each fills the triangle in the YZ plane with corners at the flange front face on the plate top `(y = plate_width − flange_thickness, z = plate_thickness)`, `rib_length` in front of it along the plate top, and `rib_height` above it along the flange face. The outer face of each rib is `rib_inset` from its side of the plate, so the ribs span `x ∈ [rib_inset, rib_inset + rib_thickness]` and `x ∈ [plate_length − rib_inset − rib_thickness, plate_length − rib_inset]`.
5. **Four counterbored mounting holes**: vertical through-holes of diameter `hole_diameter`, each with a counterbore of diameter `cbore_diameter` and depth `cbore_depth` cut down from the plate top. Their centres are at `x ∈ {hole_inset, plate_length − hole_inset}` and `y ∈ {hole_inset, plate_width − flange_thickness − hole_inset}` (the back row is inset from the flange front face).
6. **Adjustment slot**: a vertical through-slot with rounded ends (a stadium shape). Its long axis runs along X, it is `slot_length` long tip to tip and `slot_width` wide, and it is centred at `x = plate_length / 2`, `y = (plate_width − flange_thickness) / 2`.

## What to deliver

1. **`/app/params.json`**: your measured value of every parameter, in millimetres, as a JSON object with exactly these keys:

   `plate_length`, `plate_width`, `plate_thickness`, `corner_radius`, `hole_diameter`, `cbore_diameter`, `cbore_depth`, `hole_inset`, `slot_length`, `slot_width`, `flange_height`, `flange_thickness`, `bore_diameter`, `bore_height`, `bore_chamfer`, `bolt_circle_diameter`, `flange_hole_diameter`, `rib_thickness`, `rib_inset`, `rib_length`, `rib_height`

2. **`/app/make_bracket.py`**: a parametric FreeCAD build script, run as

   ```bash
   python3 /app/make_bracket.py <params.json> <out.step>
   ```

   It must read the parameters from the given JSON file, build the bracket described above with FreeCAD, and export it as a STEP file. The installed version is FreeCAD 0.20.2, and `import FreeCAD, Part` works with plain `python3`. Always import `FreeCAD` before `Part` or `Mesh`, because importing them first crashes Python in this build. The output must be **one valid solid** in the frame above, built from exact geometric features (planes, cylinders and cones), with **at most 80 faces**. A meshed or faceted copy of the scan does not count. The script must not read the scan: it must work for **any** parameter set that follows the design rules above, including sizes different from the scanned part.

## How it will be checked

The verifier makes five checks, and your reward is the fraction you pass:

1. Every value in `/app/params.json` is within **±0.05 mm** of the true dimension.
2. Your script, run with the **true** parameters, produces a valid single solid with at most 80 faces whose geometry matches the design exactly (symmetric-difference volume against the reference at most 1 mm³).
3. to 5. The same geometric check for three **other** parameter sets that follow the same design rules (for example, a larger footprint, a bigger bearing and bolt circle, or a heavier plate).

Each script run has a 120-second limit.
