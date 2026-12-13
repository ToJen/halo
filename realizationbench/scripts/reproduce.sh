#!/usr/bin/env bash
# run.command: retrain the submitted adapter with Halo and score it, from a clean checkout in the public Halo 1.3.0
# image on one GPU (submitted model: Qwen3-8B LoRA on the v1.4 data).
#
#   bash realizationbench/scripts/reproduce.sh
#
# Installs nothing, needs no token, downloads only public Qwen/Qwen3-8B, writes only under $OUT (outside the repo).
# 1. builds the train/test DatasetDict the recipe reads from the committed JSONL, data/sft-v14 = v1.2 train + the
#    teacher paraphrases + the entity rewrites (scripts/build_halo_dataset.py);
# 2. copies the committed recipe, changing only its `dataset:` path to that folder (dataset is YAML-only in Halo);
# 3. trains with Halo: halo launch sft <recipe> -- --output_dir=$OUT/checkpoints --report_to=none --seed=42;
# 4. scores base and the last checkpoint on final_eval with scripts/judge_eval.py (greedy + seeds 0 1 2).
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT="${OUT:-/tmp/realizationbench-run}"
RB=realizationbench
RECIPE="$RB/recipes/qwen3-8b-realizationbench-lora.yaml"
SFT="$RB/data/sft-v14"
mkdir -p "$OUT"

python "$RB/scripts/build_halo_dataset.py" --train "$SFT/train.jsonl" --dev "$SFT/dev.jsonl" --out "$OUT/data/halo"

sed "s#^- ./data/sft/halo\$#- $OUT/data/halo#" "$RECIPE" > "$OUT/recipe.yaml"
grep -qx -- "- $OUT/data/halo" "$OUT/recipe.yaml" || { echo "dataset path not replaced in $RECIPE" >&2; exit 1; }
[ "$(diff "$RECIPE" "$OUT/recipe.yaml" | grep -c '^[<>]')" -eq 2 ] || { echo "recipe copy differs in more than the dataset line" >&2; exit 1; }

if command -v halo >/dev/null 2>&1; then HALO=(halo); else HALO=(python -m halo.cli); fi
PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True "${HALO[@]}" launch sft "$OUT/recipe.yaml" -- \
  --output_dir="$OUT/checkpoints" --report_to=none --seed=42

CKPT="$(ls -d "$OUT"/checkpoints/checkpoint-* | sort -t- -k2 -n | tail -1)"
echo "scoring $CKPT"
python "$RB/scripts/judge_eval.py" --adapter "$CKPT" --out "$OUT/eval"
