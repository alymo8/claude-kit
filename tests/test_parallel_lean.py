"""/parallel on lean /ship: resumable /ship, child mode, no Agent Teams lanes."""

from __future__ import annotations

import subprocess

from helpers import PLUGIN, REPO

SHIP = (PLUGIN / "commands" / "ship.md").read_text(encoding="utf-8")
PARALLEL = (PLUGIN / "commands" / "parallel.md").read_text(encoding="utf-8")
HOOKS = (PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8")
GONE = ("lane-worker", "LANES.md", "integrate.py", "task_gate")
HISTORY = (
    "docs/superpowers/specs/",
    "docs/superpowers/plans/",
    "docs/superpowers/gates/",
    "docs/superpowers/followups/",
    "docs/next-steps/archive/",
    "docs/next-steps/learning/",
    "knowledge/decisions/",
    "bench/",
    "tests/",
    "plugin/scripts/token-report.py",
    "tests/test_token_report",
)


def flat(text: str) -> str:
    return " ".join(text.split())


def test_ship_resumes_existing_work():
    text = flat(SHIP)
    for part in (
        "gh pr list --head feat/<slug> --state merged",
        "a worktree on `feat/<slug>` exists: work there",
        "`git worktree add .worktrees/<slug> feat/<slug>`",
        "`git log origin/main..HEAD`",
        "an open PR: step 4's CI wait",
    ):
        assert part in text, part
    resume = text.index("Resume when there is earlier work")
    fresh = text.index("-b feat/<slug> origin/main")
    assert resume < fresh


def test_ship_catches_up_with_main_before_merging():
    merge = flat(SHIP.split("5. **Merge.**", 1)[1].split("6. **", 1)[0])
    for part in (
        "`origin/main` is not an ancestor of `HEAD`",
        "`git merge origin/main`",
        "never rebase",
        "wait for green CI again",
        "3 fix attempts",
    ):
        assert part in merge, part
    assert merge.index("git merge origin/main") < merge.index("gh pr merge --squash")


def test_ship_writes_and_clears_its_stop_marker():
    text = flat(SHIP)
    assert "write `.claude/ship-stop/<slug>.md` in the main checkout" in text
    assert "`.git/info/exclude`" in text
    assert "A later `/ship` of the same spec continues from there" in text
    clean = flat(SHIP.split("6. **Verify and clean up.**", 1)[1])
    assert "delete `.claude/ship-stop/<slug>.md` in the main checkout" in clean


def test_ship_child_mode():
    text = flat(SHIP)
    assert "When the prompt or system prompt has a `Coordinator:` line" in text
    assert "never ask the user" in text
    assert "goes to the coordinator" in text
    assert "skip step 6's fast-forward of local `main`" in text
    assert "the first token of `$ARGUMENTS`" in text


def test_ship_resume_is_safe():
    text = flat(SHIP)
    assert "--state merged --json title" in text
    assert "titled with the spec's first `# ` heading" in text
    assert "On a new branch it must be green before you change anything" in text
    assert "on a resumed one, red tests are the work to finish" in text
    assert "`.claude/ship-stop/<slug>.md` in the main checkout if present" in text


def test_parallel_has_no_lanes_or_gated_release():
    for part in (
        "AGENT_TEAMS",
        "lane",
        "goal/<name>",
        "ship-full.md",
        "ship-finish.md",
        "plan-gate",
        "spec-gate",
        "integration",
    ):
        assert part not in PARALLEL, part


def test_parallel_children_ship_in_waves_in_both_modes():
    text = flat(PARALLEL)
    for part in (
        "`/agent-kit:ship <spec>`",
        "`/agent-kit:ship --full <spec>`",
        "- **Ship:** full",
        "`use_worktree: false`",
        '`permission_mode: "auto"`',
        "`set_remote_control`",
        "Child brief footer",
        "background Bash command",
        "A wave ends when each of its children is `done`",
        "Children of one wave never wait on each other",
        "skipped: <dependency> <its status>",
        "launch the specs skipped because of it as a new wave",
        "identical to its file on `origin/main`",
        "--state merged --json title",
        "rerun the same `/parallel`",
        "Reply go, or say what to change",
        "detached temporary worktree of `origin/main`",
        "never commits to `main`",
    ):
        assert part in text, part


def test_task_completed_hook_is_gone():
    assert "TaskCompleted" not in HOOKS
    assert not (PLUGIN / "hooks" / "task_gate.py").exists()
    assert not (PLUGIN / "templates" / "agents").exists()
    assert not (PLUGIN / "templates" / "coordination").exists()


def test_no_live_file_names_the_retired_lane_machinery():
    files = subprocess.run(
        ["git", "ls-files"],
        cwd=REPO,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout.splitlines()
    found = []
    for name in files:
        if name.startswith(HISTORY) or name.startswith("lite/"):
            continue
        path = REPO / name
        if path.suffix not in {".md", ".py", ".json", ".toml", ".yml", ".yaml"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        found += [(name, word) for word in GONE if word in text]
    assert found == []


def test_ship_marker_is_only_for_a_real_stop():
    assert "never to record progress or a time limit" in flat(SHIP)


def test_parallel_falls_back_to_headless_when_a_child_cannot_start():
    text = flat(PARALLEL)
    assert "If `start_session` refuses" in text
    assert "rest of the batch headless" in text


def test_parallel_time_limit_per_run_and_per_repo():
    text = flat(PARALLEL)
    assert "`--minutes N`" in text
    assert "`timeout_minutes` in `.claude/ship-child.json`" in text
    assert "a killed attempt resumes" in text
