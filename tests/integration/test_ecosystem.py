"""Combined operation with Engineering Mentor (when available) and Claude Code's own validator."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from tests.lib import ROOT, agents, skills

EM_DIR = Path(os.environ.get("ENGINEERING_MENTOR_DIR", ROOT.parent / "engineering-mentor")).resolve()
EM_AVAILABLE = (EM_DIR / ".claude-plugin" / "plugin.json").is_file()


@unittest.skipUnless(EM_AVAILABLE, "engineering-mentor not found (set ENGINEERING_MENTOR_DIR)")
class EngineeringMentorCombinedTests(unittest.TestCase):
    def test_every_referenced_engineering_mentor_skill_exists(self) -> None:
        em = {p.name for p in (EM_DIR / "skills").iterdir() if p.is_dir()}
        em |= {p.stem for p in (EM_DIR / "agents").glob("*.md")}
        files = [
            *(s.path for s in skills()),
            *(a.path for a in agents()),
            ROOT / "README.md",
            *(ROOT / "rules").glob("*.md"),
            *(ROOT / "docs").glob("*.md"),
        ]
        for f in files:
            for name in set(
                re.findall(
                    r"engineering-mentor:([a-z][a-z0-9-]+)",
                    f.read_text(encoding="utf-8"),
                )
            ):
                with self.subTest(file=f.name, skill=name):
                    self.assertIn(name, em)

    def test_no_skill_name_collides_with_engineering_mentor(self) -> None:
        em = {p.name for p in (EM_DIR / "skills").iterdir() if p.is_dir()}
        self.assertEqual({s.name for s in skills()} & em, set())

    def test_passes_engineering_mentor_packaging_validator(self) -> None:
        validator = EM_DIR / "scripts" / "validate_claude_plugin.py"
        if not validator.is_file():
            self.skipTest("validator not present")
        r = subprocess.run(
            [sys.executable, str(validator), str(ROOT)],
            capture_output=True,
            text=True,
            check=False,
        )
        if "PyYAML is required" in r.stderr:
            self.skipTest("PyYAML not installed")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


@unittest.skipUnless(shutil.which("claude"), "claude CLI not installed")
class ClaudeCodeValidatorTests(unittest.TestCase):
    def test_claude_plugin_validate_strict(self) -> None:
        r = subprocess.run(
            ["claude", "plugin", "validate", str(ROOT), "--strict"],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        if "only `claude -p" in r.stdout + r.stderr:
            self.skipTest("this claude binary does not support `claude plugin` subcommands")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
