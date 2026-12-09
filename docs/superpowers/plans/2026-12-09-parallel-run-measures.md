# Parallel run measures Implementation Plan

- **Status:** approved
- **Date:** 2026-12-09
- **Frozen:** `tests/test_token_report_window.py`, `tests/test_task_gate_checks_first.py`, `tests/test_parallel_run_measures.py`, `tests/test_task_gate.py`, `tests/test_task_gate_edges.py`, `tests/test_task_gate_goals.py`, `tests/test_parallel_templates.py`, `tests/test_parallel_many_goals.py`

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `/parallel` measure only the run's own time window, let checks-first items merge as `expected red` without breaking the merge gate or the done gate, and guard the machine (keep awake, Docker, hold lane checks) during the coordinator's checks.

**Architecture:** `plugin/scripts/token-report.py --parallel` gains `--from`/`--to`, filtering each transcript's records before the existing cost and owner logic runs. The done gate `plugin/hooks/task_gate.py` still runs and logs the checks but exits 0 for a `(checks first)` task subject and for any task while the goal's `LANES.md` has a `## Expected red` entry. The new coordinator rules (checks-first items, machine guards, the run's window) go in `plugin/references/parallel-runs.md`, with short pointers in `plugin/commands/parallel.md` steps 3, 6, 7, 8, 10, 11 and 12, because `parallel.md` is about 18,250 bytes of a 20,000-byte limit. Templates and the lane-worker role carry the lane-side rules. Task 1 writes the three new frozen test files first, behind conditional `xfail` marks that switch off by themselves.

**Tech Stack:** Python 3.11+ (standard library only), pytest, ruff 0.16, git, Markdown.

**Spec:** `docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md`

Spec gate record: `docs/superpowers/gates/2026-12-08-parallel-run-measures-design.md`

## Context for the executor

This repo is the kit; the Claude Code plugin lives in `plugin/` (manifest
`plugin/.claude-plugin/plugin.json`), and `lite/` is a generated
Markdown-only copy built by `python scripts/build-lite.py` (`--check`
reports drift; `tests/test_lite_build.py` fails on drift). `/parallel`, its
templates, its references, the hook and `token-report.py` are excluded from
`lite/`; only the version reaches it. Work in the feature worktree; never
switch branches. Setup once:
`pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"`.

Full checks: `pytest` (`pyproject.toml` sets `addopts = "-q"`; the serial
run takes 15 to 18 minutes on Windows, so run it with
`run_in_background: true`, or `pytest -n auto -o addopts="" -q` in this
worktree when `pytest-xdist` is installed), `ruff check plugin tests scripts`,
`ruff format --check plugin tests scripts`. Targeted runs below add
`-o addopts="" -rxX` so xfail and xpass results are listed.

What `/parallel` is: the user types it in the main checkout; that session
(the coordinator) gates a spec and plan, splits the plan into lanes `a`, `b`,
`c`, creates a goal worktree `.worktrees/goal-<name>` on `goal/<name>` and one
lane worktree per lane, spawns one Agent Teams teammate per lane (named
`<name>-<lane>`), merges each verified item into the goal branch after running
the `## Checks` commands from `docs/coordination/LANES.md`, and releases
through `/ship` steps 5 to 11. The `TaskCompleted` hook `task_gate.py` runs
those checks in the lane worktree when a teammate marks a task completed and
exits 2 to keep it open on a failure.

Gotchas:

- Edit `.md` and `.py` files with the Edit tool. Git Bash `sed -i` rewrites
  CRLF files to LF, and heredocs turn `\n` inside Python strings into real
  line breaks.
- `tests/test_skill_size.py` fails a command file at 20,000 bytes or more,
  counted on the working copy (CRLF on Windows). Check with
  `python -c "import pathlib; print(len(pathlib.Path('plugin/commands/parallel.md').read_bytes()))"`.
- The step parser in the frozen tests splits `parallel.md` `## Steps` on
  lines starting at column 0 with `<digits>. `; keep added prose indented
  3 spaces (4 for steps 10 to 12).
- Test code in this plan is copied verbatim; it is already within ruff's
  88-character limit.
- This repo is public: never write private repo names or a machine's
  username into tracked files.

## Global Constraints

- Hooks exit 0 except the done gate in a live run, which exits 2 only to keep a task open (ADR 0007, ADR 0065).
- `token-report.py` stays standard library only; without `--from`/`--to` its output is unchanged.
- `plugin/commands/parallel.md` stays under 20,000 bytes; `LANES.md` within 80 lines; `RUN-LOG.md` within 40 lines.
- The frozen files above are not edited; the five existing ones must still pass unchanged.
- After any `plugin/` edit or version bump, rerun `python scripts/build-lite.py` and commit `lite/`.
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Decisions this plan adds

- **D1. The detailed rules live in `plugin/references/parallel-runs.md`**, in two new sections "Checks-first items" and "Machine guards" plus a window paragraph in "A run's cost"; `parallel.md` steps carry one-line pointers. Reason: `parallel.md` has about 1,750 bytes left under the 20,000-byte compaction limit (`tests/test_skill_size.py`), and the 2026-12-05 many-goals plan moved procedures there for the same reason.
- **D2. The window filters records first; the existing logic then runs on what is left** (Task 2). An in-window owner message whose previous assistant record is before `--from` counts 0 active minutes and is never an unblocked ask; session detection (`is_parallel_session`) still reads the whole transcript.
- **D3. A session gets no row under a window when its main transcript has no record in it**, even if a subagent transcript has one.
- **D4. `--from`/`--to` without `--parallel` is refused** (argparse error, exit 2); a lone flag leaves the other end open; a time with no offset is UTC; an unreadable time is refused.
- **D5. Log keys:** on the check path (lane worktree present) the gate adds `"checks_first": true` whenever the subject is marked and `"expected_red": true` whenever the goal has an entry, whether the checks pass or fail; `passed` always records whether the checks passed. A missing worktree or unclaimed teammate logs neither key.
- **D6. Expected-red entries** are lines that start with `- ` at column 0 under `## Expected red`, up to the next line starting with `## `; blank lines, comments, indented lines and other text are not entries.
- **D7. Item format:** the marker goes after the title, before the done-when clause: `<item>: <title> (checks first) - done when <check>.`; the task subject is the item line up to ` - done when`.
- **D8. Keep-awake** uses `request_keep_awake` with `until: "session_idle"`; the coordinator never releases it (the app does after about 5 idle minutes, 12 hours, or when the session stops), so it requests it again at each step 8 merge and each `/parallel continue`. Docker starts with `Start-Process "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"` (Windows), `open -a Docker` (macOS), `systemctl --user start docker-desktop` (Linux).
- **D9. Start-time fallbacks:** when `coordinator: start goal/<name>` is missing from `gh pr view --json commits`, read it after `git fetch origin pull/<n>/head` from `FETCH_HEAD`; a run with no merged release pull request ends at `git log -1 --format=%cI goal/<name>` and takes its start from `git log origin/main..goal/<name>`; with no start found, leave out `--from` and say so.
- **D10. Version 2.6.0** with ADR 0070, as each earlier `/parallel` change bumped the minor version (`tests/test_plugin_manifest.py`'s `test_version_is_2_5_0` becomes `test_version_is_2_6_0`).

## Plan questions (from the spec gate record)

- Session detection and pre-window gaps: Task 2 (D2).
- Log fields for a checks-first task: Task 3 (D5).
- Start and end without a release PR or with a capped commit list: Task 4 (D9).
- `--from`/`--to` refusal, lone flag, no offset, unchanged output: Task 2 (D4; the unchanged output is pinned against the pre-change values and against an enclosing window).
- Keep-awake release and Docker start commands: Task 4 (D8).
- `(checks first)` versus `- done when`: Tasks 4 and 5 (D7).
- Which lines are entries: Task 3 (D6).

## Review Focus

- Real transcripts carry millisecond timestamps (`10:30:00.500Z`); a record just after `--to` must not count. Pinned in Task 1's `test_a_millisecond_after_the_window_does_not_count`.
- A goal's `LANES.md` checked out with CRLF line endings must still yield its expected-red entries. Pinned in `test_a_crlf_lanes_file_still_counts_entries`.
- A legacy run (`.worktrees/goal`, teammate `a`) with an expected red must get the same exception. Pinned in `test_a_legacy_run_honours_an_expected_red`.
- A `TaskCompleted` event with no or a non-string `task_subject` must not crash the hook or close the task. Pinned in `test_a_missing_subject_is_not_checks_first`.
- A goal whose `LANES.md` predates this change (no `## Expected red` heading) must behave as today. Pinned in `test_an_entry_in_another_goal_does_not_count` (goal `alpha` has no section).

---

### Task 1: Write the checks first

**Files:**
- Create: `tests/test_token_report_window.py`
- Create: `tests/test_task_gate_checks_first.py`
- Create: `tests/test_parallel_run_measures.py`

**Depends on:** none

**Interfaces:**
- Produces: the three frozen test files. Their `xfail` marks switch off when `token-report.py` contains `--from` (Task 2), `task_gate.py` contains `checks_first` (Task 3), `parallel.md` contains `(checks first)` and `parallel-runs.md` contains `## Machine guards` (Task 4), `LANES.md` contains `## Expected red`, `RUN-LOG.md` contains `expected red` and `lane-worker.md` contains `hold checks` (Task 5).
- Later tasks call: `parallel_rows(files, start, end)` with `datetime | None` bounds; the hook reads `task_subject` and the goal's `## Expected red`.

- [ ] **Step 1: Write `tests/test_token_report_window.py`**

```python
"""token-report.py --parallel --from/--to counts only a run's window (row 1).

Spec: docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest
from helpers import PLUGIN, load_module, run_script

SCRIPT = PLUGIN / "scripts" / "token-report.py"
FROM = "2026-12-05T10:00:00Z"
TO = "2026-12-05T10:30:00Z"
EARLY = "2000-01-01T00:00:00Z"
LATE = "2100-01-01T00:00:00Z"
PARALLEL_CALL = (
    "<command-message>agent-kit:parallel</command-message>\n"
    "<command-name>/agent-kit:parallel</command-name>\n"
    "<command-args>docs/superpowers/specs/x-design.md</command-args>"
)

pytestmark = pytest.mark.xfail(
    "--from" not in SCRIPT.read_text(encoding="utf-8"),
    reason="checks first: Task 2 adds the run's window to token-report.py",
    strict=False,
)


def at(time: str) -> datetime:
    return datetime.fromisoformat(f"2026-12-05T{time}+00:00")


def stamped(record: dict, time: str | None) -> str:
    if time is None:
        return json.dumps(record)
    return json.dumps({**record, "timestamp": f"2026-12-05T{time}Z"})


def said(text: str, mid: str, inp: int, time: str | None) -> str:
    usage = {
        "input_tokens": inp,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
        "output_tokens": 0,
    }
    content = [{"type": "text", "text": text}]
    message = {"id": mid, "usage": usage, "content": content}
    return stamped({"type": "assistant", "message": message}, time)


def typed(text: str, time: str) -> str:
    return stamped({"type": "user", "message": {"content": text}}, time)


def write_lines(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def append(path: Path, line: str) -> None:
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def make_project(root: Path) -> Path:
    folder = root / "C--proj"
    write_lines(
        folder / "win1.jsonl",
        [
            typed(PARALLEL_CALL, "09:00:00"),
            said("Before the window?", "m1", 100, "09:01:00"),
            typed("Answer in the window.", "10:00:00"),
            said("Which file?", "m2", 200, "10:05:00"),
            typed("File x.", "10:12:00"),
            said("Merged.\n\nWaiting on you\n\n1. Ship it?", "m3", 300, "10:20:00"),
            typed("yes", "10:24:00"),
            said("Should I run azd provision?", "m4", 400, "10:30:00"),
            typed("no", "11:00:00"),
            said("OK.", "m5", 500, "11:05:00"),
        ],
    )
    write_lines(
        folder / "win1" / "subagents" / "agent-a.jsonl",
        [
            said("Lane a before.", "s1", 1_000, "09:30:00"),
            said("Lane a inside.", "s2", 2_000, "10:10:00"),
            said("Lane a after.", "s3", 4_000, "10:45:00"),
        ],
    )
    write_lines(
        folder / "late.jsonl",
        [
            typed(PARALLEL_CALL, "12:00:00"),
            said("Later run.", "m9", 50, "12:01:00"),
        ],
    )
    return folder


def rows(folder: Path, start=None, end=None) -> dict:
    mod = load_module(SCRIPT, "token_report")
    found = mod.parallel_rows(sorted(folder.glob("*.jsonl")), start, end)
    return {r.sid: r for r in found}


def cli(root: Path, *flags: str):
    return run_script(SCRIPT, "--all", "--root", str(root), "--parallel", *flags)


def test_the_window_counts_only_cost_inside_it(tmp_path):
    folder = make_project(tmp_path)
    row = rows(folder, at("10:00:00"), at("10:30:00"))["win1"]
    assert row.main == 200 + 300 + 400
    assert row.teammates == 2_000
    assert row.start == FROM
    assert row.end == TO
    assert row.date == "2026-12-05"


def test_the_window_counts_owner_messages_minutes_and_asks_inside_it(tmp_path):
    folder = make_project(tmp_path)
    row = rows(folder, at("10:00:00"), at("10:30:00"))["win1"]
    # "Answer in the window.", "File x." and "yes".
    assert row.owner_messages == 3
    # 0 (no counted assistant record before it) + 7 + 4
    assert row.active_minutes == pytest.approx(11.0)
    # "Which file?" only: the ask before --from and the one answered after
    # --to do not count.
    assert row.unblocked_asks == 1


def test_a_session_with_no_record_in_the_window_has_no_row(tmp_path):
    folder = make_project(tmp_path)
    assert set(rows(folder, at("10:00:00"), at("10:30:00"))) == {"win1"}


def test_without_a_window_every_record_counts(tmp_path):
    folder = make_project(tmp_path)
    found = rows(folder)
    assert set(found) == {"win1", "late"}
    row = found["win1"]
    assert row.main == 1_500
    assert row.teammates == 7_000
    assert row.owner_messages == 5
    # 0 + 10 (59, capped) + 7 + 4 + 10 (30, capped)
    assert row.active_minutes == pytest.approx(31.0)
    assert row.unblocked_asks == 3
    assert (row.start, row.end) == ("2026-12-05T09:00:00Z", "2026-12-05T11:05:00Z")


def test_a_lone_flag_leaves_the_other_end_open(tmp_path):
    folder = make_project(tmp_path)
    after = rows(folder, at("10:00:00"), None)
    assert set(after) == {"win1", "late"}
    assert after["win1"].main == 200 + 300 + 400 + 500
    assert after["win1"].end == "2026-12-05T11:05:00Z"
    before = rows(folder, None, at("10:30:00"))
    assert set(before) == {"win1"}
    assert before["win1"].main == 100 + 200 + 300 + 400
    assert before["win1"].start == "2026-12-05T09:00:00Z"


def test_a_record_with_no_timestamp_counts_only_without_flags(tmp_path):
    folder = make_project(tmp_path)
    append(folder / "win1.jsonl", said("No time.", "m0", 9_000, None))
    assert rows(folder)["win1"].main == 1_500 + 9_000
    wide = rows(folder, at("00:00:00"), at("23:59:59"))
    assert wide["win1"].main == 1_500


def test_a_millisecond_after_the_window_does_not_count(tmp_path):
    folder = make_project(tmp_path)
    append(folder / "win1.jsonl", said("Just after.", "m7", 70, "10:30:00.500"))
    row = rows(folder, at("10:00:00"), at("10:30:00"))["win1"]
    assert row.main == 200 + 300 + 400
    assert row.end == TO


def test_cli_window_prints_only_the_runs_rows(tmp_path):
    make_project(tmp_path)
    out = cli(tmp_path, "--from", FROM, "--to", TO)
    assert out.returncode == 0, out.stderr
    assert "win1" in out.stdout and "late" not in out.stdout
    for value in (FROM, TO, "2,000", "2,900"):
        assert value in out.stdout, value


def test_cli_reads_offsets_and_reads_a_time_without_one_as_utc(tmp_path):
    make_project(tmp_path)
    utc = cli(tmp_path, "--from", FROM, "--to", TO)
    offset = cli(
        tmp_path,
        "--from",
        "2026-12-05T05:00:00-05:00",
        "--to",
        "2026-12-05T05:30:00-05:00",
    )
    naive = cli(
        tmp_path,
        "--from",
        "2026-12-05T10:00:00",
        "--to",
        "2026-12-05T10:30:00",
    )
    assert utc.returncode == offset.returncode == naive.returncode == 0
    assert offset.stdout == utc.stdout
    assert naive.stdout == utc.stdout


def test_cli_without_flags_is_unchanged_by_an_enclosing_window(tmp_path):
    make_project(tmp_path)
    plain = cli(tmp_path)
    wide = cli(tmp_path, "--from", EARLY, "--to", LATE)
    assert plain.returncode == 0, plain.stderr
    assert wide.stdout == plain.stdout
    for value in ("2026-12-05T09:00:00Z", "2026-12-05T11:05:00Z", "7,000", "8,500"):
        assert value in plain.stdout, value


@pytest.mark.parametrize("flags", [("--from", FROM), ("--to", TO)])
def test_cli_refuses_a_window_without_parallel(tmp_path, flags):
    make_project(tmp_path)
    out = run_script(SCRIPT, "--all", "--root", str(tmp_path), *flags)
    assert out.returncode == 2
    assert "--parallel" in out.stderr


def test_cli_refuses_a_time_it_cannot_read(tmp_path):
    make_project(tmp_path)
    out = cli(tmp_path, "--from", "yesterday")
    assert out.returncode == 2
    assert "yesterday" in out.stderr
```

- [ ] **Step 2: Write `tests/test_task_gate_checks_first.py`**

````python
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
````

- [ ] **Step 3: Write `tests/test_parallel_run_measures.py`**

```python
"""/parallel text: run windows, checks-first items, machine guards (row 3).

Spec: docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md.
"""

from __future__ import annotations

import re

import pytest
from helpers import PLUGIN

COMMAND = PLUGIN / "commands" / "parallel.md"
RUNS = PLUGIN / "references" / "parallel-runs.md"
COORDINATION = PLUGIN / "templates" / "coordination"
ROLE = PLUGIN / "templates" / "agents" / "lane-worker.md"


def read(path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def first(path, marker: str, task: str):
    return pytest.mark.xfail(
        marker not in read(path),
        reason=f"checks first: Task {task}",
        strict=False,
    )


command_first = first(COMMAND, "(checks first)", "4 edits parallel.md")
runs_first = first(RUNS, "## Machine guards", "4 edits parallel-runs.md")
lanes_first = first(COORDINATION / "LANES.md", "## Expected red", "5 edits LANES")
log_first = first(COORDINATION / "RUN-LOG.md", "expected red", "5 edits RUN-LOG")
role_first = first(ROLE, "hold checks", "5 edits lane-worker.md")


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


@command_first
def test_steps_6_and_7_mark_checks_first_items_and_their_tasks():
    six = step(6)
    assert '"Checks-first items"' in six and "`Needs Docker: yes`" in six
    assert "ends with `(checks first)`" in step(7)


@runs_first
def test_the_reference_marks_checks_first_items_with_check_file_lines():
    rules = runs("Checks-first items")
    for phrase in (
        "`<item>: <title> (checks first) - done when <check>.`",
        "`- <check file> until <item>[, <item>...]`",
        "in any lane, that must merge before that file passes",
        "up to ` - done when`, so it ends with `(checks first)`",
    ):
        assert phrase in rules, phrase


@runs_first
def test_the_reference_records_and_clears_expected_reds():
    rules = runs("Checks-first items")
    for phrase in (
        "When a checks-first item merges, copy its",
        "under `LANES.md`'s `## Expected red` and commit",
        "start with `- `",
        "`expected red: <check file>, ...` (the failing files)",
        "other merges go on, and the other lanes are told to sync",
        "Any other failure is red.",
        "Once every item a line names has merged, a failure in that file is red",
        "the lane of the last named item and append ` (due)`",
        "every item it names has merged and that file passes",
        "A failure in a file whose line was removed is red.",
    ):
        assert phrase in rules, phrase


@command_first
def test_step_8_lets_an_expected_red_merge_through():
    eight = step(8)
    assert "nothing else merges until it is green" in eight
    assert "An `expected red` merge" in eight and "blocks nothing" in eight
    assert "green or expected red, tell the other lanes to sync" in eight


@command_first
def test_step_11_releases_only_with_expected_red_empty():
    assert "`## Expected red` is empty" in step(11)


@runs_first
def test_the_release_rule_sends_a_remaining_entry_back():
    rules = runs("Checks-first items")
    assert "The release starts only with `## Expected red` empty" in rules
    assert "a remaining entry is red and goes back to the lane of its last" in rules


@runs_first
def test_machine_guards_keep_awake_docker_and_hold_checks():
    guards = runs("Machine guards")
    for phrase in (
        "`request_keep_awake`",
        "a machine that sleeps stalls the lanes",
        "`Needs Docker: yes` on the line after the `## Checks` block",
        "run `docker info` before each of your own checks runs",
        "wait up to 3 minutes for `docker info`",
        'ask the owner in the "Waiting on you" block',
        "message every running lane `hold checks`",
        "wait for each `held` reply, up to 10 minutes",
        "Send `resume` when your checks are done",
    ):
        assert phrase in guards, phrase


@command_first
def test_steps_3_8_10_and_11_apply_the_machine_guards():
    for n in (3, 8, 10, 11):
        assert '"Machine guards"' in step(n), n
    assert "awake" in step(3) and "keep-awake" in step(10)
    assert "`hold checks`" in step(8)
    assert "`docker info`" in step(8) and "`docker info`" in step(11)


@command_first
def test_step_12_passes_the_runs_window():
    twelve = step(12)
    assert "--parallel --from <start> --to <merged>" in twelve
    assert "name the window in the results line" in twelve


@runs_first
def test_a_runs_cost_uses_the_window_from_the_release_pull_request():
    cost = runs("A run's cost")
    for phrase in (
        "Pass the run's window as `--from` and `--to`; the run's `Session:` ids "
        "still pick the rows.",
        "`gh pr view <n> --json commits,mergedAt`",
        "`committedDate` of the commit whose `messageHeadline` is "
        "`coordinator: start goal/<name>`",
        "`<merged>` is `mergedAt`",
        "`git fetch origin pull/<n>/head`",
        "`git log -1 --format=%cI goal/<name>`",
    ):
        assert phrase in cost, phrase


@lanes_first
def test_lanes_template_shows_checks_first_items_and_an_empty_expected_red():
    lanes = read(COORDINATION / "LANES.md")
    assert len(lanes.splitlines()) <= 80
    item = r"^  1\. a1: <item> \(checks first\) - done when <check>\.$"
    check_line = r"^     - <check file> until <item>\[, <item>\.\.\.\]$"
    assert re.search(item, lanes, re.M), lanes
    assert re.search(check_line, lanes, re.M), lanes
    assert "\n## Expected red\n" in lanes
    assert section(lanes, "## Expected red").strip() == ""
    done = flat(section(lanes, "## Definition of done"))
    assert "for a `(checks first)` item" in done
    assert "whose line is not marked ` (due)`" in done


@log_first
def test_run_log_legend_has_expected_red():
    log = read(COORDINATION / "RUN-LOG.md")
    assert len(log.splitlines()) <= 40
    legend = flat(section(log, "## Merges"))
    assert (
        "Checks after: `green`, `expected red: <check files>` (each listed under "
        "`## Expected red`), or `red: <command>`."
    ) in legend


@role_first
def test_the_lane_worker_reads_expected_red_and_may_commit_through_it():
    role = flat(read(ROLE))
    assert '"Definition of done", `## Expected red` and your own lane' in role
    for phrase in (
        "the item's own new check files (a `(checks first)` item)",
        "listed under `## Expected red` whose line is not marked ` (due)`",
        "or fail only as step 5 allows",
        "`expected red: <check file>, ...`",
    ):
        assert phrase in role, phrase


@role_first
def test_the_lane_worker_holds_its_checks_on_request():
    role = flat(read(ROLE))
    for phrase in ("`hold checks`", "reply `held`", "`resume`"):
        assert phrase in role, phrase
    assert "mark no task completed until" in role
```

- [ ] **Step 4: Run the new files and see every behaviour test xfail**

Run: `pytest -o addopts="" -rxX tests/test_token_report_window.py tests/test_task_gate_checks_first.py tests/test_parallel_run_measures.py`
Expected: exit 0; no `FAILED` and no `ERROR`; the window, checks-first and text tests are listed as `XFAIL`; tests that hold today (missing worktree, unclaimed teammate, no live goal, missing subject, refused unreadable time, passing checks) may show as `XPASS`.

- [ ] **Step 5: Lint and commit**

Run: `ruff check tests && ruff format --check tests` — expected exit 0.

```bash
git add tests/test_token_report_window.py tests/test_task_gate_checks_first.py tests/test_parallel_run_measures.py
git commit -m "Write the parallel run measures checks first: window, done gate and command text tests"
```

---

### Task 2: `token-report.py --parallel --from/--to`

**Files:**
- Modify: `plugin/scripts/token-report.py` (module docstring Usage, `transcript_cost`, `subagent_cost`, `owner_stats`, `span`, `parallel_rows`, `main`)
- Test: `tests/test_token_report_window.py`, `tests/test_token_report.py` (unchanged, must pass)

**Depends on:** Task 1

**Interfaces:**
- Produces:
  - `window_time(value: str) -> datetime`: `parse_stamp(value)` or `argparse.ArgumentTypeError(f"not an ISO 8601 time: {value}")`; no offset reads as UTC (`parse_stamp` already does).
  - `windowed(path: Path, start: datetime | None, end: datetime | None) -> Iterator[dict]`: with both `None`, exactly `records(path)`; otherwise only records whose `parse_stamp(record.get("timestamp"))` is not `None` and lies in `[start, end]` (a `None` bound is open).
  - `transcript_cost(path, start=None, end=None)`, `subagent_cost(path, start=None, end=None)`, `owner_stats(path, start=None, end=None)`, `span(path, start=None, end=None)`: iterate `windowed(...)` instead of `records(...)`; return types unchanged. `/ship`'s callers pass no window.
  - `parallel_rows(files: list[Path], start: datetime | None = None, end: datetime | None = None) -> list[ParallelRow]`.
- CLI: `--from` (`dest="start"`, `type=window_time`) and `--to` (`dest="end"`, `type=window_time`).

- [ ] **Step 1: Run the window tests to see them xfail**

Run: `pytest -o addopts="" -rxX tests/test_token_report_window.py`
Expected: exit 0, window tests `XFAIL`.

- [ ] **Step 2: Implement the window**

Add `window_time` and `windowed` beside `parse_stamp`, thread `start`/`end` through the functions above (filter first, then the existing logic, so an in-window owner message whose previous assistant record is before `--from` gets 0 minutes and no ask: D2). `is_parallel_session` keeps reading the whole transcript. In `parallel_rows`, when `start` or `end` is not `None` and `span(path, start, end)` is `("-", "-")`, skip the session (D3). In `main`, add the two arguments with help `"with --parallel: count only records at or after this ISO 8601 time"` / `"... at or before ..."`; right after `parse_args`, when either is not `None` and `args.parallel` is false, call `parser.error("--from and --to need --parallel")` (before the transcript search, D4); pass `args.start, args.end` to `parallel_rows`. Add `token-report.py --parallel ... [--from TIME] [--to TIME]` to the docstring Usage line for `--parallel`.

- [ ] **Step 3: Run the tests**

Run: `pytest -o addopts="" -rxX tests/test_token_report_window.py tests/test_token_report.py`
Expected: exit 0, all passed, no `XFAIL`/`XPASS` in the window file.

- [ ] **Step 4: Lint and commit**

Run: `ruff check plugin tests && ruff format --check plugin tests` — exit 0.

```bash
git add plugin/scripts/token-report.py
git commit -m "token-report: --parallel counts only records inside --from/--to"
```

---

### Task 3: Done gate exits for checks-first tasks and outstanding expected reds

**Files:**
- Modify: `plugin/hooks/task_gate.py` (module docstring, `lanes_checks`, `gate`; new helpers)
- Test: `tests/test_task_gate_checks_first.py`; frozen `tests/test_task_gate.py`, `tests/test_task_gate_edges.py`, `tests/test_task_gate_goals.py` must pass unchanged

**Depends on:** Task 1

**Interfaces:**
- Produces:
  - `CHECKS_FIRST = "(checks first)"`.
  - `is_checks_first(subject: object) -> bool`: `isinstance(subject, str) and subject.rstrip().endswith(CHECKS_FIRST)` (case-sensitive).
  - `expected_red(text: str) -> list[str]`: normalise `\r\n`/`\r` to `\n`; the lines after the first line equal to `## Expected red`, up to the next line starting with `## `, that start with `- ` (D6); `[]` when the heading is missing.
  - `goal_tree(project: Path, goal: str) -> Path`: `project/.worktrees/goal` for `""`, else `project/.worktrees/goal-<goal>`.
  - `lanes_text(goal_tree: Path) -> str | None`: the `LANES.md` text (`utf-8-sig`, `errors="replace"`), `None` on `OSError`; `lanes_checks` uses it.
- Log record (D5): on the check path only, add `"checks_first": True` when `is_checks_first(event.get("task_subject"))` and `"expected_red": True` when `expected_red(lanes_text(goal_tree(project, goal)) or "")` is non-empty; `passed` is whether every check exited 0.

- [ ] **Step 1: Run the gate tests to see them xfail**

Run: `pytest -o addopts="" -rxX tests/test_task_gate_checks_first.py`
Expected: exit 0, checks-first and expected-red tests `XFAIL`.

- [ ] **Step 2: Implement the exits**

In `gate`'s lane-worktree branch, keep running and logging checks as today (stop at the first failure, print its output to stderr), track `failed`; set `record["passed"] = not failed` there; then, when `failed` and either key was added, return 0 instead of 2 and print one stderr line `Check failed but allowed: checks-first task` or `... : expected red outstanding`. The missing-worktree and unclaimed-teammate paths are unchanged (exit 2, no new keys). Update the module docstring to name the two exits and ADR 0070.

- [ ] **Step 3: Run the gate tests**

Run: `pytest -o addopts="" -rxX tests/test_task_gate_checks_first.py tests/test_task_gate.py tests/test_task_gate_edges.py tests/test_task_gate_goals.py`
Expected: exit 0, all passed, no `XFAIL`/`XPASS` in the checks-first file.

- [ ] **Step 4: Lint and commit**

Run: `ruff check plugin tests && ruff format --check plugin tests` — exit 0.

```bash
git add plugin/hooks/task_gate.py
git commit -m "task_gate: exit 0 for checks-first tasks and while an expected red is outstanding, still logging"
```

---

### Task 4: `/parallel` command steps and the `parallel-runs.md` reference

**Files:**
- Modify: `plugin/commands/parallel.md` (steps 3, 6, 7, 8, 10, 11, 12)
- Modify: `plugin/references/parallel-runs.md` (title, intro, "A run's cost"; new "Checks-first items" and "Machine guards")
- Test: `tests/test_parallel_run_measures.py`; frozen `tests/test_parallel_many_goals.py`; `tests/test_plugin_manifest.py`, `tests/test_skill_size.py`

**Depends on:** Task 1

**Interfaces:**
- Consumes: Task 2's `--from <start> --to <merged>` flags; Task 3's gate behaviour (described, not called).
- Produces: the section names `## Checks-first items` and `## Machine guards` in `parallel-runs.md`, which Task 5's templates and Task 6's ADR cite.

- [ ] **Step 1: Run the text tests to see the command and reference ones xfail**

Run: `pytest -o addopts="" -rxX tests/test_parallel_run_measures.py -k "step or reference or release or machine or cost"`
Expected: exit 0, those tests `XFAIL`.

- [ ] **Step 2: Edit `plugin/references/parallel-runs.md`**

Title line: `# Parallel runs: session rows, finding a run, a run's cost, checks-first items, machine guards`. Intro: "Read by `/parallel` at steps 3, 6, 7, 8, 10, 11 and 12." In "A run's cost", after its first paragraph, add:

```markdown
Pass the run's window as `--from` and `--to`; the run's `Session:` ids still
pick the rows. The window comes from the release pull request, which keeps
the goal branch's commits after step 11's clean-up deletes `goal/<name>`:
`gh pr view <n> --json commits,mergedAt`. `<start>` is the `committedDate`
of the commit whose `messageHeadline` is `coordinator: start goal/<name>`;
`<merged>` is `mergedAt`. When that commit is not in the list (it may be
capped), run `git fetch origin pull/<n>/head` and read it from
`git log --format="%cI %s" FETCH_HEAD`. A run with no merged release pull
request (unmerged or abandoned) ends at its goal branch's last commit,
`git log -1 --format=%cI goal/<name>`, and takes `<start>` from
`git log --format="%cI %s" origin/main..goal/<name>`. When `<start>` is
still not found, leave out `--from` and say so in one line.
```

Append the two sections at the end of the file:

```markdown
## Checks-first items

Read at steps 6, 7, 8 and 11.

- **Marking (step 6).** An item that only writes checks (the plan's
  checks-first task, or its part in that lane) is written in `LANES.md`
  Items as `<item>: <title> (checks first) - done when <check>.`, with one
  line under it per check file it adds:
  `- <check file> until <item>[, <item>...]`, naming every item, in any
  lane, that must merge before that file passes.
- **Task subject (step 7).** Its task's subject is the item line up to
  ` - done when`, so it ends with `(checks first)`.
- **Expected red (step 8).** When a checks-first item merges, copy its
  `- <check file> until ...` lines under `LANES.md`'s `## Expected red` and
  commit. Lines under that heading that start with `- `, up to the next
  `## `, are its entries; nothing else is.
- **Merge (step 8).** After each merge, when every `## Checks` failure is
  in a file listed under `## Expected red`, the Merges row's Checks after
  reads `expected red: <check file>, ...` (the failing files); other merges
  go on, and the other lanes are told to sync as after a green merge. Any
  other failure is red. Once every item a line names has merged, a failure
  in that file is red: send it back to the lane of the last named item and
  append ` (due)` to that file's line. Remove a file's line, and commit, at
  the first merge after which every item it names has merged and that file
  passes. A failure in a file whose line was removed is red.
- **Release (step 11).** The release starts only with `## Expected red`
  empty; a remaining entry is red and goes back to the lane of its last
  named item.
- **The done gate** (`task_gate.py`) exits 0 whatever the checks return
  for a task whose subject ends with `(checks first)`, and for every task
  while `## Expected red` has an entry, and still logs; the merge-time
  check stays the gate.

## Machine guards

Read at steps 3, 6, 8, 10 and 11.

- **Keep awake (step 3, each step 8 merge and each `/parallel continue`).** Where the agent
  has a keep-awake tool (the Claude desktop app's `request_keep_awake`),
  request it with `until: "session_idle"` for the run; the app releases it
  after about 5 idle minutes or 12 hours, or when the session stops, so
  never release it yourself and request it again at each merge.
  Otherwise say in one line that a machine that sleeps stalls the lanes.
- **Needs Docker (step 6).** When the repo's checks need Docker (a
  `## Checks` command or the repo's test setup runs `docker` or
  `docker compose`), write `Needs Docker: yes` on the line after the
  `## Checks` block.
- **Docker (steps 8, 10 and 11).** In a run marked `Needs Docker: yes`,
  run `docker info` before each of your own checks runs. If it fails,
  start Docker the platform's way (Windows:
  `Start-Process "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"`;
  macOS: `open -a Docker`; Linux: `systemctl --user start docker-desktop`),
  wait up to 3 minutes for `docker info` to answer, and add an Incidents
  row. If Docker still does not answer, merge nothing more and ask the
  owner in the "Waiting on you" block.
- **Hold checks (steps 8 and 10).** Before each of your own checks runs,
  message every running lane `hold checks` and wait for each `held` reply,
  up to 10 minutes; name a lane that has not replied by then in an
  Incidents row and go on. Send `resume` when your checks are done. Lanes
  still run their own checks at the same time as each other.
```

- [ ] **Step 3: Edit `plugin/commands/parallel.md`**

Keep every added line indented as its step (3 spaces, 4 for steps 10 to 12):

- Step 3, at its end: `Keep the machine awake by \`${CLAUDE_PLUGIN_ROOT}/references/parallel-runs.md\` "Machine guards".`
- Step 6, after "...no shell (pipes, `&&`, redirects).": `Mark checks-first items and write \`Needs Docker: yes\` by \`parallel-runs.md\` "Checks-first items" and "Machine guards".`
- Step 7, after "Add one task per lane item to the shared task list.": `A \`(checks first)\` item's task subject ends with \`(checks first)\` (\`parallel-runs.md\`, "Checks-first items").`
- Step 8, the checks bullet becomes: `Run every \`## Checks\` command in the goal worktree, after \`parallel-runs.md\` "Machine guards" (\`docker info\`, \`hold checks\`).`; the last bullet becomes: `A red check sends the failure back to the lane, and nothing else merges until it is green. An \`expected red\` merge (\`parallel-runs.md\`, "Checks-first items") blocks nothing. Once the checks are green or expected red, tell the other lanes to sync.`
- Step 10, after the sentence ending "(step 3 adds it when the first case below finishes step 3).": `Request keep-awake again; checks run on a pause follow \`parallel-runs.md\` "Machine guards" as step 8 does.`
- Step 11, its opening becomes: `When every lane item is merged and \`LANES.md\`'s \`## Expected red\` is empty (\`parallel-runs.md\`, "Checks-first items"), shut down every teammate still running, run the full checks on the goal tip (after \`docker info\` when \`Needs Docker: yes\`, "Machine guards"), then run \`/ship\` steps 5 to 11: ...` (rest unchanged).
- Step 12: the command becomes `python "${CLAUDE_PLUGIN_ROOT}/scripts/token-report.py" --parallel --from <start> --to <merged>`, followed by `, the run's window,` before "summed over this run's sessions only", and the sentence ending "...with the rule proposed for each." gains `; name the window in the results line`.

- [ ] **Step 4: Check the size and run the tests**

Run: `python -c "import pathlib; print(len(pathlib.Path('plugin/commands/parallel.md').read_bytes()))"` — expected below 20,000.
Run: `pytest -o addopts="" -rxX tests/test_parallel_run_measures.py tests/test_parallel_many_goals.py tests/test_plugin_manifest.py tests/test_skill_size.py tests/test_parallel_templates.py`
Expected: exit 0; every command and reference test in `test_parallel_run_measures.py` passes; only the `lanes_first`, `log_first` and `role_first` tests remain `XFAIL`.

- [ ] **Step 5: Commit**

```bash
git add plugin/commands/parallel.md plugin/references/parallel-runs.md
git commit -m "/parallel: run window for cost, checks-first items merge as expected red, machine guards"
```

---

### Task 5: Coordination templates and the lane-worker role

**Files:**
- Modify: `plugin/templates/coordination/LANES.md`
- Modify: `plugin/templates/coordination/RUN-LOG.md`
- Modify: `plugin/templates/agents/lane-worker.md`
- Test: `tests/test_parallel_run_measures.py`; frozen `tests/test_parallel_templates.py`, `tests/test_parallel_many_goals.py`

**Depends on:** Task 1

**Interfaces:**
- Consumes: the item format and entry rule (D6, D7) that Task 3's hook parses: `## Expected red` heading, entries starting `- `.

- [ ] **Step 1: Run the template tests to see them xfail**

Run: `pytest -o addopts="" -rxX tests/test_parallel_run_measures.py -k "lanes or log or lane_worker"`
Expected: exit 0, those tests `XFAIL`.

- [ ] **Step 2: Edit `LANES.md`**

- "Definition of done" becomes: `An item is done when its test was written first and failed without the change, every \`## Checks\` command passes in the lane's worktree (or every failure is in the item's own new check files, for a \`(checks first)\` item, or in a file listed under \`## Expected red\` whose line is not marked \` (due)\`), the item is committed, and its STATUS file lists it with its evidence.`
- After the `## Checks` block, before `## Coordinator owns`, add the heading `## Expected red` followed by one blank line and nothing else.
- Lane a's Items become exactly:

```markdown
- **Items:**
  1. a1: <item> (checks first) - done when <check>.
     - <check file> until <item>[, <item>...]
  2. a2: <item> - done when <check>.
```

The file stays within 80 lines.

- [ ] **Step 3: Edit `RUN-LOG.md`**

Replace the line `Checks after: \`green\`, or \`red: <command>\`.` with
`Checks after: \`green\`, \`expected red: <check files>\` (each listed under`
/ `` \`## Expected red\`), or \`red: <command>\`. `` (two lines). The file stays within 40 lines.

- [ ] **Step 4: Edit `lane-worker.md`**

- Step 1: `Read only \`docs/coordination/LANES.md\`'s "Common rules", "Definition of done", \`## Expected red\` and your own lane section, then ...` (rest unchanged).
- Step 5: "When all pass," becomes `When all pass, or every failure is in the item's own new check files (a \`(checks first)\` item) or in a file listed under \`## Expected red\` whose line is not marked \` (due)\`,` (rest unchanged).
- Step 6: `Mark the item's task completed only after the checks pass, or fail only as step 5 allows. If it stays open with a failing check, fix the cause and mark it again.`
- Step 7: `Message the coordinator \`verified: <item> <sha>\`, adding \`expected red: <check file>, ...\` (the failing files) when step 5's exception applied, and start your next item at once.`
- New step 11: `On \`hold checks\`: finish the command you are running, reply \`held\`, and start no check and mark no task completed until the coordinator sends \`resume\`.`

- [ ] **Step 5: Run the tests**

Run: `pytest -o addopts="" -rxX tests/test_parallel_run_measures.py tests/test_parallel_templates.py tests/test_parallel_many_goals.py`
Expected: exit 0, all passed, no `XFAIL` in `test_parallel_run_measures.py`.

- [ ] **Step 6: Commit**

```bash
git add plugin/templates/coordination/LANES.md plugin/templates/coordination/RUN-LOG.md plugin/templates/agents/lane-worker.md
git commit -m "Coordination templates and lane worker: checks-first items, expected red, hold checks"
```

---

### Task 6: ADR 0070, version 2.6.0, lite build and full verification

**Files:**
- Create: `knowledge/decisions/0070-parallel-run-measures.md`
- Modify: `knowledge/decisions/README.md` (rows 0007, 0065; new row 0070)
- Modify: `knowledge/decisions/0065-parallel-mode.md` (Status line)
- Modify: `knowledge/decisions/0007-hooks-are-python-exit-zero.md` (Status line)
- Modify: `plugin/.claude-plugin/plugin.json` (`"version": "2.6.0"`)
- Modify: `tests/test_plugin_manifest.py` (`test_version_is_2_5_0` becomes `test_version_is_2_6_0`, asserting `"2.6.0"`)
- Modify: `lite/` (regenerated)

**Depends on:** Task 2, Task 3, Task 4, Task 5

**Interfaces:**
- Consumes: the behaviour of Tasks 2 to 5, which the ADR records.

- [ ] **Step 1: Check the ADR number**

Run: `git fetch origin && git ls-tree --name-only origin/main knowledge/decisions/ | grep 0070`
Expected: no output. If `0070` is taken, use the next free number in the file name, title, index row, both Status lines, the spec's Scope and row 4's commands, and in this task's commands.

- [ ] **Step 2: Write `knowledge/decisions/0070-parallel-run-measures.md`**

Format as ADR 0069: title `# ADR 0070: Parallel runs measure only the run, merge checks-first items as expected red, and guard the machine`; `- **Status:** accepted`; `- **Date:** 2026-12-09`. Context: the first real `/parallel` run missed row 7 of the parallel-mode spec for the spec's three reasons (whole-session measure, merge gate versus checks-first plans, the machine), with a link to `../../docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md`; name no private repo. Decision bullets: the run's window from `gh pr view <n> --json commits,mergedAt` and `--from`/`--to`; checks-first items merge as `expected red` with `## Expected red` lines in `LANES.md` (rejected: holding the checks commit); the done gate exits 0 for a `(checks first)` subject and while an entry is outstanding, still logging; keep-awake, `docker info` for runs marked `Needs Docker: yes`, `hold checks` around the coordinator's checks. Consequences: amends ADR 0065 and ADR 0007, which stay accepted; checked by the three new test files; row 5 is measured on the next real run through the follow-up ledger.

- [ ] **Step 3: Update the index and Status lines**

- `README.md` row 0007's status cell: `accepted; amended by 0065, 0070`; row 0065's: `accepted; amended by 0068, 0070`; add after row 0069: `| [0070](0070-parallel-run-measures.md) | Parallel runs measure only the run, merge checks-first items as expected red, and guard the machine | accepted | 2026-12-09 |`.
- `0065-parallel-mode.md`: `- **Status:** accepted; amended by 0068, 0070`.
- `0007-hooks-are-python-exit-zero.md`: `- **Status:** accepted; amended by 0065, 0070`.

- [ ] **Step 4: Bump the version and rebuild lite**

Set `"version": "2.6.0"` in `plugin/.claude-plugin/plugin.json`; rename and update the version test in `tests/test_plugin_manifest.py`. Run `python scripts/build-lite.py`, then `python scripts/build-lite.py --check` — expected `ok`.

- [ ] **Step 5: Run row 4's checks**

Run each; all exit 0 and each `grep -c` prints at least `1`:

```bash
pytest -o addopts="" tests/test_task_gate.py tests/test_task_gate_edges.py tests/test_task_gate_goals.py tests/test_parallel_templates.py tests/test_parallel_many_goals.py
ls knowledge/decisions/0070-parallel-run-measures.md
grep -c "amended by 0068, 0070" knowledge/decisions/README.md
grep -c "amended by 0065, 0070" knowledge/decisions/README.md
grep -c "amended by 0068, 0070" knowledge/decisions/0065-parallel-mode.md
grep -c "amended by 0065, 0070" knowledge/decisions/0007-hooks-are-python-exit-zero.md
grep -c "2026-12-08: fix forward" docs/superpowers/followups/2026-12-04-parallel-mode-7.md
grep -c "Re-armed at:" docs/superpowers/followups/2026-12-05-parallel-many-goals-4.md
python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md
python scripts/build-lite.py --check
ruff check plugin tests scripts
ruff format --check plugin tests scripts
```

Then the full suite: `pytest` (in the background) or `pytest -n auto -o addopts="" -q` — expected exit 0 with no failures. Also `git diff origin/main --stat -- tests/test_task_gate.py tests/test_task_gate_edges.py tests/test_task_gate_goals.py tests/test_parallel_templates.py tests/test_parallel_many_goals.py` prints nothing (frozen files untouched).

- [ ] **Step 6: Commit**

```bash
git add knowledge/decisions/0070-parallel-run-measures.md knowledge/decisions/README.md knowledge/decisions/0065-parallel-mode.md knowledge/decisions/0007-hooks-are-python-exit-zero.md plugin/.claude-plugin/plugin.json tests/test_plugin_manifest.py lite
git commit -m "ADR 0070: parallel runs measure only the run, checks-first items merge as expected red; version 2.6.0"
```

---

Row 5 (the next real `/parallel` run) is measured after merge through the
follow-up ledger, so this plan has no `## Your checks` section. The
follow-up entries for rows 4 and 7 were already committed with the spec.
