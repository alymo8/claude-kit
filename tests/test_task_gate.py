"""Tests for plugin/hooks/task_gate.py (parallel mode spec, row 1)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from helpers import PLUGIN, clean_env, run_script

HOOK = PLUGIN / "hooks" / "task_gate.py"
HOOKS_JSON = PLUGIN / "hooks" / "hooks.json"
PY = f'"{Path(sys.executable).as_posix()}"'
PASS = f'{PY} -c "print(1)"'
FAIL = f"{PY} -c \"import sys; print('boom'); sys.exit(3)\""
MARK = f"{PY} -c \"open('ran.txt', 'w').write('x')\""
CWD = f"{PY} -c \"import os; open('cwd.txt', 'w').write(os.getcwd())\""
LONG = f"{PY} -c \"print('x' * 5000 + 'END'); raise SystemExit(1)\""

pytestmark = pytest.mark.xfail(
    not HOOK.exists(),
    reason="checks first: Task 2 creates task_gate.py",
    strict=True,
)


def lanes_text(commands: list[str] | None) -> str:
    text = "# Lanes\n\n## Current state\n\nRunning.\n\n"
    if commands is not None:
        text += "## Checks\n\n```\n" + "\n".join(commands) + "\n```\n\n"
    return text + "## Pool\n\n| Item | Done when | Claimed by |\n|---|---|---|\n"


def make_project(
    tmp_path: Path,
    commands: list[str] | None,
    lanes: tuple[str, ...] = ("a",),
    newline: str = "\n",
) -> Path:
    root = tmp_path / "proj"
    coordination = root / ".worktrees" / "goal" / "docs" / "coordination"
    coordination.mkdir(parents=True)
    lanes_file = coordination / "LANES.md"
    lanes_file.write_text(lanes_text(commands), encoding="utf-8", newline=newline)
    for lane in lanes:
        (root / ".worktrees" / lane).mkdir()
    return root


def payload(root: Path, teammate: str | None) -> str:
    data = {
        "hook_event_name": "TaskCompleted",
        "session_id": "s1",
        "cwd": str(root),
        "task_id": "7",
        "task_subject": "a1: week ranges",
    }
    if teammate is not None:
        data["teammate_name"] = teammate
    return json.dumps(data)


def run(root: Path, teammate: str | None = "a", project_env: bool = True):
    env = clean_env()
    env.pop("CLAUDE_PROJECT_DIR", None)
    if project_env:
        env["CLAUDE_PROJECT_DIR"] = str(root)
    return run_script(HOOK, stdin=payload(root, teammate), cwd=root, env=env)


def log_lines(root: Path) -> list[dict]:
    path = root / ".claude" / "gate-log" / "task-completed.jsonl"
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def test_exits_0_without_a_live_lanes_file(tmp_path):
    root = tmp_path / "proj"
    (root / ".worktrees" / "a").mkdir(parents=True)
    result = run(root)
    assert result.returncode == 0, result.stderr
    assert not (root / ".claude" / "gate-log").exists()


def test_a_lanes_file_only_in_the_project_docs_does_not_activate(tmp_path):
    root = tmp_path / "proj"
    (root / ".worktrees" / "a").mkdir(parents=True)
    coordination = root / "docs" / "coordination"
    coordination.mkdir(parents=True)
    (coordination / "LANES.md").write_text(lanes_text([FAIL]), encoding="utf-8")
    result = run(root)
    assert result.returncode == 0, result.stderr
    assert not (root / ".claude" / "gate-log").exists()


def test_exits_0_without_a_checks_block(tmp_path):
    root = make_project(tmp_path, None)
    result = run(root)
    assert result.returncode == 0, result.stderr
    assert log_lines(root) == []


def test_exits_0_without_a_teammate_name(tmp_path):
    root = make_project(tmp_path, [FAIL])
    result = run(root, teammate=None)
    assert result.returncode == 0, result.stderr
    assert log_lines(root) == []


def test_a_missing_worktree_exits_2(tmp_path):
    root = make_project(tmp_path, [PASS])
    result = run(root, teammate="b")
    assert result.returncode == 2
    assert "No worktree at" in result.stderr
    assert "for teammate 'b'" in result.stderr
    assert log_lines(root)[-1]["passed"] is False


def test_a_teammate_name_that_is_not_a_lane_name_runs_nothing(tmp_path):
    root = make_project(tmp_path, [MARK])
    result = run(root, teammate="../goal")
    assert result.returncode == 2
    assert "No worktree at" in result.stderr
    assert not (root / ".worktrees" / "goal" / "ran.txt").exists()
    assert not (root / ".worktrees" / "ran.txt").exists()


def test_runs_each_check_in_the_teammate_worktree(tmp_path):
    root = make_project(tmp_path, [CWD])
    result = run(root)
    assert result.returncode == 0, result.stderr
    worktree = root / ".worktrees" / "a"
    written = (worktree / "cwd.txt").read_text(encoding="utf-8")
    assert Path(written).resolve() == worktree.resolve()
    assert not (root / "cwd.txt").exists()


def test_first_failure_exits_2_with_the_command_and_its_output(tmp_path):
    root = make_project(tmp_path, [PASS, FAIL, MARK])
    result = run(root)
    assert result.returncode == 2
    assert "sys.exit(3)" in result.stderr
    assert "boom" in result.stderr
    assert not (root / ".worktrees" / "a" / "ran.txt").exists()


def test_failure_output_is_cut_to_its_last_2000_characters(tmp_path):
    root = make_project(tmp_path, [LONG])
    result = run(root)
    assert result.returncode == 2
    assert "END" in result.stderr
    assert "x" * 2001 not in result.stderr


def test_exits_0_when_every_check_passes(tmp_path):
    root = make_project(tmp_path, [PASS, PASS])
    result = run(root)
    assert result.returncode == 0, result.stderr


def test_blank_and_comment_lines_are_not_run(tmp_path):
    root = make_project(tmp_path, ["# one command per line", "", PASS])
    result = run(root)
    assert result.returncode == 0, result.stderr
    assert [c["command"] for c in log_lines(root)[-1]["checks"]] == [PASS]


def test_a_crlf_lanes_file_reads_like_an_lf_one(tmp_path):
    root = make_project(tmp_path, [PASS], newline="\r\n")
    result = run(root)
    assert result.returncode == 0, result.stderr
    assert log_lines(root)[-1]["checks"] == [{"command": PASS, "exit_code": 0}]


def test_appends_one_log_line_per_call(tmp_path):
    root = make_project(tmp_path, [PASS])
    assert run(root).returncode == 0
    assert run(root, teammate="b").returncode == 2
    first, second = log_lines(root)
    keys = {"time", "task_id", "task_subject", "teammate", "worktree", "checks"}
    assert keys | {"passed"} <= set(first)
    assert first["task_id"] == "7"
    assert first["task_subject"] == "a1: week ranges"
    assert first["teammate"] == "a"
    assert Path(first["worktree"]).resolve() == (root / ".worktrees" / "a").resolve()
    assert first["checks"] == [{"command": PASS, "exit_code": 0}]
    assert first["passed"] is True
    assert second["teammate"] == "b"
    assert second["passed"] is False


def test_falls_back_to_the_working_directory(tmp_path):
    root = make_project(tmp_path, [PASS])
    result = run(root, project_env=False)
    assert result.returncode == 0, result.stderr
    assert len(log_lines(root)) == 1


def test_an_unexpected_exception_exits_0(tmp_path):
    root = make_project(tmp_path, [PASS])
    (root / ".claude").mkdir()
    (root / ".claude" / "gate-log").write_text("not a folder", encoding="utf-8")
    result = run(root)
    assert result.returncode == 0
    assert "task_gate" in result.stderr


def test_hooks_json_registers_the_gate_with_timeout_600():
    hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"]
    groups = hooks["TaskCompleted"]
    assert all("matcher" not in group for group in groups)
    entries = [hook for group in groups for hook in group["hooks"]]
    command = 'python "${CLAUDE_PLUGIN_ROOT}/hooks/task_gate.py"'
    assert entries == [{"type": "command", "command": command, "timeout": 600}]
