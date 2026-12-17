---
name: embeddings
description: Text (and multimodal) embeddings — what embedding vectors represent, similarity measures (cosine, dot product, Euclidean) and normalization, choosing and evaluating embedding models on your own queries, Sentence Transformers and hosted embedding APIs, query vs document encoding and instructions, batching and caching, dimensionality and storage cost, multilingual embeddings, and uses in semantic search, clustering, deduplication and classification. Use when choosing an embedding model, computing similarity, building semantic search, or debugging poor retrieval quality.
---

# Embeddings

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Represent text so that similar meaning means nearby vectors, choose the embedding model by measurement on your data, and use embeddings efficiently. Retrieval quality — and so RAG quality — starts here. Governed by `rules/ai-quality.md` (AI-40, AI-41).

## Scope

**In scope:** embedding concepts, similarity math, model selection and evaluation, encoding practice, cost, applications.

**Out of scope:** storing and indexing vectors (`vector-databases`); the RAG pipeline (`rag-development`); training transformers (`transformers`, `fine-tuning`).

## When to Use

- Building semantic search, recommendations by content, deduplication or clustering of text.
- Picking between embedding models or dimensions.
- Retrieval returns irrelevant results.

## Prerequisites

`mathematics-for-ml` (dot products, norms), `natural-language-processing`.

## Learning Objectives

1. Explain what an embedding captures and its limits.
2. Compute cosine similarity correctly and know when vectors must be normalized.
3. Build a labeled query set and evaluate embedding models by recall@k and MRR.
4. Encode queries and documents correctly for asymmetric models.
5. Batch, cache and version embeddings.
6. Choose dimensions and precision for cost/quality trade-offs.

## Core Concepts

**Embedding:** a dense vector produced by a model trained so that related texts (paraphrases, question–answer pairs) are close. Embeddings capture topical and semantic similarity well, and exact identifiers, numbers, negation and rare terms poorly — the reason hybrid search exists.

**Similarity:** cosine similarity = dot product of L2-normalized vectors. If vectors are normalized, dot product, cosine and Euclidean ranking agree. Use the metric the model was trained for.

**Symmetric vs asymmetric tasks:** paraphrase similarity uses the same encoding for both sides; search (short query vs long passage) often benefits from models trained for retrieval, some of which expect query/passage prefixes or instructions — follow the model card.

**Evaluation on your data:** public leaderboards measure general benchmarks; your domain (Indian GST terms, product codes, Hinglish queries) can reorder models. Label 50–200 real queries with their relevant documents and compare recall@k and MRR (AI-40).

**Dimensions and precision:** more dimensions can mean better quality but more storage and slower search. Some models support truncating dimensions (Matryoshka-style training); quantization (float16, int8, binary) cuts memory with measurable quality loss.

**Versioning:** vectors from different models (or versions) are not comparable. Changing the model means re-embedding the corpus.

## Implementation

Encode and compare with Sentence Transformers (pin the revision):

```python
import numpy as np
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", revision=EMBED_REVISION)
docs = ["How to file GST returns for a small business",
        "Resetting your account password",
        "GSTR-1 filing deadline and late fees"]
doc_vecs = model.encode(docs, batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
query_vec = model.encode(["when is the gst return due"], normalize_embeddings=True)[0]

scores = doc_vecs @ query_vec          # cosine similarity because vectors are normalized
for i in np.argsort(-scores):
    print(f"{scores[i]:.3f}  {docs[i]}")
```

Evaluating candidate embedding models on labeled queries:

```python
from collections.abc import Callable

def evaluate_retrieval(encode: Callable[[list[str]], np.ndarray], corpus: dict[str, str],
                       queries: dict[str, str], relevant: dict[str, set[str]], k: int = 5) -> dict[str, float]:
    ids = list(corpus)
    D = encode([corpus[i] for i in ids])
    Q = encode(list(queries.values()))
    sims = Q @ D.T
    recall, rr = [], []
    for row, qid in enumerate(queries):
        ranked = [ids[j] for j in np.argsort(-sims[row])]
        rel = relevant[qid]
        recall.append(len(rel & set(ranked[:k])) / len(rel))
        first = next((r for r, doc_id in enumerate(ranked, start=1) if doc_id in rel), None)
        rr.append(1 / first if first else 0.0)
    return {f"recall@{k}": float(np.mean(recall)), "mrr": float(np.mean(rr))}

for name in CANDIDATE_MODELS:
    m = SentenceTransformer(name, revision=REVISIONS[name])
    print(name, evaluate_retrieval(lambda t, m=m: m.encode(t, normalize_embeddings=True), corpus, queries, qrels))
```

Embedding cache keyed by model and content hash:

```python
import hashlib
import sqlite3

class EmbeddingCache:
    def __init__(self, path: str, model_id: str) -> None:
        self._db = sqlite3.connect(path)
        self._db.execute("CREATE TABLE IF NOT EXISTS emb (key TEXT PRIMARY KEY, vec BLOB)")
        self._model_id = model_id

    def _key(self, text: str) -> str:
        return hashlib.sha256(f"{self._model_id}\x00{text}".encode()).hexdigest()

    def get_or_compute(self, texts: list[str], encode: Callable[[list[str]], np.ndarray]) -> np.ndarray:
        keys = [self._key(t) for t in texts]
        found = {k: np.frombuffer(v, dtype=np.float32) for k, v in
                 self._db.execute(f"SELECT key, vec FROM emb WHERE key IN ({','.join('?' * len(keys))})", keys)}
        missing = [t for t, k in zip(texts, keys) if k not in found]
        if missing:
            vecs = encode(missing).astype(np.float32)
            rows = [(self._key(t), v.tobytes()) for t, v in zip(missing, vecs)]
            self._db.executemany("INSERT OR REPLACE INTO emb VALUES (?, ?)", rows)
            self._db.commit()
            found.update({k: v for (k, _), v in zip(rows, vecs)})
        return np.stack([found[k] for k in keys])
```

Near-duplicate detection:

```python
sim = doc_vecs @ doc_vecs.T
np.fill_diagonal(sim, 0)
dupe_pairs = np.argwhere(np.triu(sim) > 0.95)
```

## Advanced Topics

- **Fine-tuning embeddings** on in-domain query–document pairs (contrastive loss) when evaluation plateaus.
- **Multilingual and cross-lingual models** for mixed-language corpora; evaluate per language.
- **Late-interaction models** (ColBERT-style) and **sparse learned representations** for higher-quality retrieval at higher cost.
- **Multimodal embeddings** (image–text) for product search.
- **Hubness and anisotropy** problems in high dimensions; normalization and centering help.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Choosing a model from a leaderboard only | Evaluate on your labeled queries (AI-41) |
| Mixing vectors from different models/versions | Version embeddings; re-embed on change |
| Dot product on unnormalized vectors when the model expects cosine | Normalize or use the right metric |
| Ignoring query/passage prefixes the model requires | Follow the model card |
| Embedding huge documents as one vector | Chunk first (`rag-development`) |
| Expecting embeddings to match IDs, SKUs, numbers | Hybrid search with keyword matching |
| Re-embedding unchanged documents every run | Content-hash cache |

## Best Practices

- Keep model ID, revision, dimension and normalization with every stored vector.
- Batch encoding; use GPUs for large corpora; cache by content hash.
- Treat embedding model changes as migrations with evaluation.

## Performance

- Cost = corpus tokens × price (hosted) or GPU hours (self-hosted); queries are cheap individually but add latency — keep the query encoder warm.
- Storage = vectors × dimensions × bytes; halve with float16, cut further with int8/binary after measuring recall loss.

## Security

- Embeddings can leak information about the source text (inversion attacks); protect vector stores like the original data and apply the same access controls (`rules/ai-quality.md` AI-21).
- Do not embed secrets; redact personal data where not needed (`rules/security.md` SE-21).
- Third-party embedding APIs receive your text; check data-handling terms (AI-20).

## Testing

- Unit tests for normalization and caching; a retrieval evaluation test in CI that fails if recall@k drops below the agreed threshold (`rules/testing.md` TE-42).

## Production

- Re-embedding plan for model upgrades (dual-write, backfill, switch, delete old).
- Monitor query latency and the distribution of top-1 similarity scores (drops can indicate drift or broken encoding).

## Exercises

1. **(Beginner)** Show that cosine similarity equals the dot product of normalized vectors.
2. **(Intermediate)** Label 50 queries for a FAQ corpus and compare two embedding models by recall@5 and MRR.
3. **(Intermediate)** Find near-duplicate support articles with embeddings and verify a sample manually.
4. **(Advanced)** Quantize embeddings to int8 and binary; measure memory and recall@10 changes.

## Mini Projects

Retrieval evaluation for the RAG chatbot (`context/projects/advanced.md`, A4): two embedding models × two chunking strategies, reported by recall@5 and MRR.

## Official Documentation

- Sentence Transformers: https://sbert.net/
- Hugging Face Hub (model cards, revisions): https://huggingface.co/docs/hub
- Claude API docs: https://docs.claude.com/ · OpenAI API docs: https://developers.openai.com/api/docs

Last verified: Sentence Transformers and Hub indexes verified 2026-12-17; others listed in `context/official-documentation.md`.

## Related Skills

- `vector-databases` — storing and searching vectors at scale.
- `rag-development` — chunking and retrieval pipelines.
- `natural-language-processing` — text fundamentals.
- `unsupervised-learning` — clustering embeddings.
