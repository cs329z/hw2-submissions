#!/bin/bash
# Oracle: install the reference transcription of each score (notes, rests and
# lyrics exactly as engraved). The references are written by
# generation/scores.py from the same source that produced the LilyPond scores,
# so they are what a careful proofreader produces after correcting homr's
# output against the image (see the report for the per-score error list).
set -euo pipefail
for dir in /app/scores/*/; do
  name="$(basename "$dir")"
  cp "/solution/reference/$name.musicxml" "$dir/corrected.musicxml"
done
