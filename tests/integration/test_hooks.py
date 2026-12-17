"""Behavior of the hook scripts, run as subprocesses exactly as Claude Code runs them."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.lib import ROOT

GUARD = ROOT / "scripts" / "guard_secrets.py"
LINT = ROOT / "scripts" / "lint_python_file.py"

# Built at runtime so no secret-shaped literal is committed.
FAKE_ANTHROPIC = "sk-" + "ant-" + "a1B2" * 8
FAKE_AWS = "AKI" + "A" + "ABCDEFGHIJKLMNOP"
FAKE_HF = "hf" + "_" + "x" * 34


def run_hook(script: Path, event: dict, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        timeout=60,
        env={**os.environ, **(env or {})},
        check=False,
    )


def decision(result: subprocess.CompletedProcess[str]) -> str | None:
    if not result.stdout.strip():
        return None
    return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]


class GuardSecretsTests(unittest.TestCase):
    def test_asks_for_api_keys_in_written_code(self) -> None:
        for key in (FAKE_ANTHROPIC, FAKE_AWS, FAKE_HF):
            with self.subTest(key=key[:6]):
                r = run_hook(
                    GUARD,
                    {
                        "tool_name": "Write",
                        "tool_input": {
                            "file_path": "app/config.py",
                            "content": f'KEY = "{key}"\n',
                        },
                    },
                )
                self.assertEqual(r.returncode, 0)
                self.assertEqual(decision(r), "ask")
                self.assertNotIn(key, r.stdout, "never echo the secret")

    def test_checks_edit_multiedit_and_notebooks(self) -> None:
        events = [
            {
                "tool_name": "Edit",
                "tool_input": {"file_path": "a.py", "new_string": FAKE_ANTHROPIC},
            },
            {
                "tool_name": "MultiEdit",
                "tool_input": {
                    "file_path": "a.py",
                    "edits": [{"new_string": "x"}, {"new_string": FAKE_AWS}],
                },
            },
            {
                "tool_name": "NotebookEdit",
                "tool_input": {"notebook_path": "n.ipynb", "new_source": FAKE_HF},
            },
        ]
        for e in events:
            with self.subTest(tool=e["tool_name"]):
                self.assertEqual(decision(run_hook(GUARD, e)), "ask")

    def test_allows_ordinary_code_and_env_lookups(self) -> None:
        code = 'import os\nAPI_KEY = os.environ["ANTHROPIC_API_KEY"]\nprefix = "sk-"\n'
        r = run_hook(
            GUARD,
            {
                "tool_name": "Write",
                "tool_input": {"file_path": "app/config.py", "content": code},
            },
        )
        self.assertEqual(r.returncode, 0)
        self.assertIsNone(decision(r))

    def test_env_files_ask_but_templates_pass(self) -> None:
        self.assertEqual(
            decision(
                run_hook(
                    GUARD,
                    {
                        "tool_name": "Write",
                        "tool_input": {"file_path": "/p/.env", "content": "X=1"},
                    },
                )
            ),
            "ask",
        )
        self.assertEqual(
            decision(
                run_hook(
                    GUARD,
                    {
                        "tool_name": "Write",
                        "tool_input": {
                            "file_path": "/p/.env.production",
                            "content": "X=1",
                        },
                    },
                )
            ),
            "ask",
        )
        self.assertIsNone(
            decision(
                run_hook(
                    GUARD,
                    {
                        "tool_name": "Write",
                        "tool_input": {"file_path": "/p/.env.example", "content": "X="},
                    },
                )
            )
        )

    def test_disable_switches(self) -> None:
        e = {
            "tool_name": "Write",
            "tool_input": {"file_path": "a.py", "content": FAKE_ANTHROPIC},
        }
        for env in ({"PY_MENTOR_HOOKS": "off"}, {"PY_MENTOR_GUARD": "off"}):
            with self.subTest(env=env):
                self.assertIsNone(decision(run_hook(GUARD, e, env)))

    def test_tolerates_bad_input(self) -> None:
        r = subprocess.run(
            [sys.executable, str(GUARD)],
            input="not json",
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r.returncode, 0)


@unittest.skipUnless(shutil.which("ruff"), "ruff not installed")
class LintHookTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def _event(self, path: Path) -> dict:
        return {"tool_name": "Write", "tool_input": {"file_path": str(path)}}

    def test_skips_projects_without_ruff_config(self) -> None:
        (self.tmp / "pyproject.toml").write_text('[project]\nname = "x"\n')
        f = self.tmp / "a.py"
        f.write_text("import os\nx=1\n")
        r = run_hook(LINT, self._event(f))
        self.assertEqual(r.returncode, 0)
        self.assertEqual(f.read_text(), "import os\nx=1\n", "must not touch unconfigured projects")

    def test_formats_and_fixes_in_configured_projects(self) -> None:
        (self.tmp / "pyproject.toml").write_text('[project]\nname = "x"\n[tool.ruff.lint]\nselect = ["F", "I"]\n')
        f = self.tmp / "a.py"
        f.write_text("import os\nimport sys\nx=1\nprint(sys.argv)\n")
        r = run_hook(LINT, self._event(f))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(f.read_text(), "import sys\n\nx = 1\nprint(sys.argv)\n")

    def test_returns_unfixable_errors_to_claude(self) -> None:
        (self.tmp / "ruff.toml").write_text('[lint]\nselect = ["F"]\n')
        f = self.tmp / "b.py"
        f.write_text("print(undefined_name)\n")
        r = run_hook(LINT, self._event(f))
        self.assertEqual(r.returncode, 2)
        self.assertIn("F821", r.stderr)

    def test_ignores_non_python_files_and_disable_switch(self) -> None:
        (self.tmp / "ruff.toml").write_text("")
        md = self.tmp / "README.md"
        md.write_text("# x\n")
        self.assertEqual(run_hook(LINT, self._event(md)).returncode, 0)
        f = self.tmp / "c.py"
        f.write_text("print(undefined_name)\n")
        self.assertEqual(run_hook(LINT, self._event(f), {"PY_MENTOR_LINT": "off"}).returncode, 0)


if __name__ == "__main__":
    unittest.main()
