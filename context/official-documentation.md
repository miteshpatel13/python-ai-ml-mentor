# Official Documentation Registry

The single list of external documentation this plugin links to. Skills link only to URLs in this file (enforced by `tests/integration/test_links.py`), so a moved page is fixed in one place and re-verified with:

```bash
python3 scripts/check_doc_links.py            # HEAD/GET every URL in this registry; needs network access
python3 scripts/check_doc_links.py --all      # every external URL in the plugin
```

**How to use documentation in answers.** Prefer these sources over memory for API names, parameters, defaults and version behavior. When the project pins a version, read that version's docs (most sites have a version switcher). Explain concepts in your own words and link to the source; do not copy documentation pages into the repository or into answers. If a page and a skill disagree, the page wins and the skill should be fixed.

**Status legend.** `verified` = fetched and confirmed on the date shown. `listed` = a well-known canonical URL not individually fetched yet; run the checker before relying on it in a published document.

## Required sources

| Library | URL | Status | Notes (as verified) |
|---|---|---|---|
| Python | https://docs.python.org/3/ | verified 2026-12-17 | Docs for 3.15 (stable) |
| Python versions | https://devguide.python.org/versions/ | verified 2026-12-17 | 3.11–3.15 supported; 3.10 EOL 2026-10 |
| NumPy | https://numpy.org/doc/ | verified 2026-12-17 | 2.5 is the newest listed |
| NumPy stable | https://numpy.org/doc/stable/ | listed | |
| pandas | https://pandas.pydata.org/docs/ | verified 2026-12-17 | 3.1 docs |
| pandas 3.0 migration | https://pandas.pydata.org/docs/user_guide/migration.html | verified 2026-12-17 | Copy-on-Write is the only mode; default `str` dtype; chained assignment never works |
| SciPy | https://docs.scipy.org/doc/scipy/ | verified 2026-12-17 | 1.18 |
| scikit-learn | https://scikit-learn.org/stable/ | verified 2026-12-17 | 1.10 |
| PyTorch | https://docs.pytorch.org/ | verified 2026-12-17 | Stable docs redirect to 2.15 |
| PyTorch API | https://docs.pytorch.org/docs/stable/index.html | verified 2026-12-17 | |
| TensorFlow | https://www.tensorflow.org/ | verified 2026-12-17 | |
| Hugging Face | https://huggingface.co/docs | verified 2026-12-17 | Index of all HF libraries |
| FastAPI | https://fastapi.tiangolo.com/ | verified 2026-12-17 | |
| Pydantic | https://docs.pydantic.dev/ | verified 2026-12-17 | Redirects to https://pydantic.dev/docs/ |
| Pydantic validation | https://pydantic.dev/docs/validation/latest/get-started/ | verified 2026-12-17 | Current home of the validation library docs |
| MLflow | https://mlflow.org/docs/latest/ | verified 2026-12-17 | Sections: "LLMs & Agents" and "Machine Learning" |
| LangChain | https://docs.langchain.com/ | verified 2026-12-17 | LangChain, LangGraph, LangSmith |
| LlamaIndex | https://docs.llamaindex.ai/ | verified 2026-12-17 | Redirects to developers.llamaindex.ai |
| LlamaIndex framework | https://developers.llamaindex.ai/python/framework/ | verified 2026-12-17 | |
| OpenAI | https://platform.openai.com/docs/ | verified 2026-12-17 | Redirects to https://developers.openai.com/api/docs |
| OpenAI API docs | https://developers.openai.com/api/docs | verified 2026-12-17 | |
| Model Context Protocol | https://modelcontextprotocol.io/ | verified 2026-12-17 | Spec revision 2026-07-28; Python SDK uses `from mcp.server import MCPServer` |
| MCP build a server | https://modelcontextprotocol.io/docs/2026-07-28/develop/build-server.md | verified 2026-12-17 | Never write to stdout from a stdio server |
| OWASP Top 10 for LLM Apps | https://genai.owasp.org/llm-top-10/ | verified 2026-12-17 | 2025 edition, LLM01–LLM10 |

## Python language and tooling

| Topic | URL | Status |
|---|---|---|
| Tutorial | https://docs.python.org/3/tutorial/index.html | listed |
| Language reference: data model | https://docs.python.org/3/reference/datamodel.html | listed |
| typing | https://docs.python.org/3/library/typing.html | listed |
| dataclasses | https://docs.python.org/3/library/dataclasses.html | listed |
| enum | https://docs.python.org/3/library/enum.html | listed |
| json | https://docs.python.org/3/library/json.html | listed |
| csv | https://docs.python.org/3/library/csv.html | listed |
| pathlib | https://docs.python.org/3/library/pathlib.html | listed |
| venv | https://docs.python.org/3/library/venv.html | listed |
| logging | https://docs.python.org/3/library/logging.html | listed |
| Logging HOWTO | https://docs.python.org/3/howto/logging.html | listed |
| itertools | https://docs.python.org/3/library/itertools.html | listed |
| functools | https://docs.python.org/3/library/functools.html | listed |
| contextlib | https://docs.python.org/3/library/contextlib.html | listed |
| Descriptor HOWTO | https://docs.python.org/3/howto/descriptor.html | listed |
| asyncio | https://docs.python.org/3/library/asyncio.html | listed |
| threading | https://docs.python.org/3/library/threading.html | listed |
| multiprocessing | https://docs.python.org/3/library/multiprocessing.html | listed |
| concurrent.futures | https://docs.python.org/3/library/concurrent.futures.html | listed |
| gc | https://docs.python.org/3/library/gc.html | listed |
| tracemalloc | https://docs.python.org/3/library/tracemalloc.html | listed |
| Profilers | https://docs.python.org/3/library/profile.html | listed |
| timeit | https://docs.python.org/3/library/timeit.html | listed |
| unittest.mock | https://docs.python.org/3/library/unittest.mock.html | listed |
| pickle (security warning) | https://docs.python.org/3/library/pickle.html | listed |
| secrets | https://docs.python.org/3/library/secrets.html | listed |
| Free-threading HOWTO | https://docs.python.org/3/howto/free-threading-python.html | listed |
| What's New | https://docs.python.org/3/whatsnew/index.html | listed |
| PEP 8 | https://peps.python.org/pep-0008/ | listed |
| PEP 257 | https://peps.python.org/pep-0257/ | listed |
| PEP 484 | https://peps.python.org/pep-0484/ | listed |
| PEP 695 | https://peps.python.org/pep-0695/ | listed |
| Python Packaging User Guide | https://packaging.python.org/ | listed |
| pip | https://pip.pypa.io/ | listed |
| uv | https://docs.astral.sh/uv/ | listed |
| Ruff | https://docs.astral.sh/ruff/ | listed |
| mypy | https://mypy.readthedocs.io/ | listed |
| Pyright | https://microsoft.github.io/pyright/ | listed |
| pytest | https://docs.pytest.org/ | listed |
| coverage.py | https://coverage.readthedocs.io/ | listed |
| Hypothesis | https://hypothesis.readthedocs.io/ | listed |
| pre-commit | https://pre-commit.com/ | listed |
| pip-audit | https://pypi.org/project/pip-audit/ | listed |

## Backend

| Topic | URL | Status |
|---|---|---|
| FastAPI tutorial | https://fastapi.tiangolo.com/tutorial/ | listed |
| FastAPI lifespan events | https://fastapi.tiangolo.com/advanced/events/ | listed |
| FastAPI testing | https://fastapi.tiangolo.com/tutorial/testing/ | listed |
| FastAPI security | https://fastapi.tiangolo.com/tutorial/security/ | listed |
| SQLAlchemy | https://docs.sqlalchemy.org/ | listed |
| SQLAlchemy asyncio | https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html | listed |
| Alembic | https://alembic.sqlalchemy.org/ | listed |
| PostgreSQL | https://www.postgresql.org/docs/ | listed |
| MySQL | https://dev.mysql.com/doc/ | listed |
| Redis | https://redis.io/docs/latest/ | listed |
| redis-py | https://redis.readthedocs.io/ | listed |
| Celery | https://docs.celeryq.dev/ | listed |
| HTTPX | https://www.python-httpx.org/ | listed |
| OpenTelemetry Python | https://opentelemetry.io/docs/languages/python/ | listed |

## Data science and mathematics

| Topic | URL | Status |
|---|---|---|
| NumPy user guide | https://numpy.org/doc/stable/user/index.html | listed |
| NumPy broadcasting | https://numpy.org/doc/stable/user/basics.broadcasting.html | listed |
| NumPy random Generator | https://numpy.org/doc/stable/reference/random/index.html | listed |
| NumPy linear algebra | https://numpy.org/doc/stable/reference/routines.linalg.html | listed |
| pandas user guide | https://pandas.pydata.org/docs/user_guide/index.html | listed |
| pandas scaling to large datasets | https://pandas.pydata.org/docs/user_guide/scale.html | listed |
| SciPy stats | https://docs.scipy.org/doc/scipy/reference/stats.html | listed |
| SciPy optimize | https://docs.scipy.org/doc/scipy/reference/optimize.html | listed |
| statsmodels | https://www.statsmodels.org/stable/ | listed |
| Matplotlib | https://matplotlib.org/stable/ | listed |
| seaborn | https://seaborn.pydata.org/ | listed |
| Jupyter | https://docs.jupyter.org/ | listed |
| Polars | https://docs.pola.rs/ | listed |
| Apache Arrow (Python) | https://arrow.apache.org/docs/python/ | listed |
| pandera | https://pandera.readthedocs.io/ | listed |

## Machine learning

| Topic | URL | Status |
|---|---|---|
| scikit-learn user guide | https://scikit-learn.org/stable/user_guide.html | listed |
| Common pitfalls | https://scikit-learn.org/stable/common_pitfalls.html | listed |
| Cross-validation | https://scikit-learn.org/stable/modules/cross_validation.html | listed |
| Model evaluation | https://scikit-learn.org/stable/modules/model_evaluation.html | listed |
| Pipelines and composite estimators | https://scikit-learn.org/stable/modules/compose.html | listed |
| Preprocessing | https://scikit-learn.org/stable/modules/preprocessing.html | listed |
| Feature selection | https://scikit-learn.org/stable/modules/feature_selection.html | listed |
| Hyperparameter tuning | https://scikit-learn.org/stable/modules/grid_search.html | listed |
| Probability calibration | https://scikit-learn.org/stable/modules/calibration.html | listed |
| Clustering | https://scikit-learn.org/stable/modules/clustering.html | listed |
| Decomposition (PCA) | https://scikit-learn.org/stable/modules/decomposition.html | listed |
| Model persistence | https://scikit-learn.org/stable/model_persistence.html | listed |
| Permutation importance | https://scikit-learn.org/stable/modules/permutation_importance.html | listed |
| XGBoost | https://xgboost.readthedocs.io/ | listed |
| LightGBM | https://lightgbm.readthedocs.io/ | listed |
| imbalanced-learn | https://imbalanced-learn.org/ | listed |
| Optuna | https://optuna.readthedocs.io/ | listed |
| SHAP | https://shap.readthedocs.io/ | listed |
| Gymnasium (RL) | https://gymnasium.farama.org/ | listed |

## Deep learning

| Topic | URL | Status |
|---|---|---|
| PyTorch tutorials | https://docs.pytorch.org/tutorials/ | listed |
| torch.nn | https://docs.pytorch.org/docs/stable/nn.html | listed |
| Data loading | https://docs.pytorch.org/docs/stable/data.html | listed |
| Automatic mixed precision | https://docs.pytorch.org/docs/stable/amp.html | listed |
| Reproducibility | https://docs.pytorch.org/docs/stable/notes/randomness.html | listed |
| Serialization semantics | https://docs.pytorch.org/docs/stable/notes/serialization.html | listed |
| torch.compile | https://docs.pytorch.org/docs/stable/torch.compiler.html | listed |
| CUDA semantics | https://docs.pytorch.org/docs/stable/notes/cuda.html | listed |
| TensorFlow guide | https://www.tensorflow.org/guide | listed |
| Keras | https://keras.io/ | listed |
| ONNX Runtime | https://onnxruntime.ai/docs/ | listed |
| safetensors | https://huggingface.co/docs/safetensors | listed |

## Generative AI

| Topic | URL | Status |
|---|---|---|
| Transformers | https://huggingface.co/docs/transformers | verified 2026-12-17 (index) |
| Tokenizers | https://huggingface.co/docs/tokenizers | verified 2026-12-17 (index) |
| Datasets | https://huggingface.co/docs/datasets | verified 2026-12-17 (index) |
| Hub | https://huggingface.co/docs/hub | verified 2026-12-17 (index) |
| PEFT | https://huggingface.co/docs/peft | verified 2026-12-17 (index) |
| TRL | https://huggingface.co/docs/trl | verified 2026-12-17 (index) |
| Accelerate | https://huggingface.co/docs/accelerate | verified 2026-12-17 (index) |
| Sentence Transformers | https://sbert.net/ | verified 2026-12-17 (index) |
| Hugging Face LLM course | https://huggingface.co/learn/llm-course | listed |
| Claude API docs | https://docs.claude.com/ | listed |
| Prompt engineering (Claude) | https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/overview | listed |
| MCP Python SDK | https://github.com/modelcontextprotocol/python-sdk | listed |
| MCP security best practices | https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices.md | verified 2026-12-17 (linked from the MCP home page) |
| pgvector | https://github.com/pgvector/pgvector | listed |
| FAISS | https://faiss.ai/ | listed |
| Qdrant | https://qdrant.tech/documentation/ | listed |
| vLLM | https://docs.vllm.ai/ | listed |
| Ragas | https://docs.ragas.io/ | listed |

## MLOps and infrastructure

| Topic | URL | Status |
|---|---|---|
| MLflow tracking | https://mlflow.org/docs/latest/ml/tracking/ | listed |
| MLflow model registry | https://mlflow.org/docs/latest/ml/model-registry/ | listed |
| DVC | https://dvc.org/doc | listed |
| Evidently | https://docs.evidentlyai.com/ | listed |
| Docker | https://docs.docker.com/ | listed |
| Dockerfile best practices | https://docs.docker.com/build/building/best-practices/ | listed |
| Kubernetes | https://kubernetes.io/docs/home/ | listed |
| Amazon SageMaker | https://docs.aws.amazon.com/sagemaker/ | listed |
| Amazon Bedrock | https://docs.aws.amazon.com/bedrock/ | listed |
| AWS Well-Architected ML Lens | https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/machine-learning-lens.html | listed |
| GitHub Actions | https://docs.github.com/en/actions | listed |

## Security and risk

| Topic | URL | Status |
|---|---|---|
| OWASP Top 10 (web) | https://owasp.org/www-project-top-ten/ | listed |
| OWASP API Security Top 10 | https://owasp.org/www-project-api-security/ | listed |
| MITRE ATLAS | https://atlas.mitre.org/ | listed |
| NIST AI Risk Management Framework | https://www.nist.gov/itl/ai-risk-management-framework | listed |

## Licensing note

Python documentation is under the PSF license; NumPy, pandas, SciPy and scikit-learn docs are BSD-licensed; PyTorch and Hugging Face docs carry their projects' licenses. This plugin links to them and explains concepts in original wording; it vendors no documentation.
