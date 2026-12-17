---
name: natural-language-processing
description: NLP fundamentals — text normalization and Unicode, tokenization, n-grams, bag-of-words and TF-IDF, classical text classification baselines, word and sentence embeddings, named entity recognition, sequence labeling, language modeling basics and perplexity, multilingual and code-mixed text, evaluation (precision/recall/F1 per class, entity-level F1), and when to use classical NLP, fine-tuned encoders, or LLMs. Use when building text classification, extraction or search features, choosing an NLP approach, or teaching NLP foundations before GenAI.
---

# Natural Language Processing

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Give the foundations needed to work with text well: how text becomes numbers, which baseline to build first, how to evaluate, and when an LLM is genuinely the better tool. Governed by `rules/ml-quality.md` for trained models and `rules/ai-quality.md` when LLMs are used.

## Scope

**In scope:** preprocessing, representations, classical models, NER and sequence labeling, language-model basics, multilingual concerns, evaluation, approach selection.

**Out of scope:** transformer internals and fine-tuning (`transformers`); LLM applications (`generative-ai`, `llm-engineering`); dense retrieval (`embeddings`, `rag-development`).

## When to Use

- A text classification, tagging, extraction or similarity task.
- Deciding between TF-IDF, a fine-tuned encoder and an LLM.
- Handling messy, multilingual or code-mixed text (for example Hinglish).

## Prerequisites

`machine-learning`, `python-foundation` (strings and Unicode).

## Learning Objectives

1. Normalize text safely (Unicode, case, whitespace) without destroying signal.
2. Build TF-IDF + linear model baselines and interpret them.
3. Explain word vs subword tokenization and their trade-offs.
4. Evaluate classifiers and extractors with per-class and entity-level metrics.
5. Explain perplexity and next-token prediction.
6. Choose an approach by data size, latency, cost and accuracy needs.

## Core Concepts

**Text normalization:** Unicode normalization (NFC/NFKC), lowercasing (loses information for NER), whitespace cleanup, handling URLs, emails and numbers. Over-cleaning (removing stopwords or punctuation) often hurts modern models; keep raw text alongside cleaned text.

**Tokenization:** word-level (vocabulary explosion, out-of-vocabulary words), character-level (long sequences), subword (BPE/WordPiece/SentencePiece — the modern compromise).

**Bag-of-words and TF-IDF:** documents as sparse term-weight vectors; n-grams capture short phrases. With linear models they form strong, fast, interpretable baselines, especially with little data.

**Embeddings:** dense vectors where similar meanings are close. Static word embeddings (word2vec, GloVe) give one vector per word; contextual embeddings from transformers depend on the sentence.

**Sequence labeling (NER, POS):** a label per token, typically BIO tagging; evaluate at the entity level, not token level.

**Language models:** assign probabilities to sequences via next-token prediction; perplexity = exp(average negative log-likelihood) — lower is better, but only comparable with the same tokenizer and data.

**Approach selection:**
| Situation | Start with |
|---|---|
| Thousands of labeled examples, latency/cost sensitive | TF-IDF + logistic regression, then a fine-tuned small encoder |
| Few labels, many classes, changing taxonomy | LLM zero/few-shot with evaluation, possibly embeddings + nearest neighbors |
| Extraction of structured fields | LLM with schema validation, or fine-tuned token classifier at scale |
| Semantic search | Embeddings + hybrid retrieval (`rag-development`) |

## Implementation

Strong classical baseline with interpretable weights:

```python
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

X_train, X_test, y_train, y_test = train_test_split(texts, labels, test_size=0.2, stratify=labels, random_state=0)
clf = make_pipeline(
    TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_df=0.9, sublinear_tf=True, strip_accents="unicode"),
    LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced"),
)
clf.fit(X_train, y_train)
print(classification_report(y_test, clf.predict(X_test), digits=3))

vec, lr = clf[0], clf[-1]
terms = np.array(vec.get_feature_names_out())
for i, cls in enumerate(lr.classes_):
    print(cls, terms[np.argsort(lr.coef_[i])[-8:]][::-1])
```

Unicode-safe normalization:

```python
import re
import unicodedata

URL = re.compile(r"https?://\S+")

def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = URL.sub(" <url> ", text)
    return re.sub(r"\s+", " ", text).strip()
```

Character n-grams for noisy or code-mixed text:

```python
noisy_clf = make_pipeline(
    TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, sublinear_tf=True),
    LogisticRegression(max_iter=2000, class_weight="balanced"),
)
```

Entity-level evaluation for NER (using the `seqeval` package):

```python
from seqeval.metrics import classification_report as ner_report

y_true = [["B-ORG", "I-ORG", "O", "B-LOC"]]
y_pred = [["B-ORG", "O", "O", "B-LOC"]]
print(ner_report(y_true, y_pred))   # partial ORG span counts as an error at the entity level
```

Perplexity from a causal language model:

```python
import math

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

tok = AutoTokenizer.from_pretrained(LM_NAME, revision=LM_REVISION)
lm = AutoModelForCausalLM.from_pretrained(LM_NAME, revision=LM_REVISION, use_safetensors=True).eval()
with torch.inference_mode():
    enc = tok("Payments settle in two business days.", return_tensors="pt")
    loss = lm(**enc, labels=enc["input_ids"]).loss
print("perplexity", round(math.exp(loss.item()), 2))
```

## Advanced Topics

- **Weak supervision and active learning** to label efficiently.
- **Zero-shot classification** with natural-language inference models or LLMs, evaluated on a labeled sample.
- **Topic modeling:** LDA classically; embedding clustering in modern practice.
- **Language identification and transliteration** for multilingual pipelines.
- **Hierarchical/multi-label classification** with per-label thresholds.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Starting with an LLM without a baseline or eval set | TF-IDF baseline + labeled evaluation (`rules/ml-quality.md` ML-20) |
| Aggressive cleaning that removes negations or casing | Minimal normalization; test its effect |
| Accuracy on imbalanced intents | Macro-F1 and per-class reports (ML-21) |
| Token-level F1 for NER | Entity-level F1 |
| Near-duplicate texts across splits (templates, retweets) | Deduplicate before splitting (ML-13) |
| Comparing perplexity across tokenizers | Compare only with the same tokenizer and data |
| Ignoring language mix in production traffic | Measure languages; evaluate per language slice |

## Best Practices

- Keep a labeled, versioned evaluation set that reflects production text.
- Inspect errors manually; categorize them before changing models.
- Prefer the cheapest approach that meets the bar on evaluation data.

## Performance

- TF-IDF models infer in microseconds per document on CPU; transformers in milliseconds with batching; LLM calls in hundreds of milliseconds to seconds plus per-token cost.
- Cache vectorization for repeated texts; batch inference.

## Security

- Text often contains personal data (names, phone numbers, addresses): detect and redact before logging, labeling vendors or third-party APIs (`rules/security.md` SE-21, `rules/ai-quality.md` AI-20).
- Text inputs to LLM-based NLP carry prompt-injection risk (AI-01).

## Testing

- Behavioral tests: negation, typos, synonyms, entity swaps (`rules/testing.md` TE-33).
- Normalization unit tests with Unicode edge cases (combining characters, full-width forms, emojis).

## Production

- Log input length and language distribution; monitor for drift (new slang, new product names).
- Retrain or update few-shot examples on a schedule with fresh labeled data.

## Exercises

1. **(Beginner)** Build a TF-IDF + logistic regression spam classifier and list the most indicative terms.
2. **(Intermediate)** Compare word and character n-grams on noisy, code-mixed text; explain the result.
3. **(Intermediate)** Evaluate an NER model at token and entity level; explain the difference with examples.
4. **(Advanced)** Compare TF-IDF, a fine-tuned encoder and an LLM few-shot classifier on accuracy, latency and cost per 1,000 texts; recommend one.

## Mini Projects

Support-ticket triage: classify ticket intent and extract order IDs, with a classical baseline, an encoder model and an LLM variant compared on one evaluation set (feeds the AI-powered business application in `context/projects/production.md`, P3).

## Official Documentation

- scikit-learn text feature extraction (in the user guide): https://scikit-learn.org/stable/user_guide.html
- Transformers: https://huggingface.co/docs/transformers · Tokenizers: https://huggingface.co/docs/tokenizers
- Hugging Face LLM course: https://huggingface.co/learn/llm-course · Sentence Transformers: https://sbert.net/

Last verified: Hugging Face index verified 2026-12-17; others listed in `context/official-documentation.md`.

## Related Skills

- `transformers` — fine-tuning encoders.
- `embeddings` — dense representations for similarity and search.
- `llm-engineering` — LLM-based NLP with evaluation.
- `model-evaluation` — metrics and comparisons.
