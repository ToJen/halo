"""Batch text generation on Modal with vLLM (offline LLM.chat), for the retrieval benchmark (RR).

Models (all Apache-2.0, revisions pinned):
  gemma  google/gemma-4-26B-A4B-it          writes documents
  qwen   Qwen/Qwen3-30B-A3B-Instruct-2507   writes queries
  gptoss openai/gpt-oss-20b                 verifies documents and queries

Weights are cached in the Modal Volume "rbx-hf-cache". Run from a folder that is not under .claude/:
  RBX_MODEL=download modal run gen/modal_gen.py::download_all
  RBX_MODEL=gemma modal run gen/modal_gen.py --model gemma --infile modal_io/x.in.jsonl --outfile modal_io/x.out.jsonl

Input JSONL rows: {"id", "messages": [...], "max_tokens", "temperature", "top_p", "seed"}.
Output JSONL rows: {"id", "text", "finish_reason", "n_prompt_tokens", "n_output_tokens"}.
"""

import json
import os
import time

import modal

MODELS = {
    "gemma": {"repo": "google/gemma-4-26B-A4B-it", "rev": "4d7ae4984b7db7de8f8457170b3f1a419ee76d52",
              "max_len": 4096, "kwargs": {}},
    "qwen": {"repo": "Qwen/Qwen3-30B-A3B-Instruct-2507", "rev": "0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe",
             "max_len": 4096, "kwargs": {}},
    "gptoss": {"repo": "openai/gpt-oss-20b", "rev": "6cee5e81ee83917806bbde320786a8fb61efebee",
               "max_len": 6144, "kwargs": {}},
}
VLLM_IMAGE = os.environ.get("RBX_VLLM_IMAGE", "vllm/vllm-openai:v0.35.0")

app = modal.App("rbx-gen-" + os.environ.get("RBX_MODEL", "x"))
volume = modal.Volume.from_name("rbx-hf-cache", create_if_missing=True, version=2)
image = (
    modal.Image.from_registry(VLLM_IMAGE)
    .entrypoint([])
    # the image ships python3 (3.14) but no `python`; Modal needs one to detect the version
    .dockerfile_commands(["RUN ln -sf $(which python3) /usr/local/bin/python"])
    .env({"HF_HOME": "/cache/hf", "VLLM_CACHE_ROOT": "/cache/vllm", "TOKENIZERS_PARALLELISM": "false"})
)
cpu_image = modal.Image.debian_slim(python_version="3.12").pip_install("huggingface_hub[hf_xet]>=0.34").env(
    {"HF_HOME": "/cache/hf"})


@app.function(image=cpu_image, volumes={"/cache": volume}, timeout=3600, cpu=4, memory=8192)
def download(key: str) -> str:
    from huggingface_hub import snapshot_download

    m = MODELS[key]
    t = time.time()
    p = snapshot_download(m["repo"], revision=m["rev"], allow_patterns=["*.json", "*.safetensors", "*.jinja",
                                                                         "tokenizer*", "*.model", "*.txt"])
    volume.commit()
    return f"{key} {p} {time.time() - t:.0f}s"


@app.local_entrypoint()
def download_all():
    for r in download.map(list(MODELS)):
        print(r)


def _run(key: str, rows: list[dict]) -> list[dict]:
    from vllm import LLM, SamplingParams

    m = MODELS[key]
    t0 = time.time()
    llm = LLM(model=m["repo"], revision=m["rev"], max_model_len=m["max_len"], gpu_memory_utilization=0.90,
              trust_remote_code=False, seed=0, **m["kwargs"])
    t1 = time.time()
    convs = [r["messages"] for r in rows]
    params = [SamplingParams(max_tokens=r.get("max_tokens", 400), temperature=r.get("temperature", 0.8),
                             top_p=r.get("top_p", 0.95), seed=r.get("seed", 0)) for r in rows]
    default = {"gptoss": {"reasoning_effort": "low"}, "gemma": {"enable_thinking": False}}.get(key, {})
    # rows may override chat_template_kwargs (e.g. a medium-effort verification pass); one llm.chat per setting
    buckets = {}
    for i, r in enumerate(rows):
        buckets.setdefault(json.dumps(r.get("chat_template_kwargs", default), sort_keys=True), []).append(i)
    outs = [None] * len(rows)
    for kws, idx in buckets.items():
        res_b = llm.chat([convs[i] for i in idx], [params[i] for i in idx], use_tqdm=True,
                         chat_template_kwargs=json.loads(kws))
        for i, o in zip(idx, res_b):
            outs[i] = o
    t2 = time.time()
    res = []
    for r, o in zip(rows, outs):
        c = o.outputs[0]
        res.append({"id": r["id"], "text": c.text, "finish_reason": c.finish_reason,
                    "n_prompt_tokens": len(o.prompt_token_ids or []), "n_output_tokens": len(c.token_ids)})
    print(f"[rbx] {key}: load {t1 - t0:.0f}s, generate {t2 - t1:.0f}s for {len(rows)} rows, "
          f"{sum(x['n_output_tokens'] for x in res)} output tokens")
    return res


@app.function(image=image, gpu="H100!", volumes={"/cache": volume}, timeout=2 * 3600)
def generate(key: str, rows: list[dict]) -> list[dict]:
    return _run(key, rows)


@app.local_entrypoint()
def main(model: str, infile: str, outfile: str):
    rows = [json.loads(line) for line in open(infile)]
    t = time.time()
    res = generate.remote(model, rows)
    with open(outfile, "w") as f:
        for r in res:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"[rbx] wrote {len(res)} rows to {outfile} in {time.time() - t:.0f}s wall")
