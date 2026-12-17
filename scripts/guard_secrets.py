#!/usr/bin/env python3
"""PreToolUse guard: ask before writing likely secrets or real .env files.

Triggered on Write, Edit, MultiEdit and NotebookEdit. It never blocks silently:
it asks the user to confirm, with the reason, and only for high-confidence
patterns (provider API keys, cloud keys, private keys) or for writing an
environment file that is not a template. The matched value is never echoed.

Disable with PY_MENTOR_HOOKS=off or PY_MENTOR_GUARD=off.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hook_io import ask, hooks_disabled, read_event, tool_input

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}")),
    ("Hugging Face token", re.compile(r"\bhf_[A-Za-z0-9]{30,}")),
    ("AWS access key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    (
        "AWS secret access key",
        re.compile(r"aws_secret_access_key\s*[=:]\s*['\"]?[A-Za-z0-9/+=]{40}"),
    ),
    (
        "GitHub token",
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})"),
    ),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    (
        "private key",
        re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"),
    ),
)

ENV_TEMPLATE_SUFFIXES = (".example", ".sample", ".template", ".dist")


def written_text(tool_name: str, params: dict[str, object]) -> str:
    if tool_name == "Write":
        return str(params.get("content", ""))
    if tool_name == "Edit":
        return str(params.get("new_string", ""))
    if tool_name == "MultiEdit":
        edits = params.get("edits", [])
        if isinstance(edits, list):
            return "\n".join(str(e.get("new_string", "")) for e in edits if isinstance(e, dict))
        return ""
    if tool_name == "NotebookEdit":
        return str(params.get("new_source", ""))
    return ""


def is_real_env_file(path: str) -> bool:
    name = Path(path).name
    if not (name == ".env" or name.startswith(".env.")):
        return False
    return not name.endswith(ENV_TEMPLATE_SUFFIXES)


def find_secret(text: str) -> str | None:
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            return label
    return None


def main() -> None:
    if hooks_disabled("PY_MENTOR_GUARD"):
        return
    event = read_event()
    tool_name = str(event.get("tool_name", ""))
    params = tool_input(event)
    path = str(params.get("file_path") or params.get("notebook_path") or "")

    if path and is_real_env_file(path):
        ask(
            f"python-ai-ml-mentor: writing environment file {Path(path).name}. "
            "Environment files usually hold secrets and must stay out of git. Confirm this write."
        )

    label = find_secret(written_text(tool_name, params))
    if label:
        ask(
            f"python-ai-ml-mentor: the content written to {Path(path).name or 'this file'} looks like it "
            f"contains a {label}. Secrets belong in environment variables or a secrets manager, not in code, "
            "notebooks, tests or configs (rules/security.md SE-20). Confirm only if this is a known test value."
        )


if __name__ == "__main__":
    main()
