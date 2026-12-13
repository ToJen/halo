"""Serve the RealizationBench model for the demo page: one GPU on Modal that scales to zero when idle.

The static Hugging Face Space (demo/space/index.html) is the page people open; its browser code sends each capture
here. Two parts:

- `web`, a CPU-only endpoint (one container), is what the page calls. It answers /health, CORS preflight, bad input
  and refused requests itself, so none of them starts or keeps the GPU. It calls the GPU only for allowed requests.
- `Demo`, one L40S that scales to zero after 5 idle minutes, loads the base model with the LoRA adapter (unmerged,
  so one request can also ask the base model by turning the adapter off), answers greedily with the same prompt and
  chat template as the eval, and runs the repository's validator on the reply.

    modal deploy realizationbench/demo/modal_serve.py

POST <url>/predict  body {"capture": {...}, "compare_base": false}
The page is public, so there is no key to hide; cost is bounded instead. The limits below live in a modal.Dict, so a
restart or redeploy does not reset them: per address (the connecting address Modal reports, not a header the caller
can set; only a salted hash is stored), model requests per UTC day, and GPU time per UTC day (each GPU container
books its whole life, idle window included, when it stops; a running one counts as it goes). On top of that: one GPU
container at most, and the workspace's $0 spend limit (credits only).
"""

from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parent.parent  # realizationbench/
# The served model: set from results/scale/ (the dev-picked checkpoint) or a published Hub adapter.
BASE = "Qwen/Qwen3-8B"
REVISION = "b968826d9c46dd6066d109eabc6255188de91218"
ADAPTER = "/mnt/halo/scale-20261208/8b-v14/checkpoint-786"  # the submitted adapter (results/scale/8b-v14)
MAX_NEW_TOKENS = 384
PER_ADDRESS = (12, 600)  # at most 12 requests per address per 10 minutes
PER_DAY = 600  # and 600 model requests a day in all
GPU_SECONDS_PER_DAY = 2 * 3600  # and 2 hours of GPU container time a day, idle windows included
IDLE = 300  # GPU idle window (seconds) before it scales to zero
GPU_TIMEOUT = 600
ORIGINS = r"https://([a-z0-9-]+\.static\.hf\.space|huggingface\.co)"

app = modal.App("realizationbench-demo")
image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("torch==2.15.0", "transformers==5.27.0", "peft==0.22.0", "accelerate", "jsonschema",
                 "fastapi[standard]==0.165.2")
    .env({"HF_HOME": "/mnt/halo/hf"})
    .add_local_dir(ROOT / "rb", "/app/rb", ignore=["**/__pycache__"])
    .add_local_dir(ROOT / "schema", "/app/schema")
    .add_local_file(ROOT / "recipes" / "qwen3-nothink-system.jinja", "/app/recipes/qwen3-nothink-system.jinja")
)
web_image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("jsonschema", "fastapi[standard]==0.165.2")
    .add_local_dir(ROOT / "rb", "/app/rb", ignore=["**/__pycache__"])
    .add_local_dir(ROOT / "schema", "/app/schema")
)
volume = modal.Volume.from_name("halo-runs", create_if_missing=True, version=2)
limits = modal.Dict.from_name("realizationbench-demo-limits", create_if_missing=True)


def utc_day(t: float) -> str:
    import time

    return time.strftime("%Y-%m-%d", time.gmtime(t))


def book_gpu(seconds: float, t: float) -> None:
    key = f"gpu_seconds:{utc_day(t)}"
    limits[key] = limits.get(key, 0.0) + max(0.0, seconds)


@app.cls(image=image, gpu="L40S", volumes={"/mnt/halo": volume}, scaledown_window=IDLE, max_containers=1,
         timeout=GPU_TIMEOUT)
class Demo:
    @modal.enter()
    def load(self) -> None:
        import sys
        import threading
        import time

        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.started = time.time()
        stale = limits.get("gpu_session")  # a container that stopped without booking its time
        if stale:
            book_gpu(stale["last"] + IDLE - stale["start"], stale["last"])
        limits["gpu_session"] = {"start": self.started, "last": self.started}

        sys.path.insert(0, "/app")
        self.tok = AutoTokenizer.from_pretrained(BASE, revision=REVISION)
        base = AutoModelForCausalLM.from_pretrained(BASE, revision=REVISION, dtype=torch.bfloat16).to("cuda")
        self.model = PeftModel.from_pretrained(base, ADAPTER).eval()
        self.template = Path("/app/recipes/qwen3-nothink-system.jinja").read_text()
        eos = self.model.generation_config.eos_token_id
        self.eos = sorted(set(eos if isinstance(eos, list) else [eos]) | {self.tok.eos_token_id})
        self.lock = threading.Lock()

    @modal.exit()
    def close(self) -> None:
        import time

        now = time.time()
        book_gpu(now - self.started, now)
        limits.pop("gpu_session", None)

    def answer(self, capture: dict, tuned: bool) -> dict:
        import contextlib
        import time

        import torch
        from rb.serialize import CHAT_TEMPLATE_KWARGS, build_messages, parse_output
        from rb.validate import validate_output

        prompt = self.tok.apply_chat_template(build_messages(capture), tokenize=False, add_generation_prompt=True,
                                              chat_template=self.template if tuned else None, **CHAT_TEMPLATE_KWARGS)
        enc = self.tok(prompt, return_tensors="pt", add_special_tokens=False).to("cuda")
        t0 = time.perf_counter()
        with self.lock, torch.no_grad(), (contextlib.nullcontext() if tuned else self.model.disable_adapter()):
            gen = self.model.generate(**enc, max_new_tokens=MAX_NEW_TOKENS, do_sample=False, temperature=None,
                                      top_p=None, top_k=None, eos_token_id=self.eos, pad_token_id=self.tok.eos_token_id)
        ids = gen[0, enc["input_ids"].shape[1]:].tolist()
        ids = ids[: next((i for i, t in enumerate(ids) if t in self.eos), len(ids))]
        text = self.tok.decode(ids, skip_special_tokens=False)
        out = {"text": text, "seconds": round(time.perf_counter() - t0, 2), "tokens": len(ids),
               "parsed": None, "valid": False, "issues": []}
        try:
            out["parsed"] = parse_output(text)
        except ValueError as e:
            out["issues"] = [f"not a JSON object: {e}"[:300]]
            return out
        result = validate_output(capture, out["parsed"])
        out["valid"] = result.ok
        out["issues"] = [f"{i.code} at {i.path}: {i.detail}" for i in result.errors][:12]
        return out

    @modal.method()
    def predict(self, capture: dict, compare_base: bool) -> dict:
        import time

        res = {"model": f"{BASE} + LoRA ({Path(ADAPTER).name})", "tuned": self.answer(capture, tuned=True)}
        if compare_base:
            res["base"] = self.answer(capture, tuned=False)
        limits["gpu_session"] = {"start": self.started, "last": time.time()}
        return res


@app.function(image=web_image, max_containers=1, timeout=GPU_TIMEOUT)
@modal.concurrent(max_inputs=100)
@modal.asgi_app(label="realizationbench-demo-demo-web")  # the URL the page calls (the old Demo.web endpoint's)
def web():
    import hashlib
    import secrets
    import sys
    import threading
    import time

    from fastapi import FastAPI, HTTPException, Request
    from fastapi.middleware.cors import CORSMiddleware

    sys.path.insert(0, "/app")
    from rb.validate import validate_input

    lock = threading.Lock()  # one web container, so this makes each read-and-update of the counters atomic
    limits.put("salt", secrets.token_hex(16), skip_if_exists=True)
    salt = limits.get("salt")

    def gpu_seconds_today(now: float) -> float:
        session = limits.get("gpu_session")
        if session and now > session["last"] + IDLE + GPU_TIMEOUT:  # it stopped without booking its time
            book_gpu(session["last"] + IDLE - session["start"], session["last"])
            limits.pop("gpu_session", None)
            session = None
        spent = limits.get(f"gpu_seconds:{utc_day(now)}", 0.0)
        return spent + (now - session["start"] if session else 0.0)  # a running container counts so far

    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    api.add_middleware(CORSMiddleware, allow_origin_regex=ORIGINS, allow_methods=["GET", "POST"],
                       allow_headers=["content-type"])

    @api.get("/health")
    def health() -> dict:
        return {"ok": True, "base": BASE, "adapter": Path(ADAPTER).name}

    @api.post("/predict")
    def predict(body: dict, request: Request) -> dict:
        address = request.client.host if request.client else "?"
        key = "address:" + hashlib.sha256(f"{salt}:{address}".encode()).hexdigest()
        now = time.time()
        with lock:
            mine = [t for t in limits.get(key, []) if now - t < PER_ADDRESS[1]]
            if len(mine) >= PER_ADDRESS[0]:
                raise HTTPException(status_code=429, detail="Too many requests; try again in a few minutes.")
            limits[key] = mine + [now]
        capture = body.get("capture")
        if not isinstance(capture, dict):
            raise HTTPException(status_code=400, detail="capture must be an object")
        issues = validate_input(capture)
        if issues:
            raise HTTPException(status_code=400, detail=[f"{i.code} at {i.path}: {i.detail}" for i in issues])
        day = f"requests:{utc_day(now)}"
        with lock:
            count = limits.get(day, 0)
            if count >= PER_DAY or gpu_seconds_today(now) >= GPU_SECONDS_PER_DAY:
                raise HTTPException(status_code=429, detail="The demo has used its time for today; try again tomorrow.")
            limits[day] = count + 1
        return Demo().predict.remote(capture, bool(body.get("compare_base")))

    return api
