# Beginner Projects (Levels 1–2)

Every project is reviewed with `/python-ai-ml-mentor:review` and scored with `../assessment-rubrics.md`. Acceptance criteria are measurable; a project is done when all of them pass.

## B1. CLI expense tracker

**Goal.** Track personal expenses from the terminal.

**Data.** User-entered; persisted to a JSON or SQLite file in a user data directory.

**Requirements.**
- Commands: `add` (amount, category, date, note), `list` (filters: month, category), `summary` (totals per category and month), `export` (CSV), `delete` (by ID with confirmation).
- `Expense` dataclass, `Category` enum, amounts stored as integer minor units (paise/cents) or `Decimal`, never `float`.
- `argparse` (or Typer, if justified) with `--help` for every command.

**Acceptance criteria.**
1. `uv run pytest` passes with ≥ 85% branch coverage; tests cover invalid amounts, unknown categories, invalid dates, empty storage, and a corrupted storage file.
2. `ruff check` and `mypy --strict` (or Pyright strict) report no errors.
3. Summing 10,000 expenses of `0.10` gives exactly `1000.00`.
4. A corrupted data file produces a clear error message and exit code 1, not a traceback.
5. README documents install, commands and data location.

**Stretch.** Monthly budget alerts; import from a bank CSV with a column-mapping config.

## B2. CSV analyzer

**Goal.** Profile any CSV file and produce a summary report.

**Data.** Public CSVs such as a city open-data export, or scikit-learn's bundled datasets saved as CSV.

**Requirements.**
- Detect delimiter and encoding (with an override flag); stream rows so a 2 GB file uses bounded memory.
- Per column: inferred type, missing count, unique count (exact up to a limit, then approximate), min/max/mean/median for numbers, top values for strings.
- Output: terminal table and a Markdown or JSON report.
- Level 4 extension: rewrite the core with pandas and compare results and runtime against the streaming version.

**Acceptance criteria.**
1. Profiles a 1-million-row file with peak memory under 200 MB (measured with `tracemalloc` or `/usr/bin/time -v`) in the streaming version.
2. Malformed rows are counted and reported with line numbers, not fatal.
3. Results match pandas on three test files (tests compare outputs).
4. Lint, type check and tests pass in CI.

## B3. File processing utility

**Goal.** A pluggable batch processor for a directory of files (rename by pattern, resize images, convert encodings, deduplicate by content hash).

**Requirements.**
- Processor plugins registered with a decorator; each implements a `Processor` `Protocol`.
- Dry-run mode, a summary report, and an undo log.
- Concurrency: thread pool for I/O-bound processors, process pool for CPU-bound ones, chosen per plugin.
- Path safety: never write outside the target directory; never follow symlinks out of it.

**Acceptance criteria.**
1. Dry run changes nothing (verified by hashing the tree before and after).
2. Undo restores the original tree exactly.
3. A path-traversal test (`../` in generated names, symlink to outside) is rejected.
4. Measured speed-up from concurrency is reported with the machine's core count, and explained.
5. Coverage ≥ 85%, including failure of one file not aborting the batch.
