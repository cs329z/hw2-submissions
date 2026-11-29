"""Command-line entry point: python -m hoiono run ..."""

import argparse

from hoiono import io, physics


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="hoiono")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="compute ionospheric delays for receiver-satellite links")
    run.add_argument("--links", required=True)
    run.add_argument("--model", required=True)
    run.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    links = io.read_links(args.links)
    model = io.read_model(args.model)
    rows = physics.compute(links, model)
    io.write_output(args.out, rows)
    print(f"wrote {len(rows)} links to {args.out}")
    return 0
