#!/bin/sh
# One entry point. Everything the harness needs is reached from here.
#
#   sh run.sh [input_dir] [output_dir] [work_dir]
#
# defaults: /input  /app/output  /app/work   (the execution contract)
#
# POSIX sh on purpose: the execution image ships `sh`, not necessarily `bash`.
# If a shell is unavailable altogether, `python3 main.py` does the same thing.
#
# Order is deliberate:
#   1. floor.py   -- writes a complete, openable, contract-complete baseline into
#                    output/.  If every later step dies, the case still has a deck.
#   2. compile.py -- the real engine.  It writes into work/stage only, so it can
#                    never half-overwrite what step 1 delivered.
#   3. merge.py   -- replaces a baseline file only when the engine's file passes a
#                    gate that reopens it (deck: zip, slide count, XML, rels;
#                    plan: every page has a claim and notes; evidence: every page
#                    has a locator).  Otherwise the baseline stays and the
#                    limitation is written into LIMITS.md and result.json.
#
# Exit code is 0 whenever output/result.json exists: a deck with a stated
# limitation is a delivery, not a crash.

HERE=$(cd "$(dirname "$0")" && pwd)
IN=${1:-/input}
OUT=${2:-/app/output}
WORK=${3:-/app/work}

PY=
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then PY=$candidate; break; fi
done
if [ -z "$PY" ]; then
  echo "run.sh: no python interpreter on PATH" >&2
  exit 3
fi

mkdir -p "$OUT" "$WORK" || exit 3
STAGE="$WORK/stage"
rm -rf "$STAGE"
mkdir -p "$STAGE"

echo "[1/3] baseline -> $OUT"
"$PY" "$HERE/resources/floor.py" --input "$IN" --out "$OUT" --work "$WORK" || \
  echo "run.sh: baseline failed, continuing to the engine anyway" >&2

echo "[2/3] engine -> $STAGE"
"$PY" "$HERE/resources/compile.py" --input "$IN" --out "$STAGE" --work "$WORK" || \
  echo "run.sh: engine failed, merge will keep the baseline" >&2

echo "[3/3] merge"
"$PY" "$HERE/resources/merge.py" --input "$IN" --out "$OUT" --stage "$STAGE" --work "$WORK" || \
  echo "run.sh: merge failed, output keeps the baseline" >&2

if [ -f "$OUT/result.json" ]; then
  exit 0
fi
echo "run.sh: no result.json produced" >&2
exit 3
