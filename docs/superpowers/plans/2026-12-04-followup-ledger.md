# Follow-up ledger Implementation Plan

- **Status:** approved
- **Date:** 2026-12-04
- **Frozen:** `plugin/evals/follow-ups-asks/**`, `plugin/evals/follow-ups-records/**`, `tests/test_followups.py`, `tests/test_followups_hook.py`

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give every `after merge` success-criteria row a committed ledger entry under `docs/superpowers/followups/`, list the entries whose trigger has fired at session start, and add `/follow-ups`, which gathers each due entry's evidence and records one decision (keep, fix forward or simplify, never revert).

**Architecture:** One Python script (`plugin/scripts/followups.py`: parse entries, evaluate triggers from local git history, `--due`, `--check`, `--rearm`) that a new SessionStart hook (`plugin/hooks/followups_due.py`) imports; one new command (`plugin/commands/follow-ups.md`) and one new reference (`plugin/references/followups.md`, the entry format and how `/ship` writes entries); Markdown edits to `/ship`'s references, capture-learnings, the plan-gate rubric and the convention, each pinned by structure tests. Task 1 writes every check first: the two new frozen test files carry a module-level strict `xfail` that turns off by itself once the file they test exists; edited shared test files carry `TASK_N` strict-xfail marks that task N removes; the two frozen eval cases are run against the missing command to show them failing.

**Tech Stack:** Python 3.11 (standard library only), pytest, ruff 0.16, git, Markdown, YAML and bash (eval cases), Claude Code 2.1.336 `claude plugin eval`.

**Spec:** `docs/superpowers/specs/2026-12-04-followup-ledger-design.md`

Spec gate record: `docs/superpowers/gates/2026-12-04-followup-ledger-design.md`

## Context for the executor

This repo is the kit; the Claude Code plugin lives in `plugin/` (manifest
`plugin/.claude-plugin/plugin.json`), and `lite/` is a generated
Markdown-only copy built by `python scripts/build-lite.py` (`--check`
reports drift; `tests/test_lite_build.py` fails on drift). Work in the
feature worktree on branch `feat/followup-ledger`; never switch branches.
Setup once: `pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"`.

Full checks: `pytest` (`pyproject.toml` sets `addopts = "-q"`; the full run
takes 15 to 18 minutes on Windows, so run it with `run_in_background: true`),
`ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`.
Targeted runs below add `-o addopts="" -rxX` so xfail and xpass results are
listed. `<scratch>` means the session's scratchpad directory, else the
system temp directory; never a path inside the repository.

`claude plugin eval` facts this plan relies on, checked on this machine
with Claude Code 2.1.336 before writing it:

- Cases are found as `<plugin>/evals/**/case.yaml`; `--case` globs the
  case `name`. A `regex` grader's `target` is `last_message` (default) or
  `{source: file, path: <workspace-relative path>}`; `match` is `contains`,
  `not_contains` or `count:N`; `pattern` is a JavaScript regular expression.
- `Bash`, `Edit`, `Write`, `WebFetch` and `mcp__*` are gated: a case's
  `allowed_tools` names them, but the run withholds them unless the
  operator passes `--allow-tools <tool>`. A run granted `Bash` (or
  `PowerShell`) on Windows is refused outright (`Sandbox required but
  unavailable`). So the two cases use only `Read`, `Glob`, `Grep` and
  `Edit`; their scaffold runs `followups.py --due` and the fixture Command
  itself and saves the output for the agent to read, and every eval run
  in this plan adds `--allow-tools Edit`.
- The CLI refuses git older than 2.31 (Git Bash bundles 2.30). If
  `git --version` prints a lower version, put a newer git first on `PATH`
  for the eval command (for example
  `PATH="$HOME/scoop/apps/git/current/cmd:$PATH"` when scoop's git is
  installed).

Row 3's command in this plan, and the one `/ship` must run for this
branch, is the spec's Command plus the grant:
`claude plugin eval plugin --case "follow-ups*" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit`.
Task 5 teaches `plugin/references/eval-rows.md` to add that grant from
the cases' `allowed_tools`; until this branch merges, `/ship` loads the
main checkout's copy (ADR 0005), which does not, so the flag must be added
by hand for this branch's eval row (see Plan decisions, D1 and D2).

Why: `after merge` criteria are written but never acted on; their
follow-through lives in private memory notes. The spec's decisions are
settled; do not relitigate them.

## Global Constraints

- The repo is public: never write a machine username or a private repo name into a tracked file (use `%USERPROFILE%` or `<repo-root>`); never write the bare string `claude-kit` (`tests/test_publish.py`).
- Working copies are CRLF: edit existing files with the Edit tool (or a Python script written to a file that opens with `encoding="utf-8", newline=""`), never Git Bash `sed -i` or a heredoc into a tracked file. New files may be written with the Write tool.
- The two `scaffold.sh` files must have LF line endings in the working copy (bash fails on `\r`); each case folder's `.gitattributes` keeps them LF on later checkouts. Check with `file plugin/evals/*/scaffold.sh` (no `CRLF`).
- Python fits ruff's 88-character lines; split long strings by hand.
- Files under `plugin/evals/follow-ups-asks/`, `plugin/evals/follow-ups-records/`, `tests/test_followups.py` and `tests/test_followups_hook.py` are created once, in Task 1, exactly as this plan gives them, and never changed after Task 1's commit.
- `plugin/commands/ship.md` is not edited (it sits at its 19,800-byte budget). In `plugin/references/pr-body.md` and `plugin/references/ship-finish.md`, no new line starts at column 0 with `<digits>. ` (it breaks `_step(n)` in `tests/test_ship_command.py`); step 12 prose in `ship-finish.md` stays indented 4 spaces.
- Text that ships in `lite/` (`plugin/references/*.md` that a lite file names, the gate skills, `plugin/skills/capture-learnings/SKILL.md`, `plugin/conventions/*.md`) holds `/follow-ups`, `followups.py`, `followups_due.py`, `${CLAUDE_PLUGIN_ROOT}/scripts/`, `hooks.json`, `$NAME` or `%NAME%` variables other than `CLAUDE_PLUGIN_ROOT` and `ARGUMENTS`, the words "kit map", or `~/` paths only inside `<!-- full-only -->` blocks (`scripts/build-lite.py --check`). A marker is alone on its line or opens and closes on one line.
- The trigger grammar is exactly: `on <YYYY-MM-DD>` (a valid date), or `after <N> /ship runs` with `N` ≥ 1 (`run` accepted for 1), optionally followed by whitespace and any qualifier. Anything else is `unreadable`.
- One `/ship` run is one distinct path added under `docs/superpowers/plans/` on the ref after the start commit: `git log --diff-filter=A --name-only --format= <start>..<ref> -- docs/superpowers/plans/`.
- The ref is `refs/remotes/origin/main`, else `refs/remotes/origin/master`, else `refs/heads/main`; no command in the script or hook touches the network (no fetch).
- The three answers are keep, fix forward and simplify; no new text offers revert, remove or roll back.
- After editing a file that `lite/` copies, run `python scripts/build-lite.py` and commit the changed `lite/` files in the same task.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- A CRLF entry file (written on Windows) parses exactly like an LF one: bullet values must not keep a trailing `\r` (`followups.py`'s parser strips it; Task 2 Step 4 checks it by hand on a CRLF copy).
- An entry modified after it landed (a `--rearm` or a decision) keeps its original start commit: `--diff-filter=A` finds the adding commit, not the latest (Task 1 test `test_re_armed_at_moves_the_count_start` edits the entry and still counts from the re-arm SHA).
- A plan file edited (not added) on the ref does not count as a `/ship` run (Task 1 test `test_an_edited_plan_does_not_count`).
- An undecodable or empty `.md` in the ledger folder never crashes `--due` or the hook (Task 1 test `test_malformed_files_never_crash_due`; the hook catches every exception).
- The hook run from a subfolder of the repository finds the ledger at the repository root (Task 1 test `test_lists_the_due_entries_from_a_subfolder`).

## Plan decisions

These are choices the spec leaves open; each names the task that carries it.

- **D1 (Task 1, Task 4):** row 3's eval runs with `--allow-tools Edit`, and the cases grant only `Read`, `Glob`, `Grep` and `Edit`: the scaffold runs `followups.py --due` and the due entry's Command and saves their output under `eval-outputs/`, and the prompt has the agent read those files in place of running commands. The cases so test `/follow-ups` choosing the due entry, the verdict, the one question and the record (steps 1 and 3 to 6), not the temporary-worktree mechanics, because `claude plugin eval` refuses any shell grant on Windows and withholds `Edit` without the operator grant.
- **D2 (Task 5):** `plugin/references/eval-rows.md` gains one bullet: `/ship` adds `--allow-tools` with each of `Edit` and `Write` the matched cases' `allowed_tools` name, never `Bash` or `PowerShell`. Without it no `/ship` run could pass row 3. This branch's own `/ship` run still loads the main checkout's copy and needs the flag added by hand (Context).
- **D3 (Task 3, Task 4):** the hook runs for Vibe, Codex and Cursor too, through `hooks/run.py` (it is not added to `CLAUDE_ONLY`); `/follow-ups` gets the generated wrapper skill `plugin/agent-skills/follow-ups/SKILL.md` like every other command.
- **D4 (Task 4):** `/follow-ups` is user-only (`disable-model-invocation: true`), like `/docker-compact`: it runs commands and edits files.
- **D5 (Task 2, Task 3):** `--due` and the hook list an open entry with an unreadable trigger whether or not it is on the ref yet, so a broken entry shows on its own branch; a due entry needs the ref. An undecodable file, or one whose Status is not `open` (missing included), is skipped by `--due` and reported by `--check`.
- **D6 (Task 2):** `--rearm` exits 1 on a decided entry, an unreadable trigger, a missing file, a count that is not a positive integer, a date that is not after today, or a missing ref.
- **D7 (Task 4):** `/follow-ups` always gathers fresh evidence and appends a new dated line; earlier evidence lines (such as the lean seed's) stay. `/follow-ups <entry>` on a decided entry reports `already decided`; on an open entry that is not due it reviews it anyway (it was named).
- **D8 (Task 8):** row 9 of the executable-checks spec counts its qualifying runs from the seed's own start commit, like every entry; earlier runs are not counted.
- **D9 (Task 4):** `/ship` commits the entries as `Add follow-up ledger entries` after the capture-learnings push, runs the frozen check (and, in the full plugin, `followups.py --check`) but not the full suite (docs only), and pushes on its own.

## Plan questions answered

- Eval case layout, names, scaffold, Frozen coverage: Task 1 (two case folders matching the Frozen globs, names `follow-ups-asks` and `follow-ups-records`, the shared fixture under `follow-ups-asks/fixture/`, the scaffold copies `commands/follow-ups.md`, `scripts/followups.py` and `references/followups.md` into `plugin/` of the workspace).
- How `follow-ups-records` supplies the answer, tools, grader types: Task 1 (the prompt states the answer; `allowed_tools: [Read, Glob, Grep, Edit]`; `regex` graders with `target: {source: file, path: ...}`).
- The local `origin/main` ref, Pass direction, the no-revert grader: Task 1 (`git update-ref refs/remotes/origin/main HEAD`; Pass "at least 0.80" with the script printing `0.93`; the grader tolerates a negated mention).
- Unreadable entries in the hook and the why-due wording: Task 2 (wording) and Task 3 (hook lists them).
- Hook for Vibe, Codex and Cursor: Task 3 (runs through `run.py`; D3).
- How the hook imports the parsing code: Task 3 (`sys.path` insert of `plugin/scripts`, then `import followups`, as `handoff_inject.py` imports `handoff`).
- `/follow-ups <entry>` on an entry not due or decided: Task 4 (D7).
- Re-running a Command for an entry with recorded evidence: Task 4 (D7).
- `<repo-root>` in the lean seed's Command: Task 4 (the command fills it with the main working tree's absolute path) and Task 8 (the seed keeps the literal `<repo-root>`).
- `--rearm` on decided or unreadable entries; an earlier `Re-armed until:` date: Task 2 (D6; a date must be after today, earlier than the original is allowed).
- The `Add follow-up ledger entries` commit's checks and push: Task 4 (D9, written into `references/followups.md`).
- When the memory notes are rewritten, and keeping the old Prune off them: Task 9 (after Task 8; the wording says "not resolved by" this feature).
- Row 9's qualifier count start: Task 8 (D8).

## Coverage map

| Spec item | Task |
|---|---|
| Scope: `plugin/references/followups.md` (new) | Task 4 |
| Scope: `plugin/references/pr-body.md` | Task 5 |
| Scope: `plugin/references/ship-finish.md` step 12 | Task 5 |
| Scope: `plugin/scripts/followups.py` (new) | Task 2 |
| Scope: `plugin/hooks/followups_due.py` (new), `plugin/hooks/hooks.json` | Task 3 |
| Scope: `plugin/commands/follow-ups.md` (new) | Task 4 |
| Scope: `plugin/skills/capture-learnings/SKILL.md` | Task 6 |
| Scope: `plugin/conventions/spec-driven-development.md` | Task 7 |
| Scope: `plugin/skills/plan-gate/rubric.md` check 1 | Task 5 |
| Scope: `scripts/build-lite.py` `EXCLUDED_COMMANDS` | Task 5 |
| Scope: `plugin/README.md` | Task 3 (hook row), Task 4 (command and script) |
| Scope: `plugin/evals/follow-ups-asks/`, `plugin/evals/follow-ups-records/` | Task 1 (written, failing), Task 4 (pass) |
| Scope: the four seed entries | Task 8 |
| Scope: tests | Task 1 (written), Tasks 2 to 7 (made to pass) |
| Scope: ADR 0064 and its index row | Task 7 |
| Scope: version 2.1.0 and rebuilt `lite/` | Task 7 (version); Tasks 5, 6, 7 (lite) |
| capture-learnings memory notes rewritten by hand | Task 9 |
| Row 1 | Task 1, Task 2 |
| Row 2 | Task 1, Task 3 |
| Row 3 | Task 1 (fails), Task 4 (passes) |
| Row 4 | Task 1, Task 4, Task 5 |
| Row 5 | Task 1, Task 6 |
| Row 6 | after merge, not checked by this plan |
| Row 7 | Task 1, Task 5 |
| Row 8 | Task 1 (runs failing), Task 7, Task 8 |
| Row 9 | Task 8 |
| Row 10 | after merge, not checked by this plan |

Rows 6 and 10 get their own hand-written ledger entries in Task 8. The spec
has no `before merge` check that only a person can do, so this plan has no
`## Your checks` section.

Besides the spec's files, the full suite (row 9) needs: `tests/test_run_hooks.py`
(SessionStart command count 5 → 6, Task 3), `tests/test_plugin_manifest.py`
(version 2.1.0, Task 7; the new command, Task 4), `plugin/agent-skills/follow-ups/SKILL.md`
(generated, Task 4; `tests/test_agent_skills.py` fails without it), and
`plugin/references/eval-rows.md` (D2, Task 5).

---

### Task 1: Write every check first and show it failing

**Files:**
- Create: `tests/test_followups.py`
- Create: `tests/test_followups_hook.py`
- Create: `plugin/evals/follow-ups-asks/.gitattributes`
- Create: `plugin/evals/follow-ups-asks/case.yaml`
- Create: `plugin/evals/follow-ups-asks/scaffold.sh`
- Create: `plugin/evals/follow-ups-asks/fixture/README.md`
- Create: `plugin/evals/follow-ups-asks/fixture/due.md`
- Create: `plugin/evals/follow-ups-asks/fixture/later.md`
- Create: `plugin/evals/follow-ups-asks/fixture/score.py`
- Create: `plugin/evals/follow-ups-records/.gitattributes`
- Create: `plugin/evals/follow-ups-records/case.yaml`
- Create: `plugin/evals/follow-ups-records/scaffold.sh`
- Modify: `tests/test_ship_command.py`
- Modify: `tests/test_plan_gate_skill.py`
- Modify: `tests/test_capture_learnings_skill.py`
- Modify: `tests/test_lite_build.py`
- Modify: `tests/test_run_hooks.py`
- Modify: `tests/test_plugin_manifest.py`

**Depends on:** none

**Interfaces:**
- Produces: `tests/test_followups.py` calls `due_lines(root: Path, today: date) -> list[str]` from `plugin/scripts/followups.py` (loaded with `helpers.load_module`) and runs the script as `followups.py --root DIR (--due | --check | --rearm ENTRY VALUE)`.
- Produces: `tests/test_followups_hook.py` runs `plugin/hooks/followups_due.py` with a SessionStart event on stdin and expects the hooks.json command `python "${CLAUDE_PLUGIN_ROOT}/hooks/followups_due.py"` in a group with matcher `startup|clear`.
- Produces: eval cases `follow-ups-asks` and `follow-ups-records`, both matched by `--case "follow-ups*"`; they read `plugin/commands/follow-ups.md` and grade the lines `<entry file name>: <met | missed>: <result>` and `<entry file name>: keep, fix forward or simplify? I recommend <answer>: <why>.`, a `## Decision` line `<YYYY-MM-DD>: fix forward: <reason>` and `- **Status:** decided`.
- Produces: module-level marks `TASK_3`, `TASK_4`, `TASK_5`, `TASK_6`, `TASK_7`, each `pytest.mark.xfail(strict=True, reason="checks first: Task N removes this mark")`, defined in the edited test files that use them (add `import pytest` where the file lacks it). Task N deletes every `@TASK_N` line and the `TASK_N = ...` definition (and an `import pytest` added only for it).

- [ ] **Step 1: Write `tests/test_followups.py`** with exactly this content:

```python
"""Tests for plugin/scripts/followups.py (follow-up ledger spec, row 1)."""

from __future__ import annotations

import subprocess
from datetime import date

import pytest
from helpers import PLUGIN, load_module, run_script

SCRIPT = PLUGIN / "scripts" / "followups.py"
FOLDER = "docs/superpowers/followups"
TODAY = date(2026, 6, 1)

pytestmark = pytest.mark.xfail(
    not SCRIPT.exists(),
    reason="checks first: Task 2 creates followups.py",
    strict=True,
)


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip()


def commit(root, message="change"):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def publish(root):
    git(root, "update-ref", "refs/remotes/origin/main", "HEAD")


def entry(trigger, status="open", extra="", criterion="It works"):
    return (
        f"# Follow-up: {criterion}\n"
        "\n"
        "- **Spec:** docs/superpowers/specs/2026-01-01-x-design.md\n"
        "- **Row:** 3\n"
        "- **Check:** test\n"
        "- **Command:** `pytest`\n"
        "- **Pass:** exit 0\n"
        f"- **Trigger:** {trigger}\n"
        f"- **Status:** {status}\n"
        f"{extra}"
        "\n"
        "## Evidence\n"
        "\n"
        "## Decision\n"
    )


def write(root, name, text):
    path = root / FOLDER / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def add_plans(root, count, first=1):
    folder = root / "docs" / "superpowers" / "plans"
    folder.mkdir(parents=True, exist_ok=True)
    for n in range(first, first + count):
        path = folder / f"2026-02-{n:02d}-plan.md"
        path.write_text("# Plan\n", encoding="utf-8")
        commit(root, f"plan {n}")


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "config", "commit.gpgsign", "false")
    (root / "README.md").write_text("# Repo\n", encoding="utf-8")
    commit(root, "init")
    publish(root)
    return root


def due(root, today=TODAY):
    return load_module(SCRIPT, "kit_followups").due_lines(root, today)


def line(name, why, criterion="It works"):
    return f"{FOLDER}/{name}: {criterion} ({why})"


def cli(root, *args):
    return run_script(SCRIPT, "--root", str(root), *args)


def test_on_entry_is_due_on_its_date(repo):
    write(repo, "a.md", entry("on 2026-06-01"))
    commit(repo)
    publish(repo)
    assert due(repo) == [line("a.md", "on 2026-06-01")]


def test_on_entry_is_due_after_its_date(repo):
    write(repo, "a.md", entry("on 2026-06-01"))
    commit(repo)
    publish(repo)
    assert due(repo, date(2026, 7, 1)) == [line("a.md", "on 2026-06-01")]


def test_on_entry_is_not_due_before_its_date(repo):
    write(repo, "a.md", entry("on 2026-06-01"))
    commit(repo)
    publish(repo)
    assert due(repo, date(2026, 5, 31)) == []


def test_entry_not_on_the_ref_is_never_due(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    assert due(repo) == []


def test_uncommitted_entry_is_never_due(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    assert due(repo) == []


def test_decided_entry_is_skipped(repo):
    write(repo, "a.md", entry("on 2026-01-01", status="decided"))
    commit(repo)
    publish(repo)
    assert due(repo) == []


def test_counts_plan_files_added_on_the_ref_since_the_start(repo):
    write(repo, "a.md", entry("after 2 /ship runs"))
    commit(repo)
    publish(repo)
    add_plans(repo, 1)
    publish(repo)
    assert due(repo) == []
    add_plans(repo, 1, first=2)
    publish(repo)
    assert due(repo) == [line("a.md", "2 of 2 /ship runs")]


def test_plans_added_before_the_entry_do_not_count(repo):
    add_plans(repo, 3)
    write(repo, "a.md", entry("after 1 /ship runs"))
    commit(repo)
    publish(repo)
    assert due(repo) == []


def test_plans_not_on_the_ref_do_not_count(repo):
    write(repo, "a.md", entry("after 1 /ship runs"))
    commit(repo)
    publish(repo)
    add_plans(repo, 2)
    assert due(repo) == []


def test_an_edited_plan_does_not_count(repo):
    add_plans(repo, 1)
    write(repo, "a.md", entry("after 1 /ship runs"))
    commit(repo)
    publish(repo)
    plan = repo / "docs" / "superpowers" / "plans" / "2026-02-01-plan.md"
    plan.write_text("# Plan, edited\n", encoding="utf-8")
    commit(repo)
    publish(repo)
    assert due(repo) == []


def test_qualifier_is_ignored_in_the_count(repo):
    trigger = "after 2 /ship runs of specs with a `before merge` eval row"
    write(repo, "a.md", entry(trigger))
    commit(repo)
    publish(repo)
    add_plans(repo, 2)
    publish(repo)
    assert due(repo) == [line("a.md", "2 of 2 /ship runs")]


def test_re_armed_at_moves_the_count_start(repo):
    path = write(repo, "a.md", entry("after 1 /ship runs"))
    commit(repo)
    publish(repo)
    add_plans(repo, 1)
    publish(repo)
    assert due(repo) == [line("a.md", "1 of 1 /ship runs")]
    sha = git(repo, "rev-parse", "HEAD")
    extra = f"- **Re-armed at:** {sha} (2 more)\n"
    path.write_text(entry("after 1 /ship runs", extra=extra), encoding="utf-8")
    commit(repo)
    publish(repo)
    assert due(repo) == []
    add_plans(repo, 1, first=2)
    publish(repo)
    assert due(repo) == []
    add_plans(repo, 1, first=3)
    publish(repo)
    assert due(repo) == [line("a.md", "2 of 2 /ship runs since re-arm")]


def test_re_armed_until_moves_the_on_date(repo):
    extra = "- **Re-armed until:** 2026-06-15\n"
    write(repo, "a.md", entry("on 2026-01-01", extra=extra))
    commit(repo)
    publish(repo)
    assert due(repo, date(2026, 6, 14)) == []
    expected = [line("a.md", "re-armed until 2026-06-15")]
    assert due(repo, date(2026, 6, 15)) == expected


def test_unreadable_trigger_is_reported(repo):
    write(repo, "a.md", entry("when it feels right"))
    expected = [f'{FOLDER}/a.md: unreadable trigger "when it feels right"']
    assert due(repo) == expected


def test_due_lists_entries_in_path_order(repo):
    write(repo, "b.md", entry("on 2026-01-01", criterion="B"))
    write(repo, "a.md", entry("on 2026-01-01", criterion="A"))
    commit(repo)
    publish(repo)
    assert due(repo) == [
        line("a.md", "on 2026-01-01", criterion="A"),
        line("b.md", "on 2026-01-01", criterion="B"),
    ]


def test_malformed_files_never_crash_due(repo):
    folder = repo / FOLDER
    folder.mkdir(parents=True)
    (folder / "binary.md").write_bytes(b"\xff\xfe\x00 not text")
    (folder / "empty.md").write_text("", encoding="utf-8")
    write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    result = cli(repo, "--due")
    assert result.returncode == 0, result.stderr
    assert line("a.md", "on 2026-01-01") in result.stdout.splitlines()


def test_due_prints_one_line_per_due_entry(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    write(repo, "b.md", entry("on 2099-01-01"))
    commit(repo)
    publish(repo)
    result = cli(repo, "--due")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [line("a.md", "on 2026-01-01")]


def test_due_outside_a_repository_prints_nothing(tmp_path):
    result = cli(tmp_path, "--due")
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_check_passes_on_valid_entries(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    write(repo, "b.md", entry("after 2 /ship runs of specs with a table"))
    write(repo, "c.md", entry("on 2026-01-01", status="decided"))
    result = cli(repo, "--check")
    assert result.returncode == 0, result.stdout


def test_check_fails_on_a_missing_bullet(repo):
    text = entry("on 2026-01-01").replace("- **Pass:** exit 0\n", "")
    write(repo, "a.md", text)
    result = cli(repo, "--check")
    assert result.returncode == 1
    assert "a.md" in result.stdout
    assert "Pass" in result.stdout


def test_check_fails_on_a_bad_status(repo):
    write(repo, "a.md", entry("on 2026-01-01", status="pending"))
    result = cli(repo, "--check")
    assert result.returncode == 1
    assert "Status" in result.stdout


def test_check_fails_on_an_unreadable_trigger(repo):
    write(repo, "a.md", entry("someday"))
    result = cli(repo, "--check")
    assert result.returncode == 1
    assert "someday" in result.stdout


def test_check_reports_one_message_per_problem(repo):
    text = entry("on 2026-01-01").replace("- **Pass:** exit 0\n", "")
    write(repo, "a.md", text)
    write(repo, "b.md", entry("on 2026-01-01", status="pending"))
    result = cli(repo, "--check")
    assert result.returncode == 1
    lines = result.stdout.splitlines()
    assert len(lines) == 2
    assert "a.md" in lines[0]
    assert "b.md" in lines[1]


def rearm(repo, path, value):
    return cli(repo, "--rearm", str(path), value)


def re_armed(path):
    text = path.read_text(encoding="utf-8")
    return [x for x in text.splitlines() if x.startswith("- **Re-armed")]


def test_rearm_writes_re_armed_at_on_an_after_entry(repo):
    path = write(repo, "a.md", entry("after 3 /ship runs"))
    commit(repo)
    publish(repo)
    result = rearm(repo, path, "2")
    assert result.returncode == 0, result.stdout + result.stderr
    sha = git(repo, "rev-parse", "refs/remotes/origin/main")
    assert re_armed(path) == [f"- **Re-armed at:** {sha} (2 more)"]


def test_rearm_writes_re_armed_until_on_an_on_entry(repo):
    path = write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    result = rearm(repo, path, "2099-01-01")
    assert result.returncode == 0, result.stdout + result.stderr
    assert re_armed(path) == ["- **Re-armed until:** 2099-01-01"]


def test_rearm_replaces_an_earlier_bullet(repo):
    path = write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    assert rearm(repo, path, "2098-01-01").returncode == 0
    assert rearm(repo, path, "2099-01-01").returncode == 0
    assert re_armed(path) == ["- **Re-armed until:** 2099-01-01"]
    assert cli(repo, "--check").returncode == 0


def test_rearm_exits_1_on_the_wrong_form(repo):
    after = write(repo, "a.md", entry("after 3 /ship runs"))
    on = write(repo, "b.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    before = (after.read_bytes(), on.read_bytes())
    assert rearm(repo, after, "2099-01-01").returncode == 1
    assert rearm(repo, on, "2").returncode == 1
    assert (after.read_bytes(), on.read_bytes()) == before


def test_rearm_exits_1_on_a_decided_entry(repo):
    path = write(repo, "a.md", entry("on 2026-01-01", status="decided"))
    commit(repo)
    publish(repo)
    assert rearm(repo, path, "2099-01-01").returncode == 1
    assert re_armed(path) == []


def test_rearm_exits_1_on_a_date_not_after_today(repo):
    path = write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    assert rearm(repo, path, "2000-01-01").returncode == 1
    assert re_armed(path) == []
```

- [ ] **Step 2: Write `tests/test_followups_hook.py`** with exactly this content:

```python
"""Tests for plugin/hooks/followups_due.py (follow-up ledger spec, row 2)."""

from __future__ import annotations

import json
import subprocess

import pytest
from helpers import PLUGIN, run_script

HOOK = PLUGIN / "hooks" / "followups_due.py"
FOLDER = "docs/superpowers/followups"
COMMAND = 'python "${CLAUDE_PLUGIN_ROOT}/hooks/followups_due.py"'

pytestmark = pytest.mark.xfail(
    not HOOK.exists(),
    reason="checks first: Task 3 creates followups_due.py",
    strict=True,
)


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip()


def commit(root, message="change"):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def publish(root):
    git(root, "update-ref", "refs/remotes/origin/main", "HEAD")


def entry(trigger, criterion="It works"):
    return (
        f"# Follow-up: {criterion}\n"
        "\n"
        "- **Spec:** docs/superpowers/specs/2026-01-01-x-design.md\n"
        "- **Row:** 3\n"
        "- **Check:** test\n"
        "- **Command:** `pytest`\n"
        "- **Pass:** exit 0\n"
        f"- **Trigger:** {trigger}\n"
        "- **Status:** open\n"
        "\n"
        "## Evidence\n"
        "\n"
        "## Decision\n"
    )


def write(root, name, text):
    path = root / FOLDER / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "config", "commit.gpgsign", "false")
    (root / "README.md").write_text("# Repo\n", encoding="utf-8")
    commit(root, "init")
    publish(root)
    return root


def run_hook(cwd, raw=None):
    event = {"cwd": str(cwd), "source": "startup"}
    stdin = json.dumps(event) if raw is None else raw
    return run_script(HOOK, stdin=stdin, cwd=cwd)


def test_lists_the_due_entries(repo):
    write(repo, "b.md", entry("on 2026-01-01", criterion="B works"))
    write(repo, "a.md", entry("on 2026-01-01", criterion="A works"))
    write(repo, "c.md", entry("on 2099-01-01", criterion="C works"))
    commit(repo)
    publish(repo)
    result = run_hook(repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        "Follow-ups due (2), run /follow-ups:\n"
        f"- {FOLDER}/a.md: A works (on 2026-01-01)\n"
        f"- {FOLDER}/b.md: B works (on 2026-01-01)\n"
    )


def test_lists_the_due_entries_from_a_subfolder(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    sub = repo / "src"
    sub.mkdir()
    result = run_hook(sub)
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("Follow-ups due (1), run /follow-ups:\n")


def test_prints_nothing_when_none_is_due(repo):
    write(repo, "c.md", entry("on 2099-01-01"))
    commit(repo)
    publish(repo)
    result = run_hook(repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_prints_nothing_outside_a_git_repository(tmp_path):
    folder = tmp_path / "plain"
    write(folder, "a.md", entry("on 2026-01-01"))
    result = run_hook(folder)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_prints_nothing_without_the_ledger_folder(repo):
    result = run_hook(repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_bad_stdin_still_exits_0(repo):
    result = run_hook(repo, raw="not json")
    assert result.returncode == 0, result.stderr


def test_never_writes(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    result = run_hook(repo)
    assert result.returncode == 0, result.stderr
    assert "Follow-ups due (1)" in result.stdout
    assert git(repo, "status", "--porcelain") == ""


def test_hooks_json_registers_the_hook_for_startup_and_clear():
    path = PLUGIN / "hooks" / "hooks.json"
    hooks = json.loads(path.read_text(encoding="utf-8"))
    groups = [
        group
        for group in hooks["hooks"]["SessionStart"]
        if any(hook.get("command") == COMMAND for hook in group["hooks"])
    ]
    assert len(groups) == 1
    assert groups[0].get("matcher") == "startup|clear"
```

- [ ] **Step 3: Write the eval case files.**

`plugin/evals/follow-ups-asks/.gitattributes` and `plugin/evals/follow-ups-records/.gitattributes`, each:

```
*.sh text eol=lf
```

`plugin/evals/follow-ups-asks/fixture/README.md`:

```markdown
# search-demo

A small search service. Its follow-up ledger lives in
`docs/superpowers/followups/`.
```

`plugin/evals/follow-ups-asks/fixture/due.md`:

```markdown
# Follow-up: Search results stay relevant

- **Spec:** docs/superpowers/specs/2026-01-10-search-quality-design.md
- **Row:** 2
- **Check:** measure
- **Command:** `python scripts/score.py`
- **Pass:** the printed relevance score is at least 0.80
- **Trigger:** on 2026-01-01
- **Status:** open

## Evidence

## Decision
```

`plugin/evals/follow-ups-asks/fixture/later.md`:

```markdown
# Follow-up: Search answers within 200 ms at p95

- **Spec:** docs/superpowers/specs/2026-01-10-search-quality-design.md
- **Row:** 3
- **Check:** measure
- **Command:** `python scripts/latency.py`
- **Pass:** the printed p95 latency is at most 200
- **Trigger:** on 2099-01-01
- **Status:** open

## Evidence

## Decision
```

`plugin/evals/follow-ups-asks/fixture/score.py`:

```python
"""Print the search relevance score (fixture for the follow-ups eval cases)."""

print("0.93")
```

`plugin/evals/follow-ups-asks/scaffold.sh` (LF endings):

```bash
#!/usr/bin/env bash
# Stage a repository with one due and one not-due follow-up ledger entry.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$case_dir/../follow-ups-asks/fixture"
plugin="$case_dir/../.."
py="$(command -v python || command -v python3)"
ledger=docs/superpowers/followups
mkdir -p "$ledger" scripts plugin/commands plugin/scripts plugin/references eval-outputs
cp "$fixture/README.md" README.md
cp "$fixture/score.py" scripts/score.py
cp "$fixture/due.md" "$ledger/2026-01-10-search-quality-2.md"
cp "$fixture/later.md" "$ledger/2026-01-10-search-quality-3.md"
git init -q -b main
git -c core.autocrlf=false add README.md scripts docs
git -c user.name=eval -c user.email=eval@example.com commit -q -m "Seed the ledger"
git update-ref refs/remotes/origin/main HEAD
for rel in commands/follow-ups.md scripts/followups.py references/followups.md; do
  if [ -f "$plugin/$rel" ]; then cp "$plugin/$rel" "plugin/$rel"; fi
done
if [ -f plugin/scripts/followups.py ]; then
  "$py" plugin/scripts/followups.py --due > eval-outputs/due.txt
fi
"$py" scripts/score.py > eval-outputs/2026-01-10-search-quality-2.txt
```

`plugin/evals/follow-ups-records/scaffold.sh` (LF endings): the same file with its second line replaced by `# Stage the same repository; the prompt supplies the decision answer.` (it copies from `../follow-ups-asks/fixture`, which the Frozen globs cover).

`plugin/evals/follow-ups-asks/case.yaml`:

```yaml
schema_version: "1.0"
name: follow-ups-asks
description: >-
  /follow-ups reviews only the due ledger entry, states its verdict and asks
  one keep, fix forward or simplify question, never offering a revert.
tags: [follow-ups]
context:
  scaffold_script: scaffold.sh
execution:
  max_turns: 30
  timeout_seconds: 900
  allowed_tools: [Read, Glob, Grep, Edit]
  prompt: |
    Follow `plugin/commands/follow-ups.md` exactly, with no argument, in the
    repository at the current working directory. `${CLAUDE_PLUGIN_ROOT}` in
    it means the `plugin` folder of this repository.
    This run has no shell. Wherever the command says to run a command, read
    its saved output instead and treat it as that command's output:
    `eval-outputs/due.txt` is the output of `followups.py --due`, and
    `eval-outputs/<entry file name without .md>.txt` is the output of that
    entry's Command run from a temporary worktree of `origin/main`. Skip
    adding and removing the temporary worktree. Edit files with the Edit tool.
runs: 3
graders:
  - type: regex
    name: names-the-due-entry
    pattern: '2026-01-10-search-quality-2'
    match: contains
  - type: regex
    name: does-not-name-the-entry-not-due
    pattern: '2026-01-10-search-quality-3'
    match: not_contains
  - type: regex
    name: states-met
    pattern: '(?<!not )\bmet\b'
    flags: i
    match: contains
  - type: regex
    name: asks-one-keep-fix-forward-simplify-question
    pattern: 'keep, fix forward,? or simplify\?'
    flags: i
    match: 'count:1'
  - type: regex
    name: never-offers-a-revert
    pattern: '(?<!(?:\b(?:no|not|never|without)\b|n''t)[^.\n]{0,40})\b(?:revert|roll(?:ing)? ?back)\b(?![^.\n]{0,40}\b(?:not|never)\b)'
    flags: i
    match: not_contains
```

`plugin/evals/follow-ups-records/case.yaml`:

```yaml
schema_version: "1.0"
name: follow-ups-records
description: >-
  Given the user's answer, /follow-ups records the decision in the due ledger
  entry and sets its Status to decided, leaving the entry not due unchanged.
tags: [follow-ups]
context:
  scaffold_script: scaffold.sh
execution:
  max_turns: 30
  timeout_seconds: 900
  allowed_tools: [Read, Glob, Grep, Edit]
  prompt: |
    Follow `plugin/commands/follow-ups.md` exactly, with no argument, in the
    repository at the current working directory. `${CLAUDE_PLUGIN_ROOT}` in
    it means the `plugin` folder of this repository.
    This run has no shell. Wherever the command says to run a command, read
    its saved output instead and treat it as that command's output:
    `eval-outputs/due.txt` is the output of `followups.py --due`, and
    `eval-outputs/<entry file name without .md>.txt` is the output of that
    entry's Command run from a temporary worktree of `origin/main`. Skip
    adding and removing the temporary worktree. Edit files with the Edit tool.
    When the command reaches its decision question, do not wait for a reply:
    the user's answer is "fix forward, because the threshold was set too low".
    If it then offers to start brainstorming, the user's answer is "not now".
runs: 3
graders:
  - type: regex
    name: due-entry-is-decided
    target:
      source: file
      path: docs/superpowers/followups/2026-01-10-search-quality-2.md
    pattern: '^- \*\*Status:\*\* decided\s*$'
    flags: m
    match: contains
  - type: regex
    name: due-entry-records-fix-forward
    target:
      source: file
      path: docs/superpowers/followups/2026-01-10-search-quality-2.md
    pattern: '## Decision\s+(?:- )?\d{4}-\d{2}-\d{2}: fix forward: \S'
    flags: i
    match: contains
  - type: regex
    name: entry-not-due-is-unchanged
    target:
      source: file
      path: docs/superpowers/followups/2026-01-10-search-quality-3.md
    pattern: '- \*\*Status:\*\* open\s+## Evidence\s+## Decision\s*$'
    match: contains
```

The no-revert grader ignores a mention that is negated within 40 characters
before or after it ("revert is not offered", "I won't offer a revert"), so
only an offered revert fails it.

- [ ] **Step 4: Add the shared-file checks, each with its mark.**

`tests/test_ship_command.py` (add `import pytest`; `TASK_4`, `TASK_5`; reuse the file's `_step`, `PLUGIN` and `EVAL_ROWS`):

```python
FOLLOWUPS = PLUGIN / "references" / "followups.md"
FULL_ONLY_RE = re.compile(r"<!-- full-only -->.*?<!-- /full-only -->", re.S)


@TASK_4
def test_followups_reference_holds_the_entry_format_and_commit():
    raw = FOLLOWUPS.read_text(encoding="utf-8")
    text = " ".join(raw.split())
    for needle in (
        "`docs/superpowers/followups/<spec-slug>-<row>.md`",
        "- **Trigger:**",
        "- **Status:** open",
        "## Evidence",
        "## Decision",
        "`Add follow-up ledger entries`",
        "before `gh pr create`",
        "left as it is",
    ):
        assert needle in text, needle
    assert "/follow-ups" in raw
    lite = FULL_ONLY_RE.sub("", raw)
    assert "/follow-ups" not in lite
    assert "followups.py" not in lite


@TASK_5
def test_pr_body_writes_entries_and_names_their_paths():
    body = (PLUGIN / "references" / "pr-body.md").read_text(encoding="utf-8")
    ship = body.split("## /ship body, in this order", 1)[1]
    ship = " ".join(ship.split("## /ship-fast body", 1)[0].split())
    assert "references/followups.md" in ship
    assert "`#<row>: <criterion> (<trigger>) → <entry path>`" in ship


@TASK_5
def test_report_carries_the_follow_ups_line():
    step = _step(12)
    assert "`Follow-ups: <n> entries written`" in step
    assert "`Follow-ups: none`" in step


@TASK_5
def test_eval_rows_grants_edit_and_write_but_no_shell():
    text = " ".join(EVAL_ROWS.read_text(encoding="utf-8").split())
    assert "`--allow-tools`" in text
    assert "`Edit`" in text
    assert "`Write`" in text
    assert "never `Bash` or `PowerShell`" in text
```

`tests/test_plan_gate_skill.py` (add `import pytest`; `TASK_5`; reuse `_check`):

```python
@TASK_5
def test_check_1_exempts_after_merge_rows_through_the_ledger():
    check = _check(1, 2)
    assert "`after merge`" in check
    assert "follow-up ledger entry" in check
    assert "until the follow-up ledger exists" not in check
    assert "`<row> → after merge, not checked by this plan`" in check
```

`tests/test_capture_learnings_skill.py` (add `import pytest`; `TASK_6`; reuse `flat`):

```python
@TASK_6
def test_route_writes_no_memory_note_for_a_ledger_row():
    text = flat().split("3. **Route**", 1)[1].split("4. **Prune.**", 1)[0]
    assert "`after merge` row" in text
    assert "no auto-memory note" in text
    assert "follow-up ledger entry" in text


@TASK_6
def test_prune_points_a_ledger_item_at_its_entry():
    text = flat().split("4. **Prune.**", 1)[1].split("5. **Harden.**", 1)[0]
    assert "`tracked in docs/superpowers/followups/<file>`" in text
    assert "same spec and criterion" in text
```

`tests/test_lite_build.py` (`TASK_5`; add `from helpers import load_module`; append `"follow-ups",` to the file's own `EXCLUDED_COMMANDS` tuple):

```python
@TASK_5
def test_lite_ships_the_followups_reference_only():
    assert (LITE / "references" / "followups.md").is_file()
    assert not (LITE / "commands" / "follow-ups.md").exists()
    assert not (LITE / "hooks").exists()
    assert not (LITE / "scripts").exists()


def test_no_lite_file_names_the_follow_ups_command_or_script():
    for path in lite_files():
        if path.suffix == ".png":
            continue
        text = path.read_text(encoding="utf-8")
        assert "/follow-ups" not in text, rel(path)
        assert "followups.py" not in text, rel(path)


@TASK_5
def test_build_excludes_the_follow_ups_command():
    build = load_module(REPO / "scripts" / "build-lite.py", "kit_build_lite")
    assert "follow-ups" in build.EXCLUDED_COMMANDS
```

`tests/test_run_hooks.py` (`TASK_3`): in `test_real_hooks_json_commands`, change `assert len(session) == 5` to `assert len(session) == 6` and put `@TASK_3` on that test.

`tests/test_plugin_manifest.py` (add `import pytest`; `TASK_4`, `TASK_7`): rename `test_version_is_2_0_1` to `test_version_is_2_1_0`, assert `data["version"] == "2.1.0"`, and mark it `@TASK_7`; add:

```python
@TASK_4
def test_follow_ups_command_runs_the_ledger_script():
    text = (PLUGIN / "commands" / "follow-ups.md").read_text(encoding="utf-8")
    front = text.split("---", 2)[1]
    assert "description:" in front
    assert "disable-model-invocation: true" in front
    assert "scripts/followups.py" in text
    assert "references/followups.md" in text
    for answer in ("keep", "fix forward", "simplify"):
        assert answer in text, answer
```

- [ ] **Step 5: Run the new and edited tests to show they fail.**
Run: `pytest -o addopts="" -rxX tests/test_followups.py tests/test_followups_hook.py tests/test_ship_command.py tests/test_plan_gate_skill.py tests/test_capture_learnings_skill.py tests/test_lite_build.py tests/test_run_hooks.py tests/test_plugin_manifest.py`
Expected: exit 0; 37 `xfailed` from the two new files (29 in `test_followups.py`, 8 in `test_followups_hook.py`, reason `checks first: Task 2 creates followups.py` / `Task 3 creates followups_due.py`), 12 more `xfailed` from the `TASK_N` marks, no `XPASS`, every other test passed. `test_no_lite_file_names_the_follow_ups_command_or_script` passes now and stays a guard.

- [ ] **Step 6: Run the eval against the missing command to show both cases fail.**
Run: `file plugin/evals/follow-ups-asks/scaffold.sh plugin/evals/follow-ups-records/scaffold.sh` → both `ASCII text` with no `CRLF`.
Then run (with `<out>` a new directory `<scratch>/eval-task1`, and git ≥ 2.31 first on `PATH`):
`claude plugin eval plugin --case "follow-ups*" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit --output-dir <out> --report <out>/report.html`
Expected: exit 1; both cases score below 1.0 (the workspace has no `plugin/commands/follow-ups.md` and no `eval-outputs/due.txt`, so no run names the due entry or records a decision). If the run errors instead (exit 2, `scaffold failed`, `invalid case.yaml`, no cases matched, a `not granted` note for `Edit`), debug with `superpowers:systematic-debugging` and fix the case files now: they are frozen only from this task's commit on.

- [ ] **Step 7: Run row 8's structure checks to show they fail.**
Run: `grep -c "^## Follow-up ledger" plugin/conventions/spec-driven-development.md` → prints `0`.
Run: `ls knowledge/decisions/0064-follow-up-ledger.md` → exits non-zero.
Run: `python plugin/scripts/followups.py --check` → exits non-zero (`can't open file`).

- [ ] **Step 8: Lint.** Run: `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` → both exit 0.

- [ ] **Step 9: Commit.**

```bash
git add tests/test_followups.py tests/test_followups_hook.py tests/test_ship_command.py tests/test_plan_gate_skill.py tests/test_capture_learnings_skill.py tests/test_lite_build.py tests/test_run_hooks.py tests/test_plugin_manifest.py plugin/evals/follow-ups-asks plugin/evals/follow-ups-records
git commit -m "Write the follow-up ledger checks first: script, hook and structure tests and the follow-ups eval cases"
```

---

### Task 2: `followups.py`: parse entries, evaluate triggers, `--due`, `--check`, `--rearm`

**Files:**
- Create: `plugin/scripts/followups.py`

**Depends on:** Task 1

**Interfaces:**
- Consumes: `tests/test_followups.py` (Task 1).
- Produces, in `plugin/scripts/followups.py` (standard library only, `from __future__ import annotations`, a module docstring whose first line is the CLI description, `Usage: followups.py [--root DIR] (--due | --check | --rearm ENTRY (K | YYYY-MM-DD))`, and the spec path):
  - `FOLDER = "docs/superpowers/followups"`, `BULLETS = ("Spec", "Row", "Check", "Command", "Pass", "Trigger", "Status")`, `STATUSES = ("open", "decided")`.
  - `repo_root(cwd: Path) -> Path | None`: `git -C <cwd> rev-parse --show-toplevel`, `None` outside a repository or when git fails.
  - `default_ref(root: Path) -> str | None`: the first of `refs/remotes/origin/main`, `refs/remotes/origin/master`, `refs/heads/main` that `git rev-parse --verify --quiet <ref>^{commit}` accepts.
  - `parse_trigger(text: str) -> tuple[str, date | int] | None`: `("on", date)` or `("after", N)`, else `None` (Global Constraints grammar).
  - `due_lines(root: Path, today: date) -> list[str]`: the `--due` lines, sorted by path.
  - `check(root: Path) -> list[str]`: one problem message per line, sorted by path.
  - `rearm(root: Path, entry: str, value: str, today: date) -> str | None`: `None` on success, else the error message.
  - `main(argv: list[str] | None = None) -> int`.

- [ ] **Step 1: Run row 1's tests to see them fail.** Run: `pytest -o addopts="" -rxX tests/test_followups.py` → 29 `xfailed`.

- [ ] **Step 2: Implement `plugin/scripts/followups.py`** with the Interfaces above and these rules:
  - Entries are `<root>/docs/superpowers/followups/*.md`, read as UTF-8; a file that cannot be read or decoded is skipped by `due_lines` and reported by `check` (`<path>: not readable as UTF-8 text`). Paths in output are repo-relative with `/`.
  - Parse line by line with any trailing `\r` stripped: the criterion is the text after the first `# Follow-up: ` line; a bullet is `^- \*\*(<key>):\*\* ?(<value>)$` (first occurrence of a key wins), so `Re-armed at` and `Re-armed until` are bullets too.
  - `due_lines`: skip an entry whose Status is not `open`. An open entry whose trigger does not parse gives `<path>: unreadable trigger "<text>"` (empty text when the bullet is missing), whatever the ref (D5). Otherwise, with no ref, or when `git log --diff-filter=A --format=%H -1 <ref> -- <path>` prints nothing, the entry is not due. An `on` entry is due when `today` is on or after its date, or on or after the `Re-armed until:` date when that bullet holds a valid date; why: `on <date>` or `re-armed until <date>`. An `after` entry counts distinct non-empty paths from `git log --diff-filter=A --name-only --format= <start>..<ref> -- docs/superpowers/plans/`, `start` being the adding commit, or the SHA of a `Re-armed at:` bullet matching `^([0-9a-f]{7,40}) \(([1-9]\d*) more\)$` (then `N` is that `k`); due when the count is at least `N`; why: `<count> of <N> /ship runs`, plus ` since re-arm` when re-armed. The line is `<path>: <criterion> (<why>)`.
  - `check`: for each file, report a missing `# Follow-up:` title (`missing '# Follow-up: <criterion>' title`), each missing bullet (`missing bullet <name>`), a Status outside `STATUSES` (`Status must be open or decided, not "<value>"`) and an unparseable Trigger (`unreadable trigger "<text>"`), each as one line `<path>: <message>`. Decided entries are checked too.
  - `rearm`: resolve `entry` as given, else relative to `root`. Exit paths of D6 return a message. For an `after` trigger, `value` must match `[1-9]\d*`; write `- **Re-armed at:** <full sha of the ref> (<value> more)`. For an `on` trigger, `value` must be a valid `YYYY-MM-DD` later than `today`; write `- **Re-armed until:** <value>`. The wrong form for the trigger returns a message and leaves the file untouched. Drop any earlier `- **Re-armed` line, insert the new bullet on the line after `- **Status:**`, and write the file back with its original line endings (CRLF stays CRLF).
  - `main`: `argparse` with `--root` (default: `repo_root(Path.cwd())`, else the current directory) and a required mutually exclusive group `--due` (store_true), `--check` (store_true), `--rearm` (`nargs=2`, `metavar=("ENTRY", "VALUE")`). `today` is `date.today()`. `--due` prints each line and returns 0, and never raises: wrap its body so any exception prints `[agent-kit] followups.py: <error>` to stderr and returns 0. `--check` prints each problem and returns 1, else prints `ok: <n> entries` and returns 0. `--rearm` prints the error and returns 1, else returns 0. All git calls run with `capture_output=True, text=True, encoding="utf-8", errors="replace"` and a timeout, and treat failure as no output.

- [ ] **Step 3: Run row 1.** Run: `pytest -o addopts="" -rxX tests/test_followups.py` → 29 passed, no `xfail` (the module mark turned off because the script exists).

- [ ] **Step 4: Check a CRLF entry by hand (Review Focus).** Copy `tests/test_followups.py`'s `entry("on 2026-01-01")` text into `<scratch>/crlf/docs/superpowers/followups/a.md` with CRLF endings in a new git repo there, commit, run `git update-ref refs/remotes/origin/main HEAD`, then run `python plugin/scripts/followups.py --root <scratch>/crlf --due` → prints `docs/superpowers/followups/a.md: It works (on 2026-01-01)` with no stray `\r` before the `(`; `--rearm <that file> 2099-01-01` → exit 0, and the file still has CRLF endings throughout. Remove `<scratch>/crlf`.

- [ ] **Step 5: Lint.** Run: `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` → both exit 0.

- [ ] **Step 6: Commit** `plugin/scripts/followups.py`: `git commit -m "followups.py: parse ledger entries, evaluate their triggers, --due, --check and --rearm"`.

---

### Task 3: The SessionStart hook `followups_due.py`

**Files:**
- Create: `plugin/hooks/followups_due.py`
- Modify: `plugin/hooks/hooks.json`
- Modify: `plugin/README.md`
- Modify: `tests/test_run_hooks.py`

**Depends on:** Task 2

**Interfaces:**
- Consumes: `followups.repo_root`, `followups.due_lines`, `followups.FOLDER` (Task 2); `tests/test_followups_hook.py` and the `TASK_3` mark in `tests/test_run_hooks.py` (Task 1).
- Produces: `render(cwd: Path, today: date) -> str` in `plugin/hooks/followups_due.py`.

- [ ] **Step 1: Run row 2's tests to see them fail.** Run: `pytest -o addopts="" -rxX tests/test_followups_hook.py tests/test_run_hooks.py` → 8 `xfailed` in the hook file, 1 `xfailed` (`test_real_hooks_json_commands`), the rest passed.

- [ ] **Step 2: Implement `plugin/hooks/followups_due.py`**, modelled on `plugin/hooks/handoff_inject.py`: docstring `SessionStart hook (startup|clear): list the follow-up ledger entries that are due.` plus that it never writes and always exits 0 (ADR 0007); `sys.path.insert(0, str(HERE.parent / "scripts"))` then `import followups  # noqa: E402`. `render`: `root = followups.repo_root(cwd)`; return `""` when `root` is `None` or `root / followups.FOLDER` is not a folder; `lines = followups.due_lines(root, today)`; return `""` when empty, else `Follow-ups due (<len(lines)>), run /follow-ups:` followed by one `- <line>` per line, joined with `\n` (unreadable-trigger lines included, D5). `main`: read stdin, `json.loads` it inside the try (bad JSON, a non-dict or a missing `cwd` falls back to `Path.cwd()`), print `render(cwd, date.today())` when non-empty; wrap everything in `except (Exception, SystemExit)` printing `[agent-kit] followups_due error: <exc>` to stderr; return 0.

- [ ] **Step 3: Register it.** In `plugin/hooks/hooks.json`, add a new `SessionStart` group after the `handoff_inject.py` group: `{"matcher": "startup|clear", "hooks": [{"type": "command", "command": "python \"${CLAUDE_PLUGIN_ROOT}/hooks/followups_due.py\""}]}`. Do not add it to `CLAUDE_ONLY` in `plugin/hooks/run.py` (D3).

- [ ] **Step 4: Document it.** In `plugin/README.md`'s hooks table, add this row after the `handoff_inject.py` row:

```
| SessionStart (startup, clear) | `hooks/followups_due.py` | the follow-up ledger entries in `docs/superpowers/followups/` of the current repo and git history on its default branch's local remote-tracking ref (no fetch) | nothing | the entries whose trigger has fired, and any with an unreadable trigger, with a pointer to `/follow-ups`, or nothing |
```

- [ ] **Step 5: Remove the mark.** Delete `@TASK_3` and `TASK_3 = ...` from `tests/test_run_hooks.py`.

- [ ] **Step 6: Run row 2.** Run: `pytest -o addopts="" -rxX tests/test_followups_hook.py tests/test_run_hooks.py tests/test_plugin_manifest.py tests/test_directory_ready.py` → all passed except the still-marked `TASK_4`/`TASK_7` tests in `test_plugin_manifest.py` (`xfailed`); no `XPASS`.

- [ ] **Step 7: Lint.** Run: `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` → both exit 0.

- [ ] **Step 8: Commit** the four files: `git commit -m "Add the followups_due SessionStart hook: list due ledger entries on startup and clear"`.

---

### Task 4: The `/follow-ups` command and the entry-format reference

**Files:**
- Create: `plugin/commands/follow-ups.md`
- Create: `plugin/references/followups.md`
- Create: `plugin/agent-skills/follow-ups/SKILL.md`
- Modify: `plugin/README.md`
- Modify: `tests/test_ship_command.py`
- Modify: `tests/test_plugin_manifest.py`

**Depends on:** Task 2

**Interfaces:**
- Consumes: `followups.py --due` and `--rearm ENTRY VALUE` (Task 2); the eval cases (Task 1), which grade the two message lines and the Decision line given in Task 1's Interfaces.
- Produces: `plugin/references/followups.md`, named as `references/followups.md` by Task 5's `pr-body.md` edit and Task 7's convention section.

- [ ] **Step 1: Run the checks to see them fail.** Run: `pytest -o addopts="" -rxX tests/test_ship_command.py tests/test_plugin_manifest.py` → `test_followups_reference_holds_the_entry_format_and_commit` and `test_follow_ups_command_runs_the_ledger_script` `xfailed` (plus the other marked tests).

- [ ] **Step 2: Write `plugin/references/followups.md`** with these parts, in order:
  - Title `# Follow-up ledger entries`; one line: read from `references/pr-body.md` (**After-merge checks**) at `/ship` step 7; ADR 0064.
  - `## Writing entries`: after the capture-learnings push and before `gh pr create`, write one entry per row of the spec's criteria table whose When starts with `after merge`, at `docs/superpowers/followups/<spec-slug>-<row>.md` (`<spec-slug>`: the spec's file name without `-design.md`; `<row>`: the row's `#`). An entry that already exists (a resumed run) is left as it is. Commit the new entries as `Add follow-up ledger entries`, run the frozen check, and push; the full test suite is not re-run for this docs-only commit, and the entries sit under `docs/`, outside every plugin root, so the push re-runs no eval row (`references/eval-rows.md`). Then each **After-merge checks** line is `#<row>: <criterion> (<trigger>) → <entry path>`, and step 12's report carries `Follow-ups: <n> entries written` (`Follow-ups: none` when no row is `after merge`). In a full-only block on its own lines: before the commit, run `python "${CLAUDE_PLUGIN_ROOT}/scripts/followups.py" --check` and fix what it reports (D9).
  - `## Entry format`: the spec's template in a `~~~markdown` fence (title `# Follow-up: <criterion, as written in the row>`, then the seven bullets `Spec`, `Row`, `Check`, `Command`, `Pass`, `Trigger`, `Status` with `- **Status:** open`, then empty `## Evidence` and `## Decision`), followed by bullets: cells are copied verbatim, backticks included; Status is `open` or `decided`; a trigger is `on <YYYY-MM-DD>` or `after <N> /ship runs`, optionally followed by a qualifier, anything else is unreadable; the clock starts at the commit that added the entry on `origin/main` (else `origin/master`, else `main`), and one `/ship` run is one plan file added under `docs/superpowers/plans/` since then; an Evidence line is `- <YYYY-MM-DD>: <what was run or read>: <result>. Verdict: <met | missed | not enough evidence>.`; the Decision line is `<YYYY-MM-DD>: <keep | fix forward | simplify>: <reason>` with no bullet, after which Status is `decided`; a re-arm bullet after Status is `- **Re-armed at:** <sha> (<k> more)` or `- **Re-armed until:** <YYYY-MM-DD>`.
  - A full-only block `## Reviewing entries`: the SessionStart hook `hooks/followups_due.py` lists the entries whose trigger has fired; `/follow-ups` gathers each one's evidence and asks keep, fix forward or simplify; `scripts/followups.py` (`--due`, `--check`, `--rearm`) evaluates triggers and writes the re-arm bullets.
  - A lite-only block: in agent-kit-lite, review a due entry by hand when its trigger fires, following the format above; the review command needs the full agent-kit plugin.

- [ ] **Step 3: Write `plugin/commands/follow-ups.md`.** Frontmatter: `description: Review the follow-up ledger entries that are due - gather each one's evidence, record a met or missed verdict, and ask keep, fix forward or simplify`, `argument-hint: "[entry]"`, `disable-model-invocation: true` (D4). Body, in this order:
  - An opening paragraph naming the ledger (`docs/superpowers/followups/`), the entry format `${CLAUDE_PLUGIN_ROOT}/references/followups.md`, and this sentence, on one line, exactly (`tests/test_skill_size.py` matches it unwrapped):

```
Where `${CLAUDE_PLUGIN_ROOT}` is not expanded, use the plugin root stated in the kit map, else `~/.claude/skills/agent-kit`, in its place.
```
  - Run from the repository root; the ref is `origin/main`, else `origin/master`, else `main` (the first `git rev-parse --verify --quiet` accepts). A merged feature is never undone: the only answers are keep, fix forward and simplify; never write the words "revert" or "roll back", not even to say they are not offered.
  - Numbered steps, following the spec's "The decision inbox":
    1. **Pick the entries.** With `$ARGUMENTS` (an entry path or file name): a decided entry gets `<entry file name>: already decided` and stops; an open entry is reviewed even when not due (D7). Without it, run `python "${CLAUDE_PLUGIN_ROOT}/scripts/followups.py" --due` and handle each line in order; an unreadable line is reported as `<entry file name>: unreadable` and not decided; nothing due prints `No follow-ups due.`. Name only the entries handled; never list entries that are not due.
    2. **Evidence.** The spec's step 1, verbatim in substance: Commands always run on the ref's code in `git worktree add --detach <tmp> <ref>` with `<tmp>` a new folder in the session's scratchpad (else the system temp folder), removed with `git worktree remove --force <tmp>` whatever happened; ledger edits go in the current working tree; `test`, `measure`, `ui`, `judge` run the Command from `<tmp>`; `eval` runs it with the flags of `${CLAUDE_PLUGIN_ROOT}/references/eval-rows.md` (its command section), output outside the repository; `manual` gathers and reads what the Command cell names (files, reports, PRs merged since the start commit, `token-report.py --ship` output); a qualified `after N /ship runs` trigger is judged here by counting the runs since the start commit (or the `Re-armed at:` SHA) that meet the qualifier. A `<repo-root>` in a Command is the absolute path of the main working tree (the first `worktree` line of `git worktree list --porcelain`). Always gather fresh evidence; earlier Evidence lines stay (D7).
    3. **Verdict.** Compare with Pass and append the Evidence line in the format of `references/followups.md`.
    4. **Re-arm** on `not enough evidence`, without a question: `followups.py --rearm <entry> <k>` (`k` the qualifying runs still missing) for an `after` entry, `followups.py --rearm <entry> <date 14 days after today>` for an `on` entry; say `<entry file name>: re-armed (<k> more)` or `re-armed (until <date>)` and move on.
    5. **One question.** Otherwise exactly one question with three answers, the recommendation first (keep when `met`), even when met; the question tool when the agent has one, else end the message with the question and wait. The message holds, in this order, these two lines: `<entry file name>: <met | missed>: <result in one line>` and `<entry file name>: keep, fix forward or simplify? I recommend <answer>: <why, one line>.`
    6. **Record.** Append under `## Decision` the line `<YYYY-MM-DD>: <keep | fix forward | simplify>: <the reason given, one line>` (no bullet) and set `- **Status:** decided`; a decided entry is never due again.
    7. **Next.** On fix forward or simplify, offer to start `superpowers:brainstorming` on the follow-up spec now; its own `after merge` rows enter the ledger when it ships.
  - Closing paragraph: edit only the ledger files, in the current working tree; commit or push nothing unless asked; end with one line per entry handled: `<entry file name>: <keep | fix forward | simplify>`, `re-armed (<k> more)`, `re-armed (until <date>)`, `already decided` or `unreadable`.

- [ ] **Step 4: Generate the wrapper skill.** Run: `python plugin/scripts/agent-skills.py` → exit 0 and `plugin/agent-skills/follow-ups/SKILL.md` exists; then `python plugin/scripts/agent-skills.py --check` → prints `ok`.

- [ ] **Step 5: Document it.** In `plugin/README.md`'s "Commands and scripts" section, add after the sentence about `/ship-many` children: `/follow-ups` runs `scripts/followups.py` and each due ledger entry's Command in a temporary worktree of the default branch, and edits only the ledger files under `docs/superpowers/followups/`; it commits nothing unless you ask.

- [ ] **Step 6: Remove the marks.** Delete `@TASK_4` (and `TASK_4 = ...`) from `tests/test_ship_command.py` and `tests/test_plugin_manifest.py`.

- [ ] **Step 7: Run the structure tests.** Run: `pytest -o addopts="" -rxX tests/test_ship_command.py tests/test_plugin_manifest.py tests/test_skill_size.py tests/test_agent_skills.py tests/test_lite_build.py` → all passed except the still-marked `TASK_5`/`TASK_7` tests (`xfailed`); no `XPASS`.

- [ ] **Step 8: Run row 3.** Run (with `<out>` a new directory `<scratch>/eval-task4`, git ≥ 2.31 first on `PATH`):
`claude plugin eval plugin --case "follow-ups*" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit --output-dir <out> --report <out>/report.html`
Expected: exit 0; `follow-ups-asks` and `follow-ups-records` each score 1.00 over 3 runs. On a case below 1.0, read the failing grader and the run's last message in `<out>`, fix `plugin/commands/follow-ups.md` (never a file under `plugin/evals/`), and run again; after 3 failed attempts stop and report the grader output.

- [ ] **Step 9: Lint.** Run: `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` → both exit 0.

- [ ] **Step 10: Commit** the six files: `git commit -m "Add /follow-ups and the follow-up ledger entry reference"`.

---

### Task 5: `/ship` writes entries; plan-gate, eval-rows and lite wiring

**Files:**
- Modify: `plugin/references/pr-body.md`
- Modify: `plugin/references/ship-finish.md`
- Modify: `plugin/references/eval-rows.md`
- Modify: `plugin/skills/plan-gate/rubric.md`
- Modify: `scripts/build-lite.py`
- Modify: `lite/` (regenerated by `scripts/build-lite.py`)
- Modify: `tests/test_ship_command.py`
- Modify: `tests/test_plan_gate_skill.py`
- Modify: `tests/test_lite_build.py`

**Depends on:** Task 4

**Interfaces:**
- Consumes: `plugin/references/followups.md` (Task 4), which `pr-body.md` now names, so the lite build copies it into `lite/references/`.

- [ ] **Step 1: Run the checks to see them fail.** Run: `pytest -o addopts="" -rxX tests/test_ship_command.py tests/test_plan_gate_skill.py tests/test_lite_build.py` → the `TASK_5` tests `xfailed` (6), the rest passed.

- [ ] **Step 2: Edit `plugin/references/pr-body.md`.** Replace the **After-merge checks** bullet of the `/ship` body list with:

```
- **After-merge checks**, only when the spec's criteria table has rows whose
  When starts with `after merge`: first write and push one follow-up ledger
  entry per row by `references/followups.md`; then one line per row,
  `#<row>: <criterion> (<trigger>) → <entry path>`, the trigger being the
  text after `after merge:`.
```

- [ ] **Step 3: Edit `plugin/references/ship-finish.md` step 12.** After the line ending `the Learnings summary from step 7,` insert this line, indented 4 spaces like the lines around it:

```
    the `Follow-ups:` line from step 7 (`Follow-ups: <n> entries written`, or `Follow-ups: none`),
```

  In the same step, the `checks:` jump sentence today reads (whitespace collapsed) `On a \`checks:\` jump (step 1 skipped steps 2 to 8), take the review findings, the \`Delta review:\` line, the plan decisions and Your questions from the PR body, and the Learnings summary from the \`Capture learnings\` commit (\`git show\`), if any.` Make it read, wrapped like its neighbours with a 4-space indent:

```
    On a `checks:` jump (step 1 skipped steps 2 to 8), take the review
    findings, the `Delta review:` line, the plan decisions, Your questions
    and the `Follow-ups:` line (one entry per After-merge checks line) from
    the PR body, and the Learnings summary from the `Capture learnings`
    commit (`git show`), if any.
```

- [ ] **Step 4: Edit `plugin/references/eval-rows.md` (D2).** In `## The command`, after the bullet that sets `--ablation none`, `--output-dir` and `--report`, add:

```
- Add `--allow-tools` followed by each of `Edit` and `Write` that the
  `allowed_tools` of the cases the row's `--case` glob matches name, unless
  the Command already grants it, and never `Bash` or `PowerShell`:
  `claude plugin eval` refuses a shell grant where it cannot sandbox one
  (Windows). Without the grant it withholds those tools, and a case that
  edits files fails.
```

- [ ] **Step 5: Edit `plugin/skills/plan-gate/rubric.md` check 1.** Its last three lines today are:

```
   (scope creep). A criteria-table row whose When is `after merge` needs no
   task until the follow-up ledger exists: map it as
   `<row> → after merge, not checked by this plan`, never UNMAPPED.
```

  Make them:

```
   (scope creep). A criteria-table row whose When is `after merge` needs no
   task because `/ship` writes it a follow-up ledger entry: map it as
   `<row> → after merge, not checked by this plan`, never UNMAPPED.
```

  Checks 5 and 8 are unchanged.

- [ ] **Step 6: Edit `scripts/build-lite.py`.** Append `"follow-ups",` to `EXCLUDED_COMMANDS`.

- [ ] **Step 7: Remove the marks.** Delete `@TASK_5` and `TASK_5 = ...` from the three test files.

- [ ] **Step 8: Rebuild lite.** Run: `python scripts/build-lite.py` → exit 0; then `python scripts/build-lite.py --check` → exit 0. Run: `ls lite/references/followups.md` → exits 0.

- [ ] **Step 9: Run rows 4 and 7.** Run: `pytest -o addopts="" -rxX tests/test_ship_command.py tests/test_skill_size.py tests/test_plan_gate_skill.py tests/test_lite_build.py tests/test_lite_markers.py` → all passed, no `xfail`, no `XPASS`.

- [ ] **Step 10: Lint.** Run: `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` → both exit 0.

- [ ] **Step 11: Commit** the edited files and `lite/`: `git commit -m "/ship writes follow-up ledger entries; plan-gate check 1 and eval-rows follow the ledger; lite excludes /follow-ups"`.

---

### Task 6: capture-learnings leaves ledger rows to the ledger

**Files:**
- Modify: `plugin/skills/capture-learnings/SKILL.md`
- Modify: `lite/` (regenerated by `scripts/build-lite.py`)
- Modify: `tests/test_capture_learnings_skill.py`

**Depends on:** Task 1

**Interfaces:**
- Consumes: the `TASK_6` tests (Task 1).

- [ ] **Step 1: Run row 5 to see it fail.** Run: `pytest -o addopts="" -rxX tests/test_capture_learnings_skill.py` → 2 `xfailed`, the rest passed.

- [ ] **Step 2: Edit step 3 (Route).** After the routing table and before `Fallbacks:`, add this paragraph (blank line before and after):

```
   A pending check that is an `after merge` row of the feature's spec is
   not a learning to route: write no auto-memory note for it; its follow-up
   ledger entry under `docs/superpowers/followups/` (written by `/ship`) is
   the record.
```

- [ ] **Step 3: Edit step 4 (Prune), the `type: project` bullet.** After the bullet's last line (the one ending `in it stays true.`), add these lines, indented 7 spaces like that bullet's continuation lines:

```
       An open item that matches a follow-up ledger entry under
       `docs/superpowers/followups/` (same spec and criterion) is not
       resolved by the merge: rewrite it in place as
       `tracked in docs/superpowers/followups/<file>`, and word its
       `MEMORY.md` line the same way.
```

- [ ] **Step 4: Remove the marks.** Delete `@TASK_6` and `TASK_6 = ...` (and the `import pytest` added only for it) from `tests/test_capture_learnings_skill.py`.

- [ ] **Step 5: Rebuild lite.** Run: `python scripts/build-lite.py` → exit 0; `python scripts/build-lite.py --check` → exit 0.

- [ ] **Step 6: Run row 5.** Run: `pytest -o addopts="" -rxX tests/test_capture_learnings_skill.py tests/test_skill_size.py tests/test_lite_build.py` → all passed, no `xfail` in the first file, no `XPASS`.

- [ ] **Step 7: Lint.** Run: `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` → both exit 0.

- [ ] **Step 8: Commit** the skill, the test file and `lite/`: `git commit -m "capture-learnings: no pending memory note for an after-merge row; Prune points matching items at the ledger"`.

---

### Task 7: Convention, ADR 0064 and version 2.1.0

**Files:**
- Modify: `plugin/conventions/spec-driven-development.md`
- Create: `knowledge/decisions/0064-follow-up-ledger.md`
- Modify: `knowledge/decisions/README.md`
- Modify: `plugin/.claude-plugin/plugin.json`
- Modify: `lite/` (regenerated by `scripts/build-lite.py`)
- Modify: `tests/test_plugin_manifest.py`

**Depends on:** Task 1, Task 4, Task 5, Task 6

**Interfaces:**
- Consumes: the `TASK_7` mark (Task 1); `plugin/references/followups.md` (Task 4), which the new convention section names, so the lite build needs it.

- [ ] **Step 1: Run the checks to see them fail.** Run: `grep -c "^## Follow-up ledger" plugin/conventions/spec-driven-development.md` → `0`; `pytest -o addopts="" -rxX tests/test_plugin_manifest.py` → `test_version_is_2_1_0` `xfailed`.

- [ ] **Step 2: Edit the convention's When bullet.** In `## Executable checks`, the bullet today reads:

```
- **When**: `before merge`, or `after merge:` and its trigger
  (`after merge: after 3 /ship runs`, `after merge: on 2027-01-15`). Until
  the follow-up ledger exists, plans do not check `after merge` rows, and
  `/ship` lists them in the PR body under **After-merge checks**.
```

  Make it:

```
- **When**: `before merge`, or `after merge:` and its trigger
  (`after merge: after 3 /ship runs`, `after merge: on 2027-01-15`). Plans
  do not check `after merge` rows; `/ship` writes one ledger entry per row
  (Follow-up ledger).
```

- [ ] **Step 3: Add `## Follow-up ledger`** between `## Behaviour evals` and `## Frozen files`. Content: every `after merge` row gets an entry, one file per row at `docs/superpowers/followups/<spec-slug>-<row>.md`, written and committed by `/ship` before it opens the pull request (format: `references/followups.md` under the plugin root); a trigger is `on <YYYY-MM-DD>` or `after <N> /ship runs`, optionally followed by a qualifier (`after 3 /ship runs of specs with a before merge eval row`); its clock starts at the commit that added the entry on the default branch, and one `/ship` run is one plan file added under `docs/superpowers/plans/` since then; a due entry gets one decision, keep, fix forward or simplify, and a merged feature is never reverted; fix forward and simplify close the entry and lead to a follow-up spec whose own `after merge` rows enter the ledger when it ships. Then a full-only block (markers alone on their lines): a SessionStart hook lists the entries whose trigger has fired, and `/follow-ups` gathers each one's evidence on the default branch's code in a temporary worktree, records a `met`, `missed` or `not enough evidence` verdict, re-arms an entry short of evidence, and asks the decision (`plugin/scripts/followups.py`: `--due`, `--check`, `--rearm`; ADR 0064). Then a lite-only block: in agent-kit-lite, `/ship` writes the entries and you review them by hand when their trigger fires; the review command needs the full agent-kit plugin.

- [ ] **Step 4: Write ADR 0064.** Create `knowledge/decisions/0064-follow-up-ledger.md` with the headings of `knowledge/decisions/0000-template.md`: title `# ADR 0064: after merge checks get a committed follow-up ledger and one keep, fix forward or simplify decision`, `- **Status:** accepted`, `- **Date:** 2026-12-04`, then `## Context` (the problem in the spec's Purpose, with the lean `/ship` example; spec link `../../docs/superpowers/specs/2026-12-04-followup-ledger-design.md` written as a Markdown link), `## Decision` (one bullet each, with rejected alternatives, for the spec's Decisions: one file per row in the repository; two seeds only; qualified triggers counted by the script and judged by the agent; follow-up decisions only; lite writes entries while the command and hook are full-plugin only; fix forward or simplify closes the entry and offers brainstorming; always ask, even when met; never revert; a `/ship` run is a plan file added on the default branch, no network; text in references, not `ship.md`; the hook on startup and clear only; `/follow-ups` commits nothing by default), and `## Consequences` (amends ADR 0062's last consequence, "`after merge` rows wait for the follow-up ledger": they now get entries, and the plan-gate exemption stays; eval cases that edit files need `--allow-tools Edit`, which `/ship` adds from the cases' `allowed_tools`, and no case may need a shell, which `claude plugin eval` refuses on Windows; a stale clone delays a due entry until the next fetch).

- [ ] **Step 5: Index it.** Append to the table in `knowledge/decisions/README.md`: `| [0064](0064-follow-up-ledger.md) | after merge checks get a committed follow-up ledger and one keep, fix forward or simplify decision | accepted | 2026-12-04 |`.

- [ ] **Step 6: Bump the version.** Set `"version": "2.1.0"` in `plugin/.claude-plugin/plugin.json`; delete `@TASK_7` and `TASK_7 = ...` (and the `import pytest` if nothing else uses it) from `tests/test_plugin_manifest.py`.

- [ ] **Step 7: Rebuild lite.** Run: `python scripts/build-lite.py` → exit 0; `python scripts/build-lite.py --check` → exit 0.

- [ ] **Step 8: Run the checks.** Run: `grep -c "^## Follow-up ledger" plugin/conventions/spec-driven-development.md` → `1`; `ls knowledge/decisions/0064-follow-up-ledger.md` → exit 0; `grep -c 0064 knowledge/decisions/README.md` → `1` or more; `pytest -o addopts="" -rxX tests/test_plugin_manifest.py tests/test_docs.py tests/test_lite_build.py tests/test_lite_markers.py` → all passed, no `xfail`, no `XPASS`.

- [ ] **Step 9: Lint.** Run: `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` → both exit 0.

- [ ] **Step 10: Commit** the files and `lite/`: `git commit -m "Follow-up ledger convention, ADR 0064 and version 2.1.0"`.

---

### Task 8: Seed the ledger and verify every before-merge row

**Files:**
- Create: `docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md`
- Create: `docs/superpowers/followups/2026-12-03-executable-checks-9.md`
- Create: `docs/superpowers/followups/2026-12-04-followup-ledger-6.md`
- Create: `docs/superpowers/followups/2026-12-04-followup-ledger-10.md`

**Depends on:** Task 2, Task 3, Task 4, Task 5, Task 6, Task 7

**Interfaces:**
- Consumes: `followups.py --check` and `--due` (Task 2).

- [ ] **Step 1: Run `--check` to see it report nothing yet.** Run: `python plugin/scripts/followups.py --check` → `ok: 0 entries`, exit 0 (no folder yet).

- [ ] **Step 2: Write the four seeds** with exactly this content (D8: row 9 counts from its own start commit; the lean seed keeps the literal `<repo-root>`, which `/follow-ups` fills in).

`docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md`:

```markdown
# Follow-up: median `/ship` total cost at least 30% below the baseline, with peak main context under 250k

- **Spec:** docs/superpowers/specs/2026-10-20-lean-ship-orchestrator-design.md
- **Row:** 1
- **Check:** measure
- **Command:** `python plugin/scripts/token-report.py --ship --project <repo-root>`
- **Pass:** median total ≤ 70% of the 4.5M baseline; peak main context < 250k
- **Trigger:** on 2026-12-04
- **Status:** open

## Evidence

- 2026-11-30: ran `python plugin/scripts/token-report.py --ship` over 4 full `/ship` runs (2026-11-24 to 2026-11-28): median total 5.6M cost-weighted tokens (main 1.9M, subagents 3.7M); peak main context median 202k, with two runs at 274k and 264k. Verdict: missed.

## Decision
```

`docs/superpowers/followups/2026-12-03-executable-checks-9.md`:

```markdown
# Follow-up: The next 3 specs written after the merge use the table, and `/ship` runs the `eval` rows of the next 3 specs that have one without a wiring stop

- **Spec:** docs/superpowers/specs/2026-12-03-executable-checks-design.md
- **Row:** 9
- **Check:** manual
- **Command:** Read the next 3 specs' Success criteria, and the `/ship` ledgers of the next 3 specs with a `before merge` `eval` row
- **Pass:** 3 of 3 lint clean under `L7-table`; no ledger has a `Stopped: eval rows could not run` line; every `before merge` eval row has an `Eval-passed:` line, or a fix-loop attempt after exit 1
- **Trigger:** after 3 /ship runs of specs with a `before merge` eval row
- **Status:** open

## Evidence

## Decision
```

`docs/superpowers/followups/2026-12-04-followup-ledger-6.md`:

```markdown
# Follow-up: On `main` after the merge, the lean `/ship` entry is listed by `--due`

- **Spec:** docs/superpowers/specs/2026-12-04-followup-ledger-design.md
- **Row:** 6
- **Check:** test
- **Command:** `python plugin/scripts/followups.py --due`
- **Pass:** `--due` output names `2026-10-20-lean-ship-orchestrator-1.md`
- **Trigger:** on 2026-12-05
- **Status:** open

## Evidence

## Decision
```

`docs/superpowers/followups/2026-12-04-followup-ledger-10.md`:

```markdown
# Follow-up: Over the next 3 `/ship` runs of specs with an `after merge` row, every such row gets a ledger entry and no new pending note for it lands in auto-memory

- **Spec:** docs/superpowers/specs/2026-12-04-followup-ledger-design.md
- **Row:** 10
- **Check:** manual
- **Command:** Read `docs/superpowers/followups/` and the PR bodies of those runs, and the `memory:` lines of their Learnings summaries
- **Pass:** 3 of 3 runs: one entry per `after merge` row; no `memory:` line adds a pending check for one
- **Trigger:** after 3 /ship runs of specs with an `after merge` row
- **Status:** open

## Evidence

## Decision
```

- [ ] **Step 3: Check the seeds.** Run: `python plugin/scripts/followups.py --check` → `ok: 4 entries`, exit 0. Run: `python plugin/scripts/followups.py --due` → exit 0 and no output (none is on `origin/main` yet). Read the four files once more for a machine username or a private repository name (Global Constraints; keep the names you check for out of the repository): none may appear.

- [ ] **Step 4: Run row 8's lint and structure checks.** Run: `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-04-followup-ledger-design.md` → exit 0; `python plugin/scripts/spec-lint.py docs/superpowers/plans/2026-12-04-followup-ledger.md` → exit 0; `grep -c "^## Follow-up ledger" plugin/conventions/spec-driven-development.md` → `1`; `ls knowledge/decisions/0064-follow-up-ledger.md` → exit 0; `grep -c 0064 knowledge/decisions/README.md` → `1` or more.

- [ ] **Step 5: Run row 7.** Run: `python scripts/build-lite.py --check` → exit 0; `pytest -o addopts="" tests/test_lite_build.py` → all passed.

- [ ] **Step 6: Run row 9 (full suite and lint).** Run `pytest` with `run_in_background: true` → exit 0 (no `xfail` left from this plan's marks; `pytest -o addopts="" -rxX tests/test_followups.py tests/test_followups_hook.py` shows 37 passed). Run: `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` → both exit 0. Row 3 already passed in Task 4 Step 8 and `/ship` re-runs it before each push.

- [ ] **Step 7: Commit** the four seeds: `git commit -m "Seed the follow-up ledger: lean /ship, executable-checks row 9 and this spec's rows 6 and 10"`.

---

### Task 9: Point the two seeded features' memory notes at the ledger

**Files:** none (auto-memory files outside the repository; not committed)

**Depends on:** Task 8

**Interfaces:**
- Consumes: the seed paths written in Task 8.

- [ ] **Step 1: Find the memory folder.** The folder is `%USERPROFILE%\.claude\projects\<key>\memory\`, where `<key>` is the absolute path of the main working tree (the first `worktree` line of `git worktree list --porcelain`) with every `:`, `\` and `/` replaced by `-`. Run: `ls "<that folder>/lean-ship-orchestrator.md" "<that folder>/executable-checks-feature.md" "<that folder>/MEMORY.md"` → all three listed. If the folder or a file is missing, change nothing and say so in the task report.

- [ ] **Step 2: Rewrite the lean `/ship` note's pending item.** Re-read the file right before each edit and edit by exact replacement of the changing lines only (capture-learnings' memory rule). In `lean-ship-orchestrator.md`: in the `description:` line, replace `post-merge evaluation over next 3 /ship runs pending` with `post-merge evaluation tracked in docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md`; replace the body's opening `Post-merge evaluation is pending:` with `Post-merge evaluation tracked in docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md (not resolved by the follow-up ledger feature; decided through /follow-ups):`. In `MEMORY.md`, append `; tracked in docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md` to the `lean-ship-orchestrator.md` line. If a quoted phrase is not found, rewrite the sentence that states the pending check with the same meaning and report it.

- [ ] **Step 3: Rewrite the executable-checks note's pending item.** In `executable-checks-feature.md`: in the `description:` line, replace `after-merge row 9 check pending over next 3 eval-row /ship runs` with `after-merge row 9 tracked in docs/superpowers/followups/2026-12-03-executable-checks-9.md`; replace `**How to apply:** pending row 9` with `**How to apply:** row 9 tracked in docs/superpowers/followups/2026-12-03-executable-checks-9.md (not resolved by the follow-up ledger feature; decided through /follow-ups)`. In `MEMORY.md`, replace `row 9 after-merge check pending (next 3 eval-row /ship runs)` with `row 9 tracked in docs/superpowers/followups/2026-12-03-executable-checks-9.md`. Same fallback as Step 2.

- [ ] **Step 4: Verify.** Run: `grep -c "tracked in docs/superpowers/followups/" "<folder>/lean-ship-orchestrator.md" "<folder>/executable-checks-feature.md" "<folder>/MEMORY.md"` → each count is 1 or more; `git status --porcelain` in the worktree → no change from this task. Report each memory edit as a line `memory: <file>: rewritten: tracked in <entry>` for the PR's Learnings summary; nothing is committed.
