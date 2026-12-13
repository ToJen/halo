"""Score the base model and the trained adapter on realizationbench final_eval: the competition's eval_command.

    python realizationbench/scripts/judge_eval.py --adapter <hub id or local dir>

Runs inside the public Halo 1.3.0 image with what it ships (torch, transformers, peft, jsonschema): it installs
nothing, needs no token, and downloads only the public base model (and the adapter when it is a Hub id). For each
model it generates once greedily and once per seed with sampling (temperature 0.7, top-p 0.95; seeds 0 1 2 by
default), in batches on one GPU, then scores every pass with the unchanged harness (`rb.eval --runtime file`).
Outputs go to --out (default /tmp/realizationbench-eval, outside the repository); the last line printed is a JSON
summary.

- base: --base at --base-revision (default Qwen/Qwen3-8B at the pinned commit), its own chat template with thinking
  off, the task's system prompt.
- tuned: the same base with the LoRA adapter merged in memory, and the chat template it was trained with
  (the adapter's chat_template.jinja; recipes/qwen3-nothink-system.jinja has the same bytes).
Headline metric: strict pass rate, the share of rows whose whole JSON object equals the gold object.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # realizationbench/
sys.path.insert(0, str(ROOT))

from rb.eval import main as score_main  # noqa: E402
from rb.eval import messages_for, render_prompt  # noqa: E402

BASE = "Qwen/Qwen3-8B"  # the submitted model's base; the earlier 0.6B runs pass --base / --base-revision
BASE_REVISION = "b968826d9c46dd6066d109eabc6255188de91218"
TEMPLATE_FILE = ROOT / "recipes" / "qwen3-nothink-system.jinja"
SPEC_PROMPT = ROOT / "prompts" / "system-optimized-v2.txt"  # base_spec: the base model told the full output format
HEADLINE = ("strict_pass_rate", "json_parse_rate", "schema_valid_rate", "validator_pass_rate")


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def adapter_template(adapter: str) -> str:
    """The chat template the adapter was trained with; must equal the repository's copy."""
    local = Path(adapter)
    if local.is_dir():
        path = local / "chat_template.jinja"
    else:
        from huggingface_hub import hf_hub_download

        path = Path(hf_hub_download(adapter, "chat_template.jinja"))
    text = path.read_text() if path.is_file() else TEMPLATE_FILE.read_text()
    if text != TEMPLATE_FILE.read_text():
        raise SystemExit(f"{adapter}: chat_template.jinja differs from {TEMPLATE_FILE.relative_to(ROOT.parent)}")
    return text


def load_model(adapter: str | None, device: str, base: str = BASE, revision: str = BASE_REVISION):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(base, revision=revision)
    model = AutoModelForCausalLM.from_pretrained(base, revision=revision, dtype=torch.bfloat16)
    if adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, adapter).merge_and_unload()
    tok.padding_side = "left"
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    return tok, model.to(device).eval()


def generate(tok, model, prompts: list[str], *, seed: int | None, batch_size: int, max_new_tokens: int,
             device: str) -> list[dict]:
    """Greedy when seed is None, else sampling at temperature 0.7 / top-p 0.95 seeded once per pass."""
    import torch

    eos = model.generation_config.eos_token_id
    eos_ids = set(eos if isinstance(eos, list) else [eos]) | {tok.eos_token_id}
    sample = seed is not None
    kwargs = ({"do_sample": True, "temperature": 0.7, "top_p": 0.95, "top_k": None} if sample else
              {"do_sample": False, "temperature": None, "top_p": None, "top_k": None})
    if sample:
        torch.manual_seed(seed)
    out: list[dict] = []
    for start in range(0, len(prompts), batch_size):
        chunk = prompts[start:start + batch_size]
        enc = tok(chunk, return_tensors="pt", padding=True, add_special_tokens=False).to(device)
        t0 = time.perf_counter()
        with torch.no_grad():
            gen = model.generate(**enc, max_new_tokens=max_new_tokens, eos_token_id=sorted(eos_ids),
                                 pad_token_id=tok.pad_token_id, **kwargs)
        per_row = (time.perf_counter() - t0) / len(chunk)
        width = enc["input_ids"].shape[1]
        for i in range(len(chunk)):
            ids = gen[i, width:].tolist()
            finish = "length"
            for j, token in enumerate(ids):
                if token in eos_ids:
                    ids, finish = ids[:j], "stop"
                    break
            out.append({"text": tok.decode(ids, skip_special_tokens=False), "finish_reason": finish,
                        "prompt_tokens": int(enc["attention_mask"][i].sum()), "output_tokens": len(ids),
                        "latency_s": per_row})
    return out


def score(data: Path, preds_path: Path, out_dir: Path, label: str) -> dict:
    code = score_main(["--data", str(data), "--runtime", "file", "--model", str(preds_path),
                       "--out", str(out_dir), "--label", label])
    if code != 0:
        raise SystemExit(f"scoring {preds_path} failed with exit code {code}")
    metrics = json.loads((out_dir / "summary.json").read_text())["metrics"]["raw"]
    return {k: metrics[k]["rate"] for k in HEADLINE} | {"entity_f1": metrics["entity_spans"]["f1"]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--adapter", required=True, help="trained LoRA adapter: Hugging Face repo id or local directory")
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "final_eval.jsonl")
    ap.add_argument("--base", default=BASE, help="base model the adapter was trained on (Hub id)")
    ap.add_argument("--base-revision", default=BASE_REVISION, help="Hub commit of --base")
    ap.add_argument("--seeds", type=int, nargs="*", default=[0, 1, 2], help="sampling seeds (one pass each)")
    ap.add_argument("--models", nargs="+", choices=["base", "base_spec", "tuned"], default=["base", "tuned"],
                    help="base_spec = the base model with prompts/system-optimized-v2.txt, which spells out the format")
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--max-new-tokens", type=int, default=384)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--limit", type=int, default=None, help="only the first N rows (smoke runs)")
    ap.add_argument("--out", type=Path, default=Path("/tmp/realizationbench-eval"))
    args = ap.parse_args(argv)

    rows = load_rows(args.data)[: args.limit]
    data = args.out / "data.jsonl"
    args.out.mkdir(parents=True, exist_ok=True)
    data.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    summary: dict = {"data": str(args.data.name), "rows": len(rows), "base": f"{args.base}@{args.base_revision}",
                     "adapter": args.adapter, "decoding": "greedy, then temperature 0.7 / top-p 0.95 per seed",
                     "seeds": args.seeds, "results": {}}
    for which in args.models:
        adapter = args.adapter if which == "tuned" else None
        template = adapter_template(args.adapter) if adapter else None
        tok, model = load_model(adapter, args.device, args.base, args.base_revision)
        system = SPEC_PROMPT.read_text().strip() if which == "base_spec" else None
        prompts = [render_prompt(tok, messages_for(r, system), template) for r in rows]
        passes = {"greedy": None} | {f"seed{s}": s for s in args.seeds}
        res = {}
        for name, seed in passes.items():
            gens = generate(tok, model, prompts, seed=seed, batch_size=args.batch_size,
                            max_new_tokens=args.max_new_tokens, device=args.device)
            preds = args.out / f"{which}-{name}.predictions.jsonl"
            preds.write_text("".join(json.dumps({"id": r["id"], **g}, ensure_ascii=False) + "\n"
                                     for r, g in zip(rows, gens)))
            res[name] = score(data, preds, args.out / f"{which}-{name}", f"judge_eval {which} {name}")
            print(f"{which:5s} {name:7s} strict {res[name]['strict_pass_rate']:.3f} "
                  f"validator {res[name]['validator_pass_rate']:.3f} entity_f1 {res[name]['entity_f1']:.3f}",
                  flush=True)
        sampled = [res[f"seed{s}"]["strict_pass_rate"] for s in args.seeds]
        if sampled:
            res["sampled_strict_mean"] = statistics.mean(sampled)
            res["sampled_strict_sd"] = statistics.stdev(sampled) if len(sampled) > 1 else 0.0
        summary["results"][which] = res
        del model
    (args.out / "judge_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
