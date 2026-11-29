# Improve a sheet layout

A previous program arranged twelve flat parts in a square measuring 219.3 mm
on each side. Improve that layout so the same parts fit in a square of
**214.5 mm or less**, with at least **0.1 mm between every pair of parts**.

This is one fixed sheet-nesting job. The profiles are illustrative clips,
brackets and joining plates, rather than production CAD. You may use any
algorithm or adjust coordinates directly. Keep the code and coordinate edits you use so someone else can inspect
your approach.

## Files and tools

Everything starts in `/app`:

- `problem.json` contains the three polygon outlines, the twelve required
  instance IDs, units, clearance and scoring targets.
- `baseline.json` contains the previous valid arrangement. It is a starting
  solution, not an optimization algorithm.
- `solve.py` is an I/O starter that copies the baseline and earns zero reward.
  Replace its optimization step with your approach.
- `check_plan.py` reports validity, reward and full-credit status.
- `inspect_layout.py` reports all pairwise clearance violations, the closest
  pair, bounds and per-part details. It can also write an SVG.
- `geometry.py` and `variant_check.py` contain the public geometry and scoring
  rules. Python, NumPy, SciPy and Shapely are installed.

For example:

```bash
python /app/solve.py
python /app/check_plan.py /app/plan.json
python /app/inspect_layout.py /app/plan.json --svg /app/layout.svg
```

A valid partial improvement returns exit code 0 from the public diagnostic
commands. Read `full_credit` and `reward` to see whether it reaches the target.
An invalid or missing layout returns exit code 1.

## Placement rules

Include every required instance exactly once. For each instance, use its
corresponding polygon from `problem.json`. Translate and rotate it freely in
the plane; scaling, reflection and deformation are not allowed.

Each row specifies a counterclockwise rotation in **degrees about the local
polygon origin**, followed by translation `(x, y)` in millimetres. These are
not centre coordinates. All numbers must be finite. The material polygons
must stay at least 0.1 mm apart. Empty notches can interlock; bounding boxes
are not the material shapes. Geometry checks use a numerical tolerance of
1e-7 mm.

There is no fixed global origin. The checker measures the tight axis-aligned
square containing the arrangement:

`S = max(max_x - min_x, max_y - min_y)`

A global translation does not change S. Negative coordinates are allowed.

## Deliverables and budget

You have **30 minutes** for coding and search, on two CPU cores with 4 GiB RAM
and no GPU. Network access is available. No particular algorithm is required.

Write `/app/plan.json` as a JSON object with a `placements` array:

```json
{"placements": [{"id": "cable-clip-1", "x": 20.0, "y": 15.0, "theta_deg": 90.0}]}
```

The example shows one row; your answer needs all twelve. The file must be at
most 1,000,000 bytes. Keep `/app/solve.py` as your entry point and put supporting
implementation files in `/app/submission/`. The verifier saves your entry
point and source files alongside the layout and metrics. Keep a checkpoint
of your best valid plan while you work.

The final layout determines the reward. The verifier also checks that
`solve.py` exists; it does not rerun your program or require a general solver
API. Hard-coded coordinates are allowed if they satisfy the same geometry
rules. Source collection does not reveal private model reasoning.

## Scoring

For a valid complete arrangement, reward is:

`clip((219.3^2 - S^2) / (219.3^2 - 214.5^2), 0, 1)`

Full credit is reward 1, reached at S <= 214.5 mm within the stated numerical
tolerance. A valid but smaller improvement earns partial credit. A layout no
better than the baseline earns zero. Missing parts, duplicate or unknown IDs,
invalid numbers, overlap, or insufficient clearance make the whole answer
invalid and earn zero. A missing entry-point script also earns zero.

The full-credit target is achievable; it is not a claim of global optimality.
Better valid arrangements are accepted and their actual size is recorded.
The private verifier uses frozen input and rule copies, so editing the public
data or diagnostic scripts does not change grading.


## Completion over perfection

A valid saved submission takes priority over an unfinished search for a perfect
layout. You have 30 minutes. Keep a usable deliverable throughout the run.

1. Before exploring new algorithms, run the starter to create /app/plan.json.
   Check it with the public checker so a valid starting submission exists.
2. Update /app/solve.py and supporting files in /app/submission/ as you develop
   your approach. Save working code early rather than keeping everything in
   temporary commands. Make sure running your entry point preserves your best
   saved layout instead of replacing it with a worse one.
3. Keep /app/plan.json as your best verified checkpoint. Write experiments to
   separate candidate files. Check a candidate before promoting it, and replace
   the checkpoint only when the candidate is valid and has a higher reward.
   Keep a backup of the best valid plan. Never overwrite it with an unverified,
   invalid, or worse candidate.
4. About every five minutes, stop to check the saved plan and record its size
   and reward. If an approach repeatedly fails to improve it, simplify or switch
   strategies while preserving the checkpoint. A partial improvement is useful.
5. Reserve the final five minutes for completion. Stop starting long searches,
   verify the best checkpoint, ensure /app/plan.json and /app/solve.py exist,
   and save any supporting implementation in /app/submission/. Submit the best
   valid result even if it misses the full-credit target. Do not leave a better
   verified result stranded in a temporary file.
