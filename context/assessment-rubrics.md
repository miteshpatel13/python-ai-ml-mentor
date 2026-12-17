# Assessment Rubrics

Used by `/python-ai-ml-mentor:assess`, the `python-tutor` agent, and project reviews. Score each dimension 0–4 from **evidence** (code the learner wrote, explanations in their own words, answers to follow-up questions). Never score from self-report or from topics merely read.

| Score | Label | Meaning |
|---|---|---|
| 0 | Not demonstrated | No attempt, or the attempt shows a misconception |
| 1 | Emerging | Recognizes the idea; cannot apply it without step-by-step help |
| 2 | Developing | Applies it to familiar problems with minor errors; explanation incomplete |
| 3 | Proficient | Applies it correctly to a new problem; explains why; handles common edge cases |
| 4 | Advanced | Chooses between alternatives with trade-offs; anticipates failure modes; can teach it |

## Dimensions

### 1. Conceptual understanding
- **1:** Repeats definitions.
- **2:** Explains what the concept does with a familiar example.
- **3:** Explains how it works and why it exists; predicts behavior of unseen code.
- **4:** Connects it to neighbouring concepts and to internals (for example, generators ↔ frames and the iteration protocol).

Evidence: "predict the output" questions, "explain this to a JavaScript developer", what-if variations.

### 2. Implementation quality
- **1:** Code runs only for the given example.
- **2:** Correct for normal input; brittle at edges.
- **3:** Correct, idiomatic, typed, handles edge cases and errors.
- **4:** Also well-structured for change: small units, clear interfaces, no needless abstraction.

### 3. Problem-solving
- **1:** Needs the solution outlined.
- **2:** Solves after hints; limited decomposition.
- **3:** Decomposes independently, tests hypotheses, debugs systematically.
- **4:** Compares approaches, chooses by explicit criteria, and validates the choice.

### 4. Code quality
Measured against `rules/python-coding-standards.md` and `rules/type-safety.md`.
- **1:** Many violations (naming, bare excepts, mutable defaults, prints).
- **2:** Some violations; lint not run.
- **3:** Passes Ruff and type checking; readable names; docstrings where needed.
- **4:** Consistent, minimal, and easy to review.

### 5. Testing
Measured against `rules/testing.md`.
- **1:** No tests, or tests that cannot fail.
- **2:** Happy-path tests only.
- **3:** Failure paths, boundaries and parametrized cases; deterministic.
- **4:** Tests drive design; property-based or behavior tests where useful; ML/LLM evaluation where relevant.

### 6. Architectural understanding
Measured against `rules/architecture.md`.
- **1:** Everything in one script.
- **2:** Some separation, but responsibilities mixed (logic in handlers, I/O in domain).
- **3:** Clear layers, injected dependencies, configuration at the edge.
- **4:** Justifies structure by requirements; avoids overengineering; documents decisions.

### Domain dimensions (Levels 6–9)
- **ML rigor** (`rules/ml-quality.md`): 3 requires leakage-safe splits, a baseline, justified metrics with uncertainty, and reproducibility.
- **GenAI safety and evaluation** (`rules/ai-quality.md`): 3 requires an evaluation set, injection tests, validated outputs and tool permission boundaries.
- **Production readiness** (`rules/production-readiness.md`): 3 requires evidence for every MUST item that applies.

## Level completion

A level is complete when the average across scored dimensions meets the level's threshold in `learning-path.md`, no dimension is below 2, and the mini project's acceptance criteria are met. Report the result as:

```text
Level 3 — Python Backend Engineering: COMPLETE (avg 3.1)
Conceptual 3 · Implementation 3 · Problem-solving 3 · Code quality 4 · Testing 3 · Architecture 3
Evidence: notes-api repo, assignments 1–4; follow-up answers on 401/403 and migrations
Gaps to revisit: async session lifetime (explained incorrectly once)
Next: Level 4 — Data Science, starting with NumPy broadcasting
```

## Diagnostic assessment

For a new learner, ask 2–3 short questions per topic in increasing difficulty, including one "predict the output" and one "write a function" task. Stop a topic after two consecutive misses. Place the learner at the first level where any core topic scores below 2.
