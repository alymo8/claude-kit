"""Parallel mode templates and the Coordinating sessions rule (spec rows 2, 8)."""

from __future__ import annotations

import re

import pytest
from helpers import PLUGIN, REPO, RULES

COORDINATION = PLUGIN / "templates" / "coordination"
ROLE = PLUGIN / "templates" / "agents" / "lane-worker.md"
LITE_RULES = REPO / "lite" / "skills" / "workspace-rules" / "SKILL.md"
CAPS = {"LANES.md": 80, "STATUS.md": 40, "DECISIONS.md": 30, "RUN-LOG.md": 40}
HEADING = "## Coordinating sessions"
OPEN = "<!-- full-only -->"
CLOSE = "<!-- /full-only -->"

templates_first = pytest.mark.xfail(
    not ROLE.exists() or not (COORDINATION / "LANES.md").exists(),
    reason="checks first: Task 4 writes the templates and the role",
    strict=True,
)
rules_first = pytest.mark.xfail(
    HEADING not in RULES.read_text(encoding="utf-8"),
    reason="checks first: Task 6 adds the Coordinating sessions rule",
    strict=True,
)
lite_first = pytest.mark.xfail(
    HEADING not in LITE_RULES.read_text(encoding="utf-8"),
    reason="checks first: Task 6 rebuilds lite with the rule",
    strict=True,
)


def text(name: str) -> str:
    return (COORDINATION / name).read_text(encoding="utf-8").replace("\r\n", "\n")


def section(body: str, heading: str) -> str:
    """The text under a heading line, up to the next heading of level 2."""
    rest = body.split(f"\n{heading}\n", 1)[1]
    return rest.split("\n## ", 1)[0]


def words(body: str) -> str:
    return " ".join(body.split())


@templates_first
def test_the_four_templates_exist_within_their_line_caps():
    for name, cap in CAPS.items():
        lines = text(name).splitlines()
        assert lines, name
        assert len(lines) <= cap, f"{name}: {len(lines)} lines, cap {cap}"


@templates_first
def test_lanes_has_a_checks_block():
    checks = section(text("LANES.md"), "## Checks")
    assert re.search(r"^```[^\n]*\n(?:.*\n)*?```\s*$", checks, re.M), checks


@templates_first
def test_lanes_has_a_pool_table_with_claimed_by():
    pool = section(text("LANES.md"), "## Pool")
    header = next(line for line in pool.splitlines() if line.startswith("|"))
    assert "Claimed by" in header


@templates_first
def test_each_lane_section_owns_its_status_file():
    lanes = text("LANES.md")
    letters = re.findall(r"^## Lane ([a-c])\b", lanes, re.M)
    assert len(letters) >= 2, letters
    for letter in letters:
        heading = next(
            line for line in lanes.splitlines() if line.startswith(f"## Lane {letter}")
        )
        owns = section(lanes, heading)
        assert f"docs/coordination/STATUS-{letter}.md" in owns, letter
        assert "**Owns:**" in owns and "**Must not touch:**" in owns, letter


@templates_first
def test_lanes_names_what_the_coordinator_owns():
    owns = section(text("LANES.md"), "## Coordinator owns")
    for name in ("LANES.md", "DECISIONS.md", "RUN-LOG.md"):
        assert name in owns, name


@templates_first
def test_status_has_current_questions_and_done():
    status = text("STATUS.md")
    for heading in ("## Current", "## Questions for the coordinator", "## Done"):
        assert f"\n{heading}\n" in status, heading
    assert "IN FLIGHT:" in section(status, "## Current")


@templates_first
def test_decisions_has_no_after_merge_section():
    decisions = text("DECISIONS.md")
    assert "\n## Waiting on the owner\n" in decisions
    assert "\n## Answered\n" in decisions
    assert not re.search(r"^#+ .*after[- ]merge", decisions, re.I | re.M)


@templates_first
def test_run_log_has_the_owner_merge_incident_and_result_parts():
    log = text("RUN-LOG.md")
    owner = section(log, "## Owner")
    assert "In block" in next(x for x in owner.splitlines() if x.startswith("|"))
    merges = section(log, "## Merges")
    header = next(x for x in merges.splitlines() if x.startswith("|"))
    for column in ("Lane", "Sha", "Files changed", "Owned", "Checks after"):
        assert column in header, column
    assert "rule proposed" in section(log, "## Incidents").lower()
    assert "|" in section(log, "## Results")


@templates_first
def test_the_lane_worker_role():
    role = ROLE.read_text(encoding="utf-8").replace("\r\n", "\n")
    front = role.split("---", 2)[1]
    assert re.search(r"^name: lane-worker$", front, re.M)
    assert re.search(r"^model: sonnet$", front, re.M)
    assert re.search(r"^description: \S", front, re.M)
    body = words(role.split("---", 2)[2])
    for phrase in ("verified: <item> <sha>", "git -C", "parallel-questions.md"):
        assert phrase in body, phrase
    assert "never push" in body.lower()


def rules_section(body: str) -> str:
    body = body.replace("\r\n", "\n")
    return body.split(f"\n{HEADING}\n", 1)[1].split("\n## ", 1)[0]


@rules_first
def test_rules_carry_the_coordinating_sessions_section_outside_full_only():
    rules = RULES.read_text(encoding="utf-8").replace("\r\n", "\n")
    before = rules.split(f"\n{HEADING}\n", 1)[0]
    assert before.count(OPEN) == before.count(CLOSE)
    body = rules_section(rules)
    assert "full-only" not in body
    flat = words(body)
    assert re.search(r"only [^.]{0,40}talks to the user", flat), flat
    assert "coordinator" in flat
    assert re.search(r"Remote Control[^.]{0,80}\boff\b", flat), flat


@lite_first
def test_lite_workspace_rules_carry_the_same_section():
    lite = LITE_RULES.read_text(encoding="utf-8")
    rules = RULES.read_text(encoding="utf-8")
    # build-lite rewrites references/ to ../../references/ in the rules skill.
    lite = lite.replace("../../references/", "references/")
    assert words(rules_section(lite)) == words(rules_section(rules))
