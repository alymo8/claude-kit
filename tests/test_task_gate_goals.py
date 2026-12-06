"""The done gate with several goals per repo (parallel many-goals spec, row 1).

Helpers are copied from tests/test_task_gate.py, which is frozen.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from helpers import PLUGIN, clean_env, run_script

HOOK = PLUGIN / "hooks" / "task_gate.py"
PY = f'"{Path(sys.executable).as_posix()}"'
PASS = f'{PY} -c "print(1)"'
FAIL = f"{PY} -c \"import sys; print('boom'); sys.exit(3)\""
MARK = f"{PY} -c \"open('ran.txt', 'w').write('x')\""
CWD = f"{PY} -c \"import os; open('cwd.txt', 'w').write(os.getcwd())\""
SHA = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

pytestmark = pytest.mark.xfail(
    "task-completed-" not in HOOK.read_text(encoding="utf-8"),
    reason="checks first: Task 2 adds goal-scoped runs to task_gate.py",
    strict=False,
)


def lanes_text(commands: list[str] | None) -> str:
    text = "# Lanes\n\n## Current state\n\nRunning.\n\n"
    if commands is not None:
        text += "## Checks\n\n```\n" + "\n".join(commands) + "\n```\n\n"
    return text + "## Pool\n\n| Item | Done when | Claimed by |\n|---|---|---|\n"


def write_lanes(worktree: Path, commands: list[str] | None) -> None:
    coordination = worktree / "docs" / "coordination"
    coordination.mkdir(parents=True, exist_ok=True)
    (coordination / "LANES.md").write_text(lanes_text(commands), encoding="utf-8")


def fake_worktree(root: Path, folder: str, head: str, relative: bool = False) -> Path:
    """A `.worktrees/<folder>` whose `.git` file points to a gitdir with `head`.

    An empty `head` writes no HEAD file.
    """
    worktree = root / ".worktrees" / folder
    worktree.mkdir(parents=True, exist_ok=True)
    gitdir = root / ".git" / "worktrees" / folder
    gitdir.mkdir(parents=True, exist_ok=True)
    if head:
        (gitdir / "HEAD").write_text(head + "\n", encoding="utf-8")
    if relative:
        target = f"../../.git/worktrees/{folder}"
    else:
        target = gitdir.as_posix()
    (worktree / ".git").write_text(f"gitdir: {target}\n", encoding="utf-8")
    return worktree


def goal(
    root: Path, name: str, commands: list[str] | None, relative: bool = False
) -> Path:
    head = f"ref: refs/heads/goal/{name}"
    worktree = fake_worktree(root, f"goal-{name}", head, relative)
    write_lanes(worktree, commands)
    return worktree


def lane(root: Path, name: str, letter: str) -> Path:
    head = f"ref: refs/heads/lane/{name}/{letter}"
    return fake_worktree(root, f"{name}-{letter}", head)


def legacy(root: Path, commands: list[str] | None, lanes: tuple[str, ...] = ("a",)):
    write_lanes(root / ".worktrees" / "goal", commands)
    for letter in lanes:
        (root / ".worktrees" / letter).mkdir(parents=True, exist_ok=True)


def project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    root.mkdir()
    return root


def run(root: Path, teammate: str):
    data = {
        "hook_event_name": "TaskCompleted",
        "session_id": "s1",
        "cwd": str(root),
        "task_id": "7",
        "task_subject": "a1: week ranges",
        "teammate_name": teammate,
    }
    env = clean_env()
    env["CLAUDE_PROJECT_DIR"] = str(root)
    return run_script(HOOK, stdin=json.dumps(data), cwd=root, env=env)


def gate_log(root: Path) -> Path:
    return root / ".claude" / "gate-log"


def records(root: Path, suffix: str = "") -> list[dict]:
    path = gate_log(root) / f"task-completed{suffix}.jsonl"
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def ran_in(worktree: Path) -> bool:
    written = worktree / "cwd.txt"
    if not written.exists():
        return False
    return Path(written.read_text(encoding="utf-8")).resolve() == worktree.resolve()


def test_a_teammate_runs_only_its_goals_checks_in_its_lane_worktree(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", [CWD])
    goal(root, "beta-x", [FAIL])
    worktree = lane(root, "alpha", "a")
    lane(root, "beta-x", "b")
    result = run(root, "alpha-a")
    assert result.returncode == 0, result.stderr
    assert ran_in(worktree)
    (record,) = records(root, "-alpha")
    assert record["goal"] == "alpha"
    assert record["teammate"] == "alpha-a"
    assert record["checks"] == [{"command": CWD, "exit_code": 0}]
    assert record["passed"] is True
    assert Path(record["worktree"]).resolve() == worktree.resolve()
    assert records(root, "-beta-x") == []
    assert records(root) == []


def test_a_hyphenated_goal_splits_at_the_last_hyphen(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", [FAIL])
    goal(root, "beta-x", [CWD])
    lane(root, "alpha", "a")
    worktree = lane(root, "beta-x", "b")
    result = run(root, "beta-x-b")
    assert result.returncode == 0, result.stderr
    assert ran_in(worktree)
    (record,) = records(root, "-beta-x")
    assert record["goal"] == "beta-x"
    assert record["checks"] == [{"command": CWD, "exit_code": 0}]
    assert records(root, "-alpha") == []


def test_a_failing_check_in_one_goal_does_not_affect_the_other(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", [FAIL])
    goal(root, "beta-x", [PASS])
    lane(root, "alpha", "a")
    lane(root, "beta-x", "b")
    failed = run(root, "alpha-a")
    assert failed.returncode == 2
    assert "boom" in failed.stderr
    passed = run(root, "beta-x-b")
    assert passed.returncode == 0, passed.stderr
    assert records(root, "-alpha")[-1]["passed"] is False
    assert records(root, "-beta-x")[-1]["passed"] is True


def test_a_goal_whose_lanes_file_has_no_commands_is_not_live(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", ["# one command per line"])
    lane(root, "alpha", "a")
    result = run(root, "alpha-a")
    assert result.returncode == 0, result.stderr
    assert not gate_log(root).exists()


@pytest.mark.parametrize("teammate", ["gamma-a", "alpha-d", "alpha", "../alpha-a"])
def test_a_teammate_no_goal_claims_exits_2(tmp_path, teammate):
    root = project(tmp_path)
    goal(root, "alpha", [MARK])
    goal(root, "beta-x", [MARK])
    lane(root, "alpha", "a")
    lane(root, "beta-x", "b")
    result = run(root, teammate)
    assert result.returncode == 2
    assert f"No goal for teammate '{teammate}'" in result.stderr
    assert "live goals: alpha, beta-x" in result.stderr
    (record,) = records(root)
    assert record["goal"] is None
    assert record["teammate"] == teammate
    assert record["checks"] == []
    assert record["passed"] is False
    assert sorted(p.name for p in gate_log(root).iterdir()) == ["task-completed.jsonl"]
    assert not list(root.rglob("ran.txt"))


def test_a_goal_scoped_match_without_its_lane_worktree_exits_2(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", [MARK])
    result = run(root, "alpha-a")
    assert result.returncode == 2
    assert "No worktree at" in result.stderr
    (record,) = records(root, "-alpha")
    assert record["goal"] == "alpha"
    assert record["checks"] == []
    assert record["passed"] is False
    assert not list(root.rglob("ran.txt"))


def test_a_legacy_run_alone_behaves_as_before(tmp_path):
    root = project(tmp_path)
    legacy(root, [CWD])
    result = run(root, "a")
    assert result.returncode == 0, result.stderr
    assert ran_in(root / ".worktrees" / "a")
    (record,) = records(root)
    assert record["goal"] == ""
    assert record["passed"] is True
    assert sorted(p.name for p in gate_log(root).iterdir()) == ["task-completed.jsonl"]


def test_legacy_and_goal_scoped_runs_each_reach_their_own(tmp_path):
    root = project(tmp_path)
    legacy(root, [CWD])
    goal(root, "alpha", [CWD])
    worktree = lane(root, "alpha", "a")
    assert run(root, "a").returncode == 0
    assert ran_in(root / ".worktrees" / "a")
    result = run(root, "alpha-a")
    assert result.returncode == 0, result.stderr
    assert ran_in(worktree)
    (legacy_record,) = records(root)
    assert legacy_record["goal"] == ""
    assert legacy_record["teammate"] == "a"
    (goal_record,) = records(root, "-alpha")
    assert goal_record["goal"] == "alpha"


def test_a_lane_folder_named_like_a_goal_is_not_a_live_goal(tmp_path):
    root = project(tmp_path)
    worktree = lane(root, "goal-x", "a")
    write_lanes(worktree, [FAIL])
    result = run(root, "goal-x-a")
    assert result.returncode == 0, result.stderr
    assert not gate_log(root).exists()


def test_a_goal_named_goal_x_reaches_its_lane(tmp_path):
    root = project(tmp_path)
    goal(root, "goal-x", [CWD])
    worktree = lane(root, "goal-x", "a")
    write_lanes(worktree, [FAIL])
    result = run(root, "goal-x-a")
    assert result.returncode == 0, result.stderr
    assert ran_in(worktree)
    (record,) = records(root, "-goal-x")
    assert record["goal"] == "goal-x"
    assert sorted(p.name for p in gate_log(root).iterdir()) == [
        "task-completed-goal-x.jsonl"
    ]


@pytest.mark.parametrize(
    "head", ["ref: refs/heads/feat/goal-y", "ref: refs/heads/goal/other", SHA, ""]
)
def test_a_goal_folder_not_on_its_goal_branch_is_not_live(tmp_path, head):
    root = project(tmp_path)
    worktree = fake_worktree(root, "goal-y", head)
    write_lanes(worktree, [FAIL])
    lane(root, "y", "a")
    result = run(root, "y-a")
    assert result.returncode == 0, result.stderr
    assert not gate_log(root).exists()


def test_a_relative_gitdir_is_read_from_the_worktree_folder(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", [CWD], relative=True)
    worktree = lane(root, "alpha", "a")
    result = run(root, "alpha-a")
    assert result.returncode == 0, result.stderr
    assert ran_in(worktree)
    assert len(records(root, "-alpha")) == 1


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
def test_a_real_git_worktree_is_found_by_its_branch(tmp_path):
    root = project(tmp_path)

    def git(*args: str) -> None:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        command = ["git", "-C", str(root), *identity, *args]
        subprocess.run(command, check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("commit", "-q", "--allow-empty", "-m", "init")
    goal_tree = root / ".worktrees" / "goal-alpha"
    lane_tree = root / ".worktrees" / "alpha-a"
    git("worktree", "add", "-q", str(goal_tree), "-b", "goal/alpha")
    git("worktree", "add", "-q", str(lane_tree), "-b", "lane/alpha/a", "goal/alpha")
    write_lanes(goal_tree, [CWD])
    result = run(root, "alpha-a")
    assert result.returncode == 0, result.stderr
    assert ran_in(lane_tree)
    (record,) = records(root, "-alpha")
    assert record["goal"] == "alpha"


def test_no_live_goal_exits_0_with_no_log(tmp_path):
    root = project(tmp_path)
    fake_worktree(root, "goal-alpha", "ref: refs/heads/goal/alpha")
    lane(root, "alpha", "a")
    result = run(root, "alpha-a")
    assert result.returncode == 0, result.stderr
    assert not gate_log(root).exists()
