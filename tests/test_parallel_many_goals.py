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
