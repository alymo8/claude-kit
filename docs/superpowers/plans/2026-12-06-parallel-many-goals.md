# Parallel mode, many goals Implementation Plan

- **Status:** approved
- **Date:** 2026-12-06
- **Frozen:** `tests/test_task_gate_goals.py`, `tests/test_parallel_many_goals.py`, `tests/test_task_gate_edges.py`, `tests/test_task_gate.py`, `tests/test_parallel_templates.py`

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let `/parallel` run two or more goals at once in one checkout by naming every run-specific worktree, branch, teammate and gate log after its goal, while runs started under the old single-run layout still resume.

**Architecture:** The done gate `plugin/hooks/task_gate.py` finds the goal a finished task belongs to from `teammate_name` (split at its last `-`) among the live goal worktrees it discovers (each `.worktrees/goal-<name>` checked out on `goal/<name>`, read through its `.git` file and gitdir `HEAD`, plus the legacy `.worktrees/goal`), and logs per goal. `plugin/commands/parallel.md` gains a "Run names" table and uses its placeholders in every step; the long new procedures (session rows, finding a run on `continue`, a run's cost) go in a new reference `plugin/references/parallel-runs.md` so the command stays under the 20,000-byte compaction limit. Two templates gain a `Worktree:` line and a `## Sessions` section. Task 1 writes both new frozen test files first, behind conditional `xfail` marks that switch off by themselves.

**Tech Stack:** Python 3.11+ (standard library only), pytest, ruff 0.16, git, Markdown.

**Spec:** `docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md`

Spec gate record: `docs/superpowers/gates/2026-12-05-parallel-many-goals-design.md`

## Context for the executor

This repo is the kit; the Claude Code plugin lives in `plugin/` (manifest
`plugin/.claude-plugin/plugin.json`), and `lite/` is a generated
Markdown-only copy built by `python scripts/build-lite.py` (`--check`
reports drift; `tests/test_lite_build.py` fails on drift). `/parallel`, its
templates, its references and the hook are excluded from `lite/`; only the
version reaches it. Work in the feature worktree; never switch branches.
Setup once: `pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"`.

Full checks: `pytest` (`pyproject.toml` sets `addopts = "-q"`; the full run
takes 15 to 18 minutes on Windows, so run it with `run_in_background: true`),
`ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`.
Targeted runs below add `-o addopts="" -rxX` so xfail and xpass results are
listed.

What `/parallel` is: the user types it in the main checkout; that session
(the coordinator) gates a spec and a plan, splits the plan into lanes `a`,
`b`, `c`, creates a goal worktree on `goal/<name>` from `origin/main` and one
lane worktree per lane, spawns one Agent Teams teammate per lane, merges
each verified item into the goal branch, and releases it through `/ship`
steps 5 to 11. Today every name is fixed (`.worktrees/goal`, `.worktrees/a`,
`lane/a`, teammate `a`, one gate log), so a second goal cannot start. The
`TaskCompleted` hook (`plugin/hooks/task_gate.py`) is an early warning: it
runs the `## Checks` commands of the goal's `docs/coordination/LANES.md` in
the teammate's lane worktree and exits 2 on a failure.

The two layouts, used by every task (spec "Run names"):

| | Goal-scoped run (new) | Legacy run |
|---|---|---|
| Goal worktree | `<repo-root>/.worktrees/goal-<name>` on `goal/<name>` | `<repo-root>/.worktrees/goal` (folder alone) |
| Lane worktree | `<repo-root>/.worktrees/<name>-<lane>` | `<repo-root>/.worktrees/<lane>` |
| Lane branch | `lane/<name>/<lane>` | `lane/<lane>` |
| Teammate name | `<name>-<lane>` | `<lane>` |
| Gate log | `<repo-root>/.claude/gate-log/task-completed-<name>.jsonl` | `<repo-root>/.claude/gate-log/task-completed.jsonl` |

## Global Constraints

- The repo is public: never write a machine username or a private repo name into a tracked file (use `%USERPROFILE%` or `<repo-root>`).
- Working copies are CRLF: edit existing files with the Edit tool (or a Python script that reads and writes bytes), never Git Bash `sed -i` or a heredoc into a tracked file. New files may be written with the Write tool.
- Python fits ruff's 88-character lines; `ruff format --check` passes.
- `tests/test_task_gate_goals.py` and `tests/test_parallel_many_goals.py` are created once, in Task 1, exactly as this plan gives them, and never changed after Task 1's commit. `tests/test_task_gate.py`, `tests/test_task_gate_edges.py` and `tests/test_parallel_templates.py` are never changed.
- In `task_gate.py`, `gate(event: dict, project: Path) -> int` keeps its signature and `CHECK_TIMEOUT = 540` stays a module constant (`tests/test_task_gate_edges.py` calls and patches them). The hook keeps its contract: exit 2 only during a live run, else exit 0; exit 0 on an unexpected exception.
- `plugin/commands/parallel.md` stays under 20,000 bytes (`tests/test_skill_size.py`; about 18,050 after Task 4). It already carries the `FALLBACK_RULE` line, so each new `${CLAUDE_PLUGIN_ROOT}/references/parallel-runs.md` pointer needs nothing more.
- `${CLAUDE_SESSION_ID}` and `${CLAUDE_PLUGIN_ROOT}` are expanded only in the command file, never in a reference: the reference refers to `<session id>`, which the command defines.
- `plugin/commands/ship.md` and `plugin/references/ship-finish.md` are not edited.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- A `teammate_name` holding `..` or a path separator (`../alpha-a`) never runs a check and never builds a path: only a split goal name that equals a live goal found on disk is used (Task 1 test `test_a_teammate_no_goal_claims_exits_2`).
- A folder named `goal-*` that is a lane of a goal named `goal-x` (`.worktrees/goal-x-a` on `lane/goal-x/a`) or a `/ship` worktree (`feat/goal-y`) is never a live goal, even with a filled `LANES.md` (Task 1 tests `test_a_lane_folder_named_like_a_goal_is_not_a_live_goal`, `test_a_goal_folder_not_on_its_goal_branch_is_not_live`).
- A goal folder with a detached, missing or other-branch `HEAD` is not live (Task 1 test `test_a_goal_folder_not_on_its_goal_branch_is_not_live`).
- A legacy run live beside goal-scoped runs: teammate `a` still reaches `.worktrees/a` and the old log (Task 1 test `test_legacy_and_goal_scoped_runs_each_reach_their_own`).
- The `.git` file `git worktree add` really writes (an absolute `gitdir:` with forward slashes on Windows) is read correctly, as is a relative one (Task 1 tests `test_a_real_git_worktree_is_found_by_its_branch`, `test_a_relative_gitdir_is_read_from_the_worktree_folder`).

## Plan decisions

Choices the spec leaves open; each names the task that carries it.

- **D1 (Task 4):** a new reference `plugin/references/parallel-runs.md` holds three sections, "Session rows", "Finding a run" (step 10's run lookup and re-add rules) and "A run's cost" (step 12's sum); steps 3, 10 and 12 point to it. Everything else, the Run names table included, stays in `parallel.md`. Reason: with all of it inline the command passes the 20,000-byte limit; a prototype of this split measured 18,048 bytes. The reference is excluded from `lite/` automatically (lite copies only references named by files it ships).
- **D2 (Task 4):** `<session id>` (the first 8 characters of `${CLAUDE_SESSION_ID}`) is defined once, in the command's Run names section, because a reference is not expanded. When the value reached the command empty or unexpanded, the coordinator uses the `id` of the newest `token-report.py --parallel` row (this session); with none, it writes `Session: unknown` and an Incidents row, and step 12 names that session as missing from the sum.
- **D3 (Task 4):** step 3's live-run stop matches a live run named `<name>` or `<name>-<n>`, and the stop names that run (`/parallel continue <that name>`).
- **D4 (Task 4):** step 7 stops with "it already exists and is not this run's", naming the path or branch, when `<lane worktree>` or `<lane branch>` already exists at the first spawn; it never picks another lane letter. The Stops list gains this line.
- **D5 (Task 4):** step 11 shuts down every teammate when every lane item is merged, before the full checks and the archive commit (today it does so before clean-up), so no late `TaskCompleted` from a released run reaches the hook after its `LANES.md` is archived.
- **D6 (Task 4):** a Session row added during the release (after the archive commit) goes to the archived `RUN-LOG.md` and is committed with the step's next commit, never pushed on its own (so it alone never re-fires `/ship` step 8b). Step 12 reads the run's `Session:` ids from `git show origin/main:docs/coordination/archive/<date>-<name>/RUN-LOG.md` after `git fetch origin`, plus its own `<session id>` when that row did not reach `origin/main`.
- **D7 (Task 2):** for a teammate no live goal claims, the log line's `worktree` is `null` and the stderr line lists the live goal names sorted and joined by `, ` (`live goals: alpha, beta-x`).
- **D8 (Task 1):** `tests/test_task_gate_goals.py` carries a module-level non-strict conditional `xfail` (on while the hook source lacks `task-completed-`), because 7 of its 20 tests already pass on today's hook; `tests/test_parallel_many_goals.py` carries two strict conditional `xfail` marks, one per file group.

## Plan questions answered

- Does the hook resolve a relative `gitdir:` against the worktree folder, treat a detached, missing or unreadable `HEAD` as "not a goal worktree", and accept only a split name equal to a goal it found? Yes to all three: Task 2 (`goal_branch`, `owner`), pinned by Task 1 tests.
- Real `git worktree add` or fake `.git` files in the fixtures? Both: fake `.git` files and gitdir `HEAD` files for every case (fast, any HEAD state), plus one test with real `git worktree add` (skipped when git is missing): Task 1.
- Step 7, when `<lane worktree>` or `<lane branch>` already exists and is not this run's? Stop with a named message: Task 4 (D4).
- Should step 11 shut down teammates before the archive commit? Yes: Task 4 (D5).
- Where does step 12 read the run's `Session:` ids after clean-up, is a release-time Session row pushed on its own, and does it re-fire step 8b? The archived `RUN-LOG.md` on `origin/main`; no; not on its own: Task 4 (D6).
- What does the coordinator write when `${CLAUDE_SESSION_ID}` arrives literal or empty? Task 4 (D2).
- Does step 3's live-run stop also match live runs named `<base>-<n>`? Yes: Task 4 (D3).

## Coverage map

| Spec item | Task |
|---|---|
| Scope: `plugin/commands/parallel.md` (Run names, steps 2, 3, 6, 7, 8, 10, 11, 12, argument hint, Stops, `lane-worker.md` clean-up) | Task 4 |
| Scope: `task_gate.py` and its docstring | Task 2 |
| Scope: `LANES.md` template | Task 3 |
| Scope: `RUN-LOG.md` template | Task 3 |
| Scope: the two new test files | Task 1 |
| Scope: ADR 0068 and its index row | Task 5 |
| Scope: follow-up file sentence | Task 5 |
| Scope: `plugin/README.md` `/parallel` paragraph | Task 4 |
| Scope: `plugin/README.md` hooks row | Task 2 |
| Scope: next minor version (2.4.0) | Task 5 |
| Scope: `lite/` rebuild | Task 5 |
| Row 1 | Task 1 (written, failing), Task 2 (passes), Task 6 |
| Row 2 | Task 1 (written, failing), Task 3 and Task 4 (pass), Task 6 |
| Row 3 | Task 5, Task 6 |
| Row 4 | after merge, not checked by this plan |

The spec has no `before merge` check that only a person can do, and row 4
is after merge, so this plan has no `## Your checks` section.

Besides the spec's files, the full suite needs `tests/test_plugin_manifest.py`
(its `test_version_is_2_3_0` becomes `test_version_is_2_4_0`, Task 5).

---

### Task 1: Write both checks first and show them failing

**Files:**
- Create: `tests/test_task_gate_goals.py`
- Create: `tests/test_parallel_many_goals.py`

**Depends on:** none

**Interfaces:**
- Produces: `tests/test_task_gate_goals.py` runs `plugin/hooks/task_gate.py` as a subprocess with a `TaskCompleted` payload (`teammate_name`, `task_id`, `task_subject`) and `CLAUDE_PROJECT_DIR`, and reads `<project>/.claude/gate-log/task-completed[-<name>].jsonl`. It expects each log line to carry `goal` (`"<name>"`, `""` for the legacy run, `null` for an unclaimed teammate), `teammate`, `worktree` (a path, or `null` when unclaimed), `checks` (list of `{"command", "exit_code"}`) and `passed`; the unclaimed stderr line `No goal for teammate '<teammate>'; live goals: <sorted names joined by ", ">`; the existing `No worktree at` message.
- Produces: `tests/test_parallel_many_goals.py` reads `plugin/commands/parallel.md` (its `## Run names` and `## Stops` sections, the front matter and each numbered step under `## Steps`), the sections `## Session rows`, `## Finding a run` and `## A run's cost` of `plugin/references/parallel-runs.md`, and `plugin/templates/coordination/LANES.md` and `RUN-LOG.md`. The exact phrases it asserts are the ones Tasks 3 and 4 write.

- [ ] **Step 1: Write `tests/test_task_gate_goals.py`** with exactly this content:

```python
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
```

- [ ] **Step 2: Write `tests/test_parallel_many_goals.py`** with exactly this content:

```python
"""/parallel with several goals per repo: command and template text (row 2).

Spec: docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md.
"""

from __future__ import annotations

import re

import pytest
from helpers import PLUGIN

COMMAND = PLUGIN / "commands" / "parallel.md"
RUNS = PLUGIN / "references" / "parallel-runs.md"
COORDINATION = PLUGIN / "templates" / "coordination"


def read(path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


command_first = pytest.mark.xfail(
    "\n## Run names\n" not in read(COMMAND),
    reason="checks first: Task 4 rewrites parallel.md for several goals",
    strict=True,
)
templates_first = pytest.mark.xfail(
    "**Worktree:**" not in read(COORDINATION / "LANES.md"),
    reason="checks first: Task 3 updates the coordination templates",
    strict=True,
)


def flat(text: str) -> str:
    return " ".join(text.split())


def section(body: str, heading: str) -> str:
    """The text under a heading line, up to the next level-2 heading."""
    if f"\n{heading}\n" not in body:
        return ""
    rest = body.split(f"\n{heading}\n", 1)[1]
    return rest.split("\n## ", 1)[0]


def step(n: int) -> str:
    """Step n of parallel.md's `## Steps`, whitespace collapsed."""
    body = read(COMMAND).split("\n## Steps\n", 1)[-1]
    found = {}
    for match in re.finditer(r"^(\d+)\. (.*?)(?=^\d+\. |\Z)", body, re.M | re.S):
        found[int(match.group(1))] = flat(match.group(2))
    return found.get(n, "")


def runs(heading: str) -> str:
    """A section of references/parallel-runs.md, whitespace collapsed."""
    return flat(section(read(RUNS), f"## {heading}"))


def run_names() -> str:
    return flat(section(read(COMMAND), "## Run names"))


@command_first
def test_run_names_table_has_both_layouts():
    names = run_names()
    rows = [
        "| `<goal>` | `<repo-root>/.worktrees/goal-<name>` "
        "| `<repo-root>/.worktrees/goal` |",
        "| Goal branch | `goal/<name>` | `goal/<name>` |",
        "| `<lane worktree>` | `<repo-root>/.worktrees/<name>-<lane>` "
        "| `<repo-root>/.worktrees/<lane>` |",
        "| `<lane branch>` | `lane/<name>/<lane>` | `lane/<lane>` |",
        "| `<teammate>` | `<name>-<lane>` | `<lane>` |",
        "| `<gate log>` "
        "| `<repo-root>/.claude/gate-log/task-completed-<name>.jsonl` "
        "| `<repo-root>/.claude/gate-log/task-completed.jsonl` |",
    ]
    for row in rows:
        assert row in names, row
    assert "Goal-scoped run" in names and "Legacy run" in names


@command_first
def test_goal_worktrees_are_known_by_their_goal_branch():
    names = run_names()
    assert "checked-out branch is `goal/<name>`" in names
    assert "git worktree list --porcelain" in names
    assert "known by its folder alone" in names
    assert "first 8 characters of `${CLAUDE_SESSION_ID}`" in names


@command_first
def test_the_single_run_stop_is_gone():
    text = flat(read(COMMAND)).lower()
    assert "a run is in progress" not in text
    assert ".worktrees/goal`" not in step(2)


@command_first
def test_steps_use_the_goal_scoped_names():
    text = flat(read(COMMAND))
    three = step(3)
    seven = step(7)
    assert (
        "git worktree add <repo-root>/.worktrees/goal-<name> -b goal/<name> "
        "origin/main" in three
    )
    assert "git worktree add <lane worktree> -b <lane branch> goal/<name>" in seven
    assert "named exactly `<teammate>`" in seven
    assert "git -C <lane worktree>" in text
    assert "-b lane/<lane>" not in text
    assert "worktree add <repo-root>/.worktrees/goal -b" not in text
    assert "never `goal`" not in step(6)
    assert "**Worktree:**" in step(6)


@command_first
def test_step_3_stops_on_a_live_run_of_the_same_goal():
    three = step(3)
    assert "a run of this goal is in progress: `/parallel continue <name>`" in three
    assert "`<name>-<n>`" in three
    for leftover in ("`lane/<name>`", "`lane/<name>/<lane>`", "`.worktrees/<name>-"):
        assert leftover in three, leftover


@command_first
def test_step_3_warns_that_live_goals_share_the_machine():
    three = step(3)
    for word in ("CPU", "memory", "test-database"):
        assert word in three, word
    assert "only when it is missing" in three


@command_first
def test_steps_3_and_10_log_a_session_row():
    assert "`Session:` row" in step(3)
    assert "`Session:` row" in step(10)
    rows = runs("Session rows")
    assert "`- <time> Session: <session id>`" in rows
    assert "`## Sessions`" in rows
    assert "archived `RUN-LOG.md`" in rows
    assert "Session: unknown" in rows


@command_first
def test_argument_hint_and_step_10_take_a_run_name():
    front = read(COMMAND).split("---", 2)[1]
    hint = next(x for x in front.splitlines() if x.startswith("argument-hint:"))
    assert "continue [<name>] [checks:" in hint
    assert "references/parallel-runs.md" in step(10)
    found = runs("Finding a run")
    assert "a token after `continue` that does not start with `checks:`" in found
    assert "list each as `/parallel continue <name>` and stop" in found
    assert 'stop with "no run named `<name>`"' in found
    assert 'stop with "no run in progress"' in found


@command_first
def test_step_10_reads_a_branch_only_runs_layout_from_its_lanes_file():
    found = runs("Finding a run")
    assert "**branch-only run**" in found
    assert "git show goal/<name>:docs/coordination/LANES.md" in found
    assert "the old template's literal `.worktrees/<lane>`" in found
    assert "no local `lane/<name>/*` branch exists" in found
    assert "`docs/coordination/archive/*-<name>/LANES.md`" in found
    assert "git worktree add <repo-root>/.worktrees/goal goal/<name>" in found
    assert "git worktree add <repo-root>/.worktrees/goal-<name> goal/<name>" in found
    assert "two or more branch-only runs read as legacy" in found
    assert "cannot tell which run owns `lane/a`" in found


@command_first
def test_step_10_copies_the_lane_worker_role_back_when_missing():
    ten = step(10)
    assert "${CLAUDE_PLUGIN_ROOT}/templates/agents/lane-worker.md" in ten
    assert "`<repo-root>/.claude/agents/lane-worker.md` when it is missing" in ten
    assert "`<lane worktree>` from `<lane branch>`" in ten


@command_first
def test_step_8_reads_its_own_gate_log_and_unclaimed_lines():
    eight = step(8)
    assert "`<gate log>`" in eight
    assert '`"goal": null`' in eight
    assert "git -C <lane worktree>" in flat(read(COMMAND))


@command_first
def test_step_11_keeps_the_role_while_another_run_remains():
    eleven = step(11)
    assert "each `<lane worktree>` and each `<lane branch>`" in eleven
    assert "only when no other run remains" in eleven
    assert "no branch-only run" in eleven
    shutdown = eleven.index("shut down every teammate")
    assert shutdown < eleven.index("archive commit")


@command_first
def test_step_12_sums_only_this_runs_sessions():
    assert "references/parallel-runs.md" in step(12)
    cost = runs("A run's cost")
    assert "`id` is one of them, not the sum of all rows" in cost
    assert "origin/main:docs/coordination/archive/<date>-<name>/RUN-LOG.md" in cost
    assert "starts before its first `Session:` row" in cost
    assert "overlaps the run's span" in cost
    assert "another run's `RUN-LOG.md`" in cost
    assert "differs from the archived table" in cost


@command_first
def test_the_stops_list_the_new_stops():
    stops = flat(section(read(COMMAND), "## Stops")).lower()
    for stop in (
        "a run of this goal is in progress",
        "no run named",
        "several runs",
        "cannot tell which run owns",
        "already exists and is not this run's",
    ):
        assert stop in stops, stop


@templates_first
def test_lanes_common_rules_name_no_worktree_path():
    lanes = read(COORDINATION / "LANES.md")
    rules = flat(section(lanes, "## Common rules"))
    assert ".worktrees" not in rules
    assert "the `Worktree:` path in your lane section" in rules


@templates_first
def test_each_lane_section_has_a_worktree_line():
    lanes = read(COORDINATION / "LANES.md")
    headings = [x for x in lanes.splitlines() if re.match(r"## Lane [a-c]\b", x)]
    assert len(headings) >= 2, headings
    for heading in headings:
        assert "- **Worktree:** <lane worktree>" in section(lanes, heading), heading


@templates_first
def test_run_log_has_a_sessions_section_within_its_cap():
    log = read(COORDINATION / "RUN-LOG.md")
    assert log.index("\n## Incidents\n") < log.index("\n## Sessions\n")
    assert "- <time> Session: <id>" in section(log, "## Sessions")
    assert "Session:" not in section(log, "## Incidents")
    assert len(log.splitlines()) <= 40
```

- [ ] **Step 3: Lint them.** Run: `ruff check tests/test_task_gate_goals.py tests/test_parallel_many_goals.py` then `ruff format --check tests/test_task_gate_goals.py tests/test_parallel_many_goals.py`
Expected: `All checks passed!` and `2 files already formatted`.

- [ ] **Step 4: Show the hook checks failing.** Run: `pytest -o addopts="" -rxX tests/test_task_gate_goals.py` then `pytest -o addopts="" --runxfail tests/test_task_gate_goals.py`
Expected: the first prints `13 xfailed, 7 xpassed` (exit 0); the second, which ignores the mark, prints `13 failed, 7 passed`, the failures including `test_a_teammate_runs_only_its_goals_checks_in_its_lane_worktree`, `test_a_teammate_no_goal_claims_exits_2[gamma-a]`, `test_a_legacy_run_alone_behaves_as_before` (no `goal` key yet) and `test_a_real_git_worktree_is_found_by_its_branch`. The 7 that pass already (not live, no log) are the cases today's hook also leaves alone.

- [ ] **Step 5: Show the text checks failing.** Run: `pytest -o addopts="" -rxX tests/test_parallel_many_goals.py`
Expected: `17 xfailed`, no `XPASS`, exit 0.

- [ ] **Step 6: Commit.**

```bash
git add tests/test_task_gate_goals.py tests/test_parallel_many_goals.py
git commit -m "Write the many-goals checks first: hook and command text tests" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

### Task 2: The done gate finds a task's goal and logs per goal

**Files:**
- Modify: `plugin/hooks/task_gate.py`
- Modify: `plugin/README.md`

**Depends on:** Task 1

**Interfaces:**
- Consumes: the Task 1 test `tests/test_task_gate_goals.py`.
- Produces, in `plugin/hooks/task_gate.py`: `GOAL_REF = "ref: refs/heads/goal/"`, `LANE_LETTERS = ("a", "b", "c")`, `goal_branch(worktree: Path) -> str | None`, `lanes_checks(goal_tree: Path) -> list[str] | None`, `live_goals(project: Path) -> dict[str, list[str]]`, `owner(teammate: str, goals: dict[str, list[str]]) -> str | None`, `write_log(log: Path, record: dict) -> None`; unchanged `checks`, `run_check`, `gate(event: dict, project: Path) -> int`, `main`, `NAME_RE`, `TAIL`, `CHECK_TIMEOUT = 540`, `LOG`. The constant `LANES` (the legacy path) is removed.

- [ ] **Step 1: Confirm the failing test.** Run: `pytest -o addopts="" --runxfail tests/test_task_gate_goals.py`
Expected: `13 failed, 7 passed`.

- [ ] **Step 2: Add the helpers to `plugin/hooks/task_gate.py`**, between `run_check` and `gate`:
  - `goal_branch(worktree)`: the `<name>` of the `goal/<name>` branch checked out in `worktree`, with no subprocess. Read `worktree / ".git"`: a file whose first line is `gitdir: <path>` gives the gitdir (a relative `<path>` is joined to `worktree`); a `.git` directory is its own gitdir; anything else returns `None`. Read `<gitdir>/HEAD`, strip it, and return the text after `GOAL_REF` when it starts with `GOAL_REF`, else `None` (a detached sha or another branch). Catch `OSError` and `ValueError` and return `None` (missing or unreadable files).
  - `lanes_checks(goal_tree)`: `checks()` of `goal_tree / "docs" / "coordination" / "LANES.md"` read with `encoding="utf-8-sig", errors="replace"`, or `None` when the file is missing.
  - `live_goals(project)`: a dict from goal name to its check commands for each live goal: key `""` for the legacy `project / ".worktrees" / "goal"` when `lanes_checks` gives commands (folder alone, no branch check, as today); and for each directory `project / ".worktrees" / "goal-<name>"` (sorted glob `goal-*`) whose `<name>` fully matches `NAME_RE`, whose `goal_branch` equals `<name>`, and whose `lanes_checks` gives commands, key `<name>`. A missing `.worktrees` folder gives the legacy entry or nothing.
  - `owner(teammate, goals)`: split with `teammate.rpartition("-")` into `goal, sep, letter`; when `sep` and `goal` are non-empty, `letter in LANE_LETTERS` and `goal in goals`, return `goal` (spec rule 3: the name is used only because it equals a goal found on disk). Else, when `"" in goals`, return `""` (rule 4, the legacy run). Else return `None` (rule 5).
  - `write_log(log, record)`: the existing append block (create the parent folder, append `json.dumps(record) + "\n"`, print `[agent-kit] task_gate log error: <exc>` on `OSError`).

- [ ] **Step 3: Rewrite the body of `gate(event, project)`** (signature unchanged):
  1. `goals = live_goals(project)`; when it is empty, or `teammate_name` is missing, not a string or empty: `return 0` with no log line.
  2. `goal = owner(name, goals)`. The record keys, in order: `time`, `task_id`, `task_subject`, `teammate`, `goal`, `worktree` (`None` for now), `checks` (`[]`), `passed` (`False`).
  3. `goal is None`: print `No goal for teammate '<name>'; live goals: <", ".join(sorted(goals))>` on stderr, write the record to `project / LOG` (so `"goal": null`, `"worktree": null`), return 2.
  4. Otherwise `worktree = project / ".worktrees" / name` (for a goal-scoped owner this is `<goal>-<letter>`), `record["worktree"] = str(worktree)`, and keep today's logic: a name that fails `NAME_RE`, the name `goal`, or a missing worktree prints `No worktree at <worktree> for teammate '<name>'` and gives 2; else run `goals[goal]` with `run_check` in order, stopping at the first failure with today's two stderr lines.
  5. `record["passed"] = result == 0`; the log is `project / LOG` when `goal == ""`, else `project / LOG.with_name(f"task-completed-{goal}.jsonl")`; `write_log` it; return the result.

- [ ] **Step 4: Replace the module docstring** with:

```python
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
```

- [ ] **Step 5: Update the hooks table row in `plugin/README.md`.** Replace the whole line that starts with `| TaskCompleted | \`hooks/task_gate.py\` |` by:

```markdown
| TaskCompleted | `hooks/task_gate.py` | the event's `teammate_name` and, only during a live `/parallel` run, the `## Checks` block of the `LANES.md` of the goal that teammate belongs to (teammate `<name>-<lane>`: `.worktrees/goal-<name>/docs/coordination/LANES.md`, found through its `goal/<name>` branch; a legacy run's `.worktrees/goal/docs/coordination/LANES.md`) under the project | appends one line per call to that goal's `.claude/gate-log/task-completed-<name>.jsonl`, or `task-completed.jsonl` for a legacy run or a teammate no goal claims (live runs only) | when a check fails, the teammate's worktree is missing or no live goal claims the teammate, the reason and the tail of a failing check's output, and exits 2 so the task stays open; elsewhere nothing (exits 0) |
```

- [ ] **Step 6: Run the hook tests.** Run: `pytest -o addopts="" -rxX tests/test_task_gate_goals.py tests/test_task_gate.py tests/test_task_gate_edges.py`
Expected: `42 passed` (the `xfail` mark of the new file is off now that the source holds `task-completed-`), no `xfailed`, no `XPASS`.

- [ ] **Step 7: Lint.** Run: `ruff check plugin/hooks/task_gate.py` then `ruff format --check plugin/hooks/task_gate.py`
Expected: `All checks passed!` and `1 file already formatted`.

- [ ] **Step 8: Commit.**

```bash
git add plugin/hooks/task_gate.py plugin/README.md
git commit -m "task_gate: find the finished task's goal from the teammate name; one log per goal" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

### Task 3: Templates: a Worktree line per lane and a Sessions section

**Files:**
- Modify: `plugin/templates/coordination/LANES.md`
- Modify: `plugin/templates/coordination/RUN-LOG.md`

**Depends on:** Task 1

**Interfaces:**
- Consumes: the Task 1 test `tests/test_parallel_many_goals.py` (its three `templates_first` tests).
- Produces: `LANES.md` lane sections start with `- **Worktree:** <lane worktree>`; `RUN-LOG.md` has `## Sessions` (line `- <time> Session: <id>`) between `## Incidents` and `## Results`. Task 4's step 6 fills the `Worktree:` line; the reference's "Session rows" writes into `## Sessions`.

- [ ] **Step 1: Confirm the failing tests.** Run: `pytest -o addopts="" -rxX tests/test_parallel_many_goals.py -k "common_rules or worktree_line or sessions_section"`
Expected: `3 xfailed`.

- [ ] **Step 2: Edit `LANES.md` "Common rules".** Replace the two lines

```markdown
- Work only inside your worktree, `<repo-root>/.worktrees/<lane>`, running
  git as `git -C <that path>`; merge `goal/<name>` before each item.
```

with

```markdown
- Work only inside your worktree, the `Worktree:` path in your lane section,
  running git as `git -C <that path>`; merge `goal/<name>` before each item.
```

- [ ] **Step 3: Add the Worktree line to both lane sections.** In `## Lane a: <name>` and `## Lane b: <name>`, insert `- **Worktree:** <lane worktree>` as the first bullet, directly above `- **Owns:** \`docs/coordination/STATUS-<x>.md\`, <paths>`.

- [ ] **Step 4: Add `## Sessions` to `RUN-LOG.md`**, directly after the `## Incidents` line `- <time> <what happened> - rule proposed: <the rule>` and before `## Results`:

```markdown

## Sessions

One line per coordinator session of the run.

- <time> Session: <id>
```

The file grows from 32 to 38 lines (cap 40); `LANES.md` from 67 to 69 (cap 80).

- [ ] **Step 5: Run the template tests.** Run: `pytest -o addopts="" -rxX tests/test_parallel_many_goals.py tests/test_parallel_templates.py tests/test_templates.py`
Expected: the three template tests pass, the 14 command tests still `xfailed`, `tests/test_parallel_templates.py` and `tests/test_templates.py` all pass, no `XPASS`.

- [ ] **Step 6: Commit.**

```bash
git add plugin/templates/coordination/LANES.md plugin/templates/coordination/RUN-LOG.md
git commit -m "Coordination templates: a Worktree line per lane and a Sessions section" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

### Task 4: The `/parallel` command names every run after its goal

**Files:**
- Modify: `plugin/commands/parallel.md`
- Create: `plugin/references/parallel-runs.md`
- Modify: `plugin/README.md`

**Depends on:** Task 1, Task 2, Task 3

**Interfaces:**
- Consumes: the Task 1 test `tests/test_parallel_many_goals.py`; Task 2's hook behaviour (teammate `<name>-<lane>`, per-goal log, unclaimed lines with `"goal": null`); Task 3's `**Worktree:**` line and `## Sessions` section.
- Produces: the placeholders `<goal>`, `<lane worktree>`, `<lane branch>`, `<teammate>`, `<gate log>` and `<session id>`, defined in `parallel.md`'s `## Run names`, and the reference sections `## Session rows`, `## Finding a run` and `## A run's cost`.

- [ ] **Step 1: Confirm the failing tests.** Run: `pytest -o addopts="" -rxX tests/test_parallel_many_goals.py`
Expected: `14 xfailed, 3 passed`.

- [ ] **Step 2: Write `plugin/references/parallel-runs.md`** with exactly this content:

```markdown
# Parallel runs: session rows, finding a run, a run's cost

Read by `/parallel` at steps 3, 10 and 12. `<goal>`, `<lane worktree>`,
`<lane branch>`, `<session id>` and "goal worktree" are as the command's
Run names section defines them.

## Session rows

At step 3 and at each `/parallel continue`, add
`- <time> Session: <session id>` to the `## Sessions` section of the run's
`RUN-LOG.md`; after step 11's archive commit, to the archived `RUN-LOG.md`.
A legacy run's `RUN-LOG.md` without that section gets it, after
`## Incidents`. When `<session id>` is empty or unexpanded (the command's Run
names), use the `id` of the newest row of `token-report.py --parallel`
(this session); with no row, write `Session: unknown` and add an Incidents
row saying this session's cost is missing from the report. Commit the row
with the step's next commit; never push it on its own.

## Finding a run

`/parallel continue [<name>] [checks: ...]`: a token after `continue` that
does not start with `checks:` is the name.

The runs are each goal worktree (the legacy `.worktrees/goal`'s name is its
branch's `<name>`) plus each local `goal/<name>` branch checked out in no
worktree, a **branch-only run**.

- A branch-only run is legacy when the "Common rules" of its `LANES.md`,
  read with `git show goal/<name>:docs/coordination/LANES.md`, still hold
  the old template's literal `.worktrees/<lane>` and no local
  `lane/<name>/*` branch exists; otherwise it is goal-scoped. When that
  branch has no `docs/coordination/LANES.md` (a run past step 11's archive
  commit), apply the same test to the newest
  `docs/coordination/archive/*-<name>/LANES.md` on it; a branch with
  neither is goal-scoped.
- Re-add a legacy branch-only run with
  `git worktree add <repo-root>/.worktrees/goal goal/<name>` (its
  `lane/<lane>` branches keep its lane work) and a goal-scoped one with
  `git worktree add <repo-root>/.worktrees/goal-<name> goal/<name>`.
- When two or more branch-only runs read as legacy, or one does while
  `.worktrees/goal` exists, stop with "cannot tell which run owns
  `lane/a`..." and list the runs: only one legacy run can own them.
- With a name: resume the run of that name, re-added as above if
  branch-only; with no such run, stop with "no run named `<name>`" and
  list the runs.
- Without a name: with exactly one run, resume it, re-added as above if
  branch-only; with several, list each as `/parallel continue <name>` and
  stop; with none, stop with "no run in progress".

## A run's cost

The run's sessions are the ids of its `Session:` rows, read after
`git fetch origin` from
`git show origin/main:docs/coordination/archive/<date>-<name>/RUN-LOG.md`,
plus `<session id>` when this session's row did not reach `origin/main`.
Owner replies, owner active minutes and cost are the sums of the
`token-report.py --parallel` rows whose `id` is one of them, not the sum of
all rows. A `Session: unknown` row is named in one line as missing.

A legacy run (its `## Sessions` section was added at a `continue`) also sums
the repo's `/parallel` sessions whose span starts before its first
`Session:` row and overlaps the run's span (its `RUN-LOG.md`'s first row to
its last), leaving out any id listed as a `Session:` row of another run's
`RUN-LOG.md`, live (in a goal worktree or on a `goal/*` branch) or archived
on `origin/main`; step 12 says so in one line.

That sum, not the results table filled at step 11, is the run's cost. Step
12 only reports it, says in its message when it differs from the archived
table, and writes nothing (the goal branch is merged and gone).
```

No line in it starts at column 0 with `<digits>. ` (the tests split steps on that).

In Steps 3 to 10, old texts written inline are given with the file's line breaks collapsed to single spaces (` / ` marks a break only where it helps to place the match): match them across the line breaks, and rewrap the new text to the step's indentation (3 spaces for steps 1 to 9, 4 for steps 10 to 12; no line of a step may start at column 0 with `<digits>. `). Each old text appears once.

- [ ] **Step 3: Edit the front matter and the opening of `parallel.md`.**

1. `argument-hint: "<spec path | goal text> | continue [checks: all pass | fail <n> <what I saw>]"` becomes `argument-hint: "<spec path | goal text> | continue [<name>] [checks: all pass | fail <n> <what I saw>]"`.
2. In the first paragraph, `optionally followed by a` / `` `checks:` answer; else `` becomes `optionally followed by a` / `` run name and a `checks:` answer; else ``.
3. In the coordinator paragraph, `` `<goal>` below is `` / `` `<repo-root>/.worktrees/goal`. Run every goal-branch git command as `` becomes `` `<goal>` below is the run's `` / `` goal worktree (Run names). Run every goal-branch git command as ``, and `` `git -C <repo-root>/.worktrees/<lane> ...`. `` becomes `` `git -C <lane worktree> ...`. ``.

- [ ] **Step 4: Insert the `## Run names` section** directly before `## Stops`:

```markdown
## Run names

Several goals can run at once in one checkout, one coordinator session
each. Every new run is goal-scoped; a legacy run (started before
goal-scoped names) keeps the legacy layout until it is released.

| Name | Goal-scoped run | Legacy run |
|---|---|---|
| `<goal>` | `<repo-root>/.worktrees/goal-<name>` | `<repo-root>/.worktrees/goal` |
| Goal branch | `goal/<name>` | `goal/<name>` |
| `<lane worktree>` | `<repo-root>/.worktrees/<name>-<lane>` | `<repo-root>/.worktrees/<lane>` |
| `<lane branch>` | `lane/<name>/<lane>` | `lane/<lane>` |
| `<teammate>` | `<name>-<lane>` | `<lane>` |
| `<gate log>` | `<repo-root>/.claude/gate-log/task-completed-<name>.jsonl` | `<repo-root>/.claude/gate-log/task-completed.jsonl` |

`<lane>` is `a`, `b` or `c`. A **goal worktree** is a worktree at
`.worktrees/goal-<name>` whose checked-out branch is `goal/<name>` (read
branches from `git worktree list --porcelain`), or the legacy
`.worktrees/goal`, known by its folder alone. A `goal-*` folder on another
branch (a lane on `lane/goal-x/a`, a `/ship` worktree on `feat/goal-x`) is
not one. `<session id>` is the first 8 characters of `${CLAUDE_SESSION_ID}`.

```

- [ ] **Step 5: Edit `## Stops`.** Replace `- A run is in progress (step 2).` with `` - A run of this goal is in progress (step 3): `/parallel continue <name>`. ``, and replace `` - `/parallel continue` finds no run (step 10): "no run in progress". `` with:

```markdown
- A lane worktree or branch already exists and is not this run's (step 7).
- `/parallel continue` (step 10) finds no run: "no run in progress"; no
  run named `<name>`; several runs and no name: list each as
  `/parallel continue <name>`; or cannot tell which run owns `lane/a`...:
  list the runs.
```

- [ ] **Step 6: Edit steps 2 and 3.** In step 2, delete the sentence `` If `<repo-root>/.worktrees/goal` exists and the argument is not `continue`, stop with "a run is in progress: `/parallel continue`". `` (the step then ends at `(ADR 0013).`). In step 3, replace `` ASCII letters and digits only, joined by `-`, at most 40 characters. If `goal/<name>` exists locally or on `origin`, add `-2`, `-3`, ... Run `git worktree add <repo-root>/.worktrees/goal -b goal/<name> origin/main`. `` with:

```markdown
   ASCII letters and digits only, joined by `-`, at most 40 characters. If
   a run named `<name>` or `<name>-<n>` is live (a goal worktree or a
   branch-only run, step 10), stop with "a run of this goal is in progress:
   `/parallel continue <name>`", with that run's name. Otherwise add `-2`,
   `-3`, ... while `goal/<name>` exists locally or on `origin`,
   `.worktrees/goal-<name>` or any `.worktrees/<name>-<lane>` exists, or a
   local branch `lane/<name>` (git cannot hold it beside `lane/<name>/a`)
   or `lane/<name>/<lane>` is left over. Run
   `git worktree add <repo-root>/.worktrees/goal-<name> -b goal/<name> origin/main`.
   When another goal worktree exists, say in one line which goals are live
   and that their checks share this machine's CPU, memory and any fixed
   test-database name, then go on.
```

Then, in step 3's main-checkout sentence, replace `` `<repo-root>/.claude/agents/lane-worker.md`, and add each missing entry `` with `` `<repo-root>/.claude/agents/lane-worker.md` only when it is missing (it is the same for every run), and add each missing entry ``, and replace `` to `.git/info/exclude`. Commit in the goal worktree: `` with:

```markdown
   to `.git/info/exclude`. Add this session's `Session:` row
   (`${CLAUDE_PLUGIN_ROOT}/references/parallel-runs.md`, "Session rows").
   Commit in the goal worktree:
```

- [ ] **Step 7: Edit steps 6, 7 and 8.**
  - Step 6: `` Lane names are `a`, `b`, `c`, never `goal`. Fill in `LANES.md`: each lane's Owns, Must not touch and Items, `` becomes `` Lane names are `a`, `b`, `c`. Fill in `LANES.md`: each lane's `**Worktree:**` (the absolute `<lane worktree>`), Owns, Must not touch and Items, ``.
  - Step 7: `` `git worktree add <repo-root>/.worktrees/<lane> -b lane/<lane> goal/<name>`. `` becomes `` `git worktree add <lane worktree> -b <lane branch> goal/<name>`; if `<lane worktree>` or `<lane branch>` already exists, stop with "it already exists and is not this run's", naming it. ``; `` named exactly as the lane letter: the done gate finds the worktree by the event's `teammate_name`. Each spawn prompt names the lane, the absolute worktree path, the `` becomes `` named exactly `<teammate>`: the done gate finds the goal and the worktree by the event's `teammate_name`. Each spawn prompt names the lane, the absolute `<lane worktree>`, the ``.
  - Step 8: `` The hook's log `<repo-root>/.claude/gate-log/task-completed.jsonl` is an early warning only. `` becomes `` The hook's log `<gate log>` is an early warning only; also read new lines of `<repo-root>/.claude/gate-log/task-completed.jsonl` with `"goal": null` (a teammate no live goal claims, such as a misnamed lane). ``

- [ ] **Step 8: Edit step 10** (4-space indent):
  - Replace `` On `/parallel continue`, first find the goal worktree: if there is no `.worktrees/goal`, re-add it from the one local `goal/*` branch when there is exactly one; otherwise say "no run in progress" and stop. Then read `` with:

```markdown
    On `/parallel continue [<name>]`, first find the run by
    `${CLAUDE_PLUGIN_ROOT}/references/parallel-runs.md` "Finding a run".
    Copy `${CLAUDE_PLUGIN_ROOT}/templates/agents/lane-worker.md` to
    `<repo-root>/.claude/agents/lane-worker.md` when it is missing (another
    run's release may have removed it), and add this session's `Session:`
    row. Then read
```

  - `` re-add a missing lane worktree from `lane/<lane>` `` becomes `` re-add a missing `<lane worktree>` from `<lane branch>` ``.
  - `` respawn the lanes with open items as in step 7 `` becomes `` respawn the lanes with open items as `<teammate>`, as in step 7 ``.

- [ ] **Step 9: Edit steps 11 and 12.**
  - Step 11's first line: `When every lane item is merged, run the full checks on the goal tip, then` becomes `When every lane item is merged, shut down every teammate still running, run the full checks on the goal tip, then`.
  - Replace step 11's last bullet `` - Before clean-up, shut down every teammate still running. Clean-up then also removes each lane worktree, each `lane/<lane>` branch and `<repo-root>/.claude/agents/lane-worker.md`. `` with:

```markdown
    - Clean-up also removes each `<lane worktree>` and each `<lane branch>`,
      and removes `<repo-root>/.claude/agents/lane-worker.md` only when no
      other run remains: no goal worktree other than this run's and no
      branch-only run (step 10).
```

  - Step 12: `` `python "${CLAUDE_PLUGIN_ROOT}/scripts/token-report.py" --parallel`, and `` becomes:

```markdown
    `python "${CLAUDE_PLUGIN_ROOT}/scripts/token-report.py" --parallel`,
    summed over this run's sessions only
    (`${CLAUDE_PLUGIN_ROOT}/references/parallel-runs.md`, "A run's cost"),
    and
```

- [ ] **Step 10: Update the `/parallel` paragraph of `plugin/README.md`.** Replace `` it creates a `goal/<name>` branch and one `lane/<lane>` branch per lane in worktrees under `.worktrees/`, `` with `` it creates a `goal/<name>` branch in `.worktrees/goal-<name>` and one `lane/<name>/<lane>` branch per lane in `.worktrees/<name>-<lane>`, `` and add, after the paragraph's sentence ending `asked outside a "Waiting on you" block.`, the sentence: `` Several goals can run at once in one repository, each from its own coordinator session; `/parallel continue [<name>]` resumes one, and a run started before version 2.4.0 keeps its `.worktrees/goal` layout until it is released. ``

- [ ] **Step 11: Run the text tests and the command-wide checks.** Run: `pytest -o addopts="" -rxX tests/test_parallel_many_goals.py tests/test_plugin_manifest.py tests/test_skill_size.py tests/test_docs.py tests/test_lite_build.py tests/test_agent_skills.py` then `python plugin/scripts/agent-skills.py --check`
Expected: all pass, no `xfailed`, no `XPASS`; the check exits 0. Then run: `python -c "import pathlib; print(len(pathlib.Path('plugin/commands/parallel.md').read_bytes()))"`
Expected: a number below 20000 (about 18,050).

- [ ] **Step 12: Commit.**

```bash
git add plugin/commands/parallel.md plugin/references/parallel-runs.md plugin/README.md
git commit -m "/parallel: goal-scoped worktrees, branches and teammates; continue [<name>]; per-run cost" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

### Task 5: ADR 0068, the follow-up note, version 2.4.0 and lite

**Files:**
- Create: `knowledge/decisions/0068-parallel-many-goals.md`
- Modify: `knowledge/decisions/README.md`
- Modify: `docs/superpowers/followups/2026-12-04-parallel-mode-7.md`
- Modify: `plugin/.claude-plugin/plugin.json`
- Modify: `tests/test_plugin_manifest.py`
- Modify: `lite/.claude-plugin/plugin.json`

**Depends on:** none

**Interfaces:**
- Produces: ADR 0068, its index row, the 0065 row's "amended by 0068", plugin version `2.4.0` in both manifests.

- [ ] **Step 1: Write the failing version test.** In `tests/test_plugin_manifest.py`, rename `test_version_is_2_3_0` to `test_version_is_2_4_0` and change its assertion to `assert data["version"] == "2.4.0"`. Run: `pytest -o addopts="" tests/test_plugin_manifest.py::test_version_is_2_4_0`
Expected: FAIL (`'2.3.0' == '2.4.0'`).

- [ ] **Step 2: Bump the version.** In `plugin/.claude-plugin/plugin.json`, `"version": "2.3.0"` becomes `"version": "2.4.0"`. Run: `python scripts/build-lite.py` then `git status --short lite`
Expected: exit 0; only `lite/.claude-plugin/plugin.json` changed.

- [ ] **Step 3: Check `0068` is free.** Run: `git fetch origin` then `git ls-tree --name-only origin/main knowledge/decisions/`
Expected: no `0068-*` file. If one exists, use the next free number instead of 0068 in the ADR's file name and title, the index rows (Step 5) and Task 6's commands, and say so in the commit message.

- [ ] **Step 4: Write `knowledge/decisions/0068-parallel-many-goals.md`:**

```markdown
# ADR 0068: `/parallel` runs several goals per repository

- **Status:** accepted
- **Date:** 2026-12-06

## Context

`/parallel` ([ADR 0065](0065-parallel-mode.md)) ran one goal per repository: its goal worktree, lane worktrees, lane branches, teammate names and gate log had fixed names, so a second goal in the same checkout could not start. Agent Teams allows one team per session and stores each team under a session-derived name, so two coordinator sessions have two separate teams. The design is in [the many-goals spec](../../docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md).

## Decision

- **Every run-specific name carries the goal name:** goal worktree `.worktrees/goal-<name>`, lane worktrees `.worktrees/<name>-<lane>`, lane branches `lane/<name>/<lane>`, teammates `<name>-<lane>`, and one gate log per goal, `.claude/gate-log/task-completed-<name>.jsonl`.
- **One coordinator session per goal** (Agent Teams' one team per session); several goals run at once in one checkout, and `/parallel continue [<name>]` resumes one.
- **A goal worktree is known by its `goal/<name>` branch**, not its folder name alone; the done gate takes the goal from `teammate_name` split at its last `-`.
- **The legacy `.worktrees/goal` layout resumes unchanged** and is not migrated.

## Consequences

- Concurrent runs share the machine's CPU, memory and any fixed test-database name; the kit does not isolate them, and step 3 warns in one line when another goal is live.
- A run's cost is the sum of the `token-report.py --parallel` rows of its own `Session:` rows in `RUN-LOG.md`.
- Two concurrent teams in one checkout are checked on the first real use (spec row 4); the fallback is a second coordinator in a separate clone.
- Amends ADR 0065.
```

- [ ] **Step 5: Update the index.** In `knowledge/decisions/README.md`, change the 0065 row's status cell from `accepted` to `accepted; amended by 0068`, and add after the 0067 row:

```markdown
| [0068](0068-parallel-many-goals.md) | `/parallel` runs several goals per repository | accepted | 2026-12-06 |
```

- [ ] **Step 6: Add the overlap sentence to the follow-up.** In `docs/superpowers/followups/2026-12-04-parallel-mode-7.md`, insert after the `- **Status:** open` line, before `## Evidence`, a blank line and this paragraph (a plain paragraph, not a `- **...:**` bullet, so `followups.py` reads the entry as before):

```markdown
Measure a run that did not overlap another goal's run in the same repo; with overlapping runs, sum only the rows whose `id` is one of that run's `Session:` entries in its archived `RUN-LOG.md`.
```

- [ ] **Step 7: Run the checks.** Run: `pytest -o addopts="" tests/test_plugin_manifest.py tests/test_lite_build.py tests/test_docs.py` then `python scripts/build-lite.py --check` then `python plugin/scripts/followups.py --check` then `grep -c "amended by 0068" knowledge/decisions/README.md` then `grep -c "did not overlap another goal" docs/superpowers/followups/2026-12-04-parallel-mode-7.md`
Expected: all tests pass; both scripts exit 0; each `grep` prints `1`.

- [ ] **Step 8: Commit.**

```bash
git add knowledge/decisions/0068-parallel-many-goals.md knowledge/decisions/README.md docs/superpowers/followups/2026-12-04-parallel-mode-7.md plugin/.claude-plugin/plugin.json tests/test_plugin_manifest.py lite/.claude-plugin/plugin.json
git commit -m "ADR 0068: /parallel runs several goals per repository; version 2.4.0" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

### Task 6: Verify every before-merge row

**Files:**
- Modify: `docs/superpowers/README.md`

**Depends on:** Task 2, Task 3, Task 4, Task 5

**Interfaces:**
- Consumes: everything above.
- Produces: the evidence for rows 1 to 3.

- [ ] **Step 1: Regenerate the spec index.** Run: `python plugin/scripts/spec-index.py docs/superpowers` then `git status --short docs/superpowers/README.md`
Expected: exit 0; the index lists this plan and the spec (commit it in Step 5 if it changed).

- [ ] **Step 2: Rows 1 and 2.** Run: `pytest -o addopts="" -rxX tests/test_task_gate_goals.py tests/test_parallel_many_goals.py`
Expected: `37 passed`, no `xfailed`, no `XPASS`.

- [ ] **Step 3: Row 3.** Run each: `pytest -o addopts="" tests/test_task_gate.py tests/test_task_gate_edges.py tests/test_parallel_templates.py`, `ls knowledge/decisions/0068-parallel-many-goals.md`, `grep -c "amended by 0068" knowledge/decisions/README.md`, `grep -c "did not overlap another goal" docs/superpowers/followups/2026-12-04-parallel-mode-7.md`, `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md`, `python scripts/build-lite.py --check`, `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`, and `pytest` (with `run_in_background: true`).
Expected: every command exits 0, each `grep` prints at least `1`, and the full `pytest` shows no `failed`, `xfailed` or `XPASS`. Run `git diff --stat origin/main...HEAD -- tests/test_task_gate.py tests/test_task_gate_edges.py tests/test_parallel_templates.py`
Expected: no output (the frozen tests are unchanged).

- [ ] **Step 4: Public-repo check.** Run: `git diff origin/main...HEAD | grep -i -c "[u]sers/"`
Expected: `0` (no machine path or username in the diff).

- [ ] **Step 5: Commit the index if it changed.**

```bash
git add docs/superpowers/README.md
git commit -m "Index the parallel many-goals plan" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Expected: a commit, or `nothing to commit` when Step 1 changed nothing (then skip it).
