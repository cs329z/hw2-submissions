# Implement hoiono: higher-order ionospheric delays of GPS signals

`/app` contains the start of `hoiono`, a Python package (numpy only) that
computes the ionospheric delays of GPS L1 and L2 signals along
receiver-satellite links, through a model ionosphere in the geomagnetic field.
Its specification is `/app/README.md`.

The command-line interface and the file readers and writers are done
(`hoiono/cli.py`, `hoiono/io.py`). The physics is not:
`hoiono/physics.py` raises `NotImplementedError`. The README specifies the
physical model (electron density, geomagnetic field, plasma, signal
polarization) and defines every output quantity, but it does not give the
propagation equations. Working out the correct physics and implementing it is
your job.

## Your task

Implement `hoiono/physics.py` so that

```
python -m hoiono run --links <links.csv> --model <model.json> --out out.csv
```

produces every output of README section 6 for **any** links file and model
file.

`data/example_links.csv` and `data/example_model.json` are an example
(a receiver in Graz, Austria), and `reference/example_stec.csv` gives the
correct slant TEC for those links. No reference is available for the delays
or the dual-frequency residuals.

Requirements:

- Keep the command-line interface and the output format (README section 7).
- Use numpy and the standard library only.
- Meet the accuracy and run-time requirements in the README's *Accuracy*
  section.

Your package will be run on other receivers (high, middle and low latitudes in
both hemispheres), satellites and model parameters, and every output column
will be compared with the exact values of the README's model.
