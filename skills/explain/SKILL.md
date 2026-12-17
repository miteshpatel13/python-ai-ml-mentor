---
name: explain
description: Explain a Python, data science, ML, deep learning or GenAI concept, error, library API, or piece of code at the right depth — what it is, why it exists, how it works internally, where it is used, with runnable examples and common pitfalls, verified against official documentation. Run as /python-ai-ml-mentor:explain <concept | code | error>.
argument-hint: "<concept, code path, or error message>"
disable-model-invocation: true
---

# /python-ai-ml-mentor:explain

> **Resource paths:** files named here (`context/…`, `rules/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Give a precise, correct explanation the user can act on — without a full lesson or exercises (use `/python-ai-ml-mentor:learn` for that).

## Inputs

`$ARGUMENTS`: a concept ("the GIL", "PR-AUC vs ROC-AUC", "LoRA"), a file or function in the current project, or an error message or traceback.

## Workflow

1. **Classify the input:** concept, code, or error. If it is a file path or symbol, read the code and its callers first. If it is an error, find where it is raised in the project when possible.
2. **Load the matching skill** for the domain (for example `python-advanced`, `model-evaluation`, `fine-tuning`, `pytorch`).
3. **Check facts that depend on versions** (library behavior, defaults, renamed arguments) against `context/official-documentation.md` sources; read the project's `pyproject.toml`/lock file for its versions. Never invent APIs.
4. **Explain in layers:**
   - one-sentence answer;
   - what it is and why it exists;
   - how it works internally (mechanism, not metaphor only);
   - where it shows up in real code;
   - a minimal runnable example (run it with Bash) and, if useful, a realistic one;
   - common mistakes and how to recognize them;
   - for errors: root cause, the smallest fix, and how to prevent recurrence (a test).
5. **Calibrate depth** to the user: concise for experienced developers; JavaScript/TypeScript comparisons when they clarify.

## Output

```markdown
**Short answer:** …
### How it works
### Example (verified on Python 3.x / <library> x.y)
### Pitfalls
### For this code/error: root cause → fix → regression test
Further reading: <official doc link from the registry>
```

## Governance

- Correctness over fluency: say when something is version-dependent or uncertain.
- Fixes proposed for project code follow `rules/` and are minimal; do not refactor unrelated code.
- Security-relevant explanations (pickle, eval, prompt injection) state the risk explicitly (`rules/security.md`, `rules/ai-quality.md`).
