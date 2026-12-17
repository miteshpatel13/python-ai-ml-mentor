#!/usr/bin/env python3
"""PostToolUse hook: format and lint the edited Python file with the project's Ruff.

Runs only when:
  * the edited file ends in .py or .pyi,
  * the project configures Ruff (ruff.toml, .ruff.toml, or [tool.ruff] in pyproject.toml), and
  * a Ruff executable is available in the project's virtual environment (.venv/ or venv/) or on PATH.

It never installs or downloads anything. It runs `ruff format` on the file, then
`ruff check --fix` on the file. Errors Ruff cannot fix are returned to Claude
(exit code 2) so they get fixed in the same turn; everything else exits 0.

Disable with PY_MENTOR_HOOKS=off or PY_MENTOR_LINT=off.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hook_io import hooks_disabled, read_event, tool_input

RUFF_CONFIG_FILES = ("ruff.toml", ".ruff.toml")
TIMEOUT_SECONDS = 45


def find_project_root(file_path: Path) -> Path | None:
    """Nearest ancestor that configures Ruff."""
    for directory in [file_path.parent, *file_path.parents]:
        if any((directory / name).is_file() for name in RUFF_CONFIG_FILES):
            return directory
        pyproject = directory / "pyproject.toml"
        if pyproject.is_file():
            try:
                if "[tool.ruff" in pyproject.read_text(encoding="utf-8"):
                    return directory
            except OSError:
                return None
            return None  # a pyproject without Ruff config marks the project root: stop here
    return None


def find_ruff(project_root: Path) -> str | None:
    for venv in (".venv", "venv"):
        for candidate in (
            project_root / venv / "bin" / "ruff",
            project_root / venv / "Scripts" / "ruff.exe",
        ):
            if candidate.is_file():
                return str(candidate)
    return shutil.which("ruff")


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"python-ai-ml-mentor: ruff skipped ({type(exc).__name__})", file=sys.stderr)
        return None


def main() -> int:
    if hooks_disabled("PY_MENTOR_LINT"):
        return 0
    params = tool_input(read_event())
    raw_path = params.get("file_path")
    if not raw_path:
        return 0
    file_path = Path(str(raw_path))
    if file_path.suffix not in {".py", ".pyi"} or not file_path.is_file():
        return 0
    root = find_project_root(file_path.resolve())
    if root is None:
        return 0
    ruff = find_ruff(root)
    if ruff is None:
        return 0

    run([ruff, "format", str(file_path)], cwd=root)
    result = run([ruff, "check", "--fix", "--output-format", "concise", str(file_path)], cwd=root)
    if result is None or result.returncode == 0:
        return 0
    output = (result.stdout + result.stderr).strip()
    print(
        f"python-ai-ml-mentor: Ruff found problems it could not fix in {file_path.name}:\n{output}",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
