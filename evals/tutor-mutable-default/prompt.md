---
description: Teaching a TypeScript developer why a Python function "remembers" previous calls must explain mutable default arguments mechanically, compare with JS, give a runnable fix and an exercise.
tags: [learning, python-foundation, smoke]
max_turns: 20
timeout_seconds: 300
plugins: ["../.."]
allowed_tools: [Read, Glob, Grep, Skill, Bash]
---

I'm a TypeScript developer learning Python. Why does this keep returning a longer list every time I call it? In JS default params don't do this.

```python
def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags
```
