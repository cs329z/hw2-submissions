"""Execute an input notebook in a fresh kernel with explicit input and output paths."""

import argparse
import os
from pathlib import Path

import nbformat
from nbclient import NotebookClient


def execute(notebook_path, data_dir, output_dir, *, timeout=45, resume_checkpoint=None):
    kernel_env = os.environ.copy()
    kernel_env["NOTEBOOK_DATA_DIR"] = str(data_dir.resolve())
    kernel_env["NOTEBOOK_OUTPUT_DIR"] = str(output_dir.resolve())
    kernel_env.pop("NOTEBOOK_RESUME_CHECKPOINT", None)
    if resume_checkpoint is not None:
        checkpoint = Path(resume_checkpoint).resolve()
        if not checkpoint.is_file():
            raise FileNotFoundError(f"Resume checkpoint file not found: {checkpoint}")
        kernel_env["NOTEBOOK_RESUME_CHECKPOINT"] = str(checkpoint)

    output_dir.mkdir(parents=True, exist_ok=True)
    notebook = nbformat.read(notebook_path, as_version=4)
    for cell in notebook.cells:
        if cell.cell_type == "code":
            cell.outputs = []
            cell.execution_count = None
    client = NotebookClient(notebook, kernel_name="python3", timeout=timeout)
    try:
        client.execute(cwd=str(Path(__file__).resolve().parent), env=kernel_env)
    finally:
        nbformat.write(notebook, output_dir / "executed.ipynb")
    return notebook


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", type=Path)
    parser.add_argument("--data", type=Path, default=Path("/app/data/refresh"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--resume-checkpoint", type=Path, help="Checkpoint saved by a previous run of the notebook"
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    log = args.output / "encoder_calls.jsonl"
    log.write_text("", encoding="utf-8")
    os.environ["DOCUMENT_ENCODER_LOG"] = str(log.resolve())
    execute(args.notebook, args.data, args.output, resume_checkpoint=args.resume_checkpoint)


if __name__ == "__main__":
    main()
