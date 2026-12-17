---
name: review
description: Review Python code, ML pipelines, deep learning code or LLM/RAG/agent/MCP code for correctness, data leakage, invalid evaluation, security vulnerabilities, performance bottlenecks and production readiness, with findings rated CRITICAL to INFO and a merge verdict; combines Engineering Mentor's review skills when installed. Run as /python-ai-ml-mentor:review [path | diff | branch].
argument-hint: "[path | --diff | branch-name]"
disable-model-invocation: true
---

# /python-ai-ml-mentor:review

> **Resource paths:** files named here (`context/…`, `rules/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Produce a read-only, evidence-based review with a clear verdict (Blocked / Ready with notes / Ready) and the smallest set of changes needed to merge.

## Inputs

`$ARGUMENTS`: file or directory paths; `--diff` for uncommitted changes; a branch name to review against its merge base with `main` (falls back to `master`/`develop`). Empty → the current branch's changes.

## Workflow

1. **Scope:** list the files under review and which are tests, notebooks, configs, ML or GenAI code.
2. **Delegate to the `ai-code-reviewer` agent** with the Agent tool, passing the scope and any context the user gave (for example "this model reports 0.99 AUC"). The agent is read-only and follows the review order in its instructions: security → evaluation validity → correctness → data integrity → performance → maintainability and tests.
3. **Engineering Mentor:** if `engineering-mentor` is installed, the agent also runs `/engineering-mentor:code-review` and, where those areas changed, `/engineering-mentor:security-review`, `/engineering-mentor:api-review`, `/engineering-mentor:database-review` and `/engineering-mentor:testing-review`, merging findings. Otherwise it applies this plugin's `rules/` and says Engineering Mentor was not available.
4. **Production readiness:** only when the user asks or the change is a release — walk `rules/production-readiness.md`.
5. **Present** the agent's report without softening severities; add nothing that is not evidenced.

## Output

The `ai-code-reviewer` report format:

```text
Verdict: Blocked | Ready with notes | Ready
Scope: … ; checks run: ruff … · mypy … · pytest …
Engineering Mentor: used (…) | not installed — plugin rules applied
Blocking: SEVERITY RULE-ID file:line  problem → failure scenario → fix
Non-blocking: …
Not reviewed: …
Smallest set of changes to reach Ready: …
```

## Governance

- Read-only: never edit, commit, push, deploy or run destructive commands during a review.
- Severities per `rules/README.md` (same scale as Engineering Mentor). Data leakage that invalidates a reported metric is at least HIGH; exploitable injection or unsafe deserialization of untrusted input is CRITICAL.
- A secret found in code is reported without repeating its value, with a recommendation to rotate it.
