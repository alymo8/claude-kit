"""Structure tests for the spec-gate skill."""

from __future__ import annotations

import json

import pytest
from helpers import PLUGIN, REPO

GATE = PLUGIN / "skills" / "spec-gate"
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
    assert front["name"] == "spec-gate"
    assert front["description"].startswith("Use when")
    assert len(front["description"]) <= 1024
    assert "disable-model-invocation" not in front


def test_skill_uses_linter_rubric_and_records():
    body = read("SKILL.md")
    assert LINTER_REL in body and (GATE / LINTER_REL).resolve().is_file()
    assert "rubric.md" in body
    assert "--hash" in body
    assert "docs/superpowers/gates/" in body
    assert "- **Spec SHA-256:**" in body and "- **Verdict:**" in body
    assert "3 discovery rounds" in body
    for text in (
        "verify.md",
        "verification round",
        "## Plan questions",
        "3 discovery + 2 verification",
        "--no-index",
        "exit status 1",
        "skip verification",
        "<D> discovery + <V> verification",
        "skips step 7's question",
    ):
        assert text in body
    assert "3 discovery rounds" in frontmatter(body)["description"]


def test_rubric_defines_finding_format_and_probes():
    rubric = read("rubric.md")
    for heading in (
        "### [blocking]",
        "### [minor]",
        "## Dry-run plan",
        "## Key decisions",
    ):
        assert heading in rubric
    for field in ("**Line:**", "**Problem:**", "**Fix:**"):
        assert field in rubric
    assert "more than 15 tasks" in rubric


CLASSES = (
    "wrong-build",
    "contradiction",
    "false-claim",
    "uncheckable",
    "open-what",
    "too-large",
)


def test_rubric_limits_blocking_to_classes_and_adds_plan_severity():
    rubric = read("rubric.md")
    for text in ("### [plan]", "**Class:**", "**Question:**", "six classes"):
        assert text in rubric
    for name in CLASSES:
        assert f"`{name}`" in rubric


def test_verify_rubric_is_scoped_to_the_diff():
    verify = read("verify.md")
    for text in (
        "## Fixes",
        "## Findings",
        "### [blocking]",
        "## Decisions changed",
        "outside the diff",
        "not resolved",
    ):
        assert text in verify


def test_docs_wire_the_gate():
    def text(rel):
        return (REPO / rel).read_text(encoding="utf-8")

    assert "agent-kit:spec-gate" in text("plugin/rules.md")
    assert "## Spec gate" in text("plugin/conventions/spec-driven-development.md")
    adr = "0015-spec-gate-replaces-full-read.md"
    assert (REPO / "knowledge" / "decisions" / adr).is_file()
    assert f"]({adr})" in text("knowledge/decisions/README.md")


def test_adr_0020_and_convention_wire_the_new_rounds():
    def text(rel):
        return (REPO / rel).read_text(encoding="utf-8")

    adr = "0020-gates-end-with-verification.md"
    assert (REPO / "knowledge" / "decisions" / adr).is_file()
    assert f"]({adr})" in text("knowledge/decisions/README.md")
    conv = text("plugin/conventions/spec-driven-development.md")
    spec_gate = conv.split("## Spec gate", 1)[1].split("\n## ", 1)[0]
    plan_gate = conv.split("## Plan gate", 1)[1].split("\n## ", 1)[0]
    for section in (spec_gate, plan_gate):
        assert adr in section and "verification round" in section
    assert "[plan]" in spec_gate
    manifest = json.loads(text("plugin/.claude-plugin/plugin.json"))
    version = tuple(int(part) for part in manifest["version"].split("."))
    assert version >= (0, 12, 0)


def test_rubric_checks_adr_triggers():
    rubric = read("rubric.md")
    start = rubric.index("8. **ADR triggers.**")
    check = rubric[start : rubric.index("## Severity")]
    assert rubric.index("7. **Key decisions.**") < start
    for text in (
        "knowledge/decisions/",
        "When to write one",
        "decision-log path given in the dispatch prompt",
        "open-what",
        "NOT REQUIRED",
        "SHOULD match is a `minor` finding",
    ):
        assert text in check, text


def test_dispatch_prompt_carries_decision_log_path():
    skill = read("SKILL.md")
    step = skill[skill.index("2. **Review round.**") : skill.index("3. **Fix.**")]
    assert "> The kit's decision-log playbook is at `<path>`." in step
    assert "or `none` when no kit map is present" in step


def test_pass_message_sends_the_user_to_a_fresh_ship_session():
    body = read("SKILL.md")
    step7 = body.split("7. **Report to the user.**", 1)[1]
    passed = step7.split("**pass:**", 1)[1].split("**fail:**", 1)[0]
    passed = " ".join(passed.split())
    assert "/clear" in passed
    assert "/agent-kit:ship docs/superpowers/specs/" in passed


def test_rubric_checks_frozen_bullet():
    rubric = read("rubric.md")
    item8 = rubric.index("8. **ADR triggers.**")
    item9 = rubric.index("9. **Frozen evaluator.**")
    severity = rubric.index("## Severity")
    assert item8 < item9 < severity
    assert "- **Frozen:**" in rubric
    assert "`minor`" in rubric[item9:severity]


def test_frozen_field_is_documented():
    sdd = (REPO / "plugin" / "conventions" / "spec-driven-development.md").read_text(
        encoding="utf-8"
    )
    section = sdd.split("## Frozen files", 1)[1].split("\n## ", 1)[0]
    for phrase in (
        "- **Frozen:**",
        "frozen-check.py",
        "Frozen-change-approved: <path>",
        "created once",
        "ADR 0042",
    ):
        assert phrase in section, phrase


def test_rubric_checks_build_time_choices():
    rubric = read("rubric.md")
    item9 = rubric.index("9. **Frozen evaluator.**")
    item10 = rubric.index("10. **Build-time choices.**")
    severity = rubric.index("## Severity")
    assert item9 < item10 < severity
    check = " ".join(rubric[item10:severity].split())
    for needle in ("`blocking`", "`open-what`", "`## Your checks`", "icon"):
        assert needle in check, needle
    tail = " ".join(rubric[severity:].split())
    assert (
        "that the spec does not answer, including a choice deferred to the "
        "build (check 10)."
    ) in tail


def test_convention_keeps_waiting_steps_out_of_plans():
    path = REPO / "plugin" / "conventions" / "spec-driven-development.md"
    sdd = " ".join(path.read_text(encoding="utf-8").split())
    plans = sdd.split("## Self-contained plans", 1)[1]
    plans = plans.split("## Rendered views", 1)[0]
    for needle in (
        "No step waits for the user.",
        "the plan's `## Your checks` section, after the last task",
        "`/ship` asks for all of them at once, before the merge.",
    ):
        assert needle in plans, needle


def _between(text, start, end):
    return " ".join(text.split(start, 1)[1].split(end, 1)[0].split())


@TASK_3
def test_rubric_checkability_flags_rows_that_check_text():
    check = _between(read("rubric.md"), "5. **Checkability.**", "6. **Scope size.**")
    for needle in (
        "checks text the change writes instead of the behaviour the criterion names",
        "threshold is vague",
        "`uncheckable`",
    ):
        assert needle in check, needle


@TASK_3
def test_rubric_frozen_evaluator_blocks_unfrozen_eval_cases():
    check = _between(
        read("rubric.md"), "9. **Frozen evaluator.**", "10. **Build-time choices.**"
    )
    for needle in (
        "`before merge`",
        "`<plugin root>/evals/`",
        "`--case` glob",
        "`blocking`, class `wrong-build`",
        "can be edited until it passes",
        "`minor`",
        "- **Frozen:**",
    ):
        assert needle in check, needle
