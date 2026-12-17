---
name: transformers
description: Transformer architecture and the Hugging Face Transformers library — self-attention, multi-head attention, positional information, encoder/decoder/encoder-decoder families (BERT-style, GPT-style, T5-style), tokenization, pretrained checkpoints and model cards, pinned revisions and safetensors, pipelines, AutoTokenizer/AutoModel, fine-tuning for classification with Trainer or a custom loop, evaluation, and efficient inference. Use when explaining how transformers work, choosing a pretrained model, fine-tuning an encoder for classification or extraction, or reviewing Hugging Face code.
---

# Transformers

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Understand the architecture behind modern NLP and LLMs, and use pretrained transformer models safely and effectively for classification, extraction and embeddings. Fine-tuning follows `rules/ml-quality.md`.

## Scope

**In scope:** transformer internals, model families, Hugging Face Transformers usage, fine-tuning encoders for supervised tasks, inference.

**Out of scope:** LLM application design, prompting and RAG (`generative-ai`, `llm-engineering`, `rag-development`); parameter-efficient fine-tuning of LLMs (`fine-tuning`); classical NLP (`natural-language-processing`); attention basics (`neural-networks`).

## When to Use

- "How does a transformer work?", "BERT vs GPT?".
- Fine-tuning a pretrained model for sentiment, intent, topic or NER.
- Choosing and loading a checkpoint from the Hugging Face Hub.

## Prerequisites

`neural-networks` (attention), `pytorch`.

## Learning Objectives

1. Explain self-attention, multi-head attention, residual connections and layer norm in a transformer block.
2. Distinguish encoder, decoder and encoder–decoder models and their uses.
3. Tokenize text and explain subword tokenization effects.
4. Load pinned, safe checkpoints and read model cards and licenses.
5. Fine-tune an encoder for classification and evaluate it against a classical baseline.
6. Run efficient batched inference.

## Core Concepts

**Transformer block:** multi-head self-attention → add & norm → position-wise feed-forward network → add & norm (most modern models use pre-norm). Multi-head attention runs several attention operations in parallel subspaces and concatenates them.

**Positional information:** attention is order-agnostic, so models add position information (learned or sinusoidal embeddings, or rotary embeddings in many recent LLMs).

**Families:**
| Family | Attention | Pretraining | Good for |
|---|---|---|---|
| Encoder (BERT-style) | Bidirectional | Masked language modeling | Classification, NER, embeddings, retrieval |
| Decoder (GPT-style) | Causal (left-to-right) | Next-token prediction | Generation, chat, general LLM use |
| Encoder–decoder (T5-style) | Encoder bidirectional + decoder causal with cross-attention | Denoising/seq2seq | Translation, summarization |

**Tokenization:** text → subword tokens (BPE, WordPiece, SentencePiece/Unigram) → IDs. Token counts drive cost and context limits; rare words and many non-English scripts take more tokens. Always use the tokenizer that matches the checkpoint.

**Context length:** attention cost grows with the square of sequence length in standard implementations; long inputs need truncation, chunking or efficient attention implementations.

**Pretrained checkpoints:** each has a model card (training data, intended use, limitations, license). Pin `revision` to a commit, prefer `safetensors` weights, and do not enable `trust_remote_code` unless reviewed (`rules/security.md` SE-12).

**Fine-tuning:** add a task head (for example a classification layer on the pooled representation) and train all or part of the model with a small learning rate (around 1e-5 to 5e-5 for full fine-tuning of base-size encoders), warmup and weight decay.

## Implementation

Quick inference with a pipeline (pinned revision):

```python
from transformers import pipeline

classifier = pipeline(
    "text-classification",
    model="distilbert/distilbert-base-uncased-finetuned-sst-2-english",
    revision="<commit-sha-from-the-model-page>",   # pin; do not rely on the moving main branch
)
print(classifier(["The delivery was fast and the product works.", "Support never answered."]))
```

Tokenization details:

```python
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained("distilbert/distilbert-base-uncased", revision=REVISION)
enc = tok(["Refund not received", "क्या मुझे रिफंड मिलेगा?"], truncation=True, max_length=128, padding=True,
          return_tensors="pt")
print(enc["input_ids"].shape, [tok.convert_ids_to_tokens(ids[:10]) for ids in enc["input_ids"]])
```

Fine-tuning an encoder for classification with `Trainer`:

```python
import numpy as np
from datasets import load_dataset
from sklearn.metrics import f1_score
from transformers import (AutoModelForSequenceClassification, AutoTokenizer, DataCollatorWithPadding,
                          Trainer, TrainingArguments)

MODEL, REVISION, SEED = "distilbert/distilbert-base-uncased", "<pinned-commit>", 42
ds = load_dataset("csv", data_files={"train": "data/train.csv", "validation": "data/val.csv"})
tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
ds = ds.map(lambda b: tok(b["text"], truncation=True, max_length=256), batched=True)

labels = sorted(set(ds["train"]["label"]))
model = AutoModelForSequenceClassification.from_pretrained(
    MODEL, revision=REVISION, num_labels=len(labels), use_safetensors=True)

def compute_metrics(eval_pred: tuple[np.ndarray, np.ndarray]) -> dict[str, float]:
    logits, y = eval_pred
    return {"macro_f1": f1_score(y, logits.argmax(-1), average="macro")}

args = TrainingArguments(
    output_dir="runs/intent-distilbert",
    learning_rate=3e-5, per_device_train_batch_size=32, per_device_eval_batch_size=64,
    num_train_epochs=4, weight_decay=0.01, warmup_ratio=0.1,
    eval_strategy="epoch", save_strategy="epoch", load_best_model_at_end=True,
    metric_for_best_model="macro_f1", seed=SEED, report_to="none",
)
trainer = Trainer(model=model, args=args, train_dataset=ds["train"], eval_dataset=ds["validation"],
                  data_collator=DataCollatorWithPadding(tok), compute_metrics=compute_metrics)
trainer.train()
```

(Argument names have changed across Transformers releases — for example `evaluation_strategy` became `eval_strategy` — so check the docs for the installed version.)

Batched inference without the pipeline:

```python
import torch

model.eval()
with torch.inference_mode():
    batch = tok(texts, truncation=True, max_length=256, padding=True, return_tensors="pt").to(model.device)
    probs = torch.softmax(model(**batch).logits, dim=-1)
```

## Advanced Topics

- **Token classification** (NER) with label alignment to subwords; **question answering** spans.
- **Sentence embeddings** from encoders (mean pooling, contrastive training) — see `embeddings`.
- **Efficient attention** (FlashAttention-style kernels, `scaled_dot_product_attention` in PyTorch).
- **Distillation and quantization** for faster inference; ONNX export via Optimum.
- **Long-context strategies:** sliding windows, hierarchical models, retrieval.
- **KV caching** in decoder generation (covered in `llm-engineering`).

## Common Mistakes

| Mistake | Fix |
|---|---|
| Mismatched tokenizer and model | Load both from the same checkpoint and revision |
| Unpinned `from_pretrained("name")` | Pin `revision`; record it |
| `trust_remote_code=True` by default | Only after reviewing the code, with a pinned revision (SE-12) |
| Learning rate 1e-3 for full fine-tuning | 1e-5–5e-5 with warmup |
| No classical baseline | TF-IDF + logistic regression first (`rules/ml-quality.md` ML-20) |
| Silent truncation of long texts | Measure token lengths; chunk or choose a longer-context model |
| Evaluating on the training distribution only | Held-out test set and slices (ML-10, ML-23) |
| Ignoring license/model-card limitations | Read and record them |

## Best Practices

- Start with the smallest model that might work; scale only with evidence.
- Record checkpoint, revision, tokenizer settings and training arguments in the run log (ML-31).
- Evaluate per class and on hard slices (negation, code-mixed language).

## Performance

- Dynamic padding (`DataCollatorWithPadding`) and length-grouped batching reduce wasted computation.
- Mixed precision (bf16 where supported) for training and inference; batch inference requests.
- Distilled models (DistilBERT-class) are much faster with modest quality loss — measure on your data.

## Security

- Pin and verify checkpoints; `safetensors` only from trusted publishers (SE-11, SE-12).
- Models can reproduce memorized training data; do not fine-tune on secrets or unredacted personal data (SE-21).
- Treat model outputs as untrusted input downstream (`rules/ai-quality.md` AI-04).

## Testing

- Tokenizer round-trip and max-length tests; a tiny-subset training smoke test; prediction-shape tests; behavioral tests (negation, invariance to names) (`rules/testing.md` TE-33).

## Production

- Serve with batched inference and a warm-up; set maximum input lengths at the API boundary.
- Monitor input length distribution, language mix and prediction distribution for drift.

## Exercises

1. **(Beginner)** Tokenize sentences in English and another language; compare token counts and explain cost implications.
2. **(Intermediate)** Fine-tune DistilBERT for intent classification and compare with TF-IDF + logistic regression on macro-F1, latency and model size.
3. **(Intermediate)** Implement a transformer encoder block in PyTorch and check output shapes and parameter counts.
4. **(Advanced)** Fine-tune a token-classification model for NER with subword label alignment; report entity-level F1.

## Mini Projects

Document classifier: fine-tuned encoder vs classical baseline with an evaluation report (Level 7 assignment 4), reused for routing in the document intelligence app (`context/projects/advanced.md`, A5).

## Official Documentation

- Transformers: https://huggingface.co/docs/transformers · Tokenizers: https://huggingface.co/docs/tokenizers · Datasets: https://huggingface.co/docs/datasets
- Hub (model cards, revisions): https://huggingface.co/docs/hub · safetensors: https://huggingface.co/docs/safetensors
- Hugging Face LLM course: https://huggingface.co/learn/llm-course

Last verified: Hugging Face docs index verified 2026-12-17; subpages listed in `context/official-documentation.md`.

## Related Skills

- `neural-networks` — attention fundamentals.
- `natural-language-processing` — text preprocessing and classical baselines.
- `fine-tuning` — LoRA/QLoRA for large models.
- `embeddings` — sentence and document vectors.
