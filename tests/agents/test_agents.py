"""Agents: frontmatter, required sections, responsibility boundaries, skill references."""

from __future__ import annotations

import re
import unittest

from tests.lib import AGENT_SECTIONS, REQUIRED_AGENTS, agents, h2s, section, skills

SUPPORTED_AGENT_KEYS = {
    "name",
    "description",
    "tools",
    "model",
    "color",
    "effort",
    "maxTurns",
    "disallowedTools",
    "skills",
    "memory",
    "background",
    "isolation",
}
IGNORED_IN_PLUGINS = {"hooks", "mcpServers", "permissionMode", "initialPrompt"}
KNOWN_TOOLS = {
    "Read",
    "Write",
    "Edit",
    "Glob",
    "Grep",
    "Bash",
    "Skill",
    "WebFetch",
    "WebSearch",
    "Agent",
}


class AgentTests(unittest.TestCase):
    def test_exactly_the_eight_specialists(self) -> None:
        self.assertEqual({a.name for a in agents()}, REQUIRED_AGENTS)

    def test_frontmatter(self) -> None:
        for a in agents():
            with self.subTest(agent=a.name):
                self.assertIsNotNone(a.fm)
                assert a.fm is not None
                self.assertEqual(a.fm.get("name"), a.name)
                self.assertGreaterEqual(
                    len(a.fm.get("description", "")),
                    100,
                    "description must say when to delegate",
                )
                self.assertEqual(
                    set(a.fm) & IGNORED_IN_PLUGINS,
                    set(),
                    "field ignored for plugin agents",
                )
                self.assertEqual(set(a.fm) - SUPPORTED_AGENT_KEYS, set())
                tools = {t.strip() for t in a.fm.get("tools", "").split(",") if t.strip()}
                self.assertTrue(tools, "declare tools explicitly")
                self.assertEqual(tools - KNOWN_TOOLS, set())

    def test_required_sections(self) -> None:
        for a in agents():
            with self.subTest(agent=a.name):
                present = [h for h in h2s(a.text) if h in AGENT_SECTIONS]
                self.assertEqual(present, AGENT_SECTIONS)
                for title in AGENT_SECTIONS:
                    self.assertGreater(len(section(a.text, title).strip()), 40, f"{title} too thin")

    def test_scope_boundaries_point_to_existing_agents(self) -> None:
        names = {a.name for a in agents()}
        for a in agents():
            scope = section(a.text, "Scope")
            with self.subTest(agent=a.name):
                self.assertIn("**In scope:**", scope)
                self.assertIn("**Out of scope:**", scope)
                out = scope.split("**Out of scope:**", 1)[1]
                referenced = set(re.findall(r"`([a-z][a-z0-9-]+)`", out)) & names
                self.assertTrue(referenced, "out-of-scope work must name the owning agent")
                self.assertNotIn(a.name, referenced, "an agent cannot list itself as out of scope")

    def test_every_agent_is_owned_out_of_scope_by_someone(self) -> None:
        # Boundaries are mutual: each specialist area is referenced by at least one other agent's Out of scope.
        names = {a.name for a in agents()}
        referenced: set[str] = set()
        for a in agents():
            out = section(a.text, "Scope").split("**Out of scope:**", 1)[1]
            referenced |= set(re.findall(r"`([a-z][a-z0-9-]+)`", out)) & names
        self.assertEqual(names - referenced, set())

    def test_required_skills_exist(self) -> None:
        known = {s.name for s in skills()}
        for a in agents():
            names = re.findall(r"`([a-z][a-z0-9-]+)`", section(a.text, "Required Skills"))
            with self.subTest(agent=a.name):
                self.assertTrue(names)
            for n in names:
                with self.subTest(agent=a.name, skill=n):
                    self.assertIn(n, known)

    def test_escalation_and_output_format_are_concrete(self) -> None:
        for a in agents():
            with self.subTest(agent=a.name):
                self.assertIn("→", section(a.text, "Escalation"))
                self.assertIn("```", section(a.text, "Output Format"))

    def test_resource_paths_note(self) -> None:
        for a in agents():
            with self.subTest(agent=a.name):
                if re.search(r"`(?:rules|context)/", a.text):
                    self.assertIn("${CLAUDE_PLUGIN_ROOT}", a.text)

    def test_tutor_teaching_method_has_ten_steps(self) -> None:
        tutor = next(a for a in agents() if a.name == "python-tutor")
        steps = re.findall(r"^\d+\. \*\*", section(tutor.text, "Working Instructions"), flags=re.M)
        self.assertEqual(len(steps), 10)
        self.assertIn("JavaScript", tutor.text)

    def test_ml_and_genai_agents_enforce_quality_rules(self) -> None:
        expectations = {
            "ml-engineer": "rules/ml-quality.md",
            "deep-learning-engineer": "rules/ml-quality.md",
            "mlops-engineer": "rules/production-readiness.md",
            "genai-engineer": "rules/ai-quality.md",
            "ai-code-reviewer": "rules/ml-quality.md",
        }
        by_name = {a.name: a for a in agents()}
        for name, rule in expectations.items():
            with self.subTest(agent=name):
                self.assertIn(rule, by_name[name].text)


if __name__ == "__main__":
    unittest.main()
