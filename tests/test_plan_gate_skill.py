"""Structure tests for the plan-gate skill."""

from __future__ import annotations

import json

import pytest
from helpers import PLUGIN, REPO

GATE = PLUGIN / "skills" / "plan-gate"
LINTER_REL = "../../scripts/spec-lint.py"
TASK_3 = pytest.mark.xfail(strict=True, reason="checks first: Task 3 removes this mark")


def read(name):
    return (GATE / name).read_text(encoding="utf-8")


def frontmatter(text):
    assert text.startswith("---\n")
    out = {}
    for line in text.split("---", 2)[1].strip().splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def test_frontmatter():
    front = frontmatter(read("SKILL.md"))
    assert front["name"] == "plan-gate"
    assert front["description"].startswith("Use when")
    assert len(front["description"]) <= 1024
    assert "disable-model-invocation" not in front


def test_skill_uses_linter_rubric_and_records():
    body = read("SKILL.md")
    assert LINTER_REL in body and (GATE / LINTER_REL).resolve().is_file()
    assert "rubric.md" in body
    assert "--hash" in body and "--verify-record" in body
    assert "docs/superpowers/gates/plans/" in body
    for field in (
        "- **Plan SHA-256:**",
        "- **Spec SHA-256:**",
        "- **Verdict:**",
        "- **Decisions approved:**",
    ):
        assert field in body
    assert "pass-with-decisions" in body
    assert "3 discovery rounds" in body
    assert "../spec-gate/verify.md" in body
    assert (GATE / "../spec-gate/verify.md").resolve().is_file()
    for text in (
        "verification round",
        "Plan questions",
        "## Decisions changed",
        "3 discovery + 2 verification",
        "skip verification",
        "runs steps 1–6 only",
    ):
        assert text in body
    assert "3 discovery rounds" in frontmatter(body)["description"]
    assert "P4-spec-gated" in body


def test_rubric_defines_finding_format_and_probes():
    rubric = read("rubric.md")
    for heading in (
        "## Coverage",
        "## Findings",
        "### [blocking]",
        "### [minor]",
        "## Plan-introduced decisions",
    ):
        assert heading in rubric
    for field in ("**Line:**", "**Problem:**", "**Fix:**"):
        assert field in rubric
    for probe in ("Cold execution", "Order", "Code claims", "scope creep"):
        assert probe in rubric
    assert "Plan questions" in rubric


def test_docs_and_manifest_wire_the_gate():
    def text(rel):
        return (REPO / rel).read_text(encoding="utf-8")

    assert "## Plan gate" in text("plugin/conventions/spec-driven-development.md")
    adr = "0016-plan-gate-signs-off-on-new-decisions-only.md"
    assert (REPO / "knowledge" / "decisions" / adr).is_file()
    assert f"]({adr})" in text("knowledge/decisions/README.md")
    manifest = json.loads(text("plugin/.claude-plugin/plugin.json"))
    version = tuple(int(part) for part in manifest["version"].split("."))
    assert version >= (0, 7, 0)
    assert "spec and plan gates" in manifest["description"]


def test_rubric_moves_user_only_steps_to_your_checks():
    rubric = " ".join(read("rubric.md").split())
    assert "8. **Your checks.**" in rubric
    for needle in ("approve, sign in", "moves it to `## Your checks`"):
        assert needle in rubric, needle
    assert "missing from `## Your checks`" in rubric


def _check(n, next_n):
    rubric = " ".join(read("rubric.md").split())
    return rubric.split(f"{n}. **", 1)[1].split(f"{next_n}. **", 1)[0]


def test_rubric_requires_checks_first():
    check = _check(5, 6)
    for needle in (
        "Task 1 creates every check",
        "`before merge`",
        "states that they fail",
        "Later tasks make them pass",
        "`Checks not written first`",
        "Docs-only and config-only specs are exempt",
    ):
        assert needle in check, needle


def test_rubric_exempts_after_merge_rows():
    rubric = " ".join(read("rubric.md").split())
    check8 = rubric.split("8. **Your checks.**", 1)[1].split("## Severity", 1)[0]
    for check in (_check(1, 2), _check(5, 6), check8):
        assert "`after merge`" in check


def test_check_1_exempts_after_merge_rows_through_the_ledger():
    check = _check(1, 2)
    assert "`after merge`" in check
    assert "follow-up ledger entry" in check
    assert "until the follow-up ledger exists" not in check
    assert "`<row> → after merge, not checked by this plan`" in check


@TASK_3
def test_caller_can_cap_the_rounds():
    body = " ".join(read("SKILL.md").split())
    for needle in (
        "at most D discovery rounds and at most V verification rounds",
        "uses D and V in place of 3 and 2",
        "A cap above 3 discovery or 2 verification rounds counts as 3 or 2",
        "verification round V",
    ):
        assert needle in body, needle
    assert "verification round 2" not in body
    description = frontmatter(read("SKILL.md"))["description"]
    assert "unless the caller sets lower caps" in description


@TASK_3
def test_round_caps_are_recorded_only_when_set():
    body = " ".join(read("SKILL.md").split())
    assert "- **Round caps:** D discovery, V verification (caller)" in body
    assert "only when the caller set caps" in body
