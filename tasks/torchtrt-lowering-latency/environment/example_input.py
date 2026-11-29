"""Representative input for the public model in /app/model.py."""

from model import inputs


example = inputs(
    seed=20261119,
    batch_size=2,
    heads=3,
    query_length=5,
    source_length=7,
    head_dim=8,
    value_dim=6,
    mask_kind="none",
)
args = example.args
