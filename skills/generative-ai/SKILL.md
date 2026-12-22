---
name: generative-ai
description: The generative AI application workflow (curriculum Level 8) — framing an LLM feature, risk and data classification, choosing between deterministic code, prompting, RAG, tool calling, agents and fine-tuning, evaluation-first development, model selection, architecture of LLM systems, security (OWASP Top 10 for LLM applications), cost and latency budgets, and the path to production. Use when starting or reviewing any LLM, chatbot, RAG, extraction or agent project, or when deciding which GenAI technique fits a problem.
---

# Generative AI Workflow

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Build LLM features that are useful, measurable, safe and affordable. This skill sets the order of work and the decisions; the specialized GenAI skills implement each part. Governed by `rules/ai-quality.md`.

## Scope

**In scope:** framing, technique selection, evaluation-first process, system architecture, risk, cost, production path.

**Out of scope:** implementation details of prompts (`prompt-engineering`), model calls (`llm-engineering`), retrieval (`embeddings`, `vector-databases`, `rag-development`), adaptation (`fine-tuning`), agents (`ai-agents`), MCP (`mcp-development`), threats in depth (`ai-security`).

## When to Use

- "We want to add AI/a chatbot/an assistant to X."
- Choosing between RAG, fine-tuning and agents.
- Reviewing a GenAI design before building.

## Prerequisites

`python-backend` (for services), `natural-language-processing`; `transformers` for architecture background.

## Learning Objectives

1. Frame an LLM feature with users, inputs, outputs, actions and the cost of errors.
2. Choose the simplest technique that can meet the requirement.
3. Create an evaluation set before building.
4. Design an LLM system with separated, testable components.
5. Map risks to OWASP LLM Top 10 categories and controls.
6. Estimate cost and latency and set budgets.

## Core Concepts

**LLMs are probabilistic text generators** conditioned on a prompt: capable, but they can be wrong with confidence, follow injected instructions, and vary between calls and model versions. Design so that errors are caught, bounded or harmless.

**Technique ladder** (move right only when evaluation shows the need):

```text
deterministic code → single prompt → prompt + structured output → RAG (knowledge) → tools (actions/data)
                  → fixed multi-step workflow → agent (model chooses steps) → fine-tuning (behavior/format/style)
```

| Need | Technique |
|---|---|
| Answer from private or changing knowledge | RAG |
| Act on systems or fetch live data | Tool calling (MCP if reused across clients) |
| Consistent format, tone or narrow task behavior at scale | Fine-tuning (often LoRA) after prompting plateaus |
| Open-ended multi-step tasks with unknown steps | Agent, with strict limits |
| Exact calculation, lookup, rule | Code, not the model (`rules/ai-quality.md` AI-32) |

**Evaluation-first.** Without an evaluation set, prompt changes are guesses. Build 30–100 representative cases (normal, edge, adversarial, unanswerable) with expected properties before iterating (AI-50).

**System components:** input validation and guardrails → context assembly (instructions, history, retrieved data) → model call (client with retries, timeouts, budgets) → output validation → actions (with authorization and approval) → logging and metrics. Each is testable alone (`rules/architecture.md` AR-33).

**Risks (OWASP Top 10 for LLM Applications, 2025):** prompt injection; sensitive information disclosure; supply chain; data and model poisoning; improper output handling; excessive agency; system prompt leakage; vector and embedding weaknesses; misinformation; unbounded consumption. `ai-security` maps each to controls.

**Model selection:** pick by quality on *your* evaluation set, latency, cost, context length, data-handling terms, and deployment constraints. Pin the version (AI-52). Smaller models often suffice for classification and extraction.

## Implementation

A feature brief template the `genai-engineer` agent fills in:

```markdown
## Feature: Support reply drafting
Users: support agents (internal) · Input: ticket text + order data · Output: draft reply (agent edits before sending)
Data classes: customer PII (name, email, order) → provider must not retain data; redact phone numbers
Actions: none (draft only) → low agency
Error cost: wrong refund promise → reputational/financial → must cite policy; never state amounts not in data
Technique: RAG over policy docs + tool `get_order` (read-only, scoped to ticket's customer)
Evaluation: 80 tickets (60 normal, 10 edge, 10 adversarial incl. injection in ticket text)
  Metrics: policy-grounded (judge calibrated on 40 human labels) ≥ 90%, hallucinated amounts = 0, p95 latency ≤ 6 s
Budget: ≤ 0.8 INR per draft at expected volume; alert at 80% of monthly budget
```

A minimal evaluation harness skeleton (deterministic checks first):

```python
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EvalCase:
    id: str
    input: str
    must_include: list[str]
    must_not_include: list[str]
    category: str   # normal | edge | adversarial | unanswerable


def load_cases(path: Path) -> list[EvalCase]:
    return [EvalCase(**json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_eval(cases: list[EvalCase], generate: Callable[[str], str]) -> dict[str, float]:
    results: dict[str, list[bool]] = {}
    for case in cases:
        output = generate(case.input).lower()
        ok = all(s.lower() in output for s in case.must_include) and \
             not any(s.lower() in output for s in case.must_not_include)
        results.setdefault(case.category, []).append(ok)
    return {cat: sum(v) / len(v) for cat, v in results.items()}
```

Budget estimate before building (prices are configuration — check the provider's current price list):

```python
from decimal import Decimal

def monthly_cost(requests_per_day: int, in_tokens: int, out_tokens: int,
                 price_in_per_mtok: Decimal, price_out_per_mtok: Decimal, days: int = 30) -> Decimal:
    per_request = (in_tokens * price_in_per_mtok + out_tokens * price_out_per_mtok) / Decimal(1_000_000)
    return per_request * requests_per_day * days

# e.g. 50,000 drafts/day, 3,000 input + 400 output tokens each, two candidate models
for name, p_in, p_out in [("small", Decimal("0.80"), Decimal("4.00")), ("large", Decimal("3.00"), Decimal("15.00"))]:
    print(name, monthly_cost(50_000, 3_000, 400, p_in, p_out).quantize(Decimal("1")), "USD/month")
```

## Advanced Topics

- **LLM-as-judge** calibrated against human labels (AI-51); pairwise comparisons for subjective quality.
- **Routing:** cheap model first, escalate hard cases to a larger model; each route passes the task's evaluation first (AI-65, code in `llm-engineering`).
- **Self-hosting open-weight models** (vLLM) for data residency or high volume; capacity planning becomes your job.
- **Multimodal inputs** (images, PDFs) for document intelligence.
- **Human-in-the-loop design:** drafts, approvals, confidence thresholds, feedback capture.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Building an agent for a fixed workflow | Fixed workflow first (AI-13) |
| Iterating prompts without an evaluation set | Evaluation set first (AI-50) |
| Fine-tuning to add knowledge that changes | RAG for knowledge; fine-tuning for behavior |
| Trusting output in downstream systems | Validate and escape (AI-04, AI-31) |
| Sending PII to a provider without checking terms | Data classification and provider review (AI-20) |
| No cost or rate limits | Budgets, `max_tokens`, rate limits (AI-60, AI-61) |
| Unpinned model aliases in production | Pin versions; re-evaluate on change (AI-52) |

## Best Practices

- Write the feature brief and evaluation set before code.
- Keep the provider behind a thin interface so models can be swapped and stubbed in tests.
- Human review for high-impact outputs; make AI involvement visible to users where appropriate.

## Performance

- Latency = time to first token + generation time; stream for interactive use.
- Cost scales with input and output tokens: trim context, cache, choose smaller models (`rules/performance.md` PE-40, PE-41).

## Security

Apply every MUST in `rules/ai-quality.md`; threat modeling per feature with `ai-security`. If `engineering-mentor` is installed, also run `/engineering-mentor:security-review` on the service code; otherwise use `rules/security.md`.

## Testing

- Unit tests with a stubbed model client; evaluation runs against the real model in CI or before release (`rules/testing.md` TE-40, TE-41).

## Production

- Pass the GenAI items of `rules/production-readiness.md` (PR-31) and monitoring (AI-71).
- Feature flags and gradual rollout; collect user feedback with privacy controls.

## Exercises

1. **(Beginner)** For five product ideas, choose the technique from the ladder and justify each.
2. **(Intermediate)** Write a feature brief and a 40-case evaluation set for an email-classification feature.
3. **(Intermediate)** Estimate monthly cost for 50,000 requests/day with given token counts and two model price points.
4. **(Advanced)** Threat-model a customer-facing RAG assistant against all ten OWASP LLM risks with controls and tests.

## Mini Projects

RAG chatbot, document intelligence application, AI agent with tools (`context/projects/advanced.md`, A4–A6); AI-powered business application (`context/projects/production.md`, P3).

## Official Documentation

- OWASP Top 10 for LLM Applications: https://genai.owasp.org/llm-top-10/
- Claude API docs: https://docs.claude.com/ · OpenAI API docs: https://developers.openai.com/api/docs
- Hugging Face: https://huggingface.co/docs · LangChain/LangGraph: https://docs.langchain.com/ · LlamaIndex: https://developers.llamaindex.ai/python/framework/
- NIST AI RMF: https://www.nist.gov/itl/ai-risk-management-framework · MITRE ATLAS: https://atlas.mitre.org/

Last verified: OWASP, OpenAI, LangChain and LlamaIndex locations verified 2026-12-17; others listed in `context/official-documentation.md`.

## Related Skills

- `llm-engineering` — calling models reliably.
- `rag-development` — knowledge grounding.
- `ai-agents`, `mcp-development` — tools and actions.
- `ai-security` — threat model and controls.
