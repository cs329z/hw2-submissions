#!/bin/bash
# Regenerate the task assets for every score listed in params.txt:
#   environment/scores/<name>/score.png
#   environment/scores/<name>/homr_output.musicxml
#   environment/scores/<name>/homr_internals.json (homr's own segmentation + decoder probabilities)
#   environment/tools/templates/*.png              (omr-match templates)
#   generation/degrade/<name>.json (the jittered scanner parameters; NOT shipped)
#   tests/expected.json            (ground truth + homr baseline per score)
#   solution/reference/<name>.musicxml
#
#   bash generation/generate.sh [name ...]           regenerate (default: all)
#   PREVIEW=/abs/dir bash generation/generate.sh     render + degrade only (no homr,
#                                                    task untouched) -> dir/<name>.png
#   EXTRA="--scale 0.4" bash generation/generate.sh waltz   override params for a run
#   OUTDIR=/abs/dir bash generation/generate.sh      full run incl. homr, but write only to
#                                                    dir/<name>/ (task untouched)
set -euo pipefail
GEN="$(cd "$(dirname "$0")" && pwd)"
TASK="$(dirname "$GEN")"
BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT

docker build -q -t omr-correction-gen "$GEN" >/dev/null

NAMES=("$@")
if [ ${#NAMES[@]} -eq 0 ]; then
  NAMES=($(grep -v '^#' "$GEN/params.txt" | awk 'NF {print $1}'))
fi

if [ -n "${PREVIEW:-}${OUTDIR:-}" ]; then
  python3 "$GEN/scores.py" "$BUILD" --no-task
else
  python3 "$GEN/scores.py" "$BUILD"
fi

for NAME in "${NAMES[@]}"; do
  ARGS="$(awk -v n="$NAME" '$1 == n {$1 = ""; print}' "$GEN/params.txt") ${EXTRA:-}"
  docker run --rm -v "$GEN":/gen:ro -v "$BUILD":/b -w /b omr-correction-gen bash -c "
    set -euo pipefail
    lilypond -dcrop -dresolution=300 --png -o $NAME $NAME.ly >/dev/null 2>&1
    lilypond -dcrop -dresolution=300 --png -o ${NAME}_tagged ${NAME}_tagged.ly >/dev/null 2>&1
    cp /gen/scores.py /gen/detections.py /b/
    python /b/detections.py ${NAME}_tagged.cropped.png $NAME $NAME.symbols.json >/dev/null
    python /gen/degrade.py $NAME.cropped.png $NAME.png $ARGS > $NAME.degrade.json
    if [ -z '${PREVIEW:-}' ]; then
      mkdir -p homr_$NAME && cp $NAME.png homr_$NAME/score.png && cd homr_$NAME
      python /gen/homr_internals.py score.png > homr.log 2>&1 || { cat homr.log; exit 1; }
    fi
  "
  if [ -n "${PREVIEW:-}" ]; then
    mkdir -p "$PREVIEW" && cp "$BUILD/$NAME.png" "$PREVIEW/$NAME.png"
    echo "preview: $PREVIEW/$NAME.png   ($ARGS )"
  elif [ -n "${OUTDIR:-}" ]; then
    mkdir -p "$OUTDIR/$NAME"
    cp "$BUILD/homr_$NAME/score.png" "$OUTDIR/$NAME/score.png"
    cp "$BUILD/homr_$NAME/score.musicxml" "$OUTDIR/$NAME/homr_output.musicxml"
    cp "$BUILD/homr_$NAME/score.internals.json" "$OUTDIR/$NAME/homr_internals.json"
    echo "wrote $OUTDIR/$NAME   ($ARGS )"
  else
    OUT="$TASK/environment/scores/$NAME"
    mkdir -p "$OUT"
    cp "$BUILD/homr_$NAME/score.png" "$OUT/score.png"
    cp "$BUILD/homr_$NAME/score.musicxml" "$OUT/homr_output.musicxml"
    cp "$BUILD/homr_$NAME/score.internals.json" "$OUT/homr_internals.json"
    rm -f "$OUT/detections.json"
    mkdir -p "$GEN/degrade"
    cp "$BUILD/$NAME.degrade.json" "$GEN/degrade/$NAME.json"
    python3 "$TASK/tests/test_outputs.py" --record-baseline "$NAME"
    echo "regenerated $NAME   ($ARGS )"
  fi
done

# omr-match templates, cut from the clean renders of all scores
if [ -z "${PREVIEW:-}${OUTDIR:-}" ]; then
  SPECS=""
  for NAME in "${NAMES[@]}"; do SPECS="$SPECS $NAME:/b/$NAME.cropped.png:/b/$NAME.symbols.json"; done
  rm -rf "$TASK/environment/tools/templates"
  docker run --rm -v "$GEN":/gen:ro -v "$BUILD":/b -v "$TASK/environment/tools":/tools omr-correction-gen \
    python /gen/templates.py /tools/templates $SPECS
  docker run --rm -v "$GEN":/gen:ro -v "$TASK/environment/tools":/tools omr-correction-gen \
    python /gen/timesig_templates.py /tools/templates
fi
