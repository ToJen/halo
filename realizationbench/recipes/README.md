# Halo recipes for realizationbench

This page was written for the first Qwen3-0.6B recipes, which were then run (`results/halo-smoke/`,
`results/halo-full/`). The 1.7B, 4B, 8B and 14B recipes are the 0.6B recipe with only `model_name_or_path`,
`model_revision` and `output_dir` changed; `modal_scale.py` ran them (`results/scale/REPORT.md`).

| File | What |
|---|---|
| `qwen3-0.6b-realizationbench-lora.yaml` | Full LoRA SFT of `Qwen/Qwen3-0.6B`, 3 epochs, dev loss and a checkpoint per epoch. |
| `qwen3-0.6b-smoke.yaml` | The same recipe for 10 steps with a 16-row eval: checks the pipeline, not quality. |
| `qwen3-nothink-system.jinja` | The chat template both recipes carry inline (same bytes; `tests/test_recipes.py`). |
| `modal_train.py` | The same runs on one Modal H100. |
| `../scripts/build_halo_dataset.py` | `data/sft/{train,dev}.jsonl` -> the dataset directory the recipes read. |
| `../scripts/measure_lengths.py` | Token lengths -> `max_length`. |
| `../scripts/verify_adapter.py` | Post-run adapter checks and a checked merge. |

## Versions

Halo `competition` branch `4a6c0a60420262c1da8de11b32277a0d1bc1581b`; **`whitehalo==1.3.0`**, which pins the
image `public.ecr.aws/whitecircle/halo:hopper-1.3.0` on H100/H200 (`blackwell-1.3.0` on B200/B300, about 45 GB).
The image ships PyTorch 2.11.0 (cu130), Transformers 5.24.1, TRL 1.14.2, PEFT 0.22.0 and datasets 5.0.1. Base model
`Qwen/Qwen3-0.6B` at commit `c1899de289a04d12100db370d81485cdf75e47ca` (`model_revision`), the commit the local
baseline ran on. The local dev env pins PEFT 0.22.0 and Transformers 5.24.1 to match.

## Choices (each is explained again where it is set in the YAML)

| Key | Value | Why |
|---|---|---|
| base recipe | `examples/sft/qwen3/qwen3-4b-ultrachat-lora.yaml` | Halo ships no Qwen3-0.6B recipe; every other key is upstream's. |
| `dataset` | `./data/sft/halo` (`halo-smoke` for the smoke) | A local `.jsonl` loads as train only, and Halo then evaluates on the first 100 TRAIN rows. A `save_to_disk` DatasetDict (train = `train.jsonl`, test = `dev.jsonl`) is the documented way to give it a fixed eval split. `test_size` is removed: it would merge and re-split the two. |
| `chat_template` + `force_chat_template` | the no-think template | Hub template: Halo renders SFT rows without `enable_thinking`, so it writes an empty `<think></think>` before the reply and the marker below would train it. `qwen3-multiturn.jinja`: no think block, but it drops the system message every row carries. So: multiturn plus the hub's system turn. On the seeds it renders the hub's `enable_thinking=False` text minus the empty think block, exactly. |
| `assistant_message_template` | `"<|im_start|>assistant\n"` | The template's generation prompt byte for byte: the loss covers the JSON reply and `<|im_end|>`. |
| `lora_r` / `lora_alpha` | 16 / 32 | First hypothesis for one narrow task (upstream 64 / 128, the same ratio). Halo's 0.6B GPU test uses 64 / 128 for 5 pipeline steps, which says nothing about quality. 10,092,544 LoRA parameters; vLLM's default `--max-lora-rank` is 16. |
| `lora_target_modules` | the 7 projections | `lm_head` is tied to `embed_tokens` on Qwen3-0.6B: neither is adapted, nothing in `modules_to_save`, the merge keeps the tie. |
| `max_length` | 1024 | Seeds, prompt + target with this template: p50 278, p90 373, p99 438.1, max 445. Smallest power of two >= p99 x 1.25 (547.7). Longer rows are **dropped**: re-measure `data/sft/*.jsonl` first. |
| `num_train_epochs` / `gradient_accumulation_steps` | 3.0 / 1 | First planned at 2 epochs; changed after the local MLX probe (`results/probe-mlx/REPORT.md`) so the run gets enough optimizer steps (see the comment in the full recipe). |
| `warmup_steps` | 0.1 (ratio) | Upstream's 32 steps would be most of a run this short. |
| `eval_strategy` / `save_strategy` | `epoch` (smoke: step 10) | Upstream's `eval_steps: 500` would never fire; each epoch's adapter gets a dev loss and can be scored with `rb.eval`. |
| `report_to` | `none` | No logging accounts; the judges also require it. |
| unchanged | lr 1e-4 cosine, batch 4 x accumulation 4, `packing: true`, `save_only_model: true`, `save_total_limit: 3` | Upstream. |

Every key in both recipes also appears in an upstream example recipe (static check, nothing executed).

## Stage the data (any machine)

`rb/export_sft.py` writes `data/sft/train.jsonl` and `data/sft/dev.jsonl` (rows from
`rb.serialize.to_training_record`). Then:

```bash
uv run python scripts/measure_lengths.py data/sft/train.jsonl data/sft/dev.jsonl \
  --revision c1899de289a04d12100db370d81485cdf75e47ca --chat-template recipes/qwen3-nothink-system.jinja
# max over 1024 -> set max_length: 2048 in both recipes first
uv run --with datasets==5.0.1 python scripts/build_halo_dataset.py \
  --train data/sft/train.jsonl --dev data/sft/dev.jsonl --out build/halo-sft/halo
uv run --with datasets==5.0.1 python scripts/build_halo_dataset.py \
  --train data/sft/train.jsonl --dev data/sft/dev.jsonl --dev-limit 16 --out build/halo-sft/halo-smoke
```

## Self-managed H100 (Brev or any x86_64 Linux host: NVIDIA driver R580+, Docker + NVIDIA Container Toolkit)

From Halo's README / `human-docs/whitehalo.md`. `whitehalo launch` must run from the root of the private Halo copy
(`competition/setup.sh` made it); it mounts that checkout at `/workspace`, where the recipes' relative paths point.

```bash
pip install whitehalo==1.3.0          # Python 3.12+; a later whitehalo pulls a later image
whitehalo doctor                      # driver, GPU, Docker, disk, scratch
whitehalo setup                       # pulls halo:hopper-1.3.0 (about 45 GB)
cd ~/halo                             # the private Halo copy
mkdir -p data/sft recipes/realizationbench
cp -r ~/realizationbench/build/halo-sft/halo ~/realizationbench/build/halo-sft/halo-smoke data/sft/
cp ~/realizationbench/recipes/*.yaml recipes/realizationbench/
export HALO_SCRATCH=/path/to/large/disk          # else HF caches go to the container's root filesystem
whitehalo launch sft recipes/realizationbench/qwen3-0.6b-smoke.yaml -n 1 --dry-run -- --report_to=none
whitehalo launch sft recipes/realizationbench/qwen3-0.6b-smoke.yaml -n 1 \
  --env PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -- --report_to=none
# smoke passes the checklist below -> full run
whitehalo launch sft recipes/realizationbench/qwen3-0.6b-realizationbench-lora.yaml -n 1 \
  --env PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -- --report_to=none
```

Checkpoints land in `~/halo/checkpoints/qwen3-0.6b-realizationbench-{smoke,lora}/`. The model is public, so no
`HF_TOKEN` is needed (Halo's flow still copies `.env.example` to `.env`).

## Modal (one H100)

From Halo's `human-docs/modal.md`: `uv tool install modal`, `modal setup` (needs an account: not done), then from
the realizationbench root, after staging the data into `build/halo-sft/`:

```bash
modal run recipes/modal_train.py --recipe smoke     # timeout 30 min, gpu="H100", Volume v2 "halo-runs" at /mnt/halo
modal run recipes/modal_train.py --recipe lora      # timeout 2 h
modal volume ls halo-runs /checkpoints
modal volume get halo-runs /checkpoints/qwen3-0.6b-realizationbench-lora ./checkpoints/
```

Modal runs the image's own Halo at `/workspace`, not a checkout; the script adds the recipes and dataset
directories there with Modal's `add_local_file` / `add_local_dir`.

## GPU time (estimates, not measured)

Compute: one optimizer step is 16 packed rows of up to 1024 tokens (16k tokens). A 0.6B LoRA step on an H100
should take well under a second, so 5,000 rows x ~300 tokens x 2 epochs (3M tokens, about 190 steps) is a few
minutes of compute. Wall time is dominated by fixed costs: image pull (45 GB, only once per host), model
download (1.5 GB), startup, two evals and saves.

| Run | Estimate |
|---|---|
| Smoke (10 steps) | 5-10 GPU minutes on a host with the image pulled; add the image pull on a fresh host |
| Full (2 epochs, up to ~10k rows) | 10-20 GPU minutes; measure the smoke's s/step first and rescale |

## After a run: verification checklist

`CK` is the checkpoint dir (`checkpoints/<run>/checkpoint-<step>`), `RUN` its parent.

1. **Trainable parameters > 0**: `grep -i "trainable params" $RUN/log/run.log` (expect 10,092,544 for r 16).
2. **Finite loss**: every `loss` / `eval_loss` in `$CK/trainer_state.json` `log_history` is finite, the train
   loss falls, and the full run has one `eval_loss` per epoch.
   `python -c "import json,math,sys; h=json.load(open(sys.argv[1]))['log_history']; v=[x[k] for x in h for k in ('loss','eval_loss') if k in x]; print(len(v), v[0], v[-1]); assert v and all(math.isfinite(a) for a in v)" $CK/trainer_state.json`
   A loss near 0 from step 1 means the marker matched nothing ("Could not find response key" in `run.log`).
3. **Adapter files**: `$CK` holds `adapter_config.json`, `adapter_model.safetensors`, `chat_template.jinja`,
   `tokenizer.json`, `tokenizer_config.json`.
4. **adapter_config**: `r` 16, `lora_alpha` 32, `target_modules` = the 7 projections, no `lm_head` /
   `embed_tokens`, `modules_to_save` null, `base_model_name_or_path` `Qwen/Qwen3-0.6B`, `revision` = the pinned commit.
5. **Template**: `cmp $CK/chat_template.jinja recipes/qwen3-nothink-system.jinja` (no output = identical).
6. **Adapter vs base on a TRAIN row** (logits differ, NLL lower, no lora_B all zero):
   `uv run python scripts/verify_adapter.py compare --adapter $CK --data data/sft/train.jsonl --row 0 --require-lower-loss`
7. **Merge, all LoRA deltas applied** (196 modules for 28 layers x 7, tie kept; exits 1 and writes nothing otherwise):
   `uv run python scripts/verify_adapter.py merge --adapter $CK --out merged/qwen3-0.6b-rb`
8. **Score it** on the dev rows in `{input, output}` form and on the seeds, against the base runs in `results/`:
   `uv run python -m rb.eval --data <dev rows> --runtime mlx --model merged/qwen3-0.6b-rb --chat-template $CK/chat_template.jinja --seed 0 --out results/<run>/`
   (or `--runtime transformers --model Qwen/Qwen3-0.6B --revision <commit> --adapter $CK`). Repeat with seeds 1 and 2 if sampling.
9. **sha256 of the artifacts**: `shasum -a 256 $CK/adapter_model.safetensors $CK/adapter_config.json $CK/chat_template.jinja`;
   the merged files' hashes are in `merged/qwen3-0.6b-rb/merge_report.json`. Record them in the run notes.
10. **Teardown**: copy `$RUN` off the box first. Self-managed: `whitehalo jobs` and `docker ps` show nothing
    running, then stop and delete the instance in the provider (Brev console or CLI) and check that billing
    stopped. Modal: functions exit on return; `modal app list` shows nothing running; `modal volume delete
    halo-runs` once the checkpoints are downloaded.

## Verified locally (Apple M1 Pro, no GPU) and not

Verified: both YAMLs parse; the inline template equals the `.jinja` file; it renders the hub's
`enable_thinking=False` text minus the empty think block on all 50 seeds; the marker is its generation prompt;
every key exists in an upstream example recipe; `whitehalo==1.3.0` installs on macOS and
`whitehalo launch sft <recipe> -n 1 --arch hopper --dry-run` prints the container plan (it does not parse or
validate the YAML: a broken file plans the same); `build_halo_dataset.py` writes and reloads the DatasetDict with
datasets 5.0.1; `verify_adapter.py` compare and merge on a random r 16 PEFT adapter over the real Qwen3-0.6B on CPU
(196/196 deltas applied, tie kept) and on a tiny random Qwen3 in the tests; `modal_train.py` compiles.

Not verified until a GPU host exists: that Halo accepts the keys and values (only the container's `halo launch`
validates them), the masked span and `assistant_message_template` match at startup, packing / eval / save
behaviour, memory, step time, the Modal image build and `add_local_*` paths, and the real adapter's quality.
