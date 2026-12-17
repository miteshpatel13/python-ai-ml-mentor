# 0001: Plugin architecture for Python AI/ML Mentor

- **Status:** Accepted
- **Date:** 2026-12-17

## Context

The brief asked for a Python and AI/ML mentor plugin with eight agents, about thirty-two skills, eight commands under `commands/`, governance rules, context files, hooks, tests and documentation. It had to integrate conceptually with Engineering Mentor and Node Mentor without depending on them. Repository inspection showed these existing conventions:

- Node Mentor and Engineering Mentor ship skills under `skills/<name>/SKILL.md`, agents under `agents/`, and hooks in `hooks/hooks.json`.
- Their manifests declare no plugin dependencies. Their tests assert this, and they require every cross-plugin reference to say what to do when the other plugin is not installed.
- Node Mentor implements its workflow entry points (`quality-gate`, `new-endpoint`) as skills, not as `commands/`.
- Engineering Mentor's packaging validator checks Resource paths notes, referenced paths, machine-specific paths and committed secrets.
- Engineering Mentor defines five severities (CRITICAL to INFO) and a precedence model.

Claude Code's plugin documentation, checked on 2026-12-17, says commands are the older format and that skills supersede them for new work. Plugin agents ignore the `hooks`, `mcpServers` and `permissionMode` frontmatter fields.

## Options

1. **Follow the brief literally:** put the 8 commands in `commands/`.
2. **Implement the commands as user-invoked skills** (`disable-model-invocation: true`). The invocation names stay the same (`/python-ai-ml-mentor:learn`).
3. **Merge overlapping skills** (for example `deep-learning` and `neural-networks`) to reduce the count.

## Decision

- **Option 2 for commands.** It is the format Claude Code recommends, it matches Node Mentor's practice, and a skill can keep supporting files. The commands remain user-triggered only, so they don't compete with the knowledge skills when Claude picks skills automatically.
- **Keep all the requested skills, and give each one sharp scope boundaries.** Umbrella skills own the workflow and specialized skills own the techniques. Each skill's Scope names the skill that owns what it excludes, and the tests enforce this.
- **Add `python-backend`**, because Level 3 (FastAPI, Pydantic, SQLAlchemy) had no owning skill in the brief's layout.
- **Merge three pairs of the brief's twenty skill sections** (concepts + explanations, syntax + examples, further reading + official links) into one section each, and add Scope and Related Skills. The result is 18 sections, with nothing dropped.
- **Link documentation through a registry; don't vendor it.** One file lists every external URL with its verification status, and the tests reject unregistered URLs. Node Mentor vendors the NestJS docs because they are one MIT-licensed corpus. The Python and ML documentation spans dozens of projects with different licenses and release cadences, so vendoring it would be large and quickly stale.
- **Governance with citable rule IDs** and Engineering Mentor's severity scale. The precedence keeps security above this plugin's own rules.
- **Hooks only where they add real value:**
  - a secrets/`.env` guard, which is deterministic and catches a costly mistake that is common in GenAI work;
  - Ruff on edited files, which shortens the fix loop and only runs when the project already configures Ruff.
  
  A stop-time test hook, like Node Mentor's, was not added. Python projects' test commands vary too much, and a model-evaluation run can be slow or need network access.

## Consequences

- The `commands/` directory does not exist. A test documents this so nobody adds duplicates.
- Adding a skill means updating `tests/lib.py` on purpose, so the inventory stays reviewed.
- External links need registering, and `scripts/check_doc_links.py` should run before each release on a machine with internet access.
- Listing this plugin in `mentors-marketplace` and in Engineering Mentor's stack-specialist documentation is a separate change that needs the owner's approval.
