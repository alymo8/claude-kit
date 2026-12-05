"""TaskCompleted hook: the done gate for parallel lanes.

Spec: docs/superpowers/specs/2026-12-04-parallel-mode-design.md. This
narrows ADR 0007 as amended by ADR 0065: the hook exits 2 only during a live
/parallel run (a goal worktree holding a LANES.md with a `## Checks` block),
to keep a teammate's task open; everywhere else it does nothing and exits 0.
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

LANES = Path(".worktrees") / "goal" / "docs" / "coordination" / "LANES.md"
LOG = Path(".claude") / "gate-log" / "task-completed.jsonl"
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
TAIL = 2_000
# Seconds per check: below the hook's own 600 s timeout in hooks.json.
CHECK_TIMEOUT = 540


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


def gate(event: dict, project: Path) -> int:
    lanes = project / LANES
    if not lanes.is_file():
        return 0
    text = lanes.read_text(encoding="utf-8-sig", errors="replace")
    commands = checks(text)
    name = event.get("teammate_name")
    if commands is None or not isinstance(name, str) or not name:
        return 0
    worktree = project / ".worktrees" / name
    record: dict = {
        "time": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "task_id": event.get("task_id"),
        "task_subject": event.get("task_subject"),
        "teammate": name,
        "worktree": str(worktree),
        "checks": [],
        "passed": False,
    }
    result = 0
    # `goal` is the coordinator's worktree, never a lane's.
    lane = NAME_RE.fullmatch(name) and name != "goal"
    if not lane or not worktree.is_dir():
        print(f"No worktree at {worktree} for teammate '{name}'", file=sys.stderr)
        result = 2
    else:
        for command in commands:
            code, output = run_check(command, worktree)
            record["checks"].append({"command": command, "exit_code": code})
            if code != 0:
                print(f"Check failed in {worktree}: {command}", file=sys.stderr)
                print(output[-TAIL:], file=sys.stderr)
                result = 2
                break
    record["passed"] = result == 0
    log = project / LOG
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
    except OSError as exc:
        print(f"[agent-kit] task_gate log error: {exc}", file=sys.stderr)
    return result


def main() -> int:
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
