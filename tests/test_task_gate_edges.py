"""Edge cases for plugin/hooks/task_gate.py (final review findings 1 and 2).

Helpers are copied from tests/test_task_gate.py, which is frozen.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from helpers import PLUGIN, clean_env, load_module, run_script

HOOK = PLUGIN / "hooks" / "task_gate.py"
PY = f'"{Path(sys.executable).as_posix()}"'
PASS = f'{PY} -c "print(1)"'
FAIL = f"{PY} -c \"import sys; print('boom'); sys.exit(3)\""
UNBALANCED = f"{PY} -c \"print('x')"


def lanes_text(commands: list[str] | None) -> str:
    text = "# Lanes\n\n## Current state\n\nRunning.\n\n"
    if commands is not None:
        text += "## Checks\n\n```\n" + "\n".join(commands) + "\n```\n\n"
    return text + "## Pool\n\n| Item | Done when | Claimed by |\n|---|---|---|\n"


def make_project(
    tmp_path: Path, commands: list[str] | None, lanes: tuple[str, ...] = ("a",)
) -> Path:
    root = tmp_path / "proj"
    coordination = root / ".worktrees" / "goal" / "docs" / "coordination"
    coordination.mkdir(parents=True)
    (coordination / "LANES.md").write_text(lanes_text(commands), encoding="utf-8")
    for lane in lanes:
        (root / ".worktrees" / lane).mkdir()
    return root


def run(root: Path, teammate: str = "a"):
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


def log_path(root: Path) -> Path:
    return root / ".claude" / "gate-log" / "task-completed.jsonl"


def test_a_comment_only_checks_block_is_not_live(tmp_path):
    root = make_project(tmp_path, ["# one command per line"], lanes=())
    result = run(root, teammate="nobody")
    assert result.returncode == 0, result.stderr
    assert not log_path(root).exists()


def test_an_empty_checks_block_is_not_live(tmp_path):
    root = make_project(tmp_path, [], lanes=())
    result = run(root, teammate="nobody")
    assert result.returncode == 0, result.stderr
    assert not log_path(root).exists()


def test_a_failing_check_stays_failed_when_the_log_write_fails(tmp_path):
    root = make_project(tmp_path, [FAIL])
    (root / ".claude").mkdir()
    (root / ".claude" / "gate-log").write_text("not a folder", encoding="utf-8")
    result = run(root)
    assert result.returncode == 2
    assert "Check failed" in result.stderr
    assert "task_gate" in result.stderr


def test_an_unbalanced_quote_is_a_failed_check(tmp_path):
    root = make_project(tmp_path, [UNBALANCED, PASS])
    result = run(root)
    assert result.returncode == 2
    assert UNBALANCED in result.stderr
    assert "quotation" in result.stderr.lower()
    (record,) = [json.loads(x) for x in log_path(root).read_text().splitlines()]
    assert record["passed"] is False
    assert [c["command"] for c in record["checks"]] == [UNBALANCED]


def test_a_teammate_named_goal_is_not_a_lane(tmp_path):
    root = make_project(tmp_path, [PASS])
    result = run(root, teammate="goal")
    assert result.returncode == 2
    assert "No worktree" in result.stderr
    (record,) = [json.loads(x) for x in log_path(root).read_text().splitlines()]
    assert record["passed"] is False
    assert record["checks"] == []


def test_a_check_that_runs_too_long_is_a_failed_check(tmp_path, monkeypatch, capsys):
    gate_module = load_module(HOOK, "task_gate_timeout")
    assert gate_module.CHECK_TIMEOUT == 540
    monkeypatch.setattr(gate_module, "CHECK_TIMEOUT", 0.5)
    slow = f'{PY} -c "import time; time.sleep(30)"'
    root = make_project(tmp_path, [slow])
    event = {"task_id": "7", "task_subject": "a1", "teammate_name": "a"}
    assert gate_module.gate(event, root) == 2
    assert "timed out" in capsys.readouterr().err
    (record,) = [json.loads(x) for x in log_path(root).read_text().splitlines()]
    assert record["passed"] is False
    assert record["checks"][0]["command"] == slow
