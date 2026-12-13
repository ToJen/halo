"""Token lengths of training conversations, to size a recipe's max_length.

    uv run python scripts/measure_lengths.py seeds/reference_examples.jsonl \
        --model Qwen/Qwen3-0.6B --revision c1899de289a04d12100db370d81485cdf75e47ca \
        --chat-template recipes/qwen3-nothink-system.jinja

Rows are seed rows ({"input", "output"}, turned into messages by rb.serialize) or SFT records
({"messages": [...]}). Each conversation is rendered whole (system + user + assistant, no generation prompt) with
the given template and counted with the model's tokenizer. Prints p50/p90/p99/max and the recommended max_length:
the smallest power of two >= p99 * 1.25.

It also checks that the template renders exactly what the hub template renders with enable_thinking=False, minus
the empty think block the hub writes before the last assistant reply.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run from anywhere without installing

from rb.serialize import CHAT_TEMPLATE_KWARGS, to_training_record  # noqa: E402

EMPTY_THINK = "<think>\n\n</think>\n\n"


def percentile(values: list[float], q: float) -> float:
    """Linear interpolation between closest ranks (numpy's default)."""
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def next_pow2(x: float) -> int:
    return 1 << max(0, math.ceil(math.log2(x)))


def load_conversations(path: Path) -> list[list[dict]]:
    out = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        out.append(row["messages"] if "messages" in row else to_training_record(row)["messages"])
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("data", nargs="+", type=Path)
    ap.add_argument("--model", default="Qwen/Qwen3-0.6B")
    ap.add_argument("--revision", default=None)
    ap.add_argument("--chat-template", type=Path, default=None, help="jinja file; default: the tokenizer's own")
    args = ap.parse_args(argv)

    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.model, revision=args.revision)
    template = args.chat_template.read_text() if args.chat_template else None

    convs = [c for path in args.data for c in load_conversations(path)]
    if not convs:
        print("no rows", file=sys.stderr)
        return 2
    full, prompt, target, mismatched = [], [], [], 0
    for msgs in convs:
        text = tok.apply_chat_template(msgs, tokenize=False, chat_template=template, **CHAT_TEMPLATE_KWARGS)
        prefix = tok.apply_chat_template(
            msgs[:-1], tokenize=False, add_generation_prompt=True, chat_template=template, **CHAT_TEMPLATE_KWARGS
        )
        if template is not None:
            hub = tok.apply_chat_template(msgs, tokenize=False, **CHAT_TEMPLATE_KWARGS)
            mismatched += hub.replace(EMPTY_THINK, "", 1) != text
        n_full = len(tok.encode(text, add_special_tokens=False))
        n_prompt = len(tok.encode(prefix, add_special_tokens=False))
        full.append(n_full)
        prompt.append(n_prompt)
        target.append(n_full - n_prompt)

    def stats(name: str, xs: list[int]) -> str:
        return (
            f"{name:<8} p50={percentile(xs, .5):.0f} p90={percentile(xs, .9):.0f} p99={percentile(xs, .99):.1f} "
            f"max={max(xs)}"
        )

    print(f"rows={len(convs)} template={args.chat_template or 'tokenizer (enable_thinking=False)'}")
    print(stats("full", full))
    print(stats("prompt", prompt))
    print(stats("target", target))
    p99 = percentile(full, 0.99)
    print(f"recommended max_length = next_pow2(p99 * 1.25 = {p99 * 1.25:.1f}) = {next_pow2(p99 * 1.25)}")
    if template is not None:
        print(f"rows differing from the hub render minus its empty think block: {mismatched}")
    return 1 if mismatched else 0


if __name__ == "__main__":
    sys.exit(main())
