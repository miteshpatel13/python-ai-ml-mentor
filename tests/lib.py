"""Shared helpers for the plugin's validation tests (standard library only)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_NAME = "python-ai-ml-mentor"

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
FENCE_RE = re.compile(r"^\s*```")

KNOWLEDGE_SECTIONS = [
    "Purpose",
    "Scope",
    "When to Use",
    "Prerequisites",
    "Learning Objectives",
    "Core Concepts",
    "Implementation",
    "Advanced Topics",
    "Common Mistakes",
    "Best Practices",
    "Performance",
    "Security",
    "Testing",
    "Production",
    "Exercises",
    "Mini Projects",
    "Official Documentation",
    "Related Skills",
]
COMMAND_SECTIONS = ["Purpose", "Inputs", "Workflow", "Output", "Governance"]
AGENT_SECTIONS = [
    "Responsibilities",
    "Scope",
    "Required Skills",
    "Working Instructions",
    "Quality Standards",
    "Escalation",
    "Output Format",
]

REQUIRED_AGENTS = {
    "python-architect",
    "python-tutor",
    "data-scientist",
    "ml-engineer",
    "deep-learning-engineer",
    "genai-engineer",
    "mlops-engineer",
    "ai-code-reviewer",
}
REQUIRED_COMMANDS = {
    "learn",
    "explain",
    "assess",
    "review",
    "architect",
    "implement",
    "optimize",
    "project",
}
REQUIRED_KNOWLEDGE_SKILLS = {
    "python-foundation",
    "python-advanced",
    "python-project-architecture",
    "python-testing",
    "python-performance",
    "numpy",
    "pandas",
    "data-science",
    "mathematics-for-ml",
    "statistics-and-probability",
    "machine-learning",
    "supervised-learning",
    "unsupervised-learning",
    "feature-engineering",
    "model-evaluation",
    "deep-learning",
    "pytorch",
    "neural-networks",
    "transformers",
    "natural-language-processing",
    "generative-ai",
    "llm-engineering",
    "prompt-engineering",
    "embeddings",
    "vector-databases",
    "rag-development",
    "fine-tuning",
    "ai-agents",
    "mcp-development",
    "mlops",
    "model-deployment",
    "ai-security",
    "python-backend",  # added: curriculum Level 3 had no owning skill in the original layout
}
ML_SKILLS = {
    "machine-learning",
    "supervised-learning",
    "unsupervised-learning",
    "feature-engineering",
    "model-evaluation",
    "deep-learning",
    "pytorch",
    "neural-networks",
    "transformers",
    "mlops",
    "model-deployment",
    "fine-tuning",
    "natural-language-processing",
}
GENAI_SKILLS = {
    "generative-ai",
    "llm-engineering",
    "prompt-engineering",
    "embeddings",
    "vector-databases",
    "rag-development",
    "fine-tuning",
    "ai-agents",
    "mcp-development",
    "ai-security",
}
REQUIRED_RULES = {
    "python-coding-standards.md",
    "architecture.md",
    "type-safety.md",
    "testing.md",
    "performance.md",
    "security.md",
    "ml-quality.md",
    "ai-quality.md",
    "production-readiness.md",
}
REQUIRED_CONTEXT = {
    "learning-path.md",
    "technology-selection.md",
    "official-documentation.md",
    "architecture-patterns.md",
    "assessment-rubrics.md",
}


def frontmatter(text: str) -> dict[str, str] | None:
    """Top-level `key: value` pairs of YAML frontmatter (enough for these files; no PyYAML needed)."""
    m = FRONTMATTER_RE.match(text)
    if not m:
        return None
    out: dict[str, str] = {}
    for line in m.group(1).splitlines():
        kv = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if kv:
            out[kv.group(1)] = kv.group(2).strip().strip("\"'")
    return out


def body(text: str) -> str:
    m = FRONTMATTER_RE.match(text)
    return text[m.end() :] if m else text


def h2s(text: str) -> list[str]:
    titles, fence = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            fence = not fence
            continue
        if not fence and line.startswith("## "):
            titles.append(line[3:].strip())
    return titles


def section(text: str, title: str) -> str:
    lines, out, inside, fence = text.splitlines(), [], False, False
    for line in lines:
        if FENCE_RE.match(line):
            fence = not fence
        if not fence and line.startswith("## "):
            if inside:
                break
            inside = line[3:].strip() == title
            continue
        if inside:
            out.append(line)
    return "\n".join(out)


def outside_code(text: str) -> str:
    kept, fence = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            fence = not fence
            continue
        if not fence:
            kept.append(line)
    return "\n".join(kept)


def python_blocks(text: str) -> list[tuple[int, str]]:
    """(line number, code) for each ```python fenced block."""
    blocks, current, start, lang = [], [], 0, None
    for i, line in enumerate(text.splitlines(), start=1):
        m = re.match(r"^\s*```(\w*)", line)
        if m and lang is None:
            lang, start, current = (m.group(1) or "text"), i, []
        elif m and lang is not None:
            if lang == "python":
                blocks.append((start, "\n".join(current)))
            lang = None
        elif lang is not None:
            current.append(line)
    return blocks


@dataclass
class Component:
    name: str
    path: Path
    text: str
    fm: dict[str, str] | None = field(default=None)


def skills() -> list[Component]:
    out = []
    for d in sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir()):
        f = d / "SKILL.md"
        text = f.read_text(encoding="utf-8") if f.is_file() else ""
        out.append(Component(d.name, f, text, frontmatter(text)))
    return out


def is_command(c: Component) -> bool:
    return bool(c.fm and c.fm.get("disable-model-invocation") == "true")


def knowledge_skills() -> list[Component]:
    return [s for s in skills() if not is_command(s)]


def commands() -> list[Component]:
    return [s for s in skills() if is_command(s)]


def agents() -> list[Component]:
    out = []
    for f in sorted((ROOT / "agents").glob("*.md")):
        text = f.read_text(encoding="utf-8")
        out.append(Component(f.stem, f, text, frontmatter(text)))
    return out


def manifest() -> dict:
    return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))


def markdown_files() -> list[Path]:
    return [p for p in sorted(ROOT.rglob("*.md")) if ".git" not in p.parts and ".eval-deps" not in p.parts]
