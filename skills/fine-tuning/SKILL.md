---
name: fine-tuning
description: Fine-tuning language models — deciding between prompting, RAG and fine-tuning, dataset design and quality for supervised fine-tuning (SFT), chat templates, parameter-efficient methods (LoRA, QLoRA with 4-bit quantization) with Hugging Face PEFT and TRL, hyperparameters, hardware and memory estimates, evaluation against the base model and a held-out set, catastrophic forgetting, preference tuning overview (DPO), merging and serving adapters, licensing and data governance. Use when considering or running LLM fine-tuning, building a fine-tuning dataset, or reviewing a LoRA/QLoRA training setup.
---

# Fine-Tuning LLMs

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Adapt a pretrained language model to a task, format or style when prompting and RAG are not enough — cheaply (parameter-efficient methods), measurably (evaluation against the base model), and legally (licenses and data rights). Governed by `rules/ml-quality.md` and `rules/ai-quality.md`.

## Scope

**In scope:** the fine-tuning decision, datasets, SFT with LoRA/QLoRA, evaluation, preference tuning overview, deployment of adapters, governance.

**Out of scope:** fine-tuning encoders for classification (`transformers`); embedding fine-tuning (`embeddings`); pretraining; serving infrastructure details (`model-deployment`).

## When to Use

- A prompt-based solution fails consistently on format, tone or a narrow task despite good prompts and examples.
- Latency/cost requires a smaller model to match a larger one on a narrow task.
- Reviewing a LoRA/QLoRA configuration or fine-tuning dataset.

## Prerequisites

`transformers`, `pytorch`, `llm-engineering`, `model-evaluation`.

## Learning Objectives

1. Decide whether fine-tuning is justified, with evidence from prompting/RAG baselines.
2. Build a clean, deduplicated, representative SFT dataset with the model's chat template.
3. Explain LoRA and QLoRA and configure them.
4. Estimate GPU memory and training cost.
5. Evaluate the tuned model against the base model and check for regressions.
6. Package and serve adapters with version control and licensing records.

## Core Concepts

**Fine-tuning changes behavior, not knowledge freshness.** It is good for output format, style, domain phrasing, classification-like tasks, and distilling a large model's behavior into a small one. For facts that change, use RAG (`context/technology-selection.md`).

**SFT dataset:** input–output pairs (or multi-turn conversations) showing exactly the desired behavior. Quality beats quantity: a few hundred to a few thousand clean examples often suffice for narrow tasks. Deduplicate, remove personal data unless lawful, balance categories, and hold out a test split (`rules/ml-quality.md` ML-10, ML-13).

**Chat templates:** instruction-tuned models expect a specific conversation format; use the tokenizer's chat template rather than hand-built strings.

**LoRA:** freeze the base weights and learn low-rank update matrices (rank `r`, scaling `alpha`) for selected layers (attention and often MLP projections). Trains a small fraction of parameters; adapters are small files.

**QLoRA:** load the frozen base model in 4-bit (NF4) quantization and train LoRA adapters on top — fits larger models on a single GPU at some speed cost.

**Memory intuition:** full fine-tuning needs weights + gradients + optimizer states (Adam keeps two extra values per parameter) — several times the model size. LoRA avoids gradients/optimizer states for the base; QLoRA also shrinks the base weights ~4×. Activations depend on sequence length and batch size; gradient checkpointing trades compute for memory.

**Catastrophic forgetting:** narrow tuning can degrade general abilities; evaluate on a general regression set as well as the target task.

**Preference tuning:** DPO and related methods learn from chosen/rejected pairs to shape style and refusals; requires good preference data and careful evaluation.

**Licensing and governance:** check the base model license (commercial use, attribution, output restrictions) and rights to the training data; record both.

## Implementation

Dataset in conversational format with the model's chat template:

```python
from datasets import load_dataset

ds = load_dataset("json", data_files={"train": "data/sft_train.jsonl", "test": "data/sft_test.jsonl"})
# each line: {"messages": [{"role": "system", "content": "..."}, {"role": "user", "content": "..."},
#                          {"role": "assistant", "content": "..."}]}

def check_example(ex: dict) -> bool:
    roles = [m["role"] for m in ex["messages"]]
    return roles[-1] == "assistant" and all(m["content"].strip() for m in ex["messages"])

ds = ds.filter(check_example)
```

QLoRA supervised fine-tuning with PEFT and TRL (class and argument names change between releases — check the TRL and PEFT docs for your installed versions):

```python
import torch
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer

BASE, REVISION = "<base-model-id>", "<pinned-commit>"
bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                         bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
tokenizer = AutoTokenizer.from_pretrained(BASE, revision=REVISION)
model = AutoModelForCausalLM.from_pretrained(BASE, revision=REVISION, quantization_config=bnb,
                                             device_map="auto", use_safetensors=True)

lora = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                  target_modules=["q_proj", "k_proj", "v_proj", "o_proj"])   # names depend on the architecture

config = SFTConfig(
    output_dir="runs/invoice-extractor-qlora",
    num_train_epochs=2, per_device_train_batch_size=4, gradient_accumulation_steps=8,
    learning_rate=2e-4, lr_scheduler_type="cosine", warmup_ratio=0.03,
    gradient_checkpointing=True, bf16=True, logging_steps=10,
    eval_strategy="steps", eval_steps=100, save_steps=100, seed=42, report_to="none",
)
trainer = SFTTrainer(model=model, args=config, train_dataset=ds["train"], eval_dataset=ds["test"],
                     peft_config=lora, processing_class=tokenizer)
trainer.train()
trainer.save_model("artifacts/invoice-extractor-lora")     # saves the adapter, not the base model
```

Evaluate base vs tuned on the same held-out set with the same harness:

```python
for name, generate in {"base+prompt": base_generate, "tuned": tuned_generate}.items():
    task = run_eval(task_cases, generate)                   # target task metrics
    general = run_eval(general_regression_cases, generate)  # forgetting check
    print(name, task, general)
```

Loading the adapter for inference (or merge for a single artifact):

```python
from peft import PeftModel

base = AutoModelForCausalLM.from_pretrained(BASE, revision=REVISION, torch_dtype=torch.bfloat16, use_safetensors=True)
tuned = PeftModel.from_pretrained(base, "artifacts/invoice-extractor-lora")
merged = tuned.merge_and_unload()     # optional; merging into a quantized base needs extra care
```

(In recent Transformers releases the `torch_dtype` argument is being renamed `dtype`; use the name your installed version documents.)

## Advanced Topics

- **Distillation:** generate training data with a strong model (check its terms of use), fine-tune a small model, evaluate both.
- **DPO/ORPO** with TRL for preference alignment.
- **Multi-adapter serving:** one base model with several LoRA adapters loaded on demand (supported by some serving engines such as vLLM).
- **Hosted fine-tuning APIs** as an alternative to self-managed GPUs; same evaluation discipline.
- **Hyperparameters:** rank 8–64, alpha ≈ 2×rank as a starting point, LR around 1e-4–2e-4 for LoRA; sweep rank and LR on validation loss and task metrics.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Fine-tuning to inject facts that change | RAG |
| No prompted-base baseline | Compare against base + best prompt (`rules/ml-quality.md` ML-20) |
| Hand-written prompt format instead of the chat template | `tokenizer.apply_chat_template` / TRL defaults |
| Test examples duplicated in training | Deduplicate before splitting (ML-13) |
| Evaluating only training loss | Task metrics and general regression set |
| Training on unredacted PII or data without rights | Redact; document data rights (`rules/security.md` SE-21) |
| Unpinned base model and library versions | Pin revision and versions (ML-31) |
| Ignoring the base model license | Record and check before training |

## Best Practices

- Exhaust prompting and RAG first, with numbers.
- Version dataset, base revision, adapter, config and evaluation results together (ML-31, ML-50).
- Review samples of the dataset by hand; bad examples teach bad behavior.

## Performance

- QLoRA lowers memory but trains slower than LoRA in bf16; choose by available GPU memory.
- Pack short sequences, use gradient checkpointing and accumulation; measure tokens/second.
- Serving: merged weights avoid adapter overhead; quantized inference reduces memory (measure quality).

## Security

- Data poisoning: a few malicious training examples can implant behaviors; control data sources and review data (OWASP LLM04).
- Fine-tuned models can memorize and regurgitate training data; test for leakage of sensitive strings.
- Safety behavior can degrade after fine-tuning; include refusal and abuse cases in evaluation (`rules/ai-quality.md` AI-50).
- Load base weights from pinned `safetensors` sources (SE-11, SE-12).

## Testing

- Dataset validation tests (roles, lengths, no PII patterns, no duplicates across splits).
- Overfit a tiny subset as a smoke test; evaluation harness tests with fake generations.

## Production

- Register the adapter with lineage; A/B or shadow test against the current solution before rollout (`mlops`).
- Monitor output quality, refusal rates and drift; plan periodic retraining with fresh, reviewed data.

## Exercises

1. **(Beginner)** For three use cases, argue prompting vs RAG vs fine-tuning with expected evidence.
2. **(Intermediate)** Build and validate a 500-example SFT dataset for a narrow extraction task with a held-out split.
3. **(Intermediate)** Estimate GPU memory for full fine-tuning, LoRA and QLoRA of a 7-billion-parameter model.
4. **(Advanced)** Fine-tune a small model with QLoRA; compare with the prompted base and a larger prompted model on quality, latency and cost.

## Mini Projects

Fine-tune a small model for invoice field extraction and compare it with the prompted LLM extractor in the document intelligence application (`context/projects/advanced.md`, A5).

## Official Documentation

- PEFT: https://huggingface.co/docs/peft · TRL: https://huggingface.co/docs/trl · Transformers: https://huggingface.co/docs/transformers
- Accelerate: https://huggingface.co/docs/accelerate · Datasets: https://huggingface.co/docs/datasets · Hub (licenses, model cards): https://huggingface.co/docs/hub

Last verified: Hugging Face docs index (PEFT, TRL, Accelerate) verified 2026-12-17; see `context/official-documentation.md`.

## Related Skills

- `transformers` — model and tokenizer foundations.
- `llm-engineering` — evaluation harness and serving calls.
- `generative-ai` — whether to fine-tune at all.
- `mlops` — registry and rollout.
