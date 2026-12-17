"""Slash-command workflows (/python-ai-ml-mentor:<name>): conventions and behavior contract."""

from __future__ import annotations

import re
import unittest

from tests.lib import (
    COMMAND_SECTIONS,
    PLUGIN_NAME,
    REQUIRED_COMMANDS,
    ROOT,
    agents,
    commands,
    h2s,
    section,
    skills,
)


class CommandTests(unittest.TestCase):
    def test_all_eight_commands_exist_and_are_user_invoked(self) -> None:
        self.assertEqual({c.name for c in commands()}, REQUIRED_COMMANDS)

    def test_frontmatter(self) -> None:
        for c in commands():
            with self.subTest(command=c.name):
                assert c.fm is not None
                self.assertEqual(c.fm.get("disable-model-invocation"), "true")
                self.assertTrue(
                    c.fm.get("argument-hint"),
                    "argument-hint helps users and autocomplete",
                )
                self.assertIn(
                    f"/{PLUGIN_NAME}:{c.name}",
                    c.text,
                    "the command documents its own invocation",
                )

    def test_required_sections(self) -> None:
        for c in commands():
            with self.subTest(command=c.name):
                present = [h for h in h2s(c.text) if h in COMMAND_SECTIONS]
                self.assertEqual(present, COMMAND_SECTIONS)
                for title in COMMAND_SECTIONS:
                    self.assertGreater(len(section(c.text, title).strip()), 30, f"{title} is empty")

    def test_accepts_user_context(self) -> None:
        for c in commands():
            with self.subTest(command=c.name):
                self.assertIn("$ARGUMENTS", c.text)

    def test_delegates_to_existing_agents(self) -> None:
        known_agents = {a.name for a in agents()}
        delegating = {"learn", "review", "architect", "implement", "assess", "project"}
        for c in commands():
            named = set(re.findall(r"`([a-z][a-z0-9-]+)`", c.text)) & {
                "python-architect",
                "python-tutor",
                "data-scientist",
                "ml-engineer",
                "deep-learning-engineer",
                "genai-engineer",
                "mlops-engineer",
                "ai-code-reviewer",
            }
            with self.subTest(command=c.name):
                self.assertTrue(named <= known_agents)
                if c.name in delegating:
                    self.assertTrue(named, f"{c.name} should name the agent it delegates to")

    def test_loads_skills_that_exist(self) -> None:
        known = {s.name for s in skills()}
        for c in commands():
            for name in re.findall(r"`([a-z][a-z0-9-]+)` skill", c.text):
                with self.subTest(command=c.name, skill=name):
                    self.assertIn(name, known)

    def test_follows_governance(self) -> None:
        for c in commands():
            with self.subTest(command=c.name):
                self.assertRegex(section(c.text, "Governance"), r"rules/")

    def test_review_is_read_only(self) -> None:
        review = next(c for c in commands() if c.name == "review")
        self.assertRegex(section(review.text, "Governance"), r"(?i)read-only")
        reviewer = (ROOT / "agents" / "ai-code-reviewer.md").read_text(encoding="utf-8")
        tools_line = next(line for line in reviewer.splitlines() if line.startswith("tools:"))
        self.assertNotIn("Write", tools_line)
        self.assertNotIn("Edit", tools_line)

    def test_progress_tracking_is_file_based_and_consented(self) -> None:
        for name in ("learn", "assess"):
            c = next(x for x in commands() if x.name == name)
            with self.subTest(command=name):
                self.assertIn("python-ml-progress.md", c.text)
                self.assertRegex(c.text, r"(?i)\bask\b|permission")

    def test_no_legacy_commands_directory_needed(self) -> None:
        # Commands are implemented as skills (Claude Code's recommended format); a commands/ dir would duplicate them.
        self.assertFalse((ROOT / "commands").exists())


if __name__ == "__main__":
    unittest.main()
