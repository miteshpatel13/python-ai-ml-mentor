# Python AI/ML Mentor Rules

These rules are the review bar for every Python and AI/ML artifact this plugin produces or reviews. Agents and skills cite them by ID (for example `ML-04`) so findings are traceable.

| File | Prefix | Covers |
|---|---|---|
| [python-coding-standards.md](python-coding-standards.md) | `PY` | Style, naming, structure, errors, logging, dependencies, tooling |
| [type-safety.md](type-safety.md) | `TS` | Type hints, checker configuration, runtime validation at boundaries |
| [architecture.md](architecture.md) | `AR` | Layering, dependency direction, configuration, async boundaries |
| [testing.md](testing.md) | `TE` | Test levels, fixtures, determinism, ML-specific tests |
| [performance.md](performance.md) | `PE` | Measure first, vectorization, concurrency model, memory |
| [security.md](security.md) | `SE` | Untrusted input, secrets, deserialization, dependencies, auth |
| [ml-quality.md](ml-quality.md) | `ML` | Data validation, splits, leakage, baselines, metrics, reproducibility, monitoring |
| [ai-quality.md](ai-quality.md) | `AI` | Prompt injection, privacy, grounding, evaluation, tool permissions, cost |
| [production-readiness.md](production-readiness.md) | `PR` | The gate a service or model must pass before it is called production-ready |

## Levels

- **MUST**: a violation is a finding. Its severity is set by impact (see below), never lowered because the rule is "just style".
- **SHOULD**: deviate only with a stated reason.
- **MAY**: a recommendation.

## Severity

Findings use the five levels Engineering Mentor defines, so reports from both plugins combine cleanly:

| Severity | Meaning | Blocking |
|---|---|---|
| CRITICAL | Exploitable security flaw, data loss or corruption, a model whose reported quality is invalid (leakage into evaluation), secrets exposed | Yes |
| HIGH | Real correctness, security, or data-integrity risk with narrower impact; evaluation that cannot support the decision made from it | Yes, unless the requester records a justification |
| MEDIUM | Maintainability, performance, or test gaps that will cause defects or cost later | No |
| LOW | Minor clarity or convention issues | No |
| INFO | Observations and optional improvements | No |

If `engineering-mentor` is installed, its `context/standards/Severity Taxonomy.md` is the authoritative definition; otherwise use the table above.

## Precedence

When guidance conflicts, apply this order:

1. The user's explicit request.
2. Security, safety, privacy and data integrity (`SE`, the safety parts of `AI`, and Engineering Mentor's Mandatory rules when it is installed). Nothing below weakens this tier.
3. The project's own conventions and requirements (its `pyproject.toml`, existing patterns, `.mentor/` rules if present).
4. Official library documentation for the versions the project uses (facts about behavior).
5. Engineering Mentor global standards, when installed.
6. These rules.
7. General best practice.

This plugin may be stricter than Engineering Mentor for Python and ML work, never weaker. When the official documentation for a library contradicts a skill, the documentation wins and the skill is fixed.
