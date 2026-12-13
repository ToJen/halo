"""Rehearse the judges' eval_command on Modal: a clean checkout inside the public Halo 1.3.0 image, one H100.

Nothing is installed in the image (the judges install nothing), the base model downloads from the public Hub, and the
adapter is mounted from a local directory until it is published. The checkout is `git archive` of a commit, so it
holds only tracked files.

    git archive <commit> | tar -x -C <dir>            # a clean checkout
    CHECKOUT=<dir> ADAPTER=<checkpoint dir> modal run realizationbench/recipes/modal_judge_eval.py
Results are written to realizationbench/results/judge-eval/.
"""

import os
from pathlib import Path

import modal

CHECKOUT = os.environ.get("CHECKOUT", "")
ADAPTER = os.environ.get("ADAPTER", "")  # a local directory, or a Hub id (then nothing is mounted)
EXTRA = os.environ.get("JUDGE_ARGS", "").split()  # more judge_eval.py arguments, e.g. "--models base_spec"
OUT = Path(__file__).resolve().parent.parent / "results" / os.environ.get("RESULTS", "judge-eval")

app = modal.App("realizationbench-judge-eval")
image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .env({"HF_HOME": "/mnt/halo/hf", "TMPDIR": "/mnt/halo/tmp"})
)
if CHECKOUT:
    image = image.add_local_dir(CHECKOUT, "/repo")
    if Path(ADAPTER).is_dir():
        image = image.add_local_dir(ADAPTER, "/adapter")
volume = modal.Volume.from_name("halo-runs", create_if_missing=True, version=2)


@app.function(image=image, gpu="H100", volumes={"/mnt/halo": volume}, timeout=60 * 60)
def judge(adapter: str, extra: list[str]) -> dict:
    import subprocess

    Path("/mnt/halo/tmp").mkdir(parents=True, exist_ok=True)
    cmd = ["python", "realizationbench/scripts/judge_eval.py", "--adapter", adapter, "--out", "/tmp/realizationbench-eval", *extra]
    proc = subprocess.run(cmd, cwd="/repo", capture_output=True, text=True)
    files = {}
    root = Path("/tmp/realizationbench-eval")
    if root.is_dir():
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.suffix in (".json", ".jsonl", ".md"):
                files[str(p.relative_to(root))] = p.read_text()
    volume.commit()
    return {"returncode": proc.returncode, "stdout": proc.stdout[-20000:], "stderr": proc.stderr[-20000:], "files": files}


@app.local_entrypoint()
def main() -> None:
    if not (CHECKOUT and ADAPTER):
        raise SystemExit("set CHECKOUT and ADAPTER")
    res = judge.remote("/adapter" if Path(ADAPTER).is_dir() else ADAPTER, EXTRA)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in res["files"].items():
        (OUT / name).parent.mkdir(parents=True, exist_ok=True)
        (OUT / name).write_text(text)
    (OUT / "stdout.txt").write_text(res["stdout"])
    (OUT / "stderr.txt").write_text(res["stderr"])
    print(res["stdout"][-3000:])
    if res["returncode"] != 0:
        print(res["stderr"][-3000:])
        raise SystemExit(res["returncode"])
