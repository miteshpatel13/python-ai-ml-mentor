---
name: project
description: Start, guide or evaluate a hands-on curriculum project — beginner (CLI expense tracker, CSV analyzer, file processing utility), intermediate (sales prediction, customer segmentation, recommendation engine, analytics dashboard), advanced (demand forecasting, inventory prediction, intelligent recommender, RAG chatbot, document intelligence, AI agent with tools) or production (model serving platform, scalable inference API, AI-powered business app, end-to-end ML pipeline) — with specs, milestones, scaffolding and acceptance-criteria checks. Run as /python-ai-ml-mentor:project [list | start <id> | check <id> | next <id>].
argument-hint: "[list | start B1 | check A4 | next I2]"
disable-model-invocation: true
---

# /python-ai-ml-mentor:project

> **Resource paths:** files named here (`context/…`, `rules/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Turn the curriculum into real, portfolio-quality projects with measurable acceptance criteria, guided milestone by milestone.

## Inputs

`$ARGUMENTS`:
- `list` (or empty) → show projects by level with prerequisites;
- `start <id>` → plan and scaffold the project (IDs: B1–B3, I1–I4, A1–A6, P1–P4);
- `next <id>` → guide the next milestone;
- `check <id>` → evaluate the current repository against the acceptance criteria.

## Workflow

**list**
1. Read `context/projects/beginner.md`, `intermediate.md`, `advanced.md`, `production.md`.
2. If `python-ml-progress.md` exists, recommend projects matching the learner's level.

**start**
1. Read the project's spec and the matching skills; confirm prerequisites from `context/learning-path.md`.
2. Confirm dataset access and licensing with the learner (download is their step if it needs an account).
3. Produce milestones (each ending with tests passing and something demonstrable).
4. With permission, scaffold in the current directory: `pyproject.toml` (Ruff, mypy, pytest configured), `src/<package>/`, `tests/`, `README.md` with the acceptance criteria as a checklist, `.gitignore`, and `.env.example` if configuration is needed. Do not write the solution — leave the learner the implementation, with TODOs that reference the relevant skill sections.

**next**
1. Inspect the repository and tests; find the first incomplete milestone.
2. Explain the concepts needed (via the `python-tutor` agent if a lesson is required) and give hints and tests, not the full solution, unless the learner asks for a reference implementation after attempting.

**check**
1. Run tests, lint and type checks; run the project's evaluation scripts if present.
2. Check each acceptance criterion: PASS / FAIL / NOT VERIFIED with evidence.
3. Delegate a code review to the `ai-code-reviewer` agent for advanced and production projects.
4. Score with `context/assessment-rubrics.md` and update the progress file with permission.

## Output

```markdown
## <ID> <Project name> — <action>
Milestones / acceptance checklist with status
Evidence (commands run and results)
Next step: …
```

## Governance

- Projects follow `rules/`; ML projects must satisfy `rules/ml-quality.md`, GenAI projects `rules/ai-quality.md`, production projects `rules/production-readiness.md`.
- Use realistic public datasets with compatible licenses; never commit credentials or personal data.
- Do not mark criteria as passed without running the check.
