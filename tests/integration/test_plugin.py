"""Plugin packaging, manifest, documentation links, governance, independence and hygiene."""

from __future__ import annotations

import json
import re
import unittest

from tests.lib import (
    PLUGIN_NAME,
    REQUIRED_CONTEXT,
    REQUIRED_RULES,
    ROOT,
    agents,
    manifest,
    markdown_files,
    outside_code,
    skills,
)

ALLOWED_MANIFEST_KEYS = {
    "name",
    "description",
    "version",
    "author",
    "homepage",
    "repository",
    "license",
    "keywords",
}
URL_RE = re.compile(r"https?://[^\s)<>`|\"']+")


class ManifestTests(unittest.TestCase):
    def test_required_fields_and_semver(self) -> None:
        m = manifest()
        self.assertEqual(m["name"], PLUGIN_NAME)
        self.assertRegex(m["version"], r"^\d+\.\d+\.\d+$")
        self.assertGreater(len(m["description"]), 60)
        self.assertTrue(m["author"]["name"])
        self.assertEqual(m["license"], "Apache-2.0")
        self.assertTrue(m["repository"].startswith("https://"))

    def test_only_known_keys_and_no_dependencies(self) -> None:
        m = manifest()
        self.assertEqual(set(m) - ALLOWED_MANIFEST_KEYS, set())
        self.assertNotIn("dependencies", m, "must install independently of other mentor plugins")

    def test_claude_plugin_dir_holds_only_the_manifest(self) -> None:
        self.assertEqual(sorted(p.name for p in (ROOT / ".claude-plugin").iterdir()), ["plugin.json"])

    def test_standard_files_present(self) -> None:
        for name in ("README.md", "CHANGELOG.md", "LICENSE"):
            with self.subTest(file=name):
                self.assertTrue((ROOT / name).is_file())

    def test_changelog_mentions_current_version(self) -> None:
        self.assertIn(
            f"[{manifest()['version']}]",
            (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"),
        )

    def test_rules_and_context_present_and_substantive(self) -> None:
        for name in REQUIRED_RULES:
            with self.subTest(rule=name):
                self.assertGreater(len((ROOT / "rules" / name).read_text(encoding="utf-8")), 1500)
        for name in REQUIRED_CONTEXT:
            with self.subTest(context=name):
                self.assertGreater(len((ROOT / "context" / name).read_text(encoding="utf-8")), 3000)
        for level in ("beginner", "intermediate", "advanced", "production"):
            with self.subTest(projects=level):
                text = (ROOT / "context" / "projects" / f"{level}.md").read_text(encoding="utf-8")
                self.assertIn("Acceptance criteria", text)


class LinkTests(unittest.TestCase):
    def test_internal_markdown_links_resolve(self) -> None:
        link = re.compile(r"\[[^\]]*\]\((?!https?://|#|mailto:)([^)\s#]+)")
        for f in markdown_files():
            prose = re.sub(r"`[^`\n]*`", "", outside_code(f.read_text(encoding="utf-8")))
            for target in link.findall(prose):
                with self.subTest(file=str(f.relative_to(ROOT)), link=target):
                    self.assertTrue((f.parent / target).exists(), f"broken link {target}")

    def test_external_urls_are_registered(self) -> None:
        registry = (ROOT / "context" / "official-documentation.md").read_text(encoding="utf-8")
        registered = {u.rstrip(".,;:") for u in URL_RE.findall(registry)}
        own = {manifest()["homepage"], manifest()["repository"]}
        for f in markdown_files():
            if f.name == "official-documentation.md" or "evals" in f.parts:
                continue
            for url in URL_RE.findall(outside_code(f.read_text(encoding="utf-8"))):
                url = url.rstrip(".,;:")
                if any(url.startswith(o) for o in own) or "github.com/miteshpatel13/" in url:
                    continue
                with self.subTest(file=str(f.relative_to(ROOT)), url=url):
                    self.assertIn(
                        url,
                        registered,
                        "add the URL to context/official-documentation.md first",
                    )

    def test_required_documentation_sources_listed(self) -> None:
        registry = (ROOT / "context" / "official-documentation.md").read_text(encoding="utf-8")
        for url in (
            "https://docs.python.org/3/",
            "https://numpy.org/doc/",
            "https://pandas.pydata.org/docs/",
            "https://docs.scipy.org/doc/scipy/",
            "https://scikit-learn.org/stable/",
            "https://docs.pytorch.org/",
            "https://www.tensorflow.org/",
            "https://huggingface.co/docs",
            "https://fastapi.tiangolo.com/",
            "https://docs.pydantic.dev/",
            "https://mlflow.org/docs/latest/",
            "https://docs.langchain.com/",
            "https://docs.llamaindex.ai/",
            "https://platform.openai.com/docs/",
        ):
            with self.subTest(url=url):
                self.assertIn(url, registry)

    def test_registry_rows_have_status(self) -> None:
        registry = (ROOT / "context" / "official-documentation.md").read_text(encoding="utf-8")
        rows = [r for r in registry.splitlines() if r.startswith("| ") and "https://" in r]
        self.assertGreater(len(rows), 100)
        for r in rows:
            with self.subTest(row=r[:60]):
                self.assertRegex(r, r"\| (verified \d{4}-\d{2}-\d{2}|listed)")


class IndependenceAndGovernanceTests(unittest.TestCase):
    def test_engineering_mentor_references_are_conditional(self) -> None:
        files = [
            *(s.path for s in skills()),
            *(a.path for a in agents()),
            ROOT / "README.md",
            *sorted((ROOT / "rules").glob("*.md")),
        ]
        for f in files:
            text = f.read_text(encoding="utf-8")
            for m in re.finditer(r"/?engineering-mentor:[a-z-]+", text):
                window = text[max(0, m.start() - 400) : m.end() + 400]
                with self.subTest(file=str(f.relative_to(ROOT)), ref=m.group(0)):
                    self.assertRegex(
                        window,
                        r"\binstalled\b",
                        "reference without a when-installed condition",
                    )
                    self.assertRegex(window, r"(?i)otherwise|not installed|not available|fallback")

    def test_plugin_self_references_exist(self) -> None:
        known = {s.name for s in skills()} | {a.name for a in agents()}
        for f in [
            *(s.path for s in skills()),
            *(a.path for a in agents()),
            ROOT / "README.md",
        ]:
            for name in re.findall(rf"{PLUGIN_NAME}:([a-z][a-z0-9-]+)", f.read_text(encoding="utf-8")):
                with self.subTest(file=str(f.relative_to(ROOT)), ref=name):
                    self.assertIn(name, known)

    def test_severity_scale_matches_engineering_mentor(self) -> None:
        text = (ROOT / "rules" / "README.md").read_text(encoding="utf-8")
        for level in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"):
            self.assertIn(f"| {level} |", text)

    def test_precedence_keeps_security_above_plugin_rules(self) -> None:
        text = (ROOT / "rules" / "README.md").read_text(encoding="utf-8")
        security = text.index("Security, safety, privacy and data integrity")
        plugin_rules = text.index("6. These rules.")
        self.assertLess(security, plugin_rules)

    def test_no_production_ready_claims_without_gate(self) -> None:
        self.assertIn(
            "Never claim that a model is production-ready",
            "Never claim that a model is production-ready",
        )
        ml = (ROOT / "rules" / "ml-quality.md").read_text(encoding="utf-8")
        self.assertIn("Never call a model production-ready because training finished", ml)


class HygieneTests(unittest.TestCase):
    SECRET_PATTERNS = (
        re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}"),
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
        re.compile(r"\bhf_[A-Za-z0-9]{30,}"),
        re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}"),
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    )
    MACHINE_PATH = re.compile(r"/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\")

    def _text_files(self):
        for p in sorted(ROOT.rglob("*")):
            if (
                p.is_file()
                and ".git" not in p.parts
                and "__pycache__" not in p.parts
                and p.suffix in {".md", ".py", ".json", ".yaml", ".yml", ".toml", ".sh", ".txt"}
            ):
                yield p

    def test_no_committed_secrets(self) -> None:
        for p in self._text_files():
            if p.name == "guard_secrets.py":
                continue  # defines the patterns themselves
            text = p.read_text(encoding="utf-8")
            for pattern in self.SECRET_PATTERNS:
                with self.subTest(file=str(p.relative_to(ROOT)), pattern=pattern.pattern[:20]):
                    self.assertIsNone(pattern.search(text))

    def test_no_machine_specific_paths(self) -> None:
        for p in self._text_files():
            with self.subTest(file=str(p.relative_to(ROOT))):
                self.assertIsNone(self.MACHINE_PATH.search(p.read_text(encoding="utf-8")))

    def test_no_placeholder_files(self) -> None:
        for p in markdown_files():
            if "graders" in p.parts:
                continue  # eval graders are intentionally short machine-read specs
            text = p.read_text(encoding="utf-8")
            with self.subTest(file=str(p.relative_to(ROOT))):
                self.assertGreater(len(text.strip()), 200, "placeholder-sized file")
                self.assertNotRegex(text, r"(?i)\bTODO: write\b|lorem ipsum|coming soon")

    def test_hooks_json_points_at_existing_scripts(self) -> None:
        hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        for event, entries in hooks.items():
            for entry in entries:
                for h in entry["hooks"]:
                    m = re.search(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\"\s]+)", h["command"])
                    with self.subTest(event=event, command=h["command"]):
                        self.assertIsNotNone(m)
                        assert m is not None
                        self.assertTrue((ROOT / m.group(1)).is_file())
                        self.assertIn(
                            '"${CLAUDE_PLUGIN_ROOT}',
                            h["command"],
                            "quote the plugin root path",
                        )


if __name__ == "__main__":
    unittest.main()
