"""The coordinator playbook, its rule, its lite copy and its ADR (rows 2, 5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from helpers import PLUGIN, REPO, RULES, load_module

PLAYBOOK = PLUGIN / "references" / "coordinating.md"
LITE = REPO / "lite"
LITE_PLAYBOOK = LITE / "references" / "coordinating.md"
LITE_RULES = LITE / "skills" / "workspace-rules" / "SKILL.md"
DECISIONS = REPO / "knowledge" / "decisions"
ADR_GLOB = "[0-9][0-9][0-9][0-9]-coordinator-playbook.md"
HEADING = "## Coordinating sessions"
POINTER = "references/coordinating.md"
SECTIONS = [
    "## How you hear from children",
    "## Child brief footer",
    "## Status table",
    "## Needs-you briefs",
    "## Staying reachable",
    "## Done, archive and verify",
    "## Integration branch",
    "## Release",
]
FULL_ONLY = ("integrate.py", "/ship-many", "/parallel", "<plugin root>/scripts/")
LITE_SKILLS = {
    "audit",
    "capture-learnings",
    "lean-context",
    "plan-gate",
    "pr-review-respond",
    "present",
    "review",
    "spec-gate",
    "workspace-rules",
}
LITE_COMMANDS = {"ship", "ship-fast", "handoff"}

build_lite = load_module(REPO / "scripts" / "build-lite.py", "build_lite_playbook")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def section(body: str, heading: str) -> str:
    """The text under a heading line, up to the next heading of level 2."""
    rest = body.split(f"\n{heading}\n", 1)[1]
    return rest.split("\n## ", 1)[0]


def flat(body: str) -> str:
    return " ".join(body.split())


playbook_first = pytest.mark.xfail(
    not PLAYBOOK.exists(),
    reason="checks first: Task 3 writes the playbook",
    strict=True,
)
rules_first = pytest.mark.xfail(
    POINTER not in read(RULES),
    reason="checks first: Task 3 adds the rule bullet",
    strict=True,
)
lite_first = pytest.mark.xfail(
    not LITE_PLAYBOOK.exists(),
    reason="checks first: Task 4 ships the playbook in lite",
    strict=True,
)
adr_first = pytest.mark.xfail(
    not list(DECISIONS.glob(ADR_GLOB)),
    reason="checks first: Task 5 writes the ADR",
    strict=True,
)


@playbook_first
def test_playbook_has_its_eight_sections_in_order():
    lines = read(PLAYBOOK).split("\n")
    assert [line for line in lines if line.startswith("## ")] == SECTIONS


@playbook_first
def test_footer_carries_the_report_format_questions_done_and_grandchildren():
    footer = flat(section(read(PLAYBOOK), "## Child brief footer"))
    for part in (
        'get_session {"session_id": "self"}',
        "permission_mode",
        "SendMessage",
        "send_message",
        "<coordinator id>",
        "Status: <state> - <one-line summary>",
        "working, needs-user, blocked, done",
        "Branch:",
        "Question:",
        "Options: A)",
        "Recommend:",
        "Blocked meanwhile:",
        "recommended reversible answer",
        "end the turn at once",
        "Docker hygiene",
        "no PR opened",
        "Grandchildren",
        "git merge --no-ff",
        "never run Release",
    ):
        assert part in footer, part


@playbook_first
def test_status_table_has_its_columns_and_overrides():
    table = flat(section(read(PLAYBOOK), "## Status table"))
    for part in (
        "| Session | Task | State | Branch | Next |",
        'list_sessions {"linked": true}',
        "[title](#local_<id>)",
        "waiting: prompt in its window",
        "`failed`",
        "archived and clean",
    ):
        assert part in table, part


@playbook_first
def test_needs_you_template_and_the_prompt_line():
    briefs = section(read(PLAYBOOK), "## Needs-you briefs")
    for part in (
        "**Needs you**",
        "1. [Session title](#local_<id>): <what it needs, one sentence>.",
        "A) <option> B) <option>. I recommend A because <reason>.",
        "Blocked meanwhile: <what stops until you answer>.",
        'Reply: "1A" or your own answer.',
        "I cannot approve prompts for you.",
        "above the table",
    ):
        assert part in briefs, part


@playbook_first
def test_staying_reachable_checks_on_every_wake_without_polling():
    reach = flat(section(read(PLAYBOOK), "## Staying reachable"))
    for part in (
        "subagents",
        'list_sessions {"linked": true}',
        "needs_input",
        "never schedule",
    ):
        assert part in reach, part


@playbook_first
def test_done_steps_run_in_order_and_end_with_verify():
    done = flat(section(read(PLAYBOOK), "## Done, archive and verify"))
    order = (
        "status --porcelain",
        "Merge the child's branch",
        "archive_session",
        "git worktree remove",
        "integrate.py verify-clean --branch",
        "git ls-remote --heads origin",
        "archived, clean",
    )
    positions = [done.find(part) for part in order]
    assert -1 not in positions, list(zip(order, positions, strict=True))
    assert positions == sorted(positions)
    assert "standing yes" in done


@playbook_first
def test_integration_branch_and_release():
    text = read(PLAYBOOK)
    branch = flat(section(text, "## Integration branch"))
    for part in (
        "first child's `done`",
        "`integration/<batch>`",
        "`.worktrees/integration-<batch>`",
        "integrate.py merge --name <batch>",
        'git merge --no-ff -m "integrate: <branch>"',
    ):
        assert part in branch, part
    release = flat(section(text, "## Release"))
    for part in (
        "git merge origin/main",
        "never rebase",
        "Auto-fix",
        "agent-kit:review",
        "`code-review`",
        "agent-kit:capture-learnings",
        "ready for you to merge and deploy",
        "superpowers:finishing-a-development-branch",
    ):
        assert part in release, part


@playbook_first
def test_kit_scripts_and_commands_are_full_only():
    full = read(PLAYBOOK)
    lite = build_lite.apply_markers(full, "plugin/references/coordinating.md")
    assert "integrate.py" in full
    for part in FULL_ONLY:
        assert part not in lite, part
    for part in ("git merge --no-ff", "git ls-remote --heads origin"):
        assert part in lite, part
    kit = sorted(
        p.name
        for sub in ("scripts", "hooks")
        for p in (PLUGIN / sub).iterdir()
        if p.is_file()
    )
    lite = build_lite.rewrite_skill_names(lite)
    rel = "references/coordinating.md"
    assert build_lite.check_text(rel, lite, kit, LITE_SKILLS, LITE_COMMANDS) == []


@rules_first
def test_rule_bullet_names_the_playbook_outside_full_only():
    rules = build_lite.apply_markers(read(RULES), "plugin/rules.md")
    body = section(rules, HEADING)
    bullets = re.split(r"\n(?=- )", body.strip())
    found = [bullet for bullet in bullets if POINTER in bullet]
    assert len(found) == 1, bullets
    bullet = flat(found[0])
    assert len(bullet) <= 250, len(bullet)
    for part in (
        "status table",
        "Needs-you",
        "idle",
        "archive",
        "verify",
        "integration branch",
        "without asking",
    ):
        assert part in bullet, part


@lite_first
def test_lite_carries_the_playbook_and_the_bullet():
    assert POINTER in section(read(LITE_RULES), HEADING)
    text = read(LITE_PLAYBOOK)
    for part in FULL_ONLY:
        assert part not in text, part
    assert "<!--" not in text
    assert "**Needs you**" in text


@lite_first
def test_build_ships_a_reference_named_only_in_the_rules(tmp_path):
    root = tmp_path / "kit"
    refs = root / "plugin" / "references"
    refs.mkdir(parents=True)
    (refs / "spec-lint-checks.md").write_text("# Lint\n", encoding="utf-8")
    (refs / "only-in-rules.md").write_text("# Only\n", encoding="utf-8")
    rules = "# Rules\n\nSee `references/only-in-rules.md`.\n"
    (root / "plugin" / "rules.md").write_text(rules, encoding="utf-8")
    build_lite.build(root, tmp_path / "out")
    assert (tmp_path / "out" / "references" / "only-in-rules.md").is_file()


@adr_first
def test_adr_amends_0066_and_has_an_index_row():
    found = sorted(DECISIONS.glob(ADR_GLOB))
    assert len(found) == 1, found
    adr = found[0]
    number = adr.name[:4]
    assert int(number) > 66
    text = read(adr)
    assert text.startswith(f"# ADR {number}: ")
    assert "- **Status:** accepted" in text
    assert "Amends" in text
    assert "0066-coordinating-sessions.md" in text
    index = read(DECISIONS / "README.md")
    row = next(line for line in index.split("\n") if f"({adr.name})" in line)
    assert row.startswith(f"| [{number}]({adr.name}) |")
    assert "integrate them into one branch" in row
