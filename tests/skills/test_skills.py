"""Knowledge skills: frontmatter, required sections, content depth, references, code syntax."""

from __future__ import annotations

import ast
import re
import unittest

from tests.lib import (
    GENAI_SKILLS,
    KNOWLEDGE_SECTIONS,
    ML_SKILLS,
    REQUIRED_KNOWLEDGE_SKILLS,
    ROOT,
    agents,
    h2s,
    knowledge_skills,
    python_blocks,
    section,
    skills,
)


class SkillFrontmatterTests(unittest.TestCase):
    def test_every_skill_dir_has_skill_md_with_matching_name_and_description(
        self,
    ) -> None:
        for s in skills():
            with self.subTest(skill=s.name):
                self.assertTrue(s.path.is_file(), "missing SKILL.md")
                self.assertIsNotNone(s.fm, "missing frontmatter")
                assert s.fm is not None
                self.assertEqual(
                    s.fm.get("name"),
                    s.name,
                    "frontmatter name must equal the directory name",
                )
                self.assertRegex(s.name, r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")
                desc = s.fm.get("description", "")
                self.assertGreaterEqual(len(desc), 40, "description too short to trigger reliably")
                self.assertLessEqual(len(desc), 1024, "description over 1,024 characters")

    def test_only_supported_frontmatter_keys(self) -> None:
        allowed = {"name", "description", "argument-hint", "disable-model-invocation"}
        for s in skills():
            with self.subTest(skill=s.name):
                assert s.fm is not None
                self.assertEqual(set(s.fm) - allowed, set(), "unexpected frontmatter keys")

    def test_all_required_knowledge_skills_exist(self) -> None:
        present = {s.name for s in knowledge_skills()}
        self.assertEqual(REQUIRED_KNOWLEDGE_SKILLS - present, set())

    def test_no_unexpected_knowledge_skills(self) -> None:
        present = {s.name for s in knowledge_skills()}
        self.assertEqual(
            present - REQUIRED_KNOWLEDGE_SKILLS,
            set(),
            "add new skills to tests/lib.py deliberately",
        )


class SkillStructureTests(unittest.TestCase):
    def test_required_sections_present_in_order(self) -> None:
        for s in knowledge_skills():
            with self.subTest(skill=s.name):
                present = [h for h in h2s(s.text) if h in KNOWLEDGE_SECTIONS]
                self.assertEqual(present, KNOWLEDGE_SECTIONS)

    def test_no_empty_sections(self) -> None:
        for s in knowledge_skills():
            for title in KNOWLEDGE_SECTIONS:
                with self.subTest(skill=s.name, section=title):
                    self.assertGreater(
                        len(section(s.text, title).strip()),
                        30,
                        "section empty or a stub",
                    )

    def test_scope_names_in_and_out(self) -> None:
        for s in knowledge_skills():
            with self.subTest(skill=s.name):
                scope = section(s.text, "Scope")
                self.assertIn("**In scope:**", scope)
                self.assertIn("**Out of scope:**", scope)

    def test_depth_not_a_topic_list(self) -> None:
        for s in knowledge_skills():
            with self.subTest(skill=s.name):
                lines = s.text.count("\n")
                self.assertGreaterEqual(lines, 150, "skill too shallow")
                self.assertLess(
                    lines,
                    500,
                    "keep SKILL.md under 500 lines; move detail to reference files",
                )
                self.assertGreaterEqual(
                    len(python_blocks(s.text)) + s.text.count("```sql") + s.text.count("```bash"),
                    2,
                    "needs runnable examples",
                )

    def test_at_least_three_exercises_and_a_project(self) -> None:
        for s in knowledge_skills():
            with self.subTest(skill=s.name):
                exercises = re.findall(r"^\d+\. ", section(s.text, "Exercises"), flags=re.M)
                self.assertGreaterEqual(len(exercises), 3)
                self.assertTrue(section(s.text, "Mini Projects").strip())

    def test_official_documentation_has_links_and_verification_line(self) -> None:
        for s in knowledge_skills():
            with self.subTest(skill=s.name):
                docs = section(s.text, "Official Documentation")
                self.assertRegex(docs, r"https://")
                self.assertIn("Last verified", docs)

    def test_resource_paths_note_when_plugin_files_are_named(self) -> None:
        ref = re.compile(r"`((?:rules|context|scripts|docs)/[^`\s]+)`")
        for s in skills():
            with self.subTest(skill=s.name):
                if ref.search(s.text):
                    self.assertIn("${CLAUDE_PLUGIN_ROOT}", s.text, "missing Resource paths note")

    def test_referenced_plugin_files_exist(self) -> None:
        ref = re.compile(r"`((?:rules|context|scripts|docs|tests|skills|agents)/[^`\s<>…*]+)`")
        for s in skills():
            for path in ref.findall(s.text):
                with self.subTest(skill=s.name, path=path):
                    self.assertTrue((ROOT / path.rstrip("/")).exists(), f"{path} does not exist")

    def test_related_skills_exist(self) -> None:
        known = {s.name for s in skills()} | {a.name for a in agents()}
        for s in knowledge_skills():
            names = re.findall(r"`([a-z][a-z0-9-]+)`", section(s.text, "Related Skills"))
            with self.subTest(skill=s.name):
                self.assertTrue(names, "Related Skills names no skills")
            for n in names:
                with self.subTest(skill=s.name, related=n):
                    self.assertIn(n, known)


class GovernanceCoverageTests(unittest.TestCase):
    def test_ml_skills_cite_ml_quality_rules(self) -> None:
        for s in knowledge_skills():
            if s.name in ML_SKILLS:
                with self.subTest(skill=s.name):
                    self.assertIn("rules/ml-quality.md", s.text)

    def test_genai_skills_cite_ai_quality_rules(self) -> None:
        for s in knowledge_skills():
            if s.name in GENAI_SKILLS:
                with self.subTest(skill=s.name):
                    self.assertIn("rules/ai-quality.md", s.text)

    def test_rule_ids_cited_exist(self) -> None:
        defined = set()
        for f in (ROOT / "rules").glob("*.md"):
            defined.update(re.findall(r"\*\*([A-Z]{2}-\d{2})\b", f.read_text(encoding="utf-8")))
        self.assertGreater(len(defined), 80)
        for s in [*skills(), *agents()]:
            for rule_id in set(re.findall(r"\b(PY|TS|AR|TE|PE|SE|ML|AI|PR)-(\d{2})\b", s.text)):
                rid = "-".join(rule_id)
                with self.subTest(file=s.path.name, component=s.name, rule=rid):
                    self.assertIn(rid, defined)


class CodeExampleTests(unittest.TestCase):
    def test_python_examples_are_valid_syntax(self) -> None:
        for s in skills():
            for line, code in python_blocks(s.text):
                with self.subTest(skill=s.name, line=line):
                    try:
                        ast.parse(code)
                    except SyntaxError as exc:
                        self.fail(f"{s.name} line {line + (exc.lineno or 0)}: {exc.msg}")

    def test_examples_do_not_use_unsafe_loading(self) -> None:
        for s in skills():
            for line, code in python_blocks(s.text):
                with self.subTest(skill=s.name, line=line):
                    self.assertNotIn("weights_only=False", code)
                    self.assertNotIn("allow_pickle=True", code)
                    self.assertNotRegex(code, r"\beval\(\s*input")
                    self.assertNotIn("yaml.load(", code)


if __name__ == "__main__":
    unittest.main()
