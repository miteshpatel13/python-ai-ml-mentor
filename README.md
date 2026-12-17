# python-ai-ml-mentor

Claude Code plugin that **teaches** Python, data science, machine learning, deep learning and generative AI from fundamentals to production engineering, and **mentors real work**: architecting, implementing, reviewing, testing and optimizing Python and AI/ML applications.

It works on its own. When [`engineering-mentor`](https://github.com/miteshpatel13/engineering-mentor) is also installed, its global governance and review skills combine with this plugin's Python, ML and GenAI expertise. Engineering Mentor covers *how software should be engineered*; Python AI/ML Mentor covers *how Python and AI systems should be built and learned*. See [docs/integration-with-engineering-mentor.md](docs/integration-with-engineering-mentor.md).

## What you get

### Slash commands

| Command | Use it for |
|---|---|
| `/python-ai-ml-mentor:learn [topic\|level-N\|continue]` | A structured lesson on the 9-level curriculum: explanation, internals, runnable examples, exercises, progress file |
| `/python-ai-ml-mentor:explain <concept\|code\|error>` | A precise, version-aware explanation with a verified example, or root cause and fix for an error |
| `/python-ai-ml-mentor:assess [diagnostic\|level-N\|path]` | Placement diagnostic, level completion check, or grading a submission against rubrics |
| `/python-ai-ml-mentor:review [path\|--diff\|branch]` | Read-only review of Python/ML/GenAI code: leakage, invalid evaluation, security, performance; CRITICAL–INFO findings and a verdict |
| `/python-ai-ml-mentor:architect <system>` | Requirements → architecture → decisions with trade-offs → risks → incremental plan |
| `/python-ai-ml-mentor:implement <task>` | End-to-end implementation with tests, static analysis, review and a production-readiness report |
| `/python-ai-ml-mentor:optimize <target>` | Evidence-first performance and cost optimization with before/after numbers |
| `/python-ai-ml-mentor:project [list\|start\|next\|check] <id>` | Curriculum projects (beginner → production) with specs, scaffolding and acceptance checks |

The commands are user-invoked skills (`disable-model-invocation: true`), the format Claude Code recommends over the older `commands/` directory. They work exactly like commands and can keep rubrics and templates beside them.

### Agents

| Agent | Owns |
|---|---|
| `python-ai-ml-mentor:python-architect` | Python service architecture, layering, DI, FastAPI structure, concurrency, database integration |
| `python-ai-ml-mentor:python-tutor` | Teaching with a ten-step method, exercises, grading, gap analysis, next topic |
| `python-ai-ml-mentor:data-scientist` | Data validation, cleaning, EDA, statistics, visualization, feature preparation |
| `python-ai-ml-mentor:ml-engineer` | Classical ML: framing, leakage-safe pipelines, CV, tuning, evaluation, packaging |
| `python-ai-ml-mentor:deep-learning-engineer` | PyTorch models, training loops, debugging, GPU efficiency |
| `python-ai-ml-mentor:genai-engineer` | LLM apps, prompts, embeddings, RAG, fine-tuning decisions, agents, MCP, evaluation |
| `python-ai-ml-mentor:mlops-engineer` | Serving, registry, pipelines, CI/CD, monitoring, drift, AWS/Kubernetes, readiness |
| `python-ai-ml-mentor:ai-code-reviewer` | Read-only review with severities, combining Engineering Mentor reviews when installed |

### Knowledge skills (33, loaded automatically when relevant)

| Area | Skills |
|---|---|
| Python | `python-foundation`, `python-advanced`, `python-project-architecture`, `python-testing`, `python-performance`, `python-backend` |
| Data and math | `numpy`, `pandas`, `data-science`, `mathematics-for-ml`, `statistics-and-probability` |
| Machine learning | `machine-learning`, `supervised-learning`, `unsupervised-learning`, `feature-engineering`, `model-evaluation` |
| Deep learning | `deep-learning`, `pytorch`, `neural-networks`, `transformers`, `natural-language-processing` |
| Generative AI | `generative-ai`, `llm-engineering`, `prompt-engineering`, `embeddings`, `vector-databases`, `rag-development`, `fine-tuning`, `ai-agents`, `mcp-development` |
| Production | `mlops`, `model-deployment`, `ai-security` |

Every knowledge skill has the same 18 sections, from Purpose and Prerequisites through Exercises, Mini Projects and Official Documentation. The standard is in [docs/skill-standard.md](docs/skill-standard.md).

### Governance

[`rules/`](rules/README.md) defines the review bar with citable IDs: Python coding standards (`PY`), type safety (`TS`), architecture (`AR`), testing (`TE`), performance (`PE`), security (`SE`), **ML quality** (`ML`: leakage, splits, baselines, metrics, reproducibility, monitoring), **GenAI quality** (`AI`: prompt injection, privacy, grounding, evaluation, tool permissions, cost), and **production readiness** (`PR`). Findings use the same five severities as Engineering Mentor. A model is never called production-ready just because training finished.

### Curriculum and projects

[`context/learning-path.md`](context/learning-path.md) has nine levels, from Python Foundation to AI Production Engineering. Each level lists prerequisites, objectives, assignments, knowledge checks, a mini project and completion criteria. [`context/assessment-rubrics.md`](context/assessment-rubrics.md) scores demonstrated understanding. [`context/projects/`](context/projects/beginner.md) specifies 17 projects with measurable acceptance criteria, from a CLI expense tracker to an end-to-end ML pipeline.

**Progress tracking.** Claude does not remember a learner between sessions. Progress lives in `python-ml-progress.md` in your working directory, a file you own. `learn` and `assess` read it, and ask before writing to it.

### Hooks (automatic)

| When | What happens | Blocks? |
|---|---|---|
| Before Claude writes or edits a file | Asks you to confirm if the content looks like a real secret (Anthropic/OpenAI/Hugging Face/AWS/GitHub/Google/Slack keys, private keys) or if the file is a real `.env` (templates such as `.env.example` pass). The secret is never echoed. | Asks; you decide |
| After Claude edits a `.py` file | If your project configures Ruff and a `ruff` executable exists (project `.venv`/`venv` or `PATH`), runs `ruff format` and `ruff check --fix` on that file only. It reports errors that Ruff can't fix back to Claude. | Hands errors back to Claude |

The hooks never install or download anything. Projects without Ruff configuration are left untouched. Hooks need `python3` on `PATH`.

| Variable | Effect |
|---|---|
| `PY_MENTOR_HOOKS=off` | Disable all hooks |
| `PY_MENTOR_GUARD=off` | Disable the secrets/`.env` guard |
| `PY_MENTOR_LINT=off` | Disable Ruff on edit |

## Install

Until the plugin is listed in the marketplace, load it from a local clone:

```bash
claude --plugin-dir /path/to/python-ai-ml-mentor
# with the other mentors:
claude --plugin-dir /path/to/engineering-mentor --plugin-dir /path/to/python-ai-ml-mentor
```

After the repository is published and added to `mentors-marketplace`:

```text
/plugin marketplace add miteshpatel13/mentors-marketplace
/plugin install python-ai-ml-mentor@mentors-marketplace
/plugin install engineering-mentor@mentors-marketplace   # optional
```

Machines without a GitHub SSH key can set `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1`.

## Quick start

```text
/python-ai-ml-mentor:assess diagnostic            # find your level
/python-ai-ml-mentor:learn continue               # next lesson
/python-ai-ml-mentor:project start I1             # sales prediction project
/python-ai-ml-mentor:review --diff                # review your current changes
/python-ai-ml-mentor:architect RAG assistant over our GST help docs
```

## Development

```bash
python3 -m unittest discover -s tests -t . -v      # structure, governance, links, hooks, ecosystem checks
claude plugin validate . --strict                  # Claude Code's own manifest/component validation
python3 scripts/check_doc_links.py                 # verify the documentation registry online
claude plugin eval . --runs 1 --ablation none      # behavioral evals in evals/
```

The tests need only the Python standard library. The Ruff hook tests run when `ruff` is installed. The combined-operation tests run when `../engineering-mentor` (or `ENGINEERING_MENTOR_DIR`) exists; they also run Engineering Mentor's packaging validator, which needs PyYAML. New skills follow [docs/skill-standard.md](docs/skill-standard.md). Architecture and decisions are in [docs/architecture.md](docs/architecture.md) and [docs/decisions/](docs/decisions/0001-plugin-architecture.md). Every external link must be registered in [context/official-documentation.md](context/official-documentation.md).

## Releases

Users receive a new release only when `version` in `.claude-plugin/plugin.json` changes. Bump it on every release (semantic versioning) and record the change in [CHANGELOG.md](CHANGELOG.md).

## License

Apache-2.0. Official documentation is linked, not vendored; see the licensing note in [context/official-documentation.md](context/official-documentation.md).
