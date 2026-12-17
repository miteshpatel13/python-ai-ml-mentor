"""Shared helpers for python-ai-ml-mentor hook scripts (standard library only)."""

from __future__ import annotations

import json
import os
import sys
from typing import Any


def hooks_disabled(*flags: str) -> bool:
    """True when PY_MENTOR_HOOKS=off or any of the given specific flags is 'off'."""
    names = ("PY_MENTOR_HOOKS", *flags)
    return any(os.environ.get(name, "").strip().lower() in {"off", "0", "false"} for name in names)


def read_event() -> dict[str, Any]:
    """Read the hook event JSON from stdin; return {} on empty or invalid input."""
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def tool_input(event: dict[str, Any]) -> dict[str, Any]:
    value = event.get("tool_input")
    return value if isinstance(value, dict) else {}


def ask(reason: str) -> None:
    """Emit a PreToolUse decision asking the user to confirm, then exit 0."""
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": reason,
                }
            }
        )
    )
    sys.exit(0)
