# Recover the task dependencies from a project plan diagram

The planning file for our office move was lost. What survives is the diagram that was exported
from it: `/app/plan/plan.png`.

In the diagram every box is a task, labelled with its code (`T01` to `T46`) and its name. An arrow
from task A to task B means that A must be finished before B can start, so A is a direct
prerequisite of B. `/app/plan/tasks.csv` lists the 46 task codes and names.

## What to deliver

Write `/app/output/prerequisites.csv` with the header `task,prerequisites` and one row for each of
the 46 tasks. In the second column give the codes of that task's direct prerequisites, separated
by single spaces, in any order. Leave it empty for a task that has no arrow pointing at it.

Example rows (not from this plan):

```
task,prerequisites
T01,
T02,T05 T11
```

Only arrows drawn in the diagram count: list direct prerequisites, not the prerequisites of
prerequisites.

A row is correct when it names exactly the tasks whose arrows point at that task. The task is
complete only when all 46 rows are correct.

## Tools

Python 3.12 is installed with numpy, pandas, scipy, Pillow, OpenCV (`cv2`), scikit-image,
networkx, matplotlib and `pytesseract`; the `tesseract` OCR program is installed too.
