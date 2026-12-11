import re

import pytest

from conftest import ROOT, SKILL

TEXT_EXT = {".py", ".md", ".js", ".mjs", ".json", ".sh", ".ps1", ".yml", ".yaml", ".txt", ".toml", ".cfg"}
SKIP_DIRS = {".git", ".superpowers", "__pycache__", ".pytest_cache", "node_modules", "dist", "fixtures"}


def text_files():
    for p in ROOT.rglob("*"):
        rel = p.relative_to(ROOT)
        if p.is_file() and p.suffix.lower() in TEXT_EXT and not SKIP_DIRS & set(rel.parts) and p.name != "test_docs.py":
            yield p


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), "SKILL.md must start with YAML frontmatter"
    head, body = text[4:].split("\n---\n", 1)
    meta = {}
    for line in head.splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    return meta, body


def test_skill_frontmatter():
    meta, body = frontmatter(SKILL / "SKILL.md")
    assert meta["name"] == "zepp-watchface"
    assert 50 <= len(meta["description"]) <= 1024
    assert len(body.splitlines()) <= 300


DOCS = [SKILL / "SKILL.md", ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "prompts" / "chat-assistant.md",
        *sorted((SKILL / "references").glob("*.md"))]
PREFIXES = ("scripts/", "references/", "templates/", "generator/", "examples/", "prompts/", "fonts/", "skills/", "tools/")


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: p.name)
def test_links_resolve(doc):
    text = doc.read_text(encoding="utf-8")
    refs = set(re.findall(r"`([A-Za-z0-9_./-]+)`", text)) | set(re.findall(r"\]\(([^)#\s]+)\)", text))
    missing = []
    for ref in refs:
        if ref.startswith("http") or "<" in ref or "*" in ref or not ref.startswith(PREFIXES):
            continue
        ref = ref.rstrip("/").split(":")[0]
        # the skill ships alone (zip, skill folders): its docs may only point inside it
        bases = (SKILL, doc.parent) if SKILL in doc.parents else (ROOT, SKILL, doc.parent)
        if not any((base / ref).exists() for base in bases):
            missing.append(ref)
    assert missing == []


# Leftover Italian identifiers from the original private skill.
ITALIAN = re.compile(r"strumenti|quadrant|variante|anteprim", re.I)

# Private terms (project names, appIds, local paths) must not be listed in a public file, not even
# here: they live in an untracked file, one term per line (see CONTRIBUTING.md).
PRIVATE_TERMS = ROOT / ".private-terms"


def lines_matching(match):
    return [f"{p.relative_to(ROOT)}:{i}" for p in text_files()
            for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1)
            if match(line)]


def test_no_italian_leftovers():
    assert lines_matching(ITALIAN.search) == []


def test_no_private_data():
    if not PRIVATE_TERMS.is_file():
        pytest.skip(f"{PRIVATE_TERMS.name} not found: private-data check skipped")
    terms = [t.strip().lower() for t in PRIVATE_TERMS.read_text(encoding="utf-8").splitlines()
             if t.strip() and not t.startswith("#")]
    assert terms, f"{PRIVATE_TERMS.name} is empty"
    assert lines_matching(lambda line: any(t in line.lower() for t in terms)) == []


def test_email_only_where_allowed():
    allowed = {"LICENSE", "README.md", "CONTRIBUTING.md"}
    files = {p.name for p in ROOT.rglob("*") if p.is_file() and not SKIP_DIRS & set(p.relative_to(ROOT).parts)
             and p.name != "test_docs.py" and p.suffix.lower() in TEXT_EXT | {""} and "antann@gmail.com" in p.read_text(encoding="utf-8", errors="ignore")}
    assert files and files <= allowed


def test_bundled_example_config_matches_example():
    """references/example_config.py is the repository example, minus its header comment."""
    def body(path):
        text = path.read_text(encoding="utf-8")
        return text[text.index("IMAGE = "):]
    assert body(SKILL / "references" / "example_config.py") == \
        body(ROOT / "examples" / "night-mountains" / "night_mountains.py")
