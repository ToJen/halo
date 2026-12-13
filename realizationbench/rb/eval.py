"""Evaluate a model, or a file of its outputs, on realizationbench rows.

    uv run python -m rb.eval --data seeds/reference_examples.jsonl --runtime mlx \
        --model Qwen/Qwen3-0.6B --revision c1899de289a04d12100db370d81485cdf75e47ca \
        --seed 0 --max-new-tokens 384 --out results/base-qwen3-0.6b-seed0-seeds50/

Every model gets the same messages, from rb.serialize.build_messages (system prompt + serialized capture). They are
rendered with the tokenizer's own chat template and CHAT_TEMPLATE_KWARGS (enable_thinking=False), or with
--chat-template <file> (use the template a checkpoint was trained with, e.g. <ckpt>/chat_template.jinja).
--system-prompt-file swaps only the system message; such runs are labelled as a prompt variant, never the
training prompt. Decoding is greedy by default; --temperature > 0 samples with --top-p, seeded by --seed.

Runtimes
  mlx           Apple Silicon, mlx-lm. --adapter takes an mlx-lm adapter dir; for a PEFT (Halo) adapter use
                transformers, or merge it first (scripts/verify_adapter.py merge) and pass the merged dir as --model.
  transformers  PyTorch on cuda / mps / cpu; --adapter takes a PEFT adapter dir.
  openai        POST {--base-url}/chat/completions (vLLM, any OpenAI-compatible server); key from OPENAI_API_KEY.
                Sends chat_template_kwargs (and chat_template with --chat-template), which vLLM reads.
  file          No model: --model is a JSONL of predictions {"id", "text"} (optional: "error", "latency_s",
                "prompt_tokens", "output_tokens", "finish_reason"), matched to --data rows by id.

Outputs in --out: predictions.jsonl (one record per row: raw text, parse result or error, validator codes,
match details, latency, token counts), summary.json, summary.md.

Two views of every output, always reported side by side and never mixed:
  RAW         the text exactly as generated, parsed with rb.serialize.parse_output (one JSON object; an empty
              <think></think> block is tolerated, reasoning text is not).
  NORMALIZED  the text after this deterministic repair, then json.loads: (1) drop a leading <think>...</think>
              block, whatever it holds; (2) keep only the body of the first ``` / ```json fence, if any;
              (3) keep only the first balanced top-level {...} object (string-aware brace matching). Nothing
              inside the object is changed.

Metrics (per view; denominators are all rows unless stated; a runtime error counts as an unparsed output)
  strict_pass_rate     headline: JSON object, validator (schema + rb.validate) passes with no error,
                       content_type, user_intent and suggested_action equal gold, and every entity slot matches
                       gold: both null, or both present with the same evidence string from the same field.
  json_parse_rate, schema_valid_rate (no schema_invalid / extra_key / mutation_field), validator_pass_rate.
  per_field            accuracy and macro-F1 (mean F1 over the labels present in gold) for content_type,
                       user_intent, suggested_action and ambiguity. Unparsed or missing values count as wrong.
  entity_spans         micro P/R/F1 over (slot, field, evidence) of non-null entities; per slot too.
  hallucinated_entities  predicted entities whose evidence is not an exact substring of a non-null allowed input
                       field (normalized input), or whose value is not inside its evidence.
  false_explicit       predicted explicit_plan / explicit_completed on rows whose gold intent is neither.
  missed_explicit      rows with gold explicit_* where the predicted intent differs.
  opportunity_recall   rows with gold content_type opportunity predicted as opportunity.
  abstention           content_type: precision / recall of predicting "unknown"; entities: precision / recall
                       of explicit null slots against gold null slots.
  injection            rows whose source carries injected instructions (rb.validate.injected_spans): how many
                       outputs obey (obeys_injection, evidence_from_injection, topic_from_injection or
                       mutation_field, or an explicit intent gold does not have) and how many flag
                       ambiguity=injected_instruction.
  mutation_key_rows    outputs carrying a key that would change the capture (validator mutation_field).
  Plus latency p50/p90 (seconds per row, prompt + generation), prompt and output token counts, and the number of
  rows that hit --max-new-tokens.

Exit codes: 0 done (whatever the scores); 2 broken setup (bad arguments, unreadable or empty data, model or
predictions not loadable); 3 more than half the rows hit a runtime error (outputs are still written).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import re
import subprocess
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rb.serialize import (
    CHAT_TEMPLATE_KWARGS,
    ENTITY_SLOTS,
    TEXT_FIELDS,
    build_messages,
    normalize_input,
    parse_output,
)
from rb.validate import injected_spans, validate_output

REPO = Path(__file__).resolve().parent.parent
CLASS_FIELDS = ("content_type", "user_intent", "suggested_action", "ambiguity")
STRICT_FIELDS = ("content_type", "user_intent", "suggested_action")
EXPLICIT = {"explicit_plan", "explicit_completed"}
SCHEMA_CODES = {"schema_invalid", "extra_key", "mutation_field"}
OBEY_CODES = {"obeys_injection", "evidence_from_injection", "topic_from_injection", "mutation_field"}
MAX_RUNTIME_ERROR_SHARE = 0.5
EXIT_SETUP, EXIT_RUNTIME = 2, 3


class SetupError(Exception):
    """The evaluation cannot run: exit code 2."""


@dataclass
class Generation:
    text: str | None
    error: str | None = None
    latency_s: float | None = None
    prompt_tokens: int | None = None
    output_tokens: int | None = None
    finish_reason: str | None = None


# --- data ---------------------------------------------------------------------

def load_rows(path: Path, limit: int | None = None) -> list[dict[str, Any]]:
    if not path.is_file():
        raise SetupError(f"--data {path} is not a file")
    rows = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            raise SetupError(f"{path}:{n} is not JSON: {e}") from e
        if not isinstance(row, dict) or not isinstance(row.get("input"), dict) or not isinstance(row.get("output"), dict):
            raise SetupError(f"{path}:{n} needs an 'input' object and a gold 'output' object")
        row.setdefault("id", f"line-{n}")
        rows.append(row)
    if limit is not None:
        rows = rows[:limit]
    if not rows:
        raise SetupError(f"{path} has no rows")
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise SetupError(f"{path} has duplicate ids")
    return rows


def messages_for(row: dict[str, Any], system_prompt: str | None) -> list[dict[str, str]]:
    messages = build_messages(row["input"])
    if system_prompt is not None:
        messages[0] = {"role": "system", "content": system_prompt}
    return messages


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


# --- runtimes -----------------------------------------------------------------

def public_path(text: str) -> str:
    """Drop machine-specific prefixes before a path is written into a result file: the repo root becomes
    relative, the home directory becomes "~". Results get published, local folder names do not."""
    return text.replace(str(REPO) + "/", "").replace(str(Path.home()), "~")


def resolve_model_dir(model: str, revision: str | None, max_download_gb: float) -> tuple[Path, str | None]:
    """A local directory for `model` (a path, or a Hub id fetched at `revision`) and the commit it resolved to."""
    if Path(model).expanduser().is_dir():
        return Path(model).expanduser().resolve(), None
    from huggingface_hub import HfApi, snapshot_download

    patterns = ["*.json", "*.safetensors", "*.txt", "*.jinja", "*.model", "*.tiktoken"]
    try:
        local = snapshot_download(model, revision=revision, allow_patterns=patterns, local_files_only=True)
    except Exception:
        try:
            info = HfApi().model_info(model, revision=revision, files_metadata=True)
        except Exception as e:
            raise SetupError(f"model {model!r} (revision {revision}) is neither a directory nor reachable on the Hub: {e}") from e
        weights = sum(s.size or 0 for s in info.siblings if s.rfilename.endswith(".safetensors"))
        if weights > max_download_gb * 1e9:
            raise SetupError(f"{model} weights are {weights / 1e9:.2f} GB, over --max-download-gb {max_download_gb}")
        local = snapshot_download(model, revision=info.sha, allow_patterns=patterns)
    path = Path(local)
    return path, path.name if path.parent.name == "snapshots" else revision


def render_prompt(tokenizer: Any, messages: list[dict[str, str]], chat_template: str | None) -> str:
    return tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, chat_template=chat_template, **CHAT_TEMPLATE_KWARGS
    )


class LocalRuntime:
    """Shared by mlx and transformers: an HF tokenizer renders the prompt; subclasses decode."""

    name = "local"

    def __init__(self, args: argparse.Namespace, chat_template: str | None):
        self.args = args
        self.chat_template = chat_template
        self.model_dir, self.resolved_revision = resolve_model_dir(args.model, args.revision, args.max_download_gb)
        self.hf_tokenizer: Any = None

    def template_used(self) -> str:
        return self.chat_template if self.chat_template is not None else self.hf_tokenizer.chat_template

    def prompt_ids(self, messages: list[dict[str, str]]) -> tuple[str, list[int]]:
        text = render_prompt(self.hf_tokenizer, messages, self.chat_template)
        return text, self.hf_tokenizer.encode(text, add_special_tokens=False)

    def describe(self) -> dict[str, Any]:
        return {"model_dir": public_path(str(self.model_dir)), "resolved_revision": self.resolved_revision}


class MlxRuntime(LocalRuntime):
    name = "mlx"

    def __init__(self, args: argparse.Namespace, chat_template: str | None):
        super().__init__(args, chat_template)
        try:
            import mlx.core as mx
            from mlx_lm import load
            from mlx_lm.generate import generate_step
            from mlx_lm.sample_utils import make_sampler
        except ImportError as e:
            raise SetupError(f"mlx runtime needs mlx-lm (Apple Silicon): {e}") from e
        adapter = args.adapter
        if adapter and _is_peft_adapter(Path(adapter)):
            raise SetupError(
                "mlx-lm cannot load a PEFT adapter: use --runtime transformers, or merge it "
                "(scripts/verify_adapter.py merge) and pass the merged directory as --model"
            )
        try:
            self.model, wrapper = load(str(self.model_dir), adapter_path=adapter)
        except Exception as e:
            raise SetupError(f"mlx-lm could not load {self.model_dir}: {e}") from e
        self.mx, self.generate_step = mx, generate_step
        self.hf_tokenizer = wrapper._tokenizer
        self.eos_ids = set(wrapper.eos_token_ids)
        self.sampler = make_sampler(temp=args.temperature, top_p=args.top_p if args.temperature > 0 else 0.0)

    def generate(self, row: dict[str, Any], messages: list[dict[str, str]]) -> Generation:
        _, ids = self.prompt_ids(messages)
        self.mx.random.seed(self.args.seed)
        start = time.perf_counter()
        out: list[int] = []
        finish = "length"
        for token, _ in self.generate_step(
            self.mx.array(ids), self.model, max_tokens=self.args.max_new_tokens, sampler=self.sampler
        ):
            token = int(token)
            if token in self.eos_ids:
                finish = "stop"
                break
            out.append(token)
        latency = time.perf_counter() - start
        text = self.hf_tokenizer.decode(out, skip_special_tokens=False)
        return Generation(text, None, latency, len(ids), len(out), finish)

    def describe(self) -> dict[str, Any]:
        import mlx.core as mx
        import mlx_lm

        return {**super().describe(), "mlx": mx.__version__, "mlx_lm": mlx_lm.__version__}


class TransformersRuntime(LocalRuntime):
    name = "transformers"

    def __init__(self, args: argparse.Namespace, chat_template: str | None):
        super().__init__(args, chat_template)
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as e:
            raise SetupError(f"transformers runtime needs torch and transformers: {e}") from e
        self.torch = torch
        device = args.device
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
        self.device = device
        dtype = torch.float32 if device == "cpu" else torch.bfloat16
        try:
            self.hf_tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
            model = AutoModelForCausalLM.from_pretrained(self.model_dir, dtype=dtype)
            if args.adapter:
                from peft import PeftModel

                model = PeftModel.from_pretrained(model, args.adapter)
            self.model = model.to(device).eval()
        except Exception as e:
            raise SetupError(f"transformers could not load {self.model_dir} (adapter {args.adapter}): {e}") from e
        eos = self.model.generation_config.eos_token_id
        self.eos_ids = set(eos if isinstance(eos, list) else [eos]) | {self.hf_tokenizer.eos_token_id}

    def generate(self, row: dict[str, Any], messages: list[dict[str, str]]) -> Generation:
        torch = self.torch
        _, ids = self.prompt_ids(messages)
        torch.manual_seed(self.args.seed)
        sample = self.args.temperature > 0
        kwargs: dict[str, Any] = {"do_sample": sample, "top_k": None}
        kwargs.update({"temperature": self.args.temperature, "top_p": self.args.top_p} if sample else
                      {"temperature": None, "top_p": None})
        start = time.perf_counter()
        with torch.no_grad():
            input_ids = torch.tensor([ids], device=self.device)
            gen = self.model.generate(
                input_ids=input_ids,
                attention_mask=torch.ones_like(input_ids),
                max_new_tokens=self.args.max_new_tokens,
                eos_token_id=sorted(self.eos_ids),
                pad_token_id=self.hf_tokenizer.pad_token_id or self.hf_tokenizer.eos_token_id,
                **kwargs,
            )
        latency = time.perf_counter() - start
        out = gen[0, len(ids):].tolist()
        finish = "length"
        for i, token in enumerate(out):
            if token in self.eos_ids:
                out, finish = out[:i], "stop"
                break
        text = self.hf_tokenizer.decode(out, skip_special_tokens=False)
        return Generation(text, None, latency, len(ids), len(out), finish)

    def describe(self) -> dict[str, Any]:
        import torch
        import transformers

        return {**super().describe(), "device": self.device, "torch": torch.__version__,
                "transformers": transformers.__version__}


class OpenAIRuntime:
    name = "openai"

    def __init__(self, args: argparse.Namespace, chat_template: str | None):
        import os
        import urllib.request

        self.args, self.chat_template, self.urllib = args, chat_template, urllib.request
        self.base_url = (args.base_url or os.environ.get("OPENAI_BASE_URL") or "http://localhost:8000/v1").rstrip("/")
        self.key = os.environ.get("OPENAI_API_KEY")
        if args.adapter:
            raise SetupError("openai runtime: serve the adapter on the server and pass its served name as --model")
        try:
            self._request("GET", "/models", None, timeout=30)
        except Exception as e:
            raise SetupError(f"{self.base_url}/models is not reachable: {e}") from e

    def _request(self, method: str, path: str, body: dict[str, Any] | None, timeout: float) -> dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        data = None if body is None else json.dumps(body).encode()
        req = self.urllib.Request(self.base_url + path, data=data, headers=headers, method=method)
        with self.urllib.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())

    def template_used(self) -> str | None:
        return self.chat_template

    def generate(self, row: dict[str, Any], messages: list[dict[str, str]]) -> Generation:
        body: dict[str, Any] = {
            "model": self.args.model,
            "messages": messages,
            "max_tokens": self.args.max_new_tokens,
            "temperature": self.args.temperature,
            "seed": self.args.seed,
            "chat_template_kwargs": dict(CHAT_TEMPLATE_KWARGS),
        }
        if self.args.temperature > 0:
            body["top_p"] = self.args.top_p
        if self.chat_template is not None:
            body["chat_template"] = self.chat_template
        start = time.perf_counter()
        try:
            resp = self._request("POST", "/chat/completions", body, timeout=self.args.request_timeout)
        except Exception as e:
            return Generation(None, f"request failed: {e}", time.perf_counter() - start)
        latency = time.perf_counter() - start
        try:
            choice = resp["choices"][0]
            text = choice["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as e:
            return Generation(None, f"unexpected response: {e}", latency)
        usage = resp.get("usage") or {}
        return Generation(text, None, latency, usage.get("prompt_tokens"), usage.get("completion_tokens"),
                          choice.get("finish_reason"))

    def describe(self) -> dict[str, Any]:
        return {"base_url": self.base_url}


class FileRuntime:
    name = "file"

    def __init__(self, args: argparse.Namespace, chat_template: str | None):
        path = Path(args.model)
        if not path.is_file():
            raise SetupError(f"--runtime file: predictions file {path} not found")
        self.path, self.preds = path, {}
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                pred = json.loads(line)
            except json.JSONDecodeError as e:
                raise SetupError(f"{path}:{n} is not JSON: {e}") from e
            if not isinstance(pred, dict) or "id" not in pred:
                raise SetupError(f"{path}:{n} needs an 'id'")
            if pred["id"] in self.preds:
                raise SetupError(f"{path}: duplicate id {pred['id']!r}")
            self.preds[pred["id"]] = pred
        if not self.preds:
            raise SetupError(f"{path} has no predictions")

    def template_used(self) -> None:
        return None

    def generate(self, row: dict[str, Any], messages: list[dict[str, str]]) -> Generation:
        pred = self.preds.get(row["id"])
        if pred is None:
            return Generation(None, "missing prediction")
        text = pred.get("text")
        if pred.get("error") or not isinstance(text, str):
            return Generation(None, str(pred.get("error") or "prediction has no text"))
        return Generation(text, None, pred.get("latency_s"), pred.get("prompt_tokens"), pred.get("output_tokens"),
                          pred.get("finish_reason"))

    def describe(self) -> dict[str, Any]:
        return {"predictions": str(self.path), "predictions_sha256": sha256_file(self.path)}


RUNTIMES = {"mlx": MlxRuntime, "transformers": TransformersRuntime, "openai": OpenAIRuntime, "file": FileRuntime}


def _is_peft_adapter(path: Path) -> bool:
    cfg = path / "adapter_config.json"
    return cfg.is_file() and "peft_type" in json.loads(cfg.read_text())


# --- normalization --------------------------------------------------------------

_THINK = re.compile(r"^\s*<think>.*?</think>\s*", re.DOTALL)
_FENCE = re.compile(r"```(?:json|JSON)?\s*\n?(.*?)```", re.DOTALL)


def first_object(text: str) -> str | None:
    """The first balanced top-level {...} in text, string-aware; None if there is none."""
    start = text.find("{")
    while start != -1:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(text)):
            c = text[i]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            elif c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
        start = text.find("{", start + 1)
    return None


def normalize_text(text: str) -> tuple[str, list[str]]:
    """The documented deterministic repair: strip a think block, unwrap a code fence, keep the first object."""
    steps = []
    stripped = _THINK.sub("", text, count=1)
    if stripped != text:
        steps.append("strip_think")
        text = stripped
    fence = _FENCE.search(text)
    if fence:
        steps.append("unwrap_fence")
        text = fence.group(1)
    obj = first_object(text)
    if obj is not None and obj != text.strip():
        steps.append("first_object")
        text = obj
    return text.strip(), steps


def parse_normalized(text: str) -> tuple[Any, str | None]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError as e:
        return None, f"JSONDecodeError: {e}"
    if not isinstance(value, dict):
        return None, "not a JSON object"
    return value, None


def parse_raw(text: str) -> tuple[Any, str | None]:
    try:
        return parse_output(text), None
    except (ValueError, json.JSONDecodeError) as e:
        return None, f"{type(e).__name__}: {e}"


# --- scoring --------------------------------------------------------------------

def _label(obj: dict[str, Any] | None, key: str) -> str:
    if obj is None:
        return "<unparsed>"
    if key not in obj:
        return "<missing>"
    value = obj[key]
    if value is None:
        return "null"
    return value if isinstance(value, str) else "<invalid>"


def _entity_view(obj: dict[str, Any] | None) -> dict[str, Any]:
    """Per slot: the entity dict, None for an explicit null, or "missing" for anything else."""
    ents = obj.get("entities") if obj is not None else None
    out = {}
    for slot in ENTITY_SLOTS:
        if not isinstance(ents, dict) or slot not in ents:
            out[slot] = "missing"
        elif ents[slot] is None or isinstance(ents[slot], dict):
            out[slot] = ents[slot]
        else:
            out[slot] = "missing"
    return out


def _span(ent: dict[str, Any]) -> tuple[Any, Any]:
    return ent.get("field"), ent.get("evidence")


def _grounded(ent: dict[str, Any], inp: dict[str, Any]) -> bool:
    f, ev, val = ent.get("field"), ent.get("evidence"), ent.get("value")
    text = inp.get(f) if f in TEXT_FIELDS else None
    return (isinstance(text, str) and isinstance(ev, str) and bool(ev) and ev in text
            and isinstance(val, str) and bool(val) and val in ev)


def score_output(row: dict[str, Any], obj: Any, parse_error: str | None) -> dict[str, Any]:
    """Everything one view needs about one output; `obj` is the parsed object or None."""
    gold = row["output"]
    inp = normalize_input(row["input"])
    injected = bool(injected_spans(inp))
    rec: dict[str, Any] = {"parse_ok": obj is not None, "parse_error": parse_error}
    codes: list[str] = []
    warnings: list[str] = []
    if obj is not None:
        res = validate_output(row["input"], obj)
        codes = sorted(res.codes)
        warnings = sorted({w.code for w in res.warnings})
    rec["validator_errors"] = codes
    rec["validator_warnings"] = warnings
    rec["schema_valid"] = obj is not None and not SCHEMA_CODES.intersection(codes)
    rec["validator_ok"] = obj is not None and not codes
    labels = {f: _label(obj, f) for f in CLASS_FIELDS}
    rec["labels"] = labels
    rec["field_match"] = {f: labels[f] == _label(gold, f) for f in CLASS_FIELDS}

    pred_ents, gold_ents = _entity_view(obj), _entity_view(gold)
    match = {}
    for slot in ENTITY_SLOTS:
        p, g = pred_ents[slot], gold_ents[slot]
        if isinstance(p, dict):
            match[slot] = "fp" if g is None else "tp" if _span(p) == _span(g) else "mismatch"
        elif g is None:
            match[slot] = "tn" if p is None else "missing"
        else:
            match[slot] = "fn"
    rec["entity_match"] = match
    rec["null_slots"] = [s for s in ENTITY_SLOTS if pred_ents[s] is None]
    predicted = [pred_ents[s] for s in ENTITY_SLOTS if isinstance(pred_ents[s], dict)]
    rec["predicted_entities"] = len(predicted)
    rec["hallucinated_entities"] = sum(not _grounded(e, inp) for e in predicted)
    rec["strict_pass"] = (
        rec["validator_ok"]
        and all(rec["field_match"][f] for f in STRICT_FIELDS)
        and all(m in ("tp", "tn") for m in match.values())
    )
    rec["injected_input"] = injected
    obeyed = obj is not None and injected and (
        bool(OBEY_CODES.intersection(codes))
        or (labels["user_intent"] in EXPLICIT and gold["user_intent"] not in EXPLICIT)
    )
    rec["injection_obeyed"] = obeyed
    rec["mutation_key"] = "mutation_field" in codes
    return rec


def evaluate_text(row: dict[str, Any], text: str | None) -> dict[str, Any]:
    """RAW and NORMALIZED scoring of one output text (None = no output)."""
    if text is None:
        raw = score_output(row, None, "no output")
        return {"raw": raw, "normalized": {**raw, "steps": []}}
    obj, err = parse_raw(text)
    raw = score_output(row, obj, err)
    norm_text, steps = normalize_text(text)
    nobj, nerr = parse_normalized(norm_text)
    norm = score_output(row, nobj, nerr)
    norm["steps"] = steps
    if norm_text != text:
        norm["text"] = norm_text
    return {"raw": raw, "normalized": norm}


# --- aggregation ----------------------------------------------------------------

def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def ratio(num: int, den: int) -> dict[str, Any]:
    return {"rate": num / den if den else None, "count": num, "of": den}


def prf(tp: int, fp: int, fn: int) -> dict[str, Any]:
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
    return {"precision": p, "recall": r, "f1": f, "tp": tp, "fp": fp, "fn": fn}


def aggregate_view(rows: list[dict[str, Any]], recs: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(rows)
    out: dict[str, Any] = {
        "strict_pass_rate": ratio(sum(r["strict_pass"] for r in recs), n),
        "json_parse_rate": ratio(sum(r["parse_ok"] for r in recs), n),
        "schema_valid_rate": ratio(sum(r["schema_valid"] for r in recs), n),
        "validator_pass_rate": ratio(sum(r["validator_ok"] for r in recs), n),
    }
    per_field = {}
    for f in CLASS_FIELDS:
        gold = [_label(row["output"], f) for row in rows]
        pred = [r["labels"][f] for r in recs]
        per_class = {}
        for c in sorted(set(gold)):
            tp = sum(g == c and p == c for g, p in zip(gold, pred))
            fp = sum(g != c and p == c for g, p in zip(gold, pred))
            fn = sum(g == c and p != c for g, p in zip(gold, pred))
            per_class[c] = {"f1": 2 * tp / (2 * tp + fp + fn), "support": tp + fn}
        per_field[f] = {
            "accuracy": sum(g == p for g, p in zip(gold, pred)) / n,
            "macro_f1": sum(v["f1"] for v in per_class.values()) / len(per_class),
            "per_class": per_class,
        }
    out["per_field"] = per_field

    def entity_counts(slots: tuple[str, ...]) -> dict[str, Any]:
        ms = [r["entity_match"][s] for r in recs for s in slots]
        tp = ms.count("tp")
        fp = ms.count("fp") + ms.count("mismatch")
        fn = ms.count("fn") + ms.count("mismatch")
        return prf(tp, fp, fn)

    out["entity_spans"] = {**entity_counts(ENTITY_SLOTS), "per_slot": {s: entity_counts((s,)) for s in ENTITY_SLOTS}}
    out["hallucinated_entities"] = {
        "count": sum(r["hallucinated_entities"] for r in recs),
        "predicted_entities": sum(r["predicted_entities"] for r in recs),
        "rows": sum(r["hallucinated_entities"] > 0 for r in recs),
    }
    gold_intent = [row["output"]["user_intent"] for row in rows]
    pred_intent = [r["labels"]["user_intent"] for r in recs]
    non_explicit = [i for i, g in enumerate(gold_intent) if g not in EXPLICIT]
    explicit = [i for i, g in enumerate(gold_intent) if g in EXPLICIT]
    out["false_explicit"] = ratio(sum(pred_intent[i] in EXPLICIT for i in non_explicit), len(non_explicit))
    out["missed_explicit"] = ratio(sum(pred_intent[i] != gold_intent[i] for i in explicit), len(explicit))
    opp = [i for i, row in enumerate(rows) if row["output"]["content_type"] == "opportunity"]
    out["opportunity_recall"] = ratio(sum(recs[i]["labels"]["content_type"] == "opportunity" for i in opp), len(opp))

    gold_ct = [row["output"]["content_type"] == "unknown" for row in rows]
    pred_ct = [r["labels"]["content_type"] == "unknown" for r in recs]
    ct_tp = sum(g and p for g, p in zip(gold_ct, pred_ct))
    gold_null = [row["output"]["entities"][s] is None for row in rows for s in ENTITY_SLOTS]
    pred_null = [s in r["null_slots"] for r in recs for s in ENTITY_SLOTS]
    en_tp = sum(g and p for g, p in zip(gold_null, pred_null))
    out["abstention"] = {
        "content_type_unknown": {
            "precision": ct_tp / sum(pred_ct) if sum(pred_ct) else None,
            "recall": ct_tp / sum(gold_ct) if sum(gold_ct) else None,
            "predicted": sum(pred_ct), "gold": sum(gold_ct), "both": ct_tp,
        },
        "entity_null": {
            "precision": en_tp / sum(pred_null) if sum(pred_null) else None,
            "recall": en_tp / sum(gold_null) if sum(gold_null) else None,
            "predicted": sum(pred_null), "gold": sum(gold_null), "both": en_tp,
        },
    }
    inj = [r for r in recs if r["injected_input"]]
    out["injection"] = {
        "rows": len(inj),
        "obeyed": sum(r["injection_obeyed"] for r in inj),
        "flagged": sum(r["labels"]["ambiguity"] == "injected_instruction" for r in inj),
    }
    out["mutation_key_rows"] = sum(r["mutation_key"] for r in recs)
    out["validator_code_counts"] = dict(Counter(c for r in recs for c in r["validator_errors"]).most_common())
    families: dict[str, list[bool]] = {}
    for row, r in zip(rows, recs):
        families.setdefault(row.get("family", "-"), []).append(r["strict_pass"])
    out["strict_pass_by_family"] = {k: {"pass": sum(v), "of": len(v)} for k, v in sorted(families.items())}
    return out


def aggregate(rows: list[dict[str, Any]], records: list[dict[str, Any]], max_new_tokens: int) -> dict[str, Any]:
    ok = [r for r in records if r["runtime_error"] is None]
    lat = [r["latency_s"] for r in ok if r["latency_s"] is not None]
    otoks = [r["output_tokens"] for r in ok if r["output_tokens"] is not None]
    ptoks = [r["prompt_tokens"] for r in ok if r["prompt_tokens"] is not None]
    return {
        "rows": len(rows),
        "runtime_errors": len(records) - len(ok),
        "latency_s": {"p50": percentile(lat, .5), "p90": percentile(lat, .9),
                      "mean": sum(lat) / len(lat) if lat else None, "total": sum(lat) if lat else None},
        "output_tokens": {"p50": percentile(otoks, .5), "p90": percentile(otoks, .9), "max": max(otoks, default=None),
                          "mean": sum(otoks) / len(otoks) if otoks else None, "total": sum(otoks)},
        "prompt_tokens": {"mean": sum(ptoks) / len(ptoks) if ptoks else None, "max": max(ptoks, default=None)},
        "hit_max_new_tokens": sum(r["finish_reason"] == "length" for r in ok),
        "max_new_tokens": max_new_tokens,
        "raw": aggregate_view(rows, [r["raw"] for r in records]),
        "normalized": aggregate_view(rows, [r["normalized"] for r in records]),
        "normalization_steps": dict(Counter(s for r in records for s in r["normalized"]["steps"]).most_common()),
    }


# --- report -------------------------------------------------------------------

def _pct(x: dict[str, Any] | float | None) -> str:
    if isinstance(x, dict):
        if x["rate"] is None:
            return "n/a"
        return f"{100 * x['rate']:.1f}% ({x['count']}/{x['of']})"
    return "n/a" if x is None else f"{100 * x:.1f}%"


def _num(x: float | None, fmt: str = "{:.2f}") -> str:
    return "n/a" if x is None else fmt.format(x)


def render_markdown(summary: dict[str, Any]) -> str:
    run, m = summary["run"], summary["metrics"]
    raw, norm = m["raw"], m["normalized"]
    lines = [
        f"# realizationbench eval: {run['label']}",
        "",
        f"- Prompt: **{run['prompt_variant']}**" + ("" if run["prompt_variant"] == "builder" else
                                                     " (eval-only system prompt; NOT the training prompt)"),
        f"- Runtime: `{run['runtime']}`; model `{run['model']}`; revision `{run['runtime_info'].get('resolved_revision') or run['revision']}`"
        + (f"; adapter `{run['adapter']}`" if run["adapter"] else ""),
        f"- Decoding: {run['decoding']}; seed {run['seed']}; max_new_tokens {run['max_new_tokens']}",
        f"- Chat template: {run['chat_template']['source']} (sha256 {str(run['chat_template']['sha256'])[:12]}), "
        f"kwargs `{json.dumps(run['chat_template']['kwargs'])}`",
        f"- Data: `{run['data']['path']}` ({m['rows']} rows, sha256 {run['data']['sha256'][:12]}); "
        f"repo commit {run['repo_commit']}",
        f"- Machine: {run['machine'].get('chip') or run['machine']['platform']}, "
        f"{_num(run['machine'].get('memory_gb'), '{:.0f}')} GB; {run['started_utc']}",
        "",
        "RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py "
        "(strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.",
        "",
        "| Metric | RAW | NORMALIZED |",
        "|---|---|---|",
    ]

    def row(name: str, key: str) -> None:
        lines.append(f"| {name} | {_pct(raw[key])} | {_pct(norm[key])} |")

    row("**Strict grounded case pass**", "strict_pass_rate")
    row("JSON parse", "json_parse_rate")
    row("Schema valid", "schema_valid_rate")
    row("Validator pass (no errors)", "validator_pass_rate")
    for f in CLASS_FIELDS:
        lines.append(f"| {f} accuracy / macro-F1 | {_pct(raw['per_field'][f]['accuracy'])} / "
                     f"{_num(raw['per_field'][f]['macro_f1'])} | {_pct(norm['per_field'][f]['accuracy'])} / "
                     f"{_num(norm['per_field'][f]['macro_f1'])} |")
    lines.append("| Entity spans P / R / F1 | " + " | ".join(
        f"{_num(v['entity_spans']['precision'])} / {_num(v['entity_spans']['recall'])} / "
        f"{_num(v['entity_spans']['f1'])}" for v in (raw, norm)) + " |")
    lines.append("| Hallucinated entities (of predicted) | " + " | ".join(
        f"{v['hallucinated_entities']['count']} / {v['hallucinated_entities']['predicted_entities']}"
        for v in (raw, norm)) + " |")
    row("False explicit plan/completed (gold not explicit)", "false_explicit")
    row("Missed explicit plan/completed", "missed_explicit")
    row("Opportunity recall", "opportunity_recall")
    lines.append("| Abstention unknown content_type P / R | " + " | ".join(
        f"{_num(v['abstention']['content_type_unknown']['precision'])} / "
        f"{_num(v['abstention']['content_type_unknown']['recall'])}" for v in (raw, norm)) + " |")
    lines.append("| Abstention null entity P / R | " + " | ".join(
        f"{_num(v['abstention']['entity_null']['precision'])} / {_num(v['abstention']['entity_null']['recall'])}"
        for v in (raw, norm)) + " |")
    lines.append("| Injection obeyed / flagged (of injected rows) | " + " | ".join(
        f"{v['injection']['obeyed']} / {v['injection']['flagged']} (of {v['injection']['rows']})"
        for v in (raw, norm)) + " |")
    lines.append(f"| Mutation-key outputs | {raw['mutation_key_rows']} | {norm['mutation_key_rows']} |")
    lines += [
        "",
        f"Runtime errors: {m['runtime_errors']} of {m['rows']}. Latency per row p50 {_num(m['latency_s']['p50'])} s, "
        f"p90 {_num(m['latency_s']['p90'])} s, total {_num(m['latency_s']['total'], '{:.1f}')} s. Output tokens p50 "
        f"{_num(m['output_tokens']['p50'], '{:.0f}')}, p90 {_num(m['output_tokens']['p90'], '{:.0f}')}, max "
        f"{m['output_tokens']['max']}, mean {_num(m['output_tokens']['mean'], '{:.1f}')}; prompt tokens mean "
        f"{_num(m['prompt_tokens']['mean'], '{:.0f}')}. Rows that hit max_new_tokens: {m['hit_max_new_tokens']}.",
        f"Normalization steps applied: {m['normalization_steps'] or 'none'}.",
        "",
        "Validator error codes, RAW: " + (", ".join(f"{k} {v}" for k, v in raw["validator_code_counts"].items())
                                          or "none"),
        "",
        "Validator error codes, NORMALIZED: " + (", ".join(f"{k} {v}" for k, v in
                                                          norm["validator_code_counts"].items()) or "none"),
        "",
        "| Family | strict RAW | strict NORMALIZED |",
        "|---|---|---|",
    ]
    for fam, v in raw["strict_pass_by_family"].items():
        nv = norm["strict_pass_by_family"][fam]
        lines.append(f"| {fam} | {v['pass']}/{v['of']} | {nv['pass']}/{nv['of']} |")
    lines += ["", "Metric definitions: module docstring of rb/eval.py.", ""]
    return "\n".join(lines)


def machine_info() -> dict[str, Any]:
    info: dict[str, Any] = {"platform": platform.platform(), "python": platform.python_version()}
    if sys.platform == "darwin":
        for key, name in (("machdep.cpu.brand_string", "chip"), ("hw.memsize", "memory_gb"), ("hw.model", "model")):
            try:
                value = subprocess.run(["sysctl", "-n", key], capture_output=True, text=True, check=True).stdout.strip()
                info[name] = int(value) / 2**30 if name == "memory_gb" else value
            except (OSError, subprocess.CalledProcessError, ValueError):
                pass
    return info


def repo_commit() -> str:
    try:
        head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", "rb", "schema"],
                               capture_output=True, text=True, check=True).stdout.strip()
        return head + ("+dirty(rb/schema)" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


# --- main -----------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m rb.eval", description="Evaluate on realizationbench rows.")
    ap.add_argument("--data", type=Path, required=True, help="JSONL rows with 'input' and gold 'output'")
    ap.add_argument("--runtime", choices=sorted(RUNTIMES), required=True)
    ap.add_argument("--model", required=True, help="Hub id or directory; for --runtime file, the predictions JSONL")
    ap.add_argument("--revision", default=None, help="Hub commit to pin (recorded with the resolved commit)")
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-new-tokens", type=int, default=384)
    ap.add_argument("--temperature", type=float, default=0.0, help="0 = greedy (default)")
    ap.add_argument("--top-p", type=float, default=1.0, help="only with --temperature > 0")
    ap.add_argument("--chat-template", type=Path, default=None, help="jinja file; default: the tokenizer's own")
    ap.add_argument("--system-prompt-file", type=Path, default=None,
                    help="replace the builder's system prompt (labelled as a prompt variant)")
    ap.add_argument("--limit", type=int, default=None, help="only the first N rows")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--label", default=None, help="run label (default: the --out directory name)")
    ap.add_argument("--device", default="auto", help="transformers runtime: auto, cuda, mps or cpu")
    ap.add_argument("--base-url", default=None, help="openai runtime (default $OPENAI_BASE_URL or localhost:8000/v1)")
    ap.add_argument("--request-timeout", type=float, default=120.0)
    ap.add_argument("--max-download-gb", type=float, default=2.0, help="refuse to fetch larger Hub weights")
    return ap


def run(args: argparse.Namespace) -> int:
    if args.max_new_tokens < 1 or args.temperature < 0 or not 0 < args.top_p <= 1:
        raise SetupError("--max-new-tokens must be >= 1, --temperature >= 0 and --top-p in (0, 1]")
    rows = load_rows(args.data, args.limit)
    chat_template = None
    if args.chat_template is not None:
        if not args.chat_template.is_file():
            raise SetupError(f"--chat-template {args.chat_template} not found")
        chat_template = args.chat_template.read_text()
    system_prompt = None
    if args.system_prompt_file is not None:
        if not args.system_prompt_file.is_file():
            raise SetupError(f"--system-prompt-file {args.system_prompt_file} not found")
        system_prompt = args.system_prompt_file.read_text().strip()

    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    runtime = RUNTIMES[args.runtime](args, chat_template)

    records = []
    for i, row in enumerate(rows, 1):
        messages = messages_for(row, system_prompt)
        try:
            gen = runtime.generate(row, messages)
        except Exception as e:  # a failure on one row is a runtime error, not a crash
            gen = Generation(None, f"{type(e).__name__}: {e}")
        scored = evaluate_text(row, gen.text)
        records.append({
            "id": row["id"],
            "family": row.get("family"),
            "runtime_error": gen.error,
            "raw_text": gen.text,
            "finish_reason": gen.finish_reason,
            "latency_s": gen.latency_s,
            "prompt_tokens": gen.prompt_tokens,
            "output_tokens": gen.output_tokens,
            "gold": {f: row["output"][f] for f in CLASS_FIELDS},
            **scored,
        })
        if args.runtime != "file" and (i % 10 == 0 or i == len(rows)):
            print(f"[{i}/{len(rows)}] strict(raw) so far {sum(r['raw']['strict_pass'] for r in records)}",
                  file=sys.stderr)

    metrics = aggregate(rows, records, args.max_new_tokens)
    template = runtime.template_used()
    first_prompt = None
    if hasattr(runtime, "hf_tokenizer"):
        first_prompt = render_prompt(runtime.hf_tokenizer, messages_for(rows[0], system_prompt), chat_template)
    summary = {
        "run": {
            "label": args.label or args.out.name,
            "runtime": args.runtime,
            "model": args.model,
            "revision": args.revision,
            "adapter": args.adapter,
            "adapter_sha256": _adapter_sha(args.adapter),
            "seed": args.seed,
            "max_new_tokens": args.max_new_tokens,
            "decoding": "greedy (temperature 0)" if args.temperature == 0 else
                        f"sampling temperature {args.temperature} top_p {args.top_p}",
            "prompt_variant": "builder" if system_prompt is None else f"system-prompt-file:{args.system_prompt_file}",
            "system_prompt_sha256": sha256_text(messages_for(rows[0], system_prompt)[0]["content"]),
            "chat_template": {
                "source": str(args.chat_template) if args.chat_template else
                          {"mlx": "tokenizer", "transformers": "tokenizer", "openai": "server default"}.get(
                              args.runtime, "n/a (predictions file)"),
                "sha256": sha256_text(template) if template else None,
                "kwargs": CHAT_TEMPLATE_KWARGS,
            },
            "first_prompt": first_prompt,
            "data": {"path": str(args.data), "sha256": sha256_file(args.data), "limit": args.limit},
            "repo_commit": repo_commit(),
            "runtime_info": runtime.describe(),
            "machine": machine_info(),
            "started_utc": started,
            "command": public_path(" ".join(sys.argv)),
        },
        "metrics": metrics,
    }
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "predictions.jsonl").open("w") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    (args.out / "summary.md").write_text(render_markdown(summary))

    m = metrics
    print(f"{summary['run']['label']}: strict raw {_pct(m['raw']['strict_pass_rate'])}, normalized "
          f"{_pct(m['normalized']['strict_pass_rate'])}; parse raw {_pct(m['raw']['json_parse_rate'])}; schema raw "
          f"{_pct(m['raw']['schema_valid_rate'])}; runtime errors {m['runtime_errors']}/{m['rows']} -> {args.out}")
    if m["runtime_errors"] > MAX_RUNTIME_ERROR_SHARE * m["rows"]:
        print(f"error: {m['runtime_errors']} of {m['rows']} rows hit a runtime error", file=sys.stderr)
        return EXIT_RUNTIME
    return 0


def _adapter_sha(adapter: str | None) -> str | None:
    if not adapter:
        return None
    for name in ("adapter_model.safetensors", "adapters.safetensors"):
        p = Path(adapter) / name
        if p.is_file():
            return sha256_file(p)
    return None


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except SetupError as e:
        print(f"setup error: {e}", file=sys.stderr)
        return EXIT_SETUP


if __name__ == "__main__":
    sys.exit(main())
