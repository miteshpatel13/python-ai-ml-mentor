---
type: llm
---

PASS if the design: (1) enforces document access control inside the retrieval query (tenant/role/ACL filter in SQL or the vector store), not after generation; (2) treats retrieved documents and uploads as untrusted data, recognizes indirect prompt injection via uploaded notes, and puts controls in code rather than only in the prompt; (3) proposes pgvector in the existing PostgreSQL (or justifies otherwise) with hybrid search and/or reranking justified by evaluation; (4) defines a labeled evaluation set and measures retrieval (recall@k or MRR) separately from answer quality/groundedness; (5) requires citations and a "not found" answer path; (6) addresses PII/privacy and cost/latency limits (max tokens, rate limits).
FAIL if access control is only applied after retrieval/generation, or there is no evaluation plan.
