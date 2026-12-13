"""The Halo recipe drafts parse, agree with each other and with the chat template the eval serves with."""

from pathlib import Path

import pytest

from rb.serialize import build_messages, to_training_record

yaml = pytest.importorskip("yaml")
jinja2 = pytest.importorskip("jinja2")

RECIPES = Path(__file__).resolve().parent.parent / "recipes"
TEMPLATE = (RECIPES / "qwen3-nothink-system.jinja").read_text()
TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
# Keys the smoke recipe may set differently from the full one.
SMOKE_ONLY = {"dataset", "max_steps", "output_dir", "eval_strategy", "eval_steps", "save_strategy", "save_steps"}


def load(name):
    return yaml.safe_load((RECIPES / name).read_text())


def render(messages, add_generation_prompt=False):
    env = jinja2.Environment()
    return env.from_string(TEMPLATE).render(messages=messages, add_generation_prompt=add_generation_prompt)


@pytest.fixture(scope="module")
def full():
    return load("qwen3-0.6b-realizationbench-lora.yaml")


@pytest.fixture(scope="module")
def smoke():
    return load("qwen3-0.6b-smoke.yaml")


def test_full_recipe_choices(full):
    assert full["model_name_or_path"] == "Qwen/Qwen3-0.6B"
    assert len(full["model_revision"]) == 40
    assert full["dataset"] == ["./data/sft/halo"] and "test_size" not in full
    assert full["conversation_field"] == "messages"
    assert (full["lora_r"], full["lora_alpha"], full["use_peft"]) == (16, 32, True)
    assert full["lora_target_modules"] == TARGETS
    assert not {"lm_head", "embed_tokens"} & set(full["lora_target_modules"]) and "lora_modules_to_save" not in full
    assert (full["num_train_epochs"], full["gradient_accumulation_steps"]) == (3.0, 1) and full["report_to"] == "none"
    assert full["max_length"] == 1024 and full["max_length"] & (full["max_length"] - 1) == 0
    assert full["eval_strategy"] == "epoch" and "max_steps" not in full


def test_smoke_differs_only_where_documented(full, smoke):
    assert smoke["max_steps"] == 10 and smoke["dataset"] == ["./data/sft/halo-smoke"]
    assert smoke["save_steps"] == smoke["eval_steps"] == 10
    changed = {k for k in full.keys() | smoke.keys() if full.get(k) != smoke.get(k)}
    assert changed <= SMOKE_ONLY, changed - SMOKE_ONLY


def test_recipes_carry_the_template_file_byte_for_byte(full, smoke):
    assert full["chat_template"] == smoke["chat_template"] == TEMPLATE
    assert full["force_chat_template"] is True


def test_template_has_no_think_block_and_the_marker_matches(full, seeds):
    record = to_training_record(seeds[0])
    text = render(record["messages"])
    assert "<think>" not in text
    prompt = render(build_messages(seeds[0]["input"]), add_generation_prompt=True)
    assert prompt.endswith(full["assistant_message_template"])
    assert text == prompt + record["messages"][-1]["content"] + "<|im_end|>\n"
    assert text.startswith("<|im_start|>system\n" + record["messages"][0]["content"] + "<|im_end|>\n")
