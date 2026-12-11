#!/usr/bin/env bash
# run.command: retrain the submitted model with Halo and score it, from a clean checkout in the public Halo 1.3.0
# image on one GPU.
#
#   bash retrieval/scripts/reproduce.sh
#
# Installs nothing, needs no token, downloads only the public google/embeddinggemma-2 at a pinned revision, and writes
# only under $OUT (default /tmp/rr-reproduce, outside the repository) and the Hugging Face cache.
# 1. checks the frozen data against retrieval/data/FREEZE.json;
# 2. trains the recipe with Halo from this checkout (3 epochs, one checkpoint per epoch):
#    python scripts/training/embedding.py retrieval/recipes/embeddinggemma2-retrieval-lora.yaml \
#        --output_dir=$OUT/checkpoints --report_to=none
# 3. cleans the epoch-1 checkpoint (the epoch the submitted run selected on dev) with scripts/clean_export.py;
# 4. interpolates it with the base at alpha 0.5 (the value selected on dev data) with scripts/interpolate.py;
# 5. scores the base and the result on the frozen test split with scripts/judge_eval.py.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"   # Halo from this checkout
OUT="${OUT:-/tmp/rr-reproduce}"
RR=retrieval
RECIPE="$RR/recipes/embeddinggemma2-retrieval-lora.yaml"
BASE=google/embeddinggemma-2
REVISION=f9972ac22e696a105c482202646979e33e4b5a1e
[ ! -e "$OUT/checkpoints" ] || { echo "$OUT/checkpoints exists: set OUT to a new directory" >&2; exit 1; }
mkdir -p "$OUT"
T0=$(date +%s)

python - "$RR/data" <<'EOF'
import hashlib, json, pathlib, sys
root = pathlib.Path(sys.argv[1])
freeze = json.loads((root / "FREEZE.json").read_text())
bad = [f for f, h in freeze["files"].items() if hashlib.sha256((root / f).read_bytes()).hexdigest() != h]
if bad:
    sys.exit(f"data differs from FREEZE.json: {bad}")
print(f"data: {len(freeze['files'])} files match FREEZE.json")
EOF

PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True python scripts/training/embedding.py "$RECIPE" \
  --output_dir="$OUT/checkpoints" --report_to=none
T1=$(date +%s)

CKPT="$(python - "$OUT/checkpoints" <<'EOF'
import json, pathlib, sys
ckpts = sorted(pathlib.Path(sys.argv[1]).glob("checkpoint-*"), key=lambda p: int(p.name.rsplit("-", 1)[1]))
epoch = json.loads((ckpts[0] / "trainer_state.json").read_text())["epoch"]
if round(epoch, 6) != 1.0:
    sys.exit(f"{ckpts[0]} is epoch {epoch}, expected 1")
print(ckpts[0])
EOF
)"
echo "epoch-1 checkpoint: $CKPT"
python "$RR/scripts/clean_export.py" "$CKPT" "$OUT/export-epoch1" --base "$BASE" --dtype float32
python "$RR/scripts/interpolate.py" --trained "$OUT/export-epoch1" --out "$OUT/model" --alpha 0.5 \
  --base "$BASE" --revision "$REVISION"
T2=$(date +%s)

python "$RR/scripts/judge_eval.py" --model "$OUT/model" --out "$OUT/eval"
T3=$(date +%s)
echo "minutes: train $(( (T1 - T0) / 60 )).$(( (T1 - T0) % 60 * 10 / 60 )), export + interpolate" \
  "$(( (T2 - T1) / 60 )).$(( (T2 - T1) % 60 * 10 / 60 )), score $(( (T3 - T2) / 60 )).$(( (T3 - T2) % 60 * 10 / 60 ))," \
  "total $(( (T3 - T0) / 60 )).$(( (T3 - T0) % 60 * 10 / 60 ))"
