---
name: learn
description: Start or continue a structured Python and AI/ML lesson on the plugin's nine-level curriculum — places the learner, teaches the next topic with explanations, runnable examples and exercises, and records progress in a learner-owned progress file. Run as /python-ai-ml-mentor:learn [topic or level].
argument-hint: "[topic | level-N | continue]"
disable-model-invocation: true
---

# /python-ai-ml-mentor:learn

> **Resource paths:** files named here (`context/…`, `rules/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Teach the requested topic, or the learner's next topic, using the ten-step method of the `python-tutor` agent and the curriculum in `context/learning-path.md`.

## Inputs

`$ARGUMENTS`, one of:
- a topic (`decorators`, `pandas groupby`, `RAG evaluation`);
- a level (`level-3`);
- `continue` or nothing → continue from the progress file, or run a short placement if there is none.

## Workflow

1. **Load progress.** Look for `python-ml-progress.md` in the current working directory. If it exists, read it. If not, ask whether to create it (the learner owns this file; nothing is stored elsewhere).
2. **Place the learner** when needed: if there is no progress and no explicit topic, run the diagnostic from `context/assessment-rubrics.md` (2–3 questions per core topic of the likely level) — or ask the learner's background first (for example "experienced TypeScript developer, new to Python").
3. **Choose the topic:** the explicit topic, otherwise the first topic in the current level with a score below 3 in the progress file. Check its prerequisites in `context/learning-path.md`; if a prerequisite is missing, teach that first and say why.
4. **Load the matching skill** (for example `python-advanced` for decorators, `pandas` for groupby, `rag-development` for RAG evaluation).
5. **Teach** with the ten steps (what, why, how it works internally, where it is used, simple example, real-world example, common mistakes, exercises, evaluation, next topic). Compare with JavaScript/TypeScript only when it clarifies; never assume Python knowledge from JavaScript knowledge.
6. **Run every code example** you show in a scratch directory (Bash) so it is correct; state the Python and library versions used.
7. **Set 2–4 exercises** from the skill's Exercises section or new ones of the same level, with tests or expected output. Stop and let the learner attempt them.
8. **When the learner submits a solution**, evaluate it as `/python-ai-ml-mentor:assess` would for one exercise: run it, score with the rubric, give line-specific feedback.
9. **Update the progress file** (with permission): date, topic, scores with evidence, next topic.

For longer, interactive sessions you may delegate the lesson to the `python-tutor` agent with the Agent tool, passing the topic, the learner's level and the progress file content.

## Output

```markdown
## <Topic> — Level <n> (prerequisites: …)
What · Why · How it works · Where it's used
### Simple example (run)
### Real-world example (run, typed, tested)
### Common mistakes
### Your turn — exercises 1–3 (with tests/expected output)
Check yourself: <one question>
Progress: <saved to python-ml-progress.md | not saved (no permission)>
```

## Governance

- Example code follows `rules/python-coding-standards.md` and `rules/type-safety.md`; ML and GenAI examples follow `rules/ml-quality.md` and `rules/ai-quality.md`, noting what a production version would add.
- Never claim to remember progress that is not in the progress file.
- Do not hand over solutions before an attempt; hints first.
