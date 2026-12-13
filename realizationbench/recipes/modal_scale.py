"""Scale-up run on Modal: train the v1.2 data on a larger Qwen3 with Halo, pick the epoch on dev, then score final_eval.

One H100 per model, the public Halo 1.3.0 image, nothing installed. Each model runs the same steps as
scripts/reproduce.sh (build the DatasetDict, copy the recipe changing only its dataset line, `halo launch sft` with
seed 42), then:
  1. every epoch checkpoint is scored on dev (tuned, greedy) with scripts/judge_eval.py;
  2. the checkpoint with the best dev strict pass (ties: higher validator pass, then the later epoch) is kept;
  3. that checkpoint and its base are scored on final_eval, greedy and seeds 0 1 2.
The adapter is written to the halo-runs Volume under scale-20261208/<model>/ and the eval files come back here.

    modal run realizationbench/recipes/modal_scale.py --models 1.7b,4b
    modal run realizationbench/recipes/modal_scale.py --models 4b --sft data/sft-v13 --tag -v13   # another SFT export
Results land in realizationbench/results/scale/<model><tag>/.
"""

from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parent.parent  # realizationbench/
OUT = ROOT / "results" / "scale"
MODELS = {
    "1.7b": ("qwen3-1.7b-realizationbench-lora.yaml", "Qwen/Qwen3-1.7B", "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"),
    "4b": ("qwen3-4b-realizationbench-lora.yaml", "Qwen/Qwen3-4B", "1cfa9a7208912126459214e8b04321603b3df60c"),
    "8b": ("qwen3-8b-realizationbench-lora.yaml", "Qwen/Qwen3-8B", "b968826d9c46dd6066d109eabc6255188de91218"),
    "14b": ("qwen3-14b-realizationbench-lora.yaml", "Qwen/Qwen3-14B", "40c069824f4251a91eefaf281ebe4c544efd3e18"),
}
IGNORE = ["checkpoints", "merged", "build", "results", "release", ".venv", "tests", "data/raw_teacher", "**/__pycache__"]

app = modal.App("realizationbench-scale")
image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .env({"HF_HOME": "/mnt/halo/hf", "TMPDIR": "/mnt/halo/tmp", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"})
    .add_local_dir(ROOT, "/repo/realizationbench", ignore=IGNORE)
)
volume = modal.Volume.from_name("halo-runs", create_if_missing=True, version=2)


@app.function(image=image, gpu="H100", volumes={"/mnt/halo": volume}, timeout=2 * 3600)
def scale(model: str, sft: str = "data/sft", tag: str = "") -> dict:
    import json
    import os
    import shutil
    import subprocess
    import time

    recipe_name, base, revision = MODELS[model]
    rb = Path("/repo/realizationbench")
    work = Path(f"/tmp/scale-{model}{tag}")
    keep = Path(f"/mnt/halo/scale-20261208/{model}{tag}")
    Path("/mnt/halo/tmp").mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    log: list[str] = []

    def run(cmd: list[str]) -> None:
        t0 = time.time()
        proc = subprocess.run(cmd, cwd="/repo", capture_output=True, text=True)
        log.append(f"$ {' '.join(cmd)}  ({(time.time() - t0) / 60:.1f} min, rc {proc.returncode})\n"
                   f"{proc.stdout[-6000:]}\n{proc.stderr[-6000:]}")
        if proc.returncode != 0:
            raise RuntimeError(f"{cmd[:3]} failed with rc {proc.returncode}:\n{proc.stderr[-4000:]}")

    t_start = time.time()
    run(["python", f"{rb}/scripts/build_halo_dataset.py", "--train", f"{rb}/{sft}/train.jsonl",
         "--dev", f"{rb}/{sft}/dev.jsonl", "--out", f"{work}/data/halo"])
    recipe = (rb / "recipes" / recipe_name).read_text()
    assert recipe.count("\n- ./data/sft/halo\n") == 1
    (work / "recipe.yaml").write_text(recipe.replace("\n- ./data/sft/halo\n", f"\n- {work}/data/halo\n"))
    t_train = time.time()
    run(["halo", "launch", "sft", f"{work}/recipe.yaml", "--", f"--output_dir={work}/checkpoints",
         "--report_to=none", "--seed=42"])
    train_minutes = (time.time() - t_train) / 60

    ckpts = sorted((work / "checkpoints").glob("checkpoint-*"), key=lambda p: int(p.name.split("-")[1]))
    dev: dict[str, dict] = {}
    for ck in ckpts:
        out = work / "dev" / ck.name
        run(["python", f"{rb}/scripts/judge_eval.py", "--adapter", str(ck), "--base", base, "--base-revision", revision,
             "--data", f"{rb}/data/dev.jsonl", "--models", "tuned", "--seeds", "--out", str(out)])
        dev[ck.name] = json.loads((out / "judge_summary.json").read_text())["results"]["tuned"]["greedy"]
    order = {ck.name: i for i, ck in enumerate(ckpts)}
    best = max(dev, key=lambda n: (dev[n]["strict_pass_rate"], dev[n]["validator_pass_rate"], order[n]))

    final_out = work / "final"
    run(["python", f"{rb}/scripts/judge_eval.py", "--adapter", str(work / "checkpoints" / best), "--base", base,
         "--base-revision", revision, "--out", str(final_out)])

    if keep.exists():
        shutil.rmtree(keep)
    keep.mkdir(parents=True)
    shutil.copytree(work / "checkpoints" / best, keep / best,
                    ignore=shutil.ignore_patterns("optimizer.pt", "scheduler.pt", "rng_state*.pth"))
    volume.commit()

    files: dict[str, str] = {}
    for sub in ("dev", "final"):
        for p in sorted((work / sub).rglob("*")):
            if p.is_file() and p.suffix in (".json", ".jsonl", ".md"):
                files[f"{sub}/{p.relative_to(work / sub)}"] = p.read_text()
    last = ckpts[-1]
    for name in ("trainer_state.json", "adapter_config.json"):
        if (last / name).is_file():
            files[f"train/{name}"] = (last / name).read_text()
    files["train/recipe.yaml"] = (work / "recipe.yaml").read_text()
    return {"model": model, "sft": sft, "tag": tag, "best": best, "dev": dev, "train_minutes": train_minutes,
            "total_minutes": (time.time() - t_start) / 60, "files": files, "log": "\n".join(log)[-60000:]}


@app.local_entrypoint()
def main(models: str = "1.7b,4b", sft: str = "data/sft", tag: str = "") -> None:
    import json
    import os

    names = [m.strip() for m in models.split(",") if m.strip()]
    home = os.path.expanduser("~")
    for res in scale.map(names, kwargs={"sft": sft, "tag": tag}, return_exceptions=True):
        if isinstance(res, Exception):
            print(f"FAILED: {res}")
            continue
        dest = OUT / f"{res['model']}{res['tag']}"
        dest.mkdir(parents=True, exist_ok=True)
        for name, text in res.pop("files").items():
            (dest / name).parent.mkdir(parents=True, exist_ok=True)
            (dest / name).write_text(text.replace(home, "~"))
        (dest / "run.log").write_text(res.pop("log").replace(home, "~"))
        (dest / "summary.json").write_text(json.dumps(res, indent=2) + "\n")
        final = json.loads((dest / "final" / "judge_summary.json").read_text())["results"]
        print(f"{res['model']}: best {res['best']} (dev strict {res['dev'][res['best']]['strict_pass_rate']:.3f}), "
              f"train {res['train_minutes']:.1f} min; final_eval tuned greedy "
              f"{final['tuned']['greedy']['strict_pass_rate']:.3f}, sampled mean {final['tuned']['sampled_strict_mean']:.3f}; "
              f"base greedy {final['base']['greedy']['strict_pass_rate']:.3f}", flush=True)
