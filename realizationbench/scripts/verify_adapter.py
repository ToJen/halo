"""Check a trained LoRA adapter for text-only Qwen3 (Qwen3ForCausalLM) before anyone trusts or ships it.

    # 1. structure + base vs adapter on one TRAIN row (greedy, teacher-forced NLL, logit difference)
    uv run python scripts/verify_adapter.py compare --adapter <ckpt> --data data/sft/train.jsonl --row 0 \
        --require-lower-loss
    # 2. merge, asserting that every LoRA delta landed in the merged weights
    uv run python scripts/verify_adapter.py merge --adapter <ckpt> --out <merged-dir>

The base defaults to the adapter's own `base_model_name_or_path` and `revision` (adapter_config.json); --base and
--revision override them. Both commands print a JSON report and exit 1 when a check fails:

compare: the adapter injects LoRA into at least one module and into nothing but the targets in adapter_config
  (never lm_head / embed_tokens: Qwen3-0.6B ties them), its lora_B weights are not all zero, its logits differ from
  the base on the row, and with --require-lower-loss its teacher-forced NLL on the row's gold reply is below the
  base's. The prompt uses the adapter's chat_template.jinja when the checkpoint has one (the template it trained
  on), else --chat-template, else the tokenizer's own with enable_thinking=False.
merge: the number of LoRA modules equals the number of modules in adapter_model.safetensors, each merged weight
  equals base + its LoRA delta (computed in float32 before the merge), no delta is all zeros, no LoRA module or
  parameter is left, and the tied lm_head / embed_tokens pair is still tied. Then it saves the merged model (in
  --dtype), the tokenizer and chat template, and merge_report.json with the sha256 of every file written.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run from anywhere without installing

from rb.serialize import CHAT_TEMPLATE_KWARGS  # noqa: E402

TEXT_ONLY_CLASS = "Qwen3ForCausalLM"
TIED_MODULES = ("lm_head", "embed_tokens")


# --- pure checks (unit-tested with a toy model) --------------------------------

def adapter_module_names(keys: list[str]) -> set[str]:
    """Module paths that carry LoRA weights in an adapter state dict (PEFT key layout)."""
    names = set()
    for key in keys:
        for marker in (".lora_A.", ".lora_B."):
            if marker in key:
                names.add(key.split(marker)[0])
    return names


def strip_peft_prefix(name: str) -> str:
    for prefix in ("base_model.model.", "base_model."):
        if name.startswith(prefix):
            return name[len(prefix):]
    return name


def check_merge(originals: dict, deltas: dict, merged: dict, atol: float = 1e-5, rtol: float = 1e-4) -> dict[str, Any]:
    """Compare merged weights with base + delta per module. All three dicts are keyed by module path."""
    import torch

    applied, missing, zero, wrong = [], [], [], []
    for name, delta in deltas.items():
        if name not in merged:
            missing.append(name)
            continue
        if not torch.any(delta != 0):
            zero.append(name)
            continue
        expected = originals[name].float() + delta.float()
        if torch.allclose(merged[name].float(), expected, atol=atol, rtol=rtol) and not torch.equal(
            merged[name].float(), originals[name].float()
        ):
            applied.append(name)
        else:
            wrong.append(name)
    return {
        "lora_modules": len(deltas),
        "applied": len(applied),
        "zero_delta": sorted(zero),
        "not_applied": sorted(wrong),
        "missing_after_merge": sorted(missing),
        "ok": bool(deltas) and len(applied) == len(deltas),
    }


def lora_layers(model) -> dict[str, Any]:
    from peft.tuners.lora import LoraLayer

    return {name: m for name, m in model.named_modules() if isinstance(m, LoraLayer)}


def structure_checks(peft_model, adapter_cfg: dict[str, Any], expected_modules: set[str]) -> dict[str, Any]:
    layers = lora_layers(peft_model)
    names = {strip_peft_prefix(n) for n in layers}
    expected = {strip_peft_prefix(n) for n in expected_modules}
    targets = adapter_cfg.get("target_modules") or []
    targets = [targets] if isinstance(targets, str) else list(targets)
    leaf = {n.rsplit(".", 1)[-1] for n in names}
    trainable = sum(p.numel() for n, p in peft_model.named_parameters() if "lora_" in n)
    b_nonzero = sum(
        int(bool((m.lora_B[a].weight != 0).any())) for m in layers.values() for a in m.lora_B.keys()
    )
    report = {
        "lora_modules": len(layers),
        "modules_in_adapter_file": len(expected),
        "target_modules": sorted(targets),
        "lora_parameters": trainable,
        "lora_B_nonzero_modules": b_nonzero,
        "tied_modules_adapted": sorted(n for n in names if n.rsplit(".", 1)[-1] in TIED_MODULES),
        "modules_to_save": adapter_cfg.get("modules_to_save"),
    }
    problems = []
    if not layers:
        problems.append("no LoRA module was injected")
    if names != expected:
        problems.append(f"{len(names ^ expected)} module(s) differ between the model and adapter_model.safetensors")
    if targets and not leaf <= set(targets):
        problems.append(f"LoRA on modules outside target_modules: {sorted(leaf - set(targets))}")
    if report["tied_modules_adapted"] or report["modules_to_save"]:
        problems.append("LoRA or modules_to_save touches lm_head / embed_tokens (tied on Qwen3-0.6B)")
    if trainable == 0:
        problems.append("no LoRA parameters")
    if b_nonzero == 0:
        problems.append("every lora_B is zero: the adapter is a no-op (untrained or not loaded)")
    report["problems"] = problems
    return report


def compare_on_ids(peft_model, prompt_ids: list[int], target_ids: list[int], max_new_tokens: int,
                   eos_ids: set[int]) -> dict[str, Any]:
    """Greedy continuation, teacher-forced NLL of target_ids and the max |logit| difference, base vs adapter."""
    import torch
    import torch.nn.functional as F

    device = next(peft_model.parameters()).device
    full = torch.tensor([prompt_ids + target_ids], device=device)
    prompt = torch.tensor([prompt_ids], device=device)

    def run() -> tuple[list[int], float, torch.Tensor]:
        with torch.no_grad():
            logits = peft_model(input_ids=full).logits[0].float()
            nll = float("nan")
            if target_ids:
                pred = logits[len(prompt_ids) - 1 : -1]
                nll = F.cross_entropy(pred, full[0, len(prompt_ids):]).item()
            gen = peft_model.generate(input_ids=prompt, attention_mask=torch.ones_like(prompt),
                                      max_new_tokens=max_new_tokens, do_sample=False, temperature=None,
                                      top_p=None, top_k=None, eos_token_id=sorted(eos_ids) or None,
                                      pad_token_id=sorted(eos_ids)[0] if eos_ids else 0)
        out = gen[0, len(prompt_ids):].tolist()
        for i, t in enumerate(out):
            if t in eos_ids:
                out = out[:i]
                break
        return out, nll, logits

    with peft_model.disable_adapter():
        base_out, base_nll, base_logits = run()
    adapter_out, adapter_nll, adapter_logits = run()
    return {
        "base_tokens": base_out,
        "adapter_tokens": adapter_out,
        "base_nll": base_nll,
        "adapter_nll": adapter_nll,
        "max_abs_logit_diff": (adapter_logits - base_logits).abs().max().item(),
        "outputs_differ": base_out != adapter_out,
    }


# --- loading --------------------------------------------------------------------

def read_adapter_config(adapter: Path) -> dict[str, Any]:
    path = adapter / "adapter_config.json"
    if not path.is_file():
        raise SystemExit(f"{path} not found")
    return json.loads(path.read_text())


def adapter_keys(adapter: Path) -> list[str]:
    from safetensors import safe_open

    path = adapter / "adapter_model.safetensors"
    if not path.is_file():
        raise SystemExit(f"{path} not found")
    with safe_open(str(path), framework="pt") as f:
        return list(f.keys())


def load_base_and_adapter(args: argparse.Namespace, dtype):
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM

    adapter = Path(args.adapter)
    cfg = read_adapter_config(adapter)
    base = args.base or cfg.get("base_model_name_or_path")
    revision = args.revision or cfg.get("revision")
    if not base:
        raise SystemExit("no --base and adapter_config.json names no base_model_name_or_path")
    torch.manual_seed(0)
    model = AutoModelForCausalLM.from_pretrained(base, revision=revision, dtype=dtype)
    if type(model).__name__ != args.expect_class:
        raise SystemExit(f"base loads as {type(model).__name__}, expected {args.expect_class} (text-only)")
    peft_model = PeftModel.from_pretrained(model, str(adapter)).to(args.device).eval()
    return peft_model, cfg, base, revision


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_tied(model) -> bool:
    out, inp = model.get_output_embeddings(), model.get_input_embeddings()
    return out is not None and out.weight.data_ptr() == inp.weight.data_ptr()


# --- commands -------------------------------------------------------------------

def cmd_compare(args: argparse.Namespace) -> int:
    import torch
    from transformers import AutoTokenizer

    adapter = Path(args.adapter)
    peft_model, cfg, base, revision = load_base_and_adapter(args, torch.float32)
    report: dict[str, Any] = {"base": base, "revision": revision, "adapter": str(adapter)}
    report["structure"] = structure_checks(peft_model, cfg, adapter_module_names(adapter_keys(adapter)))

    tok_src = adapter if (adapter / "tokenizer_config.json").is_file() else base
    tok = AutoTokenizer.from_pretrained(tok_src, revision=None if tok_src == adapter else revision)
    template_path = adapter / "chat_template.jinja"
    template_path = template_path if template_path.is_file() else args.chat_template
    template = Path(template_path).read_text() if template_path else None
    rows = [json.loads(line) for line in Path(args.data).read_text().splitlines() if line.strip()]
    row = rows[args.row]
    messages = row["messages"] if "messages" in row else None
    if not messages or messages[-1]["role"] != "assistant":
        raise SystemExit("--data rows must be SFT records whose last message is the assistant reply")
    prompt = tok.apply_chat_template(messages[:-1], tokenize=False, add_generation_prompt=True,
                                     chat_template=template, **CHAT_TEMPLATE_KWARGS)
    full = tok.apply_chat_template(messages, tokenize=False, chat_template=template, **CHAT_TEMPLATE_KWARGS)
    if not full.startswith(prompt):
        raise SystemExit("the template's generation prompt is not a prefix of the rendered conversation")
    prompt_ids = tok.encode(prompt, add_special_tokens=False)
    full_ids = tok.encode(full, add_special_tokens=False)
    target_ids = full_ids[len(prompt_ids):]
    eos = peft_model.generation_config.eos_token_id
    eos_ids = set(eos if isinstance(eos, list) else [eos]) | {tok.eos_token_id}
    cmp = compare_on_ids(peft_model, prompt_ids, target_ids, args.max_new_tokens, eos_ids)
    gold = messages[-1]["content"]
    report["row"] = {"index": args.row, "template": str(template_path) if template_path else "tokenizer"}
    report["compare"] = {
        "base_text": tok.decode(cmp["base_tokens"], skip_special_tokens=False),
        "adapter_text": tok.decode(cmp["adapter_tokens"], skip_special_tokens=False),
        "adapter_equals_gold": tok.decode(cmp["adapter_tokens"], skip_special_tokens=False) == gold,
        "base_equals_gold": tok.decode(cmp["base_tokens"], skip_special_tokens=False) == gold,
        **{k: cmp[k] for k in ("base_nll", "adapter_nll", "max_abs_logit_diff", "outputs_differ")},
    }
    problems = list(report["structure"]["problems"])
    if cmp["max_abs_logit_diff"] == 0:
        problems.append("adapter logits equal the base's on the row")
    if args.require_lower_loss and not cmp["adapter_nll"] < cmp["base_nll"]:
        problems.append("adapter NLL on a TRAIN row is not below the base's")
    report["problems"] = problems
    report["ok"] = not problems
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else 1


def merge_and_check(peft_model) -> tuple[Any, dict[str, Any]]:
    """merge_and_unload with per-module verification; returns the merged model and the check report."""
    layers = lora_layers(peft_model)
    originals, deltas = {}, {}
    for name, layer in layers.items():
        key = strip_peft_prefix(name)
        originals[key] = layer.get_base_layer().weight.detach().float().clone()
        delta = None
        for adapter_name in layer.active_adapters:
            d = layer.get_delta_weight(adapter_name).detach().float()
            delta = d if delta is None else delta + d
        deltas[key] = delta
    merged = peft_model.merge_and_unload()
    modules = dict(merged.named_modules())
    merged_w = {k: modules[k].weight.detach().float() for k in deltas if k in modules}
    report = check_merge(originals, deltas, merged_w)
    leftover = [n for n, _ in merged.named_parameters() if "lora_" in n]
    report["leftover_lora_parameters"] = len(leftover)
    report["tied_after_merge"] = is_tied(merged)
    report["tie_word_embeddings"] = bool(getattr(merged.config, "tie_word_embeddings", False))
    if leftover:
        report["ok"] = False
    if report["tie_word_embeddings"] and not report["tied_after_merge"]:
        report["ok"] = False
    return merged, report


def cmd_merge(args: argparse.Namespace) -> int:
    import torch
    from transformers import AutoTokenizer

    adapter = Path(args.adapter)
    peft_model, cfg, base, revision = load_base_and_adapter(args, torch.float32)  # merge and check in fp32
    expected = adapter_module_names(adapter_keys(adapter))
    merged, report = merge_and_check(peft_model)
    report["modules_in_adapter_file"] = len(expected)
    if report["lora_modules"] != len(expected):
        report["ok"] = False
    report.update({"base": base, "revision": revision, "adapter": str(adapter), "dtype": args.dtype})
    if not report["ok"]:
        print(json.dumps(report, indent=2))
        print("merge check FAILED: nothing written", file=sys.stderr)
        return 1
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    merged.to(getattr(torch, args.dtype)).save_pretrained(out, safe_serialization=True)
    tok_src = adapter if (adapter / "tokenizer_config.json").is_file() else base
    AutoTokenizer.from_pretrained(tok_src, revision=None if tok_src == adapter else revision).save_pretrained(out)
    if (adapter / "chat_template.jinja").is_file():
        (out / "chat_template.jinja").write_text((adapter / "chat_template.jinja").read_text())
    report["files"] = {p.name: sha256_file(p) for p in sorted(out.iterdir()) if p.is_file()}
    (out / "merge_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("compare", "merge"):
        p = sub.add_parser(name)
        p.add_argument("--adapter", required=True, help="checkpoint dir with adapter_config.json + adapter_model.safetensors")
        p.add_argument("--base", default=None, help="default: adapter_config.json base_model_name_or_path")
        p.add_argument("--revision", default=None, help="default: adapter_config.json revision")
        p.add_argument("--device", default="cpu")
        p.add_argument("--expect-class", default=TEXT_ONLY_CLASS)
        if name == "compare":
            p.add_argument("--data", required=True, help="SFT JSONL ({'messages': [...]}), e.g. data/sft/train.jsonl")
            p.add_argument("--row", type=int, default=0)
            p.add_argument("--chat-template", default=None, help="used only if the checkpoint has no chat_template.jinja")
            p.add_argument("--max-new-tokens", type=int, default=384)
            p.add_argument("--require-lower-loss", action="store_true")
        else:
            p.add_argument("--out", required=True)
            p.add_argument("--dtype", default="bfloat16", choices=["bfloat16", "float16", "float32"])
    args = ap.parse_args(argv)
    return cmd_compare(args) if args.cmd == "compare" else cmd_merge(args)


if __name__ == "__main__":
    sys.exit(main())
