# Changelog

All notable changes to this plugin are documented here. The format follows Keep a Changelog, and versions follow semantic versioning.

## [0.2.0] - 2026-12-22

### Added

- Rules `AI-05` (template-built commitments), `AI-14` (no scope or unknown fields in tool input), `AI-53` (blocking evaluation gate), `AI-63` (spending allowance before the call), `AI-64` (answer cache key) and `AI-65` (evaluated routing).
- `llm-engineering`: Redis spending allowance, tenant-safe answer cache key, cost-based routing, CI evaluation gate with a workflow, and prompt-prefix guidance.
- `ai-security`: replies built from templates, a commitment check for free text, and role-play and competitor cases in the red-team suite.
- Eval case `llm-refund-assistant-design`.
- Conditional reference to Engineering Mentor's `llm-production-readiness` in `genai-engineer`.

### Changed

- `TE-40`: evaluations run in CI as a blocking gate; "or before release" is no longer enough.
- `PR-31`: the release gate now includes the spending allowance for customer-facing features.
- `ai-agents`: the tool examples refuse unknown arguments, and declaring a scope field fails at import. Previously an extra `customer_id` was dropped without a trace.

## [0.1.0] - 2026-12-17

### Added

- Plugin manifest (`python-ai-ml-mentor`) with no dependency on other plugins.
- Eight agents with responsibilities, scope boundaries, required skills, working instructions, quality standards, escalation rules and output formats: `python-architect`, `python-tutor`, `data-scientist`, `ml-engineer`, `deep-learning-engineer`, `genai-engineer`, `mlops-engineer`, `ai-code-reviewer` (read-only).
- 33 knowledge skills covering the nine curriculum levels, each with 18 required sections, runnable examples, exercises, mini projects and registered official documentation links. Includes `python-backend`, which was added because Level 3 (FastAPI, Pydantic, SQLAlchemy) had no owning skill in the original layout.
- Eight slash commands implemented as user-invoked skills: `learn`, `explain`, `assess`, `review`, `architect`, `implement`, `optimize`, `project`.
- Governance rules with citable IDs: `PY`, `TS`, `AR`, `TE`, `PE`, `SE`, `ML`, `AI`, `PR`, using Engineering Mentor's five-level severity scale and a precedence order.
- Context: nine-level learning path, assessment rubrics, technology selection guide, architecture patterns, official documentation registry (core sources verified 2026-12-17), and 17 project specifications with acceptance criteria.
- Hooks: a secrets and `.env` guard (PreToolUse, asks) and Ruff format/lint on edited Python files (PostToolUse, project-configured Ruff only).
- Scripts: `check_doc_links.py` for online link verification.
- Test suite (standard library `unittest`) for the manifest, agents, skills, commands, links, governance, hook behavior, combined operation with Engineering Mentor, and `claude plugin validate --strict`.
- Behavioral eval cases in `evals/`.
- Documentation: README, component standard, architecture, Engineering Mentor integration, decision record 0001.
