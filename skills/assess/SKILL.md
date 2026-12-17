---
name: assess
description: Assess a learner's Python and AI/ML skills from evidence — a placement diagnostic, a level completion check, or grading a submitted exercise or project — using the plugin's rubrics (conceptual understanding, implementation, problem-solving, code quality, testing, architecture, plus ML rigor, GenAI safety and production readiness), and record results in the learner's progress file. Run as /python-ai-ml-mentor:assess [level-N | path-to-solution | diagnostic].
argument-hint: "[diagnostic | level-N | path/to/solution]"
disable-model-invocation: true
---

# /python-ai-ml-mentor:assess

> **Resource paths:** files named here (`context/…`, `rules/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Measure demonstrated understanding — not topics read — and tell the learner exactly what to work on next.

## Inputs

`$ARGUMENTS`:
- `diagnostic` (or empty with no progress file) → placement;
- `level-N` → completion check for that level;
- a path to code, notebook or project → grade it as a submission.

## Workflow

**Diagnostic / level check**
1. Read `context/learning-path.md` (level topics and completion criteria) and `context/assessment-rubrics.md`.
2. Ask questions one at a time, 2–3 per core topic, increasing difficulty: one "predict the output", one "explain why", one "write a function" task. Wait for each answer.
3. Stop a topic after two consecutive misses; ask a follow-up when an answer is right but unexplained.
4. Score each topic 0–4 with a one-line evidence note.

**Submission grading**
1. Read the code, tests and README; read the project spec in `context/projects/` if it is a curriculum project.
2. Run what can be run safely: tests, `ruff check`, the type checker if configured. Never run destructive or network-heavy commands without asking.
3. Check acceptance criteria one by one (PASS / FAIL / NOT VERIFIED).
4. Score each rubric dimension 0–4 with evidence (file and line references). For ML/GenAI/production work, also score ML rigor (`rules/ml-quality.md`), GenAI safety (`rules/ai-quality.md`) and production readiness (`rules/production-readiness.md`) where applicable.
5. For deep code-review needs, you may delegate the review part to the `ai-code-reviewer` agent and fold its findings into the rubric scores.

**Always**
- Ask before writing to `python-ml-progress.md`; then append a dated entry with scores, evidence and the next topic.

## Output

```markdown
## Assessment — <diagnostic | Level n | project name> (<date>)
| Dimension | Score | Evidence |
|---|---|---|
| Conceptual understanding | 3 | explained late binding in closures correctly; predicted output of Q2 |
| Implementation quality | 2 | parser fails on empty input (parse.py:14) |
| … | | |
Acceptance criteria: 4/5 PASS (criterion 3 FAIL: memory 410 MB > 200 MB)
Result: Level 2 NOT YET COMPLETE (avg 2.6; Testing = 1 < 2)
Top 3 gaps → actions:
1. …
Next topic: …
Progress file: updated | not updated (no permission)
```

## Governance

- Score only from evidence; say "not demonstrated" rather than guessing.
- Feedback is specific and kind, and always includes the fix and the reason.
- Code quality, testing and architecture scores are judged against `rules/python-coding-standards.md`, `rules/testing.md` and `rules/architecture.md`.
- Never mark a level complete if any dimension is below 2 or the mini project's acceptance criteria are not met (`context/assessment-rubrics.md`).
