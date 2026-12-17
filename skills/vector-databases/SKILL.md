---
name: vector-databases
description: Vector storage and search — exact vs approximate nearest neighbor search, HNSW and IVF indexes and their recall/latency/memory trade-offs, pgvector in PostgreSQL (vector columns, distance operators, HNSW indexes, filtering), FAISS for in-process search, dedicated vector databases (for example Qdrant), metadata filtering and multi-tenancy, hybrid keyword + vector search, upserts and deletions, and evaluating index recall. Use when choosing where to store embeddings, designing vector search with filters or tenants, tuning ANN indexes, or reviewing vector store code.
---

# Vector Databases

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Store and search embeddings with the right accuracy, speed, cost and access control — usually without adding a new database. Governed by `rules/ai-quality.md` (AI-21, AI-40, AI-41).

## Scope

**In scope:** ANN concepts, index types and tuning, pgvector, FAISS, dedicated vector databases, filtering, multi-tenancy, hybrid search mechanics, operations.

**Out of scope:** producing embeddings (`embeddings`); chunking, reranking and answer generation (`rag-development`); general SQL/ORM (`python-backend`).

## When to Use

- Choosing a vector store; designing schema, filters and tenancy.
- Search too slow, recall too low, or memory too high.
- Implementing hybrid search.

## Prerequisites

`embeddings`; `python-backend` for PostgreSQL usage.

## Learning Objectives

1. Explain exact vs approximate search and measure ANN recall.
2. Tune HNSW (and IVF) parameters for recall vs latency.
3. Implement vector search with metadata filters and tenant isolation in pgvector.
4. Combine keyword and vector results with reciprocal rank fusion.
5. Choose between pgvector, FAISS and a dedicated vector database.

## Core Concepts

**Exact search** compares the query with every vector (perfect recall, O(n)); fine up to tens or hundreds of thousands of vectors. **Approximate nearest neighbor (ANN)** indexes trade a little recall for large speed-ups.

**HNSW** (hierarchical navigable small world graph): excellent recall/latency, more memory, slower builds. Parameters: `m` (graph degree) and `ef_construction` at build time; `ef_search` at query time (higher → better recall, slower).

**IVF** (inverted file): clusters vectors into lists and searches the nearest `probes` lists; lower memory, needs training on representative data; recall depends on `lists`/`probes`.

**Filtering:** combining a metadata filter (tenant, permissions, date) with ANN can reduce recall if the index returns top-k before filtering. Strategies: filter-aware indexes, over-fetch then filter, partition by tenant, or exact search on small filtered subsets. Verify with recall tests on filtered queries.

**Multi-tenancy and access control:** every query must be constrained by the caller's tenant and permissions inside the database query — not after retrieval (AI-21).

**Hybrid search:** keyword search (BM25 or PostgreSQL full-text search) catches exact terms, IDs and rare words; vector search catches paraphrases. Reciprocal rank fusion (RRF) merges ranked lists without score calibration: score = Σ 1/(k + rank).

**Choosing a store** (`context/technology-selection.md`): pgvector when you already run PostgreSQL (transactions, joins, access control, backups in one place); FAISS for in-process, read-mostly indexes; a dedicated vector database for very large scale, heavy filtering at scale, or built-in multi-tenancy features.

## Implementation

pgvector schema with tenant and ACL metadata (verify syntax against the pgvector README for your version):

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE doc_chunks (
    id           bigserial PRIMARY KEY,
    tenant_id    bigint      NOT NULL,
    document_id  bigint      NOT NULL,
    acl_group    text        NOT NULL,           -- who may read this chunk
    chunk_index  int         NOT NULL,
    content      text        NOT NULL,
    content_tsv  tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    embedding    vector(384) NOT NULL,           -- matches the embedding model's dimension
    embed_model  text        NOT NULL,
    UNIQUE (document_id, chunk_index, embed_model)
);

CREATE INDEX doc_chunks_embedding_hnsw ON doc_chunks USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
CREATE INDEX doc_chunks_tsv ON doc_chunks USING gin (content_tsv);
CREATE INDEX doc_chunks_tenant ON doc_chunks (tenant_id, acl_group);
```

Filtered vector search from Python with SQLAlchemy (parameters bound, tenant enforced):

```python
from sqlalchemy import text

VECTOR_SEARCH = text("""
    SELECT id, document_id, content, 1 - (embedding <=> CAST(:q AS vector)) AS similarity
    FROM doc_chunks
    WHERE tenant_id = :tenant_id
      AND acl_group = ANY(:groups)
      AND embed_model = :model
    ORDER BY embedding <=> CAST(:q AS vector)
    LIMIT :k
""")

def vector_search(session, query_vec, tenant_id: int, groups: list[str], model: str, k: int = 20):
    session.execute(text("SET LOCAL hnsw.ef_search = 100"))       # per-transaction recall/latency knob
    vec_literal = "[" + ",".join(f"{x:.6f}" for x in query_vec) + "]"
    return session.execute(VECTOR_SEARCH, {"q": vec_literal, "tenant_id": tenant_id, "groups": groups,
                                           "model": model, "k": k}).all()
```

(The `pgvector` Python package provides SQLAlchemy and driver integrations that avoid string literals; prefer it in real code.)

Keyword search and reciprocal rank fusion:

```python
KEYWORD_SEARCH = text("""
    SELECT id, ts_rank_cd(content_tsv, websearch_to_tsquery('english', :q)) AS rank
    FROM doc_chunks
    WHERE tenant_id = :tenant_id AND acl_group = ANY(:groups)
      AND content_tsv @@ websearch_to_tsquery('english', :q)
    ORDER BY rank DESC
    LIMIT :k
""")

def rrf(*ranked_id_lists: list[int], k: int = 60) -> list[int]:
    scores: dict[int, float] = {}
    for ids in ranked_id_lists:
        for rank, doc_id in enumerate(ids, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=scores.__getitem__, reverse=True)
```

FAISS in-process index with an exact baseline for recall measurement:

```python
import faiss
import numpy as np

d = vectors.shape[1]
exact = faiss.IndexFlatIP(d)                 # inner product on normalized vectors = cosine
exact.add(vectors)
hnsw = faiss.IndexHNSWFlat(d, 32, faiss.METRIC_INNER_PRODUCT)
hnsw.hnsw.efConstruction = 80
hnsw.add(vectors)
hnsw.hnsw.efSearch = 64

_, truth = exact.search(queries, 10)
_, approx = hnsw.search(queries, 10)
recall_at_10 = np.mean([len(set(t) & set(a)) / 10 for t, a in zip(truth, approx)])
print(f"ANN recall@10 = {recall_at_10:.3f}")
```

## Advanced Topics

- **Partitioning** by tenant or time for very large tables; per-tenant indexes for strict isolation.
- **Quantization in the index** (product quantization, scalar/binary quantization) for memory reduction.
- **Iterative/filtered index scans** in newer pgvector versions to improve filtered recall — check release notes for your version.
- **Re-indexing strategy** after large bulk loads (build indexes after loading for speed).
- **Deletion and GDPR erasure:** delete chunks and vectors with the source document; verify no stale copies in caches.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Adding a vector database "because RAG" | pgvector or FAISS until measurements say otherwise (`rules/architecture.md` AR-40) |
| Filtering by tenant after retrieving top-k | Filter in the query; test filtered recall (AI-21) |
| Wrong distance operator for the model | Cosine ops for normalized cosine models |
| Never measuring ANN recall | Compare with exact search on a sample |
| Mixing embedding models in one column | Store `embed_model`; filter or separate tables |
| Building HNSW before a bulk load | Load, then build the index |
| SQL with interpolated user text | Bound parameters (`rules/security.md` SE-02) |

## Best Practices

- Keep source text, metadata, ACLs and vectors together with transactional updates where possible.
- Measure: ANN recall vs exact, latency percentiles, memory, on realistic filtered queries.
- Version embedding models in the schema.

## Performance

- HNSW memory ≈ vectors × (dimensions × bytes + graph overhead); size RAM so the index fits.
- Tune `ef_search` per query class; cache frequent queries' results where data changes slowly.
- Use exact search for small filtered subsets (it can be faster and fully accurate).

## Security

- Tenant and ACL predicates on every query; tests that prove cross-tenant retrieval is impossible (AI-21).
- Vector stores contain derived personal data; encrypt at rest, restrict access, include in data-deletion processes (SE-21).
- Poisoned documents in the corpus can inject instructions into RAG answers; control who can add content (OWASP LLM08).

## Testing

- Integration tests against a real PostgreSQL with pgvector in a container (`rules/testing.md` TE-07): tenant isolation, ACL filtering, upsert/delete, RRF ordering.
- Recall regression test against exact search.

## Production

- Monitor query latency, index size, recall samples and ingestion lag.
- Back up with the rest of PostgreSQL; plan re-embedding migrations.

## Exercises

1. **(Beginner)** Store 10,000 embeddings in pgvector and run exact vs HNSW queries; compare latency.
2. **(Intermediate)** Measure recall@10 vs `ef_search` for HNSW; choose a setting for a 50 ms p95 budget.
3. **(Intermediate)** Implement hybrid search with RRF and show a query where it beats both components.
4. **(Advanced)** Design multi-tenant isolation for 500 tenants of very different sizes; benchmark filtered recall and latency.

## Mini Projects

Retrieval layer of the RAG chatbot (`context/projects/advanced.md`, A4): pgvector with ACLs, hybrid search with RRF, recall and isolation tests.

## Official Documentation

- pgvector: https://github.com/pgvector/pgvector · PostgreSQL: https://www.postgresql.org/docs/
- FAISS: https://faiss.ai/ · Qdrant: https://qdrant.tech/documentation/
- SQLAlchemy: https://docs.sqlalchemy.org/

Last verified: listed in `context/official-documentation.md`; run `scripts/check_doc_links.py`.

## Related Skills

- `embeddings` — what goes into the store.
- `rag-development` — retrieval pipeline and reranking.
- `python-backend` — PostgreSQL and SQLAlchemy practice.
- `ai-security` — vector and embedding weaknesses.
