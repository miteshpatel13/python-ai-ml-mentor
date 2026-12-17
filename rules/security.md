# Security (`SE`)

If `engineering-mentor` is installed, its Security Standards, Mandatory rules and `security-review` skill apply first; these rules add Python and ML specifics and never weaken them. Otherwise these rules are the security bar.

## Input and injection

- **SE-01 (MUST)** Validate and constrain all untrusted input at the boundary (type, length, range, allowed values), including file uploads (size, type by content, filename).
- **SE-02 (MUST)** SQL uses parameterized queries or the ORM's bound parameters. Never build SQL with f-strings or `%` formatting from input, including `ORDER BY` columns (map them through an allow-list).
- **SE-03 (MUST NOT)** Use `eval`, `exec`, or `compile` on untrusted data, including model or LLM output.
- **SE-04 (MUST)** `subprocess` calls pass an argument list with `shell=False`; never interpolate input into a shell string.
- **SE-05 (MUST)** File paths built from input are resolved and checked to stay inside an allowed directory (path traversal).
- **SE-06 (MUST)** Outbound HTTP to user-supplied URLs (webhooks, "fetch this page" tools, RAG ingestion) goes through an allow-list or SSRF protection that blocks private, loopback and metadata addresses after DNS resolution.

## Deserialization and model artifacts

- **SE-10 (MUST)** Never unpickle data from an untrusted source. This includes `pickle`, `joblib`, `cloudpickle`, `dill`, `pandas.read_pickle`, `numpy.load(allow_pickle=True)`, and `torch.load` with `weights_only=False`.
- **SE-11 (MUST)** Load PyTorch checkpoints with `weights_only=True` (the default since PyTorch 2.6), and prefer the `safetensors` format for weights you exchange or download.
- **SE-12 (MUST)** Model files from hubs or third parties are pinned to a specific revision/commit and verified (hash) before loading. `trust_remote_code=True` is not used unless the code was reviewed and the revision is pinned.
- **SE-13 (MUST)** YAML is loaded with `yaml.safe_load`.

## Secrets and data

- **SE-20 (MUST)** No secrets in code, notebooks, prompts, logs, test fixtures, container images or git history. Load them from the environment or a secrets manager at runtime.
- **SE-21 (MUST)** Personal and sensitive data is minimized, access-controlled, and excluded from logs, prompts sent to third parties, and training data unless there is a documented legal basis and consent.
- **SE-22 (MUST)** Passwords are hashed with Argon2id or bcrypt; tokens and API keys are compared in constant time (`hmac.compare_digest`) and stored hashed when possible.

## Authentication and authorization

- **SE-30 (MUST)** Authentication is enforced server-side on every protected route; authorization checks ownership or tenancy of the specific resource (prevents IDOR/BOLA), not only the role.
- **SE-31 (MUST)** JWT validation pins the algorithm and checks signature, `exp`, `iss` and `aud`.
- **SE-32 (MUST)** Errors returned to clients never include stack traces, SQL, file paths or model internals; details go to server logs with a correlation ID.
- **SE-33 (SHOULD)** Rate-limit authentication, expensive endpoints, and every endpoint that calls a paid model API.

## Supply chain

- **SE-40 (MUST)** Dependencies are pinned through a lock file and scanned (`pip-audit` or an equivalent) in CI.
- **SE-41 (SHOULD)** Watch for typosquatted package names; verify the package name and publisher before adding a dependency.
- **SE-42 (MUST)** Container images run as a non-root user, contain no build tools or secrets, and are rebuilt on base-image security updates.
