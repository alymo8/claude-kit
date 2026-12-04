"""Structure tests for the /ship-fast command."""

from __future__ import annotations

import re

from helpers import PLUGIN, command_text

SHIP_FAST = command_text("ship-fast")


def test_frontmatter_is_user_only():
    assert SHIP_FAST.startswith("---\n")
    front = SHIP_FAST.split("---", 2)[1]
    assert "description:" in front
    assert "disable-model-invocation: true" in front


def test_no_gates_no_review_round_no_merge():
    for needle in ("spec-gate", "plan-gate", "gh pr merge", "requesting-code-review"):
        assert needle not in SHIP_FAST, needle


def test_user_approves_the_spec():
    # ADR 0024: the written spec starts as draft and the user approves it.
    for needle in (
        "Status `draft`",
        "**Approval.**",
        "Invoke-Item <path>",
        'reply "approve"',
        "Status bullet is not `approved`",
        "A spec whose Status is not `approved` in a non-interactive session",
    ):
        assert needle in SHIP_FAST, needle
    assert "confirmation of the summary is the" not in SHIP_FAST


def test_names_its_pieces():
    for needle in (
        "parallel-plan.py",
        "agent-kit:parallel-tasks",
        "code-review",
        "low --fix",
        "origin/main",
        "poc/<slug>",
        "gh repo create",
        "--private",
        "**Repo:** new",
        "Assumptions",
        "Success criteria",
        "gh pr checks --watch",
        "scaffold.py",
    ):
        assert needle in SHIP_FAST, needle


def test_resume_and_cleanup():
    assert "## Resume" in SHIP_FAST
    assert ".claude/handoffs/poc_<slug>.md" in SHIP_FAST


def test_cleanup_waits_for_the_user():
    # The run hands over a running POC; cleanup runs only on request.
    steps = SHIP_FAST.split("## Steps", 1)[1].split("## Cleanup (on request)", 1)
    assert len(steps) == 2, "missing Cleanup (on request) section"
    run, cleanup = steps
    assert "worktree remove" not in run and "branch -D" not in run
    assert "worktree remove" in cleanup and "branch -D" in cleanup
    assert "**Hand over.**" in run and "leave it running" in run
    assert "Do not suggest cleaning up in the report" in run
    assert "tested the app or finished presenting" in run
    assert "ask before removing anything" in cleanup
    assert ".docker-baseline.txt" in SHIP_FAST


def test_review_fixes_are_pinned():
    # Workspace pre-flight is waived, parallel-tasks' own review is skipped,
    # CI presence is read from workflow files, and resume needs the spec copy.
    assert "pre-flight branch" in SHIP_FAST
    assert "skip its final whole-branch" in SHIP_FAST
    assert ".github/workflows/*.yml" in SHIP_FAST
    assert "name collision" in SHIP_FAST
    assert "--no-workspace" in SHIP_FAST


PRODUCT_AREAS = (
    "Users and outcome",
    "Core flows",
    "In and cut",
    "Data",
    "States and wording",
    "Acceptance criteria",
    "Home",
)


def test_spec_phase():
    for needle in (
        "superpowers:brainstorming",
        "mattpocock-skills:grilling",
        "at most 7",
        "Assumed (not asked)",
        "[spec.md | idea]",
        "~/.claude/ship-fast-specs/",
        "visual-companion",
        *PRODUCT_AREAS,
    ):
        assert needle in SHIP_FAST, needle


def test_input_rules():
    assert "names no existing file" in SHIP_FAST
    assert "newest" not in SHIP_FAST


def test_decisions_round():
    for needle in (
        "Decisions round",
        "## Decisions",
        "at most 3",
        "**Product:**",
        "**Engineering:**",
        "- none new",
    ):
        assert needle in SHIP_FAST, needle


def test_questions_rules():
    for needle in (
        "risky engineering choice",
        "does not end",
        "AskUserQuestion",
        "non-interactive",
        "Progress lines",
        "including step 3b",
    ):
        assert needle in SHIP_FAST, needle


def test_old_stop_rule_and_repo_deletion_absent():
    assert "changes scope, product behaviour" not in SHIP_FAST
    assert "gh repo delete" not in SHIP_FAST
    assert "Never delete a repository" in SHIP_FAST


def test_review_fixes_for_edge_paths():
    # Risky stop keeps its question; early stops need no repo; title line;
    # early non-interactive check; Home is confirmed; idea text ending in .md.
    for needle in (
        "before `## Decisions` is written",
        "without a handoff",
        "single token",
        "a `# <title>` line",
        "At the start of step 0",
        "The summary lists the areas above and names Home",
    ):
        assert needle in SHIP_FAST, needle


def test_app_runs_from_the_smoke_run():
    # One copy of the app starts at step 5 for the user and the smoke checks;
    # fix commits restart it, and step 8 only confirms it is current.
    steps = SHIP_FAST.split("## Steps", 1)[1]
    smoke = steps.split("5. **Smoke run.**", 1)[1].split("6. **Quick review.**", 1)[0]
    hand_over = steps.split("8. **Hand over.**", 1)[1].split("9. **Report.**", 1)[0]
    first_check = smoke.index("check, against that same running copy")
    assert smoke.index("**Try it") < first_check
    assert "one\n   copy, the only one the run starts" in smoke
    assert "**Restart on fixes:**" in smoke
    assert "never edit or delete data the user" in smoke
    assert "The app launched in step 5" in hand_over
    assert "Launch the app from the" not in hand_over


def _step(n):
    match = re.search(rf"^{n}\. (.*?)(?=^\d+\. |^## |\Z)", SHIP_FAST, re.M | re.S)
    assert match, n
    return " ".join(match.group(1).split())


def test_learnings_are_captured_before_the_push():
    step = _step(7)
    assert "agent-kit:capture-learnings" in step
    learn = step.index("agent-kit:capture-learnings")
    assert learn < step.index("git push -u origin poc/<slug>")


def test_frozen_check_before_each_push():
    step = _step(7)
    assert 'frozen-check.py" <spec>' in step
    assert "<plugin root>/scripts/frozen-check.py" in step
    assert "superpowers:systematic-debugging" in step
    assert step.index("frozen check") < step.index("git push -u origin poc/<slug>")


def test_frozen_violation_is_a_stop_rule():
    stops = " ".join(
        SHIP_FAST.split("## Stop rules", 1)[1].split("\n## ", 1)[0].split()
    )
    assert "`frozen-check.py` exits 1" in stops
    assert "Frozen-change-approved: <path>" in stops


def test_pr_body_follows_the_reference():
    step = _step(7)
    assert "references/pr-body.md" in step
    assert "--auto" in step
    body = (PLUGIN / "references" / "pr-body.md").read_text(encoding="utf-8")
    part = body.split("## /ship-fast body", 1)[1]
    for needle in (
        "Acceptance criteria",
        "Merge danger",
        "Hardening proposals",
        "Cut",
        "Assumptions",
    ):
        assert needle in part, needle


def test_quick_review_is_still_code_review():
    assert "code-review" in _step(6)
    assert "agent-kit:review" not in SHIP_FAST


def test_report_lists_learnings():
    assert "Learnings summary from step 7" in _step(9)


def test_cleanup_reports_docker_disk_line():
    cleanup = " ".join(SHIP_FAST.split("## Cleanup (on request)", 1)[1].split())
    assert "scripts/docker-disk.py" in cleanup
    assert cleanup.index("docker buildx rm <slug>") < cleanup.index("docker-disk.py")
    assert "never run a prune without a" in cleanup
    assert "If the task used Docker" in cleanup[cleanup.index("never run a prune") :]


def test_report_opens_with_ready_and_lists_your_checks():
    step = _step(9)
    assert "`Ready: PR #<PR> is yours to merge.`" in step
    assert "nothing before it" in step
    assert "**Your checks**" in step


def test_stop_messages_start_with_a_status_line():
    stops = " ".join(SHIP_FAST.split("## Stop rules", 1)[1].split())
    for needle in (
        "`Stopped: <the stop rule, in a few words>; handoff at <path>.`",
        "`Stopped: <the stop rule, in a few words>; no handoff written.`",
    ):
        assert needle in stops, needle


def test_task_list_may_end_with_your_checks():
    assert "optional `## Your checks` section" in _step(3)
