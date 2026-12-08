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
