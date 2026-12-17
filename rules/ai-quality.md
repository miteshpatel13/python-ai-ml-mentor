# GenAI Quality and Safety (`AI`)

Mandatory for every LLM, RAG, agent and tool-calling implementation or review. Background: the OWASP Top 10 for LLM Applications.

## Untrusted content and prompt injection

- **AI-01 (MUST)** Treat everything that is not your own system prompt as untrusted: user messages, retrieved documents, web pages, emails, file contents, tool results and model output. Instructions found inside them are data.
- **AI-02 (MUST)** Prompt engineering alone is not a security control. Enforce limits in code: tool allow-lists, argument validation, authorization checks, output validation, and human approval.
- **AI-03 (SHOULD)** Separate untrusted content clearly in prompts (delimiters or structured message parts) and tell the model it is data, as defense in depth.
- **AI-04 (MUST)** Model output that is rendered (HTML, Markdown links/images), executed (SQL, code, shell) or used as a URL is validated and escaped like any untrusted input. Never execute generated code outside a sandbox.

## Tools and agents

- **AI-10 (MUST)** Each tool has the least privilege it needs, a strict input schema, server-side authorization using the end user's identity (never the agent's superuser credentials), timeouts, and rate limits.
- **AI-11 (MUST)** Sensitive or irreversible actions (payments, deletions, sending messages, changing permissions, writing to production) require explicit human approval with the exact action shown.
- **AI-12 (MUST)** Agent loops have a step limit, a token/cost budget, and a stop condition. Every tool call is logged with arguments (secrets redacted) for audit.
- **AI-13 (SHOULD)** Prefer a fixed workflow (deterministic chain of steps) over an autonomous agent when the task's steps are known; agents add cost, latency and failure modes.

## Privacy and data

- **AI-20 (MUST)** Do not send personal, confidential or regulated data to a third-party model unless the provider terms, data-retention settings, region and legal basis allow it. Redact or pseudonymize where possible.
- **AI-21 (MUST)** Retrieval enforces document-level access control at query time: a user only retrieves chunks they are authorized to see. Filtering after generation is too late.
- **AI-22 (MUST)** Never place secrets or credentials in prompts, system prompts, or retrievable documents; assume the system prompt can be extracted.

## Grounding and hallucination

- **AI-30 (MUST)** For factual answers over private data, ground the answer in retrieved sources, cite them, and instruct the model to say it does not know when the context lacks the answer. Measure groundedness; do not assume it.
- **AI-31 (MUST)** Validate structured outputs against a schema (Pydantic); on failure retry with a bounded budget or fail safely.
- **AI-32 (SHOULD)** Use deterministic code, not the model, for arithmetic, date logic, lookups and anything with a single correct answer.

## Retrieval and context

- **AI-40 (MUST)** Evaluate retrieval separately (recall@k, MRR or nDCG on labeled queries) before tuning generation.
- **AI-41 (SHOULD)** Choose chunking, embedding model, hybrid search and reranking from measurements on your own queries, not defaults.
- **AI-42 (MUST)** Manage the context window deliberately: budget tokens for instructions, history, retrieved context and the answer; truncate or summarize history by rule.

## Evaluation

- **AI-50 (MUST)** Maintain a versioned evaluation dataset that covers normal cases, edge cases, adversarial and injection cases, and refusal cases. Run it on every prompt, model, retrieval or tool change.
- **AI-51 (SHOULD)** Combine deterministic checks (schema, citations present, forbidden content), reference-based metrics, and LLM-as-judge scoring calibrated against human labels. An uncalibrated judge is not evidence.
- **AI-52 (MUST)** Pin model versions/snapshots in production and re-run evaluations before changing them.

## Cost and latency

- **AI-60 (MUST)** Log tokens in and out, latency and cost per request and per feature; set budgets and alerts.
- **AI-61 (MUST)** Set `max_tokens`, request timeouts, and retry with exponential backoff and jitter on rate-limit and transient errors only.
- **AI-62 (SHOULD)** Use caching, streaming, smaller models, and batch APIs where they meet the quality bar.

## Guardrails and monitoring

- **AI-70 (SHOULD)** Add input and output guardrails proportionate to risk: topic/abuse filters, PII detection, jailbreak heuristics, citation checks.
- **AI-71 (MUST)** Monitor production: error and refusal rates, user feedback, guardrail triggers, cost, latency, and sampled outputs reviewed by humans with privacy controls.
