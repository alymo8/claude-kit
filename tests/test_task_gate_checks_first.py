"""The done gate for checks-first items and outstanding expected reds (row 2).

Spec: docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md.
Helpers are adapted from tests/test_task_gate_goals.py, which is frozen.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from helpers import PLUGIN, clean_env, run_script

HOOK = PLUGIN / "hooks" / "task_gate.py"
PY = f'"{Path(sys.executable).as_posix()}"'
PASS = f'{PY} -c "print(1)"'
FAIL = f"{PY} -c \"import sys; print('boom'); sys.exit(3)\""
FIRST = "a1: write the checks (checks first)"
ENTRY = "- tests/test_x.py until a2, b1"

pytestmark = pytest.mark.xfail(
    "checks_first" not in HOOK.read_text(encoding="utf-8"),
    reason="checks first: Task 3 adds the checks-first exits to task_gate.py",
    strict=False,
)


def lanes_text(commands: list[str], expected: list[str] | None) -> str:
    text = "# Lanes\n\n## Current state\n\nRunning.\n\n"
    text += "## Checks\n\n```\n" + "\n".join(commands) + "\n```\n\n"
    if expected is not None:
        text += "## Expected red\n\n" + "".join(f"{line}\n" for line in expected)
        text += "\n"
    return text + "## Pool\n\n| Item | Done when | Claimed by |\n|---|---|---|\n"


def fake_worktree(root: Path, folder: str, head: str) -> Path:
    worktree = root / ".worktrees" / folder
    worktree.mkdir(parents=True, exist_ok=True)
    gitdir = root / ".git" / "worktrees" / folder
    gitdir.mkdir(parents=True, exist_ok=True)
    (gitdir / "HEAD").write_text(head + "\n", encoding="utf-8")
    (worktree / ".git").write_text(f"gitdir: {gitdir.as_posix()}\n", encoding="utf-8")
    return worktree


def write_lanes(worktree: Path, text: str) -> None:
    coordination = worktree / "docs" / "coordination"
    coordination.mkdir(parents=True, exist_ok=True)
    (coordination / "LANES.md").write_bytes(text.encode("utf-8"))


def goal(root: Path, name: str, commands: list[str], expected=None) -> Path:
    worktree = fake_worktree(root, f"goal-{name}", f"ref: refs/heads/goal/{name}")
    write_lanes(worktree, lanes_text(commands, expected))
    return worktree


def lane(root: Path, name: str, letter: str) -> Path:
    head = f"ref: refs/heads/lane/{name}/{letter}"
    return fake_worktree(root, f"{name}-{letter}", head)


def project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    root.mkdir()
    return root


def run(root: Path, subject: str | None, teammate: str = "alpha-a"):
    data = {
        "hook_event_name": "TaskCompleted",
        "session_id": "s1",
        "cwd": str(root),
        "task_id": "7",
        "task_subject": subject,
        "teammate_name": teammate,
    }
    env = clean_env()
    env["CLAUDE_PROJECT_DIR"] = str(root)
    return run_script(HOOK, stdin=json.dumps(data), cwd=root, env=env)


def records(root: Path, suffix: str = "-alpha") -> list[dict]:
    path = root / ".claude" / "gate-log" / f"task-completed{suffix}.jsonl"
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


@pytest.mark.parametrize("subject", [FIRST, FIRST + "   "])
def test_a_checks_first_task_closes_with_a_failing_check(tmp_path, subject):
    root = project(tmp_path)
    goal(root, "alpha", [FAIL])
    lane(root, "alpha", "a")
    result = run(root, subject)
    assert result.returncode == 0, result.stderr
    (record,) = records(root)
    assert record["checks_first"] is True
    assert record["checks"] == [{"command": FAIL, "exit_code": 3}]
    assert record["passed"] is False
    assert "expected_red" not in record


@pytest.mark.parametrize("subject", ["a2: build it", "a1: (Checks First)"])
def test_other_subjects_stay_open_on_a_failing_check(tmp_path, subject):
    root = project(tmp_path)
    goal(root, "alpha", [FAIL])
    lane(root, "alpha", "a")
    assert run(root, subject).returncode == 2
    (record,) = records(root)
    assert "checks_first" not in record
    assert record["passed"] is False


@pytest.mark.parametrize("subject", [FIRST, "a2: build it"])
def test_a_passing_check_closes_either_task(tmp_path, subject):
    root = project(tmp_path)
    goal(root, "alpha", [PASS])
    lane(root, "alpha", "a")
    assert run(root, subject).returncode == 0
    (record,) = records(root)
    assert record["passed"] is True


def test_an_outstanding_expected_red_closes_any_task(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", [FAIL], [ENTRY])
    lane(root, "alpha", "a")
    result = run(root, "a2: build it")
    assert result.returncode == 0, result.stderr
    (record,) = records(root)
    assert record["expected_red"] is True
    assert record["passed"] is False
    assert "checks_first" not in record


@pytest.mark.parametrize(
    "expected",
    [[], ["<!-- one line per check file -->", "  - indented", "tests/x.py until a2"]],
)
def test_an_expected_red_section_without_entries_closes_nothing(tmp_path, expected):
    root = project(tmp_path)
    goal(root, "alpha", [FAIL], expected)
    lane(root, "alpha", "a")
    assert run(root, "a2: build it").returncode == 2
    (record,) = records(root)
    assert "expected_red" not in record


def test_an_entry_in_another_goal_does_not_count(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", [FAIL])
    goal(root, "beta", [FAIL], [ENTRY])
    lane(root, "alpha", "a")
    assert run(root, "a2: build it").returncode == 2


def test_a_crlf_lanes_file_still_counts_entries(tmp_path):
    root = project(tmp_path)
    worktree = goal(root, "alpha", [FAIL])
    write_lanes(worktree, lanes_text([FAIL], [ENTRY]).replace("\n", "\r\n"))
    lane(root, "alpha", "a")
    assert run(root, "a2: build it").returncode == 0
    (record,) = records(root)
    assert record["expected_red"] is True


def test_a_legacy_run_honours_an_expected_red(tmp_path):
    root = project(tmp_path)
    write_lanes(root / ".worktrees" / "goal", lanes_text([FAIL], [ENTRY]))
    (root / ".worktrees" / "a").mkdir(parents=True)
    assert run(root, "a2: build it", teammate="a").returncode == 0
    (record,) = records(root, "")
    assert record["expected_red"] is True
    assert record["passed"] is False


def test_a_missing_subject_is_not_checks_first(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", [FAIL])
    lane(root, "alpha", "a")
    assert run(root, None).returncode == 2
    (record,) = records(root)
    assert "checks_first" not in record


def test_an_entry_does_not_excuse_a_missing_lane_worktree(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", [FAIL], [ENTRY])
    assert run(root, FIRST).returncode == 2


def test_an_entry_does_not_excuse_an_unclaimed_teammate(tmp_path):
    root = project(tmp_path)
    goal(root, "alpha", [FAIL], [ENTRY])
    lane(root, "alpha", "a")
    assert run(root, FIRST, teammate="stray-a").returncode == 2


def test_no_live_goal_exits_0_with_no_log(tmp_path):
    root = project(tmp_path)
    lane(root, "alpha", "a")
    assert run(root, FIRST).returncode == 0
    assert not (root / ".claude" / "gate-log").exists()
