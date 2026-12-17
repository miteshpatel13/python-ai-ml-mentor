# Architecture

How the plugin is organized and how a request flows through it. Labels: **Implemented** describes what the code does today; **Planned** describes intended work that does not exist yet.

## Components (Implemented)

```text
python-ai-ml-mentor/
├── .claude-plugin/plugin.json   manifest: metadata only, no dependencies
├── agents/                      8 specialist subagents (system prompts + tool lists)
├── skills/
│   ├── <33 knowledge skills>/   auto-loaded by description; the domain knowledge and review checklists
│   └── <8 workflow skills>/     /python-ai-ml-mentor:<name>, user-invoked only (disable-model-invocation)
├── rules/                       governance with citable IDs (PY, TS, AR, TE, PE, SE, ML, AI, PR)
├── context/                     curriculum, rubrics, technology selection, patterns, docs registry, project specs
├── hooks/hooks.json             PreToolUse secrets guard, PostToolUse Ruff
├── scripts/                     hook scripts (stdlib Python), doc link checker
├── tests/                       unittest suites: agents/, skills/, commands/, integration/
├── evals/                       behavioral eval cases for `claude plugin eval`
└── docs/                        standards, integration, architecture, decisions
```

| Layer | Role | Loaded |
|---|---|---|
| Workflow skills (commands) | Entry points with a fixed procedure; they decide which agent and skills to use | When the user types the command |
| Agents | Specialists with a focused prompt, own context window and limited tools | When a command or Claude delegates |
| Knowledge skills | Domain guidance, examples, checklists | When a request matches the description, or explicitly by an agent |
| Rules | The review bar; cited by ID | Read on demand through `${CLAUDE_PLUGIN_ROOT}/rules/…` |
| Context | Curriculum, rubrics, patterns, registry, project specs | Read on demand through `${CLAUDE_PLUGIN_ROOT}/context/…` |
| Hooks | Deterministic guardrails that must hold every time | On every matching tool call |

Claude Code does not load `rules/` and `context/` automatically. Skills and agents name them with a Resource paths note that resolves the paths against `${CLAUDE_PLUGIN_ROOT}`. This keeps the always-loaded skill descriptions small and loads detail only when it is needed.

## Request flows (Implemented)

**Learning:** `/…:learn` → read the progress file → place the learner (`context/learning-path.md`, `context/assessment-rubrics.md`) → load the topic's knowledge skill → teach with the ten-step method (optionally through `python-tutor`) → run the examples → set exercises → update the progress file, with permission.

**Review:** `/…:review` → `ai-code-reviewer` (read-only tools) → run the project's lint, type and test commands → review in risk order using the knowledge skills and `rules/`. If Engineering Mentor is installed, its review skills run too → findings are merged with one severity scale → verdict.

**Build:** `/…:implement` → requirements (CONFIRMED/ASSUMPTION) → codebase inspection → `/…:architect` for significant changes → delegate to a specialist agent → incremental slices with tests → verification → review → readiness table (`rules/production-readiness.md`).

## Design decisions

See [decisions/0001-plugin-architecture.md](decisions/0001-plugin-architecture.md). In summary:

- Commands are implemented as user-invoked skills, not `commands/` files.
- `python-backend` was added to cover curriculum Level 3.
- Umbrella skills (`machine-learning`, `deep-learning`, `generative-ai`, `data-science`, `mlops`) own the workflow. Specialized skills own the techniques. Scope sections prevent duplication.
- Official documentation is linked through one registry, not vendored.
- There is no dependency on Engineering Mentor; every reference to it is conditional and has a fallback.

## Distribution (Implemented)

Published at `miteshpatel13/python-ai-ml-mentor`, listed in `mentors-marketplace` (catalog v1.1.0), and registered as a stack specialist in Engineering Mentor 2.4.1 (`docs/integrations/stack-specialists.md` in that repository).

## Persistence (Implemented)

The plugin keeps no state of its own. Learner progress is a Markdown file in the user's working directory, written only with permission. Hooks keep no state.

## Planned

- Record baseline eval scores (see `evals/README.md`).
- Supporting reference files (`reference.md`) for skills that grow past the 500-line limit.
- More eval cases once baseline eval runs are recorded.
