"""Recover the edit decision list for a project directory."""

import argparse
import json
from pathlib import Path


def recover(project):
    metadata = json.loads((project / "video.json").read_text())
    raise NotImplementedError(
        f"Recover the {metadata['clip_count']} clips in {project / 'preview.mkv'}"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps({"clips": recover(args.project)}, indent=2) + "\n")


if __name__ == "__main__":
    main()
