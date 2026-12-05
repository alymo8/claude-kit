"""Structure tests for the parallel-tasks skill."""

from __future__ import annotations

import pytest
from helpers import CONVENTIONS, PLUGIN, REPO

SKILL = PLUGIN / "skills" / "parallel-tasks" / "SKILL.md"
SCRIPT_REL = "../../scripts/parallel-plan.py"
TASK_4 = pytest.mark.xfail(strict=True, reason="checks first: Task 4 removes this mark")


def body():
    return SKILL.read_text(encoding="utf-8")


def frontmatter(text):
    assert text.startswith("---\n")
    out = {}
    for line in text.split("---", 2)[1].strip().splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def test_frontmatter():
    front = frontmatter(body())
    assert front["name"] == "parallel-tasks"
    assert front["description"].startswith("Use when")
    assert "disable-model-invocation" not in front


def test_skill_names_its_commands():
    text = body()
    assert SCRIPT_REL in text and (SKILL.parent / SCRIPT_REL).resolve().is_file()
    for needle in (
        "git worktree add",
        "git merge --no-ff",
        "git worktree remove --force",
        "git branch -D",
        "superpowers:executing-plans",
        "git log --merges --format=%P",
        "git rev-list --count",
    ):
        assert needle in text, needle


def test_subagent_prompt_has_the_lock_retry():
    prompt = body().split("only this prompt", 1)[1]
    assert "Unable to create '...lock': File exists" in prompt
    assert "cannot lock ref" in prompt


def test_resume_skips_complete_tasks():
    assert "complete` ledger line" in body()


def test_docs_wire_parallel_tasks():
    conventions = (CONVENTIONS / "spec-driven-development.md").read_text(
        encoding="utf-8"
    )
    assert "**Depends on:**" in conventions
    adr = "0017-parallel-plan-tasks.md"
    assert (REPO / "knowledge" / "decisions" / adr).is_file()
    index = (REPO / "knowledge" / "decisions" / "README.md").read_text(encoding="utf-8")
    assert f"]({adr})" in index


SDD = "superpowers:subagent-driven-development"


def _flat(text):
    return " ".join(text.split())


def test_one_task_wave_uses_sdd_under_ship():
    part = body().split("**One task:**", 1)[1].split("**Several tasks:**", 1)[0]
    part = _flat(part)
    assert "`/ship`" in part and SDD in part
    assert "any other caller" in part


def test_failed_task_fallback_uses_sdd_under_ship():
    text = body()
    part = text.split("A failed task's branch is not merged", 1)[1]
    part = _flat(part.split("**After the wave:**", 1)[0])
    assert "`/ship`" in part and SDD in part
    assert "any other caller" in part


def test_non_zero_script_fallback_uses_sdd_under_ship():
    part = body().split("2. **Waves.**", 1)[1].split("3. **Each wave", 1)[0]
    part = _flat(part)
    assert "non-zero" in part
    assert "`/ship`" in part and SDD in part
    assert "any other caller" in part


@TASK_4
def test_after_wave_red_suite_goes_to_a_fix_subagent_under_ship():
    after = body().split("**After the wave:**", 1)[1]
    part = _flat(after.split("4. **Final review.**", 1)[0])
    for needle in (
        "`/ship`",
        "fix subagent",
        "`Fixed: <sha>`",
        "any other caller",
        "does not read source or test files",
        "superpowers:systematic-debugging",
    ):
        assert needle in part, needle
