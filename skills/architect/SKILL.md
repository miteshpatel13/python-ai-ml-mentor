---
name: architect
description: Design the architecture for a Python service, data pipeline, ML system or GenAI application from requirements — functional and non-functional requirements, module boundaries, technology choices with trade-offs, ML/LLM components, security, testing and deployment approach, risks and an implementation plan — routing to the right specialist agent. Run as /python-ai-ml-mentor:architect <what to design>.
argument-hint: "<system or feature to design>"
disable-model-invocation: true
---

# /python-ai-ml-mentor:architect

> **Resource paths:** files named here (`context/…`, `rules/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Produce a reviewable design — decisions, trade-offs, risks and an incremental plan — before major implementation starts.

## Inputs

`$ARGUMENTS`: what to design (for example "demand forecasting service for 2,000 SKUs", "RAG assistant over our GST help docs", "FastAPI backend for invoices"). The current repository, if any, is context.

## Workflow

1. **Inspect** the existing repository (layout, `pyproject.toml`, frameworks, data stores, deployment files, docs) so the design fits what exists.
2. **Requirements:** write functional and non-functional requirements with numbers (latency, throughput, data volume, availability, freshness, privacy class, budget). Label each as CONFIRMED (stated by the user), ASSUMPTION or RECOMMENDATION. If a missing requirement would change the architecture, ask before designing; otherwise state the assumption. If `engineering-mentor` is installed, apply `/engineering-mentor:requirements-discipline` for this step; otherwise use these three labels as described.
3. **Route** to the specialist agent with the Agent tool:
   - service/backend structure → `python-architect`;
   - classical ML system → `ml-engineer` (with `python-architect` for the service boundary);
   - neural network system → `deep-learning-engineer`;
   - LLM/RAG/agent/MCP system → `genai-engineer`;
   - serving, pipelines, monitoring, cloud → `mlops-engineer`.
   Several may contribute; you integrate their outputs into one design.
4. **Patterns and technology:** start from `context/architecture-patterns.md` and `context/technology-selection.md`; for each significant choice, compare at least two options.
5. **Cross-cutting concerns:** security (`rules/security.md`, `rules/ai-quality.md`), ML quality gates (`rules/ml-quality.md`), testing (`rules/testing.md`), observability and operations (`rules/production-readiness.md`).
6. **Review:** if `engineering-mentor` is installed, run `/engineering-mentor:architecture-review` on the draft and resolve its findings; otherwise self-review against `rules/architecture.md`.
7. **Offer** to save the design as `docs/architecture/<name>.md` and decision records in `docs/decisions/` in the user's repository; write files only if the user agrees.

## Output

```markdown
# <System> — Architecture
## Requirements (CONFIRMED / ASSUMPTION / RECOMMENDATION)
## Context diagram and data flow
## Components and responsibilities
## Key decisions (options · choice · trade-offs)
## ML / GenAI design (if applicable): data, evaluation, quality gates
## Security and privacy
## Testing strategy
## Deployment and operations
## Risks and open questions
## Implementation plan (ordered, independently testable increments)
```

## Governance

- Do not overengineer: every component traces to a requirement (`rules/architecture.md` AR-40).
- Security, privacy and data integrity are designed in, never deferred.
- Never present an ML or LLM component as production-ready without its evaluation and readiness plan.
