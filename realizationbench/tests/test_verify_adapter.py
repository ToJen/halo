"""scripts/verify_adapter.py on a tiny randomly initialized Qwen3ForCausalLM (tied embeddings) with a PEFT adapter."""

import importlib.util
import json
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
peft = pytest.importorskip("peft")
transformers = pytest.importorskip("transformers")

SPEC = importlib.util.spec_from_file_location(
    "verify_adapter", Path(__file__).resolve().parent.parent / "scripts" / "verify_adapter.py"
)
va = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(va)

TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


def tiny_qwen3():
    cfg = transformers.Qwen3Config(
        vocab_size=96, hidden_size=32, intermediate_size=64, num_hidden_layers=2, num_attention_heads=4,
        num_key_value_heads=2, head_dim=8, max_position_embeddings=64, tie_word_embeddings=True,
        eos_token_id=95, pad_token_id=95,
    )
    torch.manual_seed(0)
    return transformers.Qwen3ForCausalLM(cfg)


def make_adapter(tmp_path: Path, trained: bool) -> tuple[Path, Path]:
    base_dir, adapter_dir = tmp_path / "base", tmp_path / "adapter"
    model = tiny_qwen3()
    model.save_pretrained(base_dir)
    cfg = peft.LoraConfig(r=4, lora_alpha=8, target_modules=TARGETS, task_type="CAUSAL_LM",
                          init_lora_weights=not trained)  # False = random A and B, as if trained
    torch.manual_seed(1)
    peft.get_peft_model(model, cfg).save_pretrained(adapter_dir)
    return base_dir, adapter_dir


def load(base_dir: Path, adapter_dir: Path):
    model = transformers.AutoModelForCausalLM.from_pretrained(base_dir, dtype=torch.float32)
    return peft.PeftModel.from_pretrained(model, str(adapter_dir)).eval()


def test_adapter_module_names_from_peft_keys():
    keys = [
        "base_model.model.model.layers.0.self_attn.q_proj.lora_A.weight",
        "base_model.model.model.layers.0.self_attn.q_proj.lora_B.weight",
        "base_model.model.model.layers.1.mlp.down_proj.lora_A.weight",
        "base_model.model.lm_head.weight",
    ]
    assert va.adapter_module_names(keys) == {
        "base_model.model.model.layers.0.self_attn.q_proj",
        "base_model.model.model.layers.1.mlp.down_proj",
    }


def test_check_merge_counts_applied_and_flags_the_rest():
    orig = {n: torch.zeros(2, 2) for n in "abcd"}
    deltas = {"a": torch.ones(2, 2), "b": torch.ones(2, 2), "c": torch.zeros(2, 2), "d": torch.ones(2, 2)}
    merged = {"a": torch.ones(2, 2), "b": torch.zeros(2, 2), "c": torch.zeros(2, 2)}  # b not applied, d gone
    report = va.check_merge(orig, deltas, merged)
    assert report["applied"] == 1 and report["lora_modules"] == 4 and not report["ok"]
    assert report["not_applied"] == ["b"] and report["zero_delta"] == ["c"] and report["missing_after_merge"] == ["d"]


def test_trained_adapter_passes_structure_compare_and_merge(tmp_path):
    base_dir, adapter_dir = make_adapter(tmp_path, trained=True)
    pm = load(base_dir, adapter_dir)
    cfg = json.loads((adapter_dir / "adapter_config.json").read_text())
    expected = va.adapter_module_names(va.adapter_keys(adapter_dir))
    structure = va.structure_checks(pm, cfg, expected)
    assert structure["problems"] == []
    assert structure["lora_modules"] == 2 * len(TARGETS) == structure["lora_B_nonzero_modules"]
    assert structure["lora_parameters"] > 0 and structure["tied_modules_adapted"] == []

    cmp = va.compare_on_ids(pm, prompt_ids=[1, 2, 3, 4], target_ids=[5, 6, 7], max_new_tokens=4, eos_ids={95})
    assert cmp["max_abs_logit_diff"] > 0 and cmp["base_nll"] != cmp["adapter_nll"]

    merged, report = va.merge_and_check(pm)
    assert report["ok"], report
    assert report["applied"] == report["lora_modules"] == 14
    assert report["leftover_lora_parameters"] == 0 and report["tied_after_merge"]
    # The merged model computes what the adapter computed.
    ids = torch.tensor([[1, 2, 3, 4, 5]])
    with torch.no_grad():
        assert torch.allclose(merged(input_ids=ids).logits, load(base_dir, adapter_dir)(input_ids=ids).logits, atol=1e-4)


def test_untrained_adapter_is_caught(tmp_path):
    base_dir, adapter_dir = make_adapter(tmp_path, trained=False)  # PEFT's default init: lora_B = 0
    pm = load(base_dir, adapter_dir)
    cfg = json.loads((adapter_dir / "adapter_config.json").read_text())
    structure = va.structure_checks(pm, cfg, va.adapter_module_names(va.adapter_keys(adapter_dir)))
    assert any("no-op" in p for p in structure["problems"])
    cmp = va.compare_on_ids(pm, [1, 2, 3], [4, 5], 3, {95})
    assert cmp["max_abs_logit_diff"] == 0
    _, report = va.merge_and_check(pm)
    assert not report["ok"] and len(report["zero_delta"]) == 14 and report["applied"] == 0


def test_merged_model_reloads_tied_and_lora_free(tmp_path):
    base_dir, adapter_dir = make_adapter(tmp_path, trained=True)
    out = tmp_path / "merged"
    merged, report = va.merge_and_check(load(base_dir, adapter_dir))
    assert report["ok"]
    merged.save_pretrained(out)
    reloaded = transformers.AutoModelForCausalLM.from_pretrained(out)
    assert type(reloaded).__name__ == va.TEXT_ONLY_CLASS and va.is_tied(reloaded)
    assert not any("lora_" in n for n, _ in reloaded.named_parameters())
