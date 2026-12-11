"""Rehearse run.command on Modal: `bash retrieval/scripts/reproduce.sh` from a clean checkout inside the public Halo
1.3.0 image on one H100, with nothing installed, no token and an empty Hugging Face cache.

    git archive <commit> | tar -x -C <dir>
    CHECKOUT=<dir> modal run retrieval/scripts/modal_reproduce.py
Writes retrieval/results/reproduce/ (judge_eval summary, Halo's run.log and trainer_state, interpolation provenance,
console output).
"""

import os
from pathlib import Path

import modal

CHECKOUT = os.environ.get("CHECKOUT", "")
OUT = Path(__file__).resolve().parent.parent / "results" / "reproduce"

app = modal.App("rbx-reproduce-gemma")
image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .env({"HF_HOME": "/tmp/hf"})
)
if CHECKOUT:
    image = image.add_local_dir(CHECKOUT, "/repo")


# "H100!" pins the GPU type: a plain "H100" request may be served by an H200 (billed at the H100 rate).
@app.function(image=image, gpu="H100!", timeout=60 * 60)
def reproduce() -> dict:
    import subprocess
    import time

    gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                         capture_output=True, text=True).stdout.strip()
    t0 = time.time()
    proc = subprocess.run(["bash", "retrieval/scripts/reproduce.sh"], cwd="/repo", capture_output=True, text=True,
                          env={**os.environ, "OUT": "/tmp/rr-reproduce"})
    minutes = (time.time() - t0) / 60
    files = {}
    root = Path("/tmp/rr-reproduce")
    for p in sorted(root.rglob("*")) if root.is_dir() else []:
        rel = str(p.relative_to(root))
        if p.is_file() and (rel.startswith("eval/") and p.suffix == ".json" or p.name in ("run.log", "wise_ft.json")
                            or rel.startswith("checkpoints/checkpoint-") and p.name == "trainer_state.json"):
            files[rel] = p.read_text(errors="replace")
    return {"returncode": proc.returncode, "minutes": minutes, "gpu": gpu, "stdout": proc.stdout[-40000:],
            "stderr": proc.stderr[-40000:], "files": files}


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
    print(f"returncode {res['returncode']}, {res['minutes']:.1f} minutes on {res['gpu']}")
    print(res["stdout"][-3000:])
    if res["returncode"] != 0:
        print(res["stderr"][-5000:])
        raise SystemExit(res["returncode"])
