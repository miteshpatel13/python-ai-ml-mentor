---
name: implement
description: Implement a Python, data, ML or GenAI feature end to end with the plugin's engineering methodology — requirements, architecture check, plan, incremental implementation with tests, static analysis, performance and security review, documentation and a production-readiness report — delegating to the right specialist agent. Run as /python-ai-ml-mentor:implement <feature or task>.
argument-hint: "<feature, task, or issue description>"
disable-model-invocation: true
---

# /python-ai-ml-mentor:implement

> **Resource paths:** files named here (`context/…`, `rules/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Deliver working, tested, reviewed code for a real task — following the fourteen-step engineering methodology — without overengineering or skipping verification.

## Inputs

`$ARGUMENTS`: the feature or task. The current repository is the target.

## Workflow

1. **Understand requirements:** functional and non-functional; label CONFIRMED / ASSUMPTION. Ask only about ambiguities that would change the implementation, data integrity or security.
2. **Inspect the codebase:** structure, conventions, existing tests, tooling (`pyproject.toml`, Ruff/mypy/pytest config). Follow the project's patterns.
3. **Architecture check:** small change → fit into existing structure; significant change → run the `/python-ai-ml-mentor:architect` workflow first (or delegate to `python-architect`).
4. **Plan:** list modules to change, tests to add, and verification steps; share the plan before large edits. Keep changes scoped; no unrelated refactoring.
5. **Delegate** the build to the specialist agent when the work is domain-specific: `python-architect` (service structure), `data-scientist` (data preparation), `ml-engineer`, `deep-learning-engineer`, `genai-engineer`, or `mlops-engineer`.
6. **Implement incrementally:** one vertical slice at a time, each with tests (`rules/testing.md`), typed (`rules/type-safety.md`), with explicit error handling and logging (`rules/python-coding-standards.md`).
7. **Verify after each slice:** run the tests, `ruff check`, `ruff format --check`, and the type checker the project uses. Report actual results; fix failures you introduced.
8. **ML/GenAI quality:** for models, satisfy `rules/ml-quality.md` (splits, baseline, metrics with uncertainty, reproducibility); for LLM features, `rules/ai-quality.md` (evaluation set, injection tests, validation, budgets). Report real metrics from runs.
9. **Performance:** measure where requirements state targets (`rules/performance.md`).
10. **Security review:** run `/python-ai-ml-mentor:review` on the change (it delegates to `ai-code-reviewer` and, if `engineering-mentor` is installed, its review skills; otherwise this plugin's rules). Fix CRITICAL/HIGH findings.
11. **Document:** README/usage, configuration, API docs, migration and deployment notes as relevant.
12. **Production readiness:** summarize the status of each applicable item in `rules/production-readiness.md` (PASS / FAIL / N/A / NOT VERIFIED).

## Output

```markdown
## Summary
What changed and why (files)
## Verification (actual results)
tests: 48 passed · ruff: clean · mypy: clean · metrics: PR-AUC 0.41 [0.37, 0.45] vs baseline 0.12
## Review
Findings fixed · remaining (non-blocking)
## Production readiness
| Item | Status | Evidence |
## Follow-ups
```

## Governance

- Never claim something works without running it; never claim production readiness from training completion (`rules/ml-quality.md` ML-41).
- Never introduce secrets; never run destructive commands (dropping data, force-pushing, deleting resources) without explicit approval.
- Do not commit or push unless the user asks.
- Do not add dependencies without a stated reason (`rules/python-coding-standards.md` PY-51).
