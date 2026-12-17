# Integration with Engineering Mentor and Node Mentor

Python AI/ML Mentor is an independent plugin. It installs and works alone. When [`engineering-mentor`](https://github.com/miteshpatel13/engineering-mentor) is also installed, the two combine the same way Node Mentor and Engineering Mentor do.

## Responsibilities

- **Engineering Mentor: how software should be engineered.** Principles, architecture and code review method, security governance and Mandatory rules, testing strategy, database governance, documentation standards, severity taxonomy. Technology-independent.
- **Python AI/ML Mentor: how Python, data and AI systems should be built and learned.** Python language and tooling, FastAPI backends, NumPy/pandas, statistics and the mathematics of ML, scikit-learn, PyTorch, transformers, RAG, fine-tuning, agents and MCP, MLOps, AI security, and a structured curriculum.
- **Node Mentor: how Node.js backends should be implemented.** Python AI/ML Mentor does not cover Node; for a TypeScript service calling a Python model API, each side uses its own mentor.

| Area | Engineering Mentor | Python AI/ML Mentor |
|---|---|---|
| Principles, SOLID, design patterns, architecture review | Owns the method | Applies it to Python (`python-project-architecture`, `python-architect`) |
| Code review standard, severities | Owns | Uses the same five severities (`rules/README.md`) |
| Security governance | Mandatory rules, review method | Python, ML and LLM threats (`rules/security.md`, `rules/ai-quality.md`, `ai-security`) |
| Testing strategy | Owns | pytest, ML and LLM evaluation (`rules/testing.md`, `python-testing`) |
| Database governance | Owns | SQLAlchemy/Alembic specifics (`python-backend`) |
| Performance method | Owns | Profilers, vectorization, GPU, inference (`python-performance`, `rules/performance.md`) |
| ML and GenAI quality governance | — | Owns (`rules/ml-quality.md`, `rules/ai-quality.md`) |
| Teaching curriculum | — | Owns (`context/learning-path.md`) |

## Precedence

1. The user's explicit request.
2. Security, safety, privacy and data integrity — Engineering Mentor's Mandatory rules when installed, otherwise `rules/security.md` and the safety rules in `rules/ai-quality.md`.
3. The project's own requirements and conventions.
4. Official library documentation for the project's versions.
5. Engineering Mentor standards.
6. Python AI/ML Mentor rules and recommendations.
7. General best practice.

Python AI/ML Mentor may be stricter than Engineering Mentor for its domain, never weaker.

## Behavior by installation

| Installed | What happens |
|---|---|
| Python AI/ML Mentor only | Agents and commands use this plugin's rules and checklists and label findings CRITICAL to INFO. Reports state that Engineering Mentor was not available. |
| Both | `/python-ai-ml-mentor:review` and the `ai-code-reviewer` agent also run Engineering Mentor's `code-review`, `security-review`, `api-review`, `database-review`, `testing-review`, `performance-review` and `architecture-review` where they apply, and add the Python/ML/GenAI checks on top. Findings are deduplicated and keep one severity scale. |

## Fallback map

| Engineering Mentor skill | Fallback in this plugin |
|---|---|
| `code-review` | `rules/python-coding-standards.md`, `rules/type-safety.md`, `ai-code-reviewer` agent |
| `architecture-review` | `rules/architecture.md`, `python-project-architecture` |
| `security-review`, `api-review` | `rules/security.md`, `python-backend`, `ai-security` |
| `database-review` | `python-backend` (Database section) |
| `testing-review` | `rules/testing.md`, `python-testing` |
| `performance-review` | `rules/performance.md`, `python-performance` |
| `requirements-discipline` | The requirements step of `/python-ai-ml-mentor:implement` |

## Independence guarantees

- The manifest declares no `dependencies`, so there is no install-time coupling or cycle.
- Every `engineering-mentor:` reference is conditional and has a fallback (tested).
- When `../engineering-mentor` exists, the integration tests also check that every referenced Engineering Mentor skill exists and run Engineering Mentor's packaging validator against this plugin.
- Engineering Mentor (2.4.1 and later) lists this plugin in its `docs/integrations/stack-specialists.md`, names the skills to consult for Python, ML and GenAI work, and checks with `scripts/validate_stack_independence.py` that its references to `python-ai-ml-mentor:` stay conditional. Nothing in this plugin depends on that.
