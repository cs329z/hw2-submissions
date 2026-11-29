# Read velocity–time curves off figures from the literature

`/app/charts/` contains 4 line-chart images (`chart_01.png` … `chart_04.png`). They are modelled on figures published in papers on shock experiments: each shows several measured curves of velocity against time. Your job is to read each curve's y value at a list of x positions.

You can only run shell commands and read their text output, so you cannot look at the images. Do this by analysing the image files with code.

## What the charts are like

These look like real published figures, not tidy test images:

- **Axis values are not given.** Work them out from the tick labels printed on each image. The edges of the plot frame do not necessarily fall on a tick. Axes are linear. An axis does not necessarily start at zero, and can start below zero.
- The curves are measured data, so some lines are slightly noisy. Report the centre of the line.
- Curves can lie on top of each other for long stretches (for example on a shared rising edge or plateau), cross, start late or stop early.
- Where one curve is drawn over another, the one underneath can be partly or wholly hidden. It is still there: along a hidden stretch it lies under the curve that covers it.
- Several curves in one chart can have the same colour and differ only in dash style (solid, dashed, dash-dot, dotted), or have similar colours. A dashed or dotted curve is still a continuous curve: where a listed x falls in a gap between dashes, report the value the curve has there.
- Inside the plot frame there may also be a legend, text labels, arrows, boxes and other annotations. None of these are curves.
- One image has two panels, each with its own axes.

`/app/charts.json` describes each chart, the way a figure caption would. For each chart it lists the `curves` to report. Each curve has:

- `name`: the name to use in your output;
- `line`: what the curve looks like (colour, dash style, and where needed a further hint to tell it apart);
- `x_values`: the x positions at which to read **that** curve. Each curve has its own list. The positions all come after that curve's own initial rise, inside the part of the plot where the curve is drawn, and away from its near-vertical parts;
- `panel` (only on the two-panel chart): which panel the curve is in.

A chart may also have `notes` with anything else to know about that image.

## What to produce

For every chart, write `/app/output/<chart id>.csv` (for example `/app/output/chart_01.csv`) with the header `series,x,y` and one row for each curve at each of its listed x values:

```
series,x,y
curve-one,1.25,0.482
curve-one,1.5,0.479
curve-two,1.25,0.266
```

The names and numbers in this example only show the format; they are not taken from any of the charts.

- `series` is the curve `name` from `charts.json`; `x` is one of that curve's `x_values`, copied as listed (it is how your row is matched to the position); `y` is the value of that curve at that x, in the units of the y-axis.
- Report every curve at every one of its listed x values exactly once.
- Rows for any other series name or any other x are ignored. A row whose x or y is not a number is ignored too, so the value it was meant to give counts as missing.

## How your answer is checked

Each chart is checked separately. A chart passes only if, for every curve and every listed x value, your y is within 2% of the y-axis range of the true value. The y-axis range is the span between the bottom and top edges of the plot frame (of that curve's panel). For example, on a y-axis whose frame runs from 0 to 500 your value must be within 10 of the truth.

The task is passed only if **all 4 charts pass**. There is no partial credit.

Python 3 with `numpy`, `scipy` and `Pillow` is installed. For reading text in images, the `tesseract` OCR program and the `pytesseract` Python package are also installed.
