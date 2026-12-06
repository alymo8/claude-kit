"""TaskCompleted hook: the done gate for parallel lanes.

Specs: docs/superpowers/specs/2026-12-04-parallel-mode-design.md and
docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md. This narrows
ADR 0007 as amended by ADR 0065 (and ADR 0068): the hook exits 2 only during a
live /parallel run, to keep a teammate's task open; everywhere else it does
nothing and exits 0. A live goal is a `.worktrees/goal-<name>` worktree on
branch `goal/<name>` (or the legacy `.worktrees/goal`) whose LANES.md has a
`## Checks` block. Teammate `<name>-<lane>` belongs to goal `<name>`; each
goal logs to `.claude/gate-log/task-completed-<name>.jsonl`, the legacy run
and unclaimed teammates to `task-completed.jsonl`.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

LOG = Path(".claude") / "gate-log" / "task-completed.jsonl"
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
TAIL = 2_000
# Seconds per check: below the hook's own 600 s timeout in hooks.json.
CHECK_TIMEOUT = 540
GOAL_REF = "ref: refs/heads/goal/"
LANE_LETTERS = ("a", "b", "c")


def checks(text: str) -> list[str] | None:
    """Commands in the first fenced block under `## Checks`, else None.

    A block with no commands (the template's comment-only block) is None too:
    the run is not live until the coordinator writes its checks.
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    start = None
    for i, line in enumerate(lines):
        if line == "## Checks":
            start = i + 1
            break
    if start is None:
        return None
    in_fence = False
    found = False
    commands: list[str] = []
    for line in lines[start:]:
        if not in_fence:
            if line.startswith("## "):
                break
            if line.lstrip().startswith("```"):
                in_fence = True
                found = True
            continue
        if line.lstrip().startswith("```"):
            break
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            commands.append(stripped)
    return commands if found and commands else None


def run_check(command: str, worktree: Path) -> tuple[int, str]:
    try:
        words = shlex.split(command, posix=True)
    except ValueError as exc:
        return 2, f"cannot parse the check: {exc}"
    if not words:
        return 0, ""
    words[0] = shutil.which(words[0]) or words[0]
    try:
        proc = subprocess.run(
            words,
            cwd=worktree,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=CHECK_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return 2, f"the check timed out after {CHECK_TIMEOUT} s: {command}"
    except FileNotFoundError:
        return 127, f"command not found: {words[0]}"
    return proc.returncode, proc.stdout.decode("utf-8", errors="replace")


def goal_branch(worktree: Path) -> str | None:
    """The `<name>` of the `goal/<name>` branch checked out in `worktree`."""
    try:
        dot_git = worktree / ".git"
        if dot_git.is_file():
            text = dot_git.read_text(encoding="utf-8-sig", errors="replace")
            first = text.splitlines()[0].strip() if text.strip() else ""
            if not first.startswith("gitdir:"):
                return None
            gitdir = Path(first[len("gitdir:") :].strip())
            if not gitdir.is_absolute():
                gitdir = worktree / gitdir
        elif dot_git.is_dir():
            gitdir = dot_git
        else:
            return None
        head = (gitdir / "HEAD").read_text(encoding="utf-8", errors="replace")
        head = head.strip()
    except (OSError, ValueError):
        return None
    if head.startswith(GOAL_REF):
        return head[len(GOAL_REF) :]
    return None


def lanes_checks(goal_tree: Path) -> list[str] | None:
    lanes = goal_tree / "docs" / "coordination" / "LANES.md"
    try:
        text = lanes.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None
    return checks(text)


def live_goals(project: Path) -> dict[str, list[str]]:
    """Goal name to check commands for each live goal; `""` is the legacy run."""
    goals: dict[str, list[str]] = {}
    root = project / ".worktrees"
    legacy = lanes_checks(root / "goal")
    if legacy is not None:
        goals[""] = legacy
    if not root.is_dir():
        return goals
    for tree in sorted(root.glob("goal-*")):
        if not tree.is_dir():
            continue
        name = tree.name[len("goal-") :]
        if not NAME_RE.fullmatch(name) or goal_branch(tree) != name:
            continue
        commands = lanes_checks(tree)
        if commands is not None:
            goals[name] = commands
    return goals


def owner(teammate: str, goals: dict[str, list[str]]) -> str | None:
    """The goal `teammate` belongs to, `""` for the legacy run, else None."""
    goal, sep, letter = teammate.rpartition("-")
    if sep and goal and letter in LANE_LETTERS and goal in goals:
        return goal
    if "" in goals:
        return ""
    return None


def write_log(log: Path, record: dict) -> None:
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
    except OSError as exc:
        print(f"[agent-kit] task_gate log error: {exc}", file=sys.stderr)


def gate(event: dict, project: Path) -> int:
    goals = live_goals(project)
    name = event.get("teammate_name")
    if not goals or not isinstance(name, str) or not name:
        return 0
    goal = owner(name, goals)
    record: dict = {
        "time": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "task_id": event.get("task_id"),
        "task_subject": event.get("task_subject"),
        "teammate": name,
        "goal": goal,
        "worktree": None,
        "checks": [],
        "passed": False,
    }
    if goal is None:
        live = ", ".join(sorted(goals))
        print(f"No goal for teammate '{name}'; live goals: {live}", file=sys.stderr)
        write_log(project / LOG, record)
        return 2
    worktree = project / ".worktrees" / name
    record["worktree"] = str(worktree)
    result = 0
    # `goal` is the coordinator's worktree, never a lane's.
    lane = NAME_RE.fullmatch(name) and name != "goal"
    if not lane or not worktree.is_dir():
        print(f"No worktree at {worktree} for teammate '{name}'", file=sys.stderr)
        result = 2
    else:
        for command in goals[goal]:
            code, output = run_check(command, worktree)
            record["checks"].append({"command": command, "exit_code": code})
            if code != 0:
                print(f"Check failed in {worktree}: {command}", file=sys.stderr)
                print(output[-TAIL:], file=sys.stderr)
                result = 2
                break
    record["passed"] = result == 0
    if goal == "":
        log = project / LOG
    else:
        log = project / LOG.with_name(f"task-completed-{goal}.jsonl")
    write_log(log, record)
    return result


def main() -> int:
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    try:
        raw = sys.stdin.read()
        try:
            event = json.loads(raw) if raw.strip() else {}
        except ValueError:
            event = {}
        if not isinstance(event, dict):
            event = {}
        project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd())
        return gate(event, project)
    except Exception as exc:  # noqa: BLE001
        print(f"[agent-kit] task_gate error: {exc}", file=sys.stderr)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
