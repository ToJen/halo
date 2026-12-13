"""Rehearse run.command on Modal: `bash realizationbench/scripts/reproduce.sh` from a clean checkout inside the public
Halo 1.3.0 image on one H100, with nothing installed (the judges install nothing).

    git archive <commit> | tar -x -C <dir>
    CHECKOUT=<dir> modal run realizationbench/recipes/modal_reproduce.py
Writes realizationbench/results/reproduce/ (eval summaries, the run's trainer_state and run.log, console output).
"""

import os
from pathlib import Path

import modal

CHECKOUT = os.environ.get("CHECKOUT", "")
OUT = Path(__file__).resolve().parent.parent / "results" / "reproduce"

app = modal.App("realizationbench-reproduce")
image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .env({"HF_HOME": "/mnt/halo/hf", "TMPDIR": "/mnt/halo/tmp"})
)
if CHECKOUT:
    image = image.add_local_dir(CHECKOUT, "/repo")
volume = modal.Volume.from_name("halo-runs", create_if_missing=True, version=2)


@app.function(image=image, gpu="H100", volumes={"/mnt/halo": volume}, timeout=60 * 60)
def reproduce() -> dict:
    import subprocess
    import time

    Path("/mnt/halo/tmp").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    proc = subprocess.run(["bash", "realizationbench/scripts/reproduce.sh"], cwd="/repo", capture_output=True, text=True,
                          env={**os.environ, "OUT": "/tmp/realizationbench-run"})
    minutes = (time.time() - t0) / 60
    files = {}
    root = Path("/tmp/realizationbench-run")
    for p in sorted(root.rglob("*")) if root.is_dir() else []:
        rel = str(p.relative_to(root))
        if p.is_file() and (rel.startswith("eval/") and p.suffix in (".json", ".jsonl", ".md")
                            or p.name in ("trainer_state.json", "run.log", "adapter_config.json", "recipe.yaml")):
            files[rel] = p.read_text(errors="replace")
    volume.commit()
    return {"returncode": proc.returncode, "minutes": minutes, "stdout": proc.stdout[-30000:],
            "stderr": proc.stderr[-30000:], "files": files}


@app.local_entrypoint()
def main() -> None:
    if not CHECKOUT:
        raise SystemExit("set CHECKOUT")
    res = reproduce.remote()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in res["files"].items():
        (OUT / name).parent.mkdir(parents=True, exist_ok=True)
        (OUT / name).write_text(text)
    (OUT / "stdout.txt").write_text(res["stdout"])
    (OUT / "stderr.txt").write_text(res["stderr"])
    print(f"returncode {res['returncode']}, {res['minutes']:.1f} minutes")
    print(res["stdout"][-3000:])
    if res["returncode"] != 0:
        print(res["stderr"][-5000:])
        raise SystemExit(res["returncode"])
