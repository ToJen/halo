"""Run a realizationbench recipe on one Modal H100 (Halo 1.3.0 image). DRAFT: never run.

Adapted from Halo's human-docs/modal.md ("SFT on one B200 with whitehalo"): the H100 row of its GPU table
(halo:hopper-1.3.0), a Volume v2 at /mnt/halo for caches and checkpoints, volume.commit() before returning, an
explicit timeout. Modal runs the IMAGE's Halo at /workspace, not a checkout, so the recipe and the dataset
directories are added under /workspace with Modal's Image.add_local_file / add_local_dir (Modal's API; Halo's docs
show only Hub datasets on Modal), where the recipe's relative paths expect them.

From the realizationbench root, after building build/halo-sft/{halo,halo-smoke} (recipes/README.md):
    modal run recipes/modal_train.py --recipe smoke
    modal run recipes/modal_train.py --recipe lora
    modal volume get halo-runs /checkpoints/qwen3-0.6b-realizationbench-lora ./checkpoints/
Qwen/Qwen3-0.6B is public, so no Hugging Face secret is attached.
"""

from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parent.parent
RECIPES = {
    "smoke": ("qwen3-0.6b-smoke.yaml", "qwen3-0.6b-realizationbench-smoke", 30 * 60),
    "lora": ("qwen3-0.6b-realizationbench-lora.yaml", "qwen3-0.6b-realizationbench-lora", 2 * 3600),
}

app = modal.App("realizationbench-halo-sft")

image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .run_commands("pip install --upgrade 'typing_extensions>=4.14' 'aiohttp>=3.12' 'whitehalo==1.3.0'")
    .env(
        {
            "PYTHONPATH": "/workspace",
            "CUDA_DEVICE_MAX_CONNECTIONS": "1",
            "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
            "HF_HOME": "/mnt/halo/hf",
            "HF_DATASETS_CACHE": "/mnt/halo/hf/datasets",
            "TMPDIR": "/mnt/halo/tmp",
            "HALO_DATA_ROOT": "/mnt/halo",
            "HALO_IN_CONTAINER": "1",
        }
    )
    .add_local_file(ROOT / "recipes" / RECIPES["smoke"][0], f"/workspace/recipes/realizationbench/{RECIPES['smoke'][0]}")
    .add_local_file(ROOT / "recipes" / RECIPES["lora"][0], f"/workspace/recipes/realizationbench/{RECIPES['lora'][0]}")
    .add_local_dir(ROOT / "build" / "halo-sft" / "halo", "/workspace/data/sft/halo")
    .add_local_dir(ROOT / "build" / "halo-sft" / "halo-smoke", "/workspace/data/sft/halo-smoke")
)

volume = modal.Volume.from_name("halo-runs", create_if_missing=True, version=2)


def _train(recipe: str) -> int:
    import os

    import whitehalo as wh

    config, run_name, _ = RECIPES[recipe]
    for subdir in ("hf", "hf/datasets", "tmp", "checkpoints"):
        (Path("/mnt/halo") / subdir).mkdir(parents=True, exist_ok=True)
    os.chdir("/workspace")
    result = wh.sft(
        wh.config_file(Path(f"recipes/realizationbench/{config}")),
        nproc=1,
        overrides=[
            wh.override("output_dir", f"/mnt/halo/checkpoints/{run_name}"),
            wh.override("report_to", "none"),
        ],
    )
    volume.commit()
    return result.returncode


@app.function(image=image, gpu="H100", volumes={"/mnt/halo": volume}, timeout=RECIPES["smoke"][2])
def train_smoke() -> int:
    return _train("smoke")


@app.function(image=image, gpu="H100", volumes={"/mnt/halo": volume}, timeout=RECIPES["lora"][2])
def train_lora() -> int:
    return _train("lora")


@app.local_entrypoint()
def main(recipe: str = "smoke") -> None:
    rc = {"smoke": train_smoke, "lora": train_lora}[recipe].remote()
    if rc != 0:
        raise SystemExit(rc)
