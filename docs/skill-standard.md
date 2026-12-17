# Python AI/ML Mentor Component Standard

How skills, workflow commands and agents in this plugin are written. `tests/` enforces every structural rule marked **(tested)**.

## Knowledge skills

A knowledge skill teaches one topic and supplies the guidance an agent applies when building or reviewing in that topic. Claude loads it automatically when a request matches its description.

### Frontmatter (tested)

```yaml
---
name: <kebab-case, equal to the directory name>
description: <what it covers and the requests that should trigger it; 40–1,024 characters; the key use case first>
---
```

Only fields Claude Code supports. No custom metadata.

### Required sections, in this order (tested)

| Section | Content | Brief item it satisfies |
|---|---|---|
| `## Purpose` | Outcome and why this is its own skill | Purpose |
| `## Scope` | **In scope** and **Out of scope** lists; out of scope names the owning skill | (prevents duplication) |
| `## When to Use` | Activation conditions | When to use |
| `## Prerequisites` | Skills or knowledge required first | Prerequisites |
| `## Learning Objectives` | What the learner can do afterwards, as observable verbs | Learning objectives |
| `## Core Concepts` | Fundamentals with explanations, including how it works internally | Fundamental concepts, detailed explanations |
| `## Implementation` | Syntax and idiomatic code: a simple example, then a realistic one | Syntax and implementation, practical examples |
| `## Advanced Topics` | Deeper material for experienced practitioners | Advanced concepts |
| `## Common Mistakes` | Mistakes people and agents actually make, each with the fix | Common mistakes |
| `## Best Practices` | Rules to follow, citing rule IDs from `rules/` | Best practices |
| `## Performance` | Costs, limits and how to measure | Performance considerations |
| `## Security` | Threats specific to the topic and controls | Security considerations |
| `## Testing` | What to test and how | Testing strategy |
| `## Production` | Operating it in production | Production considerations |
| `## Exercises` | Graded exercises (at least three, beginner to advanced) | Exercises |
| `## Mini Projects` | At least one project with acceptance criteria | Mini projects |
| `## Official Documentation` | Links from `context/official-documentation.md`, plus a "Last verified" line | Further reading, official documentation links |
| `## Related Skills` | Neighboring skills in backticks and what each owns | (navigation) |

The brief asked for twenty items; three pairs are merged because they are one section in practice (concepts + explanations, syntax + examples, further reading + official links). Nothing is dropped.

### Content rules

- **(tested)** Every section is non-empty. `SKILL.md` stays under 500 lines; longer material goes into a sibling `reference.md` or `examples.md`, linked from the skill.
- **(tested)** Every external URL in a skill appears in `context/official-documentation.md`.
- **(tested)** `Related Skills` names only skills that exist in this plugin.
- **(tested)** ML, deep learning, GenAI and MLOps skills cite `rules/ml-quality.md` or `rules/ai-quality.md`.
- Never invent an API. Use APIs you can point to in the official docs; when behavior differs by version, say which version.
- Compare with JavaScript/TypeScript where it helps a Node developer, but never assume Python knowledge from JavaScript knowledge.
- Code is complete enough to run (imports included), typed, and follows `rules/python-coding-standards.md`.

## Workflow commands

The eight slash commands (`/python-ai-ml-mentor:learn` … `:project`) are skills with `disable-model-invocation: true`, so only the user starts them. Claude Code's plugin documentation treats `commands/` as the older format and recommends skills for new work; a skill also keeps its rubrics and templates beside it. The command names are unchanged.

### Frontmatter (tested)

```yaml
---
name: <command name>
description: <what it does>
argument-hint: "<expected arguments>"
disable-model-invocation: true
---
```

### Required sections (tested)

`## Purpose`, `## Inputs`, `## Workflow`, `## Output`, `## Governance`. The body uses `$ARGUMENTS` **(tested)** and names the agent it delegates to when it delegates.

## Agents

### Frontmatter (tested)

`name` equal to the file name, `description` that says when to delegate, and `tools`. Optional supported fields: `model`, `color`. Plugin agents ignore `hooks`, `mcpServers` and `permissionMode`, so they are not used.

### Required sections (tested)

`## Responsibilities`, `## Scope`, `## Required Skills`, `## Working Instructions`, `## Quality Standards`, `## Escalation`, `## Output Format`. Scope names the agents that own excluded work **(tested: named agents exist)**. Required Skills names only existing skills **(tested)**.

## Resource paths

A skill or agent that names a plugin file (`rules/…`, `context/…`, `scripts/…`) includes this note, because those paths are relative to the plugin, not to the user's project **(tested)**:

> **Resource paths:** files named here (`rules/…`, `context/…`, `scripts/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Engineering Mentor references

Write them conditionally with a fallback: "If `engineering-mentor` is installed, run `/engineering-mentor:security-review`; otherwise apply `rules/security.md`." A file that references `engineering-mentor:` without the word *installed* fails the tests. The manifest declares no dependency on another plugin **(tested)**.
