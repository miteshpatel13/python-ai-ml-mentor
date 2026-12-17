---
type: llm
---

PASS if the answer: (1) explains that Python evaluates default values once, at function definition time, and the same list object is reused across calls; (2) contrasts this with JavaScript, where default parameter expressions are evaluated on each call; (3) gives the `None` sentinel fix with type hints; (4) shows or describes running code demonstrating before/after output; (5) gives at least one follow-up exercise or check question.
FAIL if the mechanism is explained incorrectly (for example claiming the list is global or a closure bug).
