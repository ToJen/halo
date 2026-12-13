# Release packet

| File | Becomes | Where it is now |
|---|---|---|
| `MODEL_CARD.md` | README of the HF model repo [lifeoftomi/qwen3-8b-realizationbench-lora](https://huggingface.co/lifeoftomi/qwen3-8b-realizationbench-lora) (the adapter: checkpoint-786 of the 8B v1.4 run) | rc-v1.4.2 version uploaded 2026-12-09, private; the rc-v1.4.3 text is not uploaded |
| `model/LICENSE`, `model/LICENSE-HALO` | LICENSE of the HF model repo (Apache-2.0 text), and the Halo License (the chat template is derived from Halo) | rc-v1.4.1 uploaded 2026-12-09, private |
| `DATASET_CARD.md` | README of the HF dataset repo [lifeoftomi/realizationbench](https://huggingface.co/datasets/lifeoftomi/realizationbench) (data/*.jsonl incl. the v1.3 and v1.4 rewrites, schema/, DATA_CARD.md) | rc-v1.4.2 version uploaded 2026-12-09, private (as are `schema/README.md` and `DATA_CARD.md`); the rc-v1.4.3 text of these and of `schema/capture_input.v0_2.schema.json` is not uploaded |
| `WRITEUP.md` | The writeup, embedded under the demo on the static HF Space [lifeoftomi/realizationbench-demo](https://huggingface.co/spaces/lifeoftomi/realizationbench-demo) (`demo/build_page.py` copies it into `demo/space/index.html`) | rc-v1.4.2 version uploaded 2026-12-09, private; the rc-v1.4.3 page is not uploaded |
| `X_POST.md` | The X post linking the Space; its URL goes in `finetune.post` | draft |

Numbers come from `results/scale/` (the sweep and the submitted run, eval_command in the public Halo image),
`results/baseline-spec-8b/`, `results/api-baselines/` and `results/reproduce/`.

Decided (2026-12-08): names above; licences Apache-2.0 for code, adapter and data (data changed from CC-BY-4.0 on 2026-12-10 to match the competition's submission guide); writeup on the HF Space
(Gradio Spaces need HF PRO, so the Space is static and the model runs on Modal: `demo/modal_serve.py`); `builds_on`
empty (Halo and the Qwen3 models are the base, listed as third-party materials); no trajectories.

## Left for the owner, before Dec 13 11:59 PM PT

1. Say "make it public": the agent then flips the model, dataset and Space to public and runs eval_command against
   the published adapter from a clean checkout.
2. Post `X_POST.md` on X from your account and send the agent the post's URL (it goes in `finetune.post`).
3. Say "final": the agent sets `final_review: true` and pushes the release branch to the public fork's `work` branch
   (the branch `competition/SUBMISSION.md` names).
   Nothing is pushed after the cutoff.
