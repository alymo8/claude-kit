"""Structure tests for the /ship-many command, an alias of /parallel --headless."""

from __future__ import annotations

from helpers import PLUGIN, REPO, RULES

SHIP_MANY = (PLUGIN / "commands" / "ship-many.md").read_text(encoding="utf-8")
PARALLEL = (PLUGIN / "commands" / "parallel.md").read_text(encoding="utf-8")
SHIP_CHILD = (PLUGIN / "scripts" / "ship-child.py").read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.split())


def test_user_only_frontmatter():
    front = SHIP_MANY.split("---", 2)[1]
    assert "disable-model-invocation: true" in front
    assert "description:" in front
    assert "--max N" in front and "--dry-run" in front


def test_defers_to_parallel_headless():
    text = flat(SHIP_MANY)
    assert "${CLAUDE_PLUGIN_ROOT}/commands/parallel.md" in text
    assert "`--headless`" in text
    assert "the merges included" in text
    assert "spec-gate" not in text


def test_child_command_and_defaults():
    for needle in (
        '"/agent-kit:ship ',
        '"--permission-mode"',
        '"auto"',
        '"--permission-prompts"',
        '"none"',
        '"--output-format"',
        '"json"',
        '"--append-system-prompt"',
        "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS",
    ):
        assert needle in SHIP_CHILD, needle


def test_parallel_launches_the_runner_headless():
    text = flat(PARALLEL)
    for quoted in (
        '--spec "<spec>"',
        '--main "<main checkout>"',
        '--log "<log dir>"',
        "ship-child.py",
        "status.json",
        "2.1.259",
        "default 3",
    ):
        assert quoted in text, quoted


def test_docs_wire_ship_many():
    assert "/ship-many" in RULES.read_text(encoding="utf-8")
    adr = "0018-ship-many-headless-children.md"
    assert (REPO / "knowledge" / "decisions" / adr).is_file()
    index = (REPO / "knowledge" / "decisions" / "README.md").read_text(encoding="utf-8")
    assert f"]({adr})" in index
