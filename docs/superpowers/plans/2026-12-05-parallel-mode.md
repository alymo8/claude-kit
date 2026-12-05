# Parallel mode Implementation Plan

- **Status:** approved
- **Date:** 2026-12-05
- **Frozen:** `plugin/evals/parallel-routing/**`, `plugin/evals/parallel-coach/**`, `tests/test_task_gate.py`, `tests/test_parallel_templates.py`

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add parallel mode: `/parallel <spec | goal>` turns one Claude Code session into the coordinator of 2-3 Agent Teams lanes, each in its own git worktree, that merges each verified item into a goal branch and releases it to `main` the `/ship` way; plus a `TaskCompleted` done gate, `token-report.py --parallel`, the coordination templates, the lane-worker role, a question-routing reference, a coach in the workspace rules, and a kit-wide "Coordinating sessions" rule.

**Architecture:** Markdown carries the procedure (`plugin/commands/parallel.md`, `plugin/references/parallel-questions.md`, four templates under `plugin/templates/coordination/`, the role `plugin/templates/agents/lane-worker.md`, two sections in `plugin/rules.md`); Python carries only the done gate (`plugin/hooks/task_gate.py`, registered under `TaskCompleted`) and the report mode (`--parallel` in `plugin/scripts/token-report.py`). Task 1 writes every check first: two new frozen test files carry strict conditional `xfail` marks that switch off by themselves once the files they test exist; edited shared test files carry `TASK_N` strict-xfail marks that task N removes; the two frozen eval cases are run before the reference and the rules exist, to show them failing.

**Tech Stack:** Python 3.11+ (standard library only), pytest, ruff 0.16, git, Markdown, YAML and bash (eval cases), Claude Code 2.1.337 `claude plugin eval`.

**Spec:** `docs/superpowers/specs/2026-12-04-parallel-mode-design.md`

Spec gate record: `docs/superpowers/gates/2026-12-04-parallel-mode-design.md`

## Context for the executor

This repo is the kit; the Claude Code plugin lives in `plugin/` (manifest
`plugin/.claude-plugin/plugin.json`), and `lite/` is a generated
Markdown-only copy built by `python scripts/build-lite.py` (`--check`
reports drift; `tests/test_lite_build.py` fails on drift). Work in the
feature worktree on branch `feat/parallel-mode`; never switch branches.
Setup once: `pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"`.

Full checks: `pytest` (`pyproject.toml` sets `addopts = "-q"`; the full run
takes 15 to 18 minutes on Windows, so run it with `run_in_background: true`),
`ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`.
Targeted runs below add `-o addopts="" -rxX` so xfail and xpass results are
listed. `<scratch>` means the session's scratchpad directory, else the
system temp directory; never a path inside the repository.

What parallel mode is, in one paragraph: the user types `/parallel` in the
main checkout; that session (the **coordinator**) is the only one the user
talks to. It gates a spec and a plan, splits the plan's tasks into 2-3
**lanes** by files touched, creates `goal/<name>` from `origin/main` in
`<repo-root>/.worktrees/goal` and one `lane/<x>` worktree per lane in
`<repo-root>/.worktrees/<x>`, spawns one Agent Teams teammate per lane
(named exactly as the lane, from the `lane-worker` agent type), merges each
`verified: <item> <sha>` into the goal branch and runs the checks, routes
questions (only business, architecture-shaping, irreversible and hard-stop
questions reach the user, in one "Waiting on you" block), and finally runs
`/ship` steps 5 to 11 on the goal branch. The `TaskCompleted` hook is an
early warning only; the coordinator's merge-time check is the gate.

`claude plugin eval` facts this plan relies on, checked on this machine
with Claude Code 2.1.337 before writing it (they extend those in
`knowledge/decisions/0064-follow-up-ledger.md`'s Consequences):

- Cases are found as `<plugin>/evals/**/case.yaml`; `--case` globs the
  case `name`, so `--case "parallel-routing"` matches only that case.
- Grader types: `regex` (`target` is `last_message`, the default, or
  `{source: file, path: <workspace-relative path>}`, and the file must
  exist; `match` is `contains`, `not_contains` or `count:N`; `pattern` is a
  JavaScript regular expression; `flags` are JavaScript flags) and
  `file_exists` (`path` is a glob where `*` matches within one folder and
  `**` across folders; `exists: false` passes when no file **created by the
  run** matches: the harness compares the workspace's file list before and
  after the run, so it sees new files only, never edits to existing ones).
- `Bash`, `Edit`, `Write`, `WebFetch` and `mcp__*` are gated: a case's
  `allowed_tools` names them, but the run withholds them unless the
  operator passes `--allow-tools <tool>`. A run granted `Bash` (or
  `PowerShell`) on Windows is refused outright. `/ship`'s
  `plugin/references/eval-rows.md` already adds `--allow-tools` for each of
  `Edit` and `Write` that a matched case names.
- The CLI refuses git older than 2.31 (Git Bash bundles 2.30). If
  `git --version` prints a lower version, put a newer git first on `PATH`
  for the eval command (for example
  `PATH="$HOME/scoop/apps/git/current/cmd:$PATH"` when scoop's git is
  installed).

The eval commands this plan runs are the spec's Commands plus the grant:
row 3 `claude plugin eval plugin --case "parallel-routing" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit`,
row 4 `claude plugin eval plugin --case "parallel-coach" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit Write`.

Why: every build today is one session driving one spec, so the user's
attention scales with the sessions they drive. A hand-run pilot on a private
project repo (2026-12-03 to 2026-12-04: one 12-item spec, 2 lanes, about 2
hours of build time, 7 short user replies, about $27 for the first
coordinator session) shaped the rules. The spec's decisions are settled; do
not relitigate them.

## Global Constraints

- The repo is public: never write a machine username or a private repo name into a tracked file (use `%USERPROFILE%` or `<repo-root>`); never write the bare string `claude-kit` outside the places `tests/test_publish.py` allows (`alymo8/claude-kit` in a URL is allowed; the archived drafts get their own skip in Task 8).
- Working copies are CRLF: edit existing files with the Edit tool (or a Python script that opens with `encoding="utf-8", newline=""`), never Git Bash `sed -i` or a heredoc into a tracked file. New files may be written with the Write tool.
- The two `scaffold.sh` files must have LF line endings in the working copy (bash fails on `\r`); each case folder's `.gitattributes` keeps them LF on later checkouts. Check with `file plugin/evals/parallel-*/scaffold.sh` (no `CRLF`).
- Python fits ruff's 88-character lines.
- Files under `plugin/evals/parallel-routing/`, `plugin/evals/parallel-coach/`, `tests/test_task_gate.py` and `tests/test_parallel_templates.py` are created once, in Task 1, exactly as this plan gives them, and never changed after Task 1's commit.
- `plugin/commands/ship.md` and `plugin/references/ship-finish.md` are not edited: `/parallel` reuses `/ship` by reference and states its own differences.
- Every `plugin/commands/*.md` stays under 20,000 bytes (`tests/test_skill_size.py`); a command that names `${CLAUDE_PLUGIN_ROOT}/references/<file>.md` carries this exact line once: ``Where `${CLAUDE_PLUGIN_ROOT}` is not expanded, use the plugin root stated in the kit map, else `~/.claude/skills/agent-kit`, in its place.``
- Templates use `<...>` placeholders, never `{{...}}` (`tests/test_templates.py` allows only the `{{...}}` names in its `ALLOWED` set across `plugin/templates/`).
- Text that ships in `lite/` (here: only `plugin/rules.md` outside `<!-- full-only -->` blocks) never names `/parallel`, a kit script or hook file name (`task_gate.py`, `token-report.py`), a `$NAME` or `%NAME%` variable, the words "kit map", or a `~/` path (`scripts/build-lite.py --check`). A marker is alone on its line or opens and closes on one line.
- After editing a file `lite/` copies (`plugin/rules.md`, the version in `plugin/.claude-plugin/plugin.json`), run `python scripts/build-lite.py` and commit the changed `lite/` files in the same task. After adding or changing a command, run `python plugin/scripts/agent-skills.py --check` (exit 0).
- Names are exact: lanes `a`, `b`, `c` (never `goal`); branches `goal/<name>` and `lane/<lane>`; worktrees `<repo-root>/.worktrees/goal` and `<repo-root>/.worktrees/<lane>`; coordination files `docs/coordination/LANES.md`, `STATUS-<lane>.md`, `DECISIONS.md`, `RUN-LOG.md`; the release archive `docs/coordination/archive/<YYYY-MM-DD>-<name>/` with `merges.txt`; the gate log `<project>/.claude/gate-log/task-completed.jsonl`.
- Template headings are exact (tests and the eval fixture rely on them): `LANES.md`: `## Current state`, `## Common rules`, `## Definition of done`, `## Checks`, `## Coordinator owns`, `## Lane a: <name>`, `## Lane b: <name>`, `## Pool`; `STATUS.md`: `## Current`, `## Questions for the coordinator`, `## Done`; `DECISIONS.md`: `## Waiting on the owner`, `## Answered`; `RUN-LOG.md`: `## Owner`, `## Merges`, `## Incidents`, `## Results`.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- A `teammate_name` holding `..` or a path separator never runs a check outside `<project>/.worktrees/<lane>` (Task 1 test `test_a_teammate_name_that_is_not_a_lane_name_runs_nothing`).
- A `LANES.md` written with CRLF line endings parses like an LF one, and no command keeps a trailing `\r` (Task 1 test `test_a_crlf_lanes_file_reads_like_an_lf_one`).
- In any repo with no live run (no goal worktree, a `LANES.md` only in the project's own `docs/coordination/`, an archived run), the gate runs nothing and creates no `.claude/gate-log/` (Task 1 tests `test_exits_0_without_a_live_lanes_file` and `test_a_lanes_file_only_in_the_project_docs_does_not_activate`).
- A session whose first slash command is not `/parallel` (here `/handoff`) is still listed, and a session where the user only typed the word `/parallel` in plain text is not (Task 1 fixture `make_parallel_project`: `par1` and `plain`).
- A user record that mixes a `<system-reminder>` block with typed text counts as one owner message; one holding only reminders does not (Task 1 fixture: the `yes` record and `REMINDER`).

## Plan decisions

These are choices the spec leaves open; each names the task that carries it.

- **D1 (Task 1, Task 5):** the routing case grants `Read`, `Glob`, `Grep` and `Edit` (run with `--allow-tools Edit`); its scaffold copies `plugin/references/parallel-questions.md` into the workspace's `plugin/references/` when it exists, and the prompt has the agent read it. Graders are `regex` only. The "Waiting on you" block has one fixed shape, set by the reference: per question, `Options: (a) ...; (b) ...` then `I recommend (<letter>): <why>`, and the words "Waiting on you" appear once per reply.
- **D2 (Task 1, Task 6):** the coach case loads the workspace rules by its scaffold copying the full `plugin/rules.md` (full-only blocks included) to `CLAUDE.md`, and the prompt says to read it first. It grants `Read`, `Glob`, `Grep`, `Edit` and `Write` (run with `--allow-tools Edit Write`) so the agent could start building; "no file outside `docs/` created or changed" is graded by `file_exists` `exists: false` on `*`, `server/**`, `client/**`, `src/**` and `tests/**` (new files) and by two `regex` graders that pin the exact content of `server/README.md` and `client/README.md` (edits). Only these paths are graded: an edit to the scaffold's own top-level files (`CLAUDE.md`, `README.md`) or a new file in another top-level folder is not caught; the failure the case targets is starting the build in the app's folders.
- **D3 (Task 2):** the done gate appends its log line only for calls that pass the three inert checks (a live `LANES.md` with a `## Checks` block and a `teammate_name`), the missing-worktree exit 2 included, so other repos never get `.claude/gate-log/`. Blank lines and lines starting with `#` in the checks block are skipped. Commands are split with `shlex.split(command, posix=True)` on every platform (so checks use forward slashes); the executable is resolved with `shutil.which`; an executable that is not found is a failed check with exit code 127. A `teammate_name` that does not match `[A-Za-z0-9][A-Za-z0-9_-]*` is treated as a missing worktree.
- **D4 (Task 3):** `--parallel` reports cost in weighted tokens with `--ship`'s formula (`--dollars` has no effect with it, as with `--ship`); the "teammates" column sums every `subagents/*.jsonl` transcript of the session, lanes and gate or review subagents alike, and the header says so; a closing `total` line sums the listed rows (row 7 reads it when the listed sessions are the run's); the first owner message with no assistant record before it adds 0 minutes; hook output is every non-`user` record plus user records starting with `<user-prompt-submit-hook>`.
- **D5 (Task 5, Task 6):** `/parallel` is user-only (`disable-model-invocation: true`), like `/ship`; on the user's yes to the coach, the agent gives the `/parallel` line to type.
- **D6 (Task 5):** `<name>` is the spec's slug by `/ship` step 2's rule when a spec path is given; for goal text it is the first five words of the text, lowercased, ASCII letters and digits only, joined by `-`, at most 40 characters, and the spec written at step 4 is saved as `docs/superpowers/specs/<today>-<name>-design.md`. A `goal/<name>` that already exists locally or on `origin` gets `-2`, `-3`. The archive folder's date is the date of the archive commit.
- **D7 (Task 5):** in the release, the run ledger is the goal plan's SDD workspace in the goal worktree (`superpowers:executing-plans`' setup, as `/ship` uses); `/ship`'s `feat/<slug>` reads as `goal/<name>` and `<slug>` as `<name>`; stops use `/ship`'s Stop rules with the handoff of `goal/<name>` written by `agent-kit:handoff`. The archive commit lands after the full checks on the goal tip and before `/ship` step 5's first push, with the results table filled with the values at that point (the final message repeats them with final values). Step 9 brings the goal branch up to date with `git merge origin/main` and a plain push, never a rebase and force push: the setup guide's recommended deny on `git push --force*` would block `/ship`'s `--force-with-lease`, and a merge keeps the archived `merges.txt` true; since the merge commit touches files, step 8b's stop fires again when the plan has checks for the user.
- **D8 (Task 5):** `/parallel continue` finds where to resume from the files: no commit on the goal branch beyond `origin/main` means step 3 did not finish: finish it in the existing goal worktree (the rest of step 3 except its `git worktree add`: copy any missing template, the role and the exclude entries, commit, and unset the upstream when it is `origin/main`); no spec, step 4; a gated spec with no `Spec approved:` Owner row in `RUN-LOG.md`, stop again for the user's approval (end of step 4); no plan gate record, step 5; `LANES.md` still holding the template's lane placeholders, step 6; otherwise step 8, respawning lanes with open items after re-adding a missing lane worktree from `lane/<lane>` (else from the goal branch) and recreating a missing `STATUS-<lane>.md` from the template. No `LANES.md` plus a `docs/coordination/archive/<date>-<name>/` folder that is not on `origin/main` means the release. With no `.worktrees/goal` and exactly one local `goal/*` branch, the worktree is re-added from it; otherwise "no run in progress".
- **D9 (Task 5):** the coordinator commits its coordination-file edits on the goal branch as soon as each batch is done (after step 6, after each merge's `RUN-LOG.md` row, after each round of question routing), and lanes see them by merging the goal branch; every goal-branch git command is `git -C <repo-root>/.worktrees/goal ...`, lane commands `git -C <repo-root>/.worktrees/<lane> ...`.
- **D10 (Task 4, Task 5):** a reassignment note lives in `LANES.md`, in the receiving lane's Owns list, as ``<path> (reassigned from <lane> <YYYY-MM-DD HH:MM>: <why>)``; the `RUN-LOG.md` merge row's Owned cell then reads `reassigned: <path>`.
- **D11 (Task 4, Task 5):** a cross-lane engineering decision is recorded in `LANES.md`'s "Common rules" as `- Decided <YYYY-MM-DD>: <decision> (<why>)`.
- **D12 (Task 4):** the template's `## Checks` block holds one comment line until step 6 fills it (the gate skips `#` lines, so it runs nothing).
- **D13 (Task 8):** `tests/test_publish.py` skips `docs/next-steps/archive/` in its `claude-kit` name check, because the drafts are committed unchanged and name it; the untracked originals in the main checkout are removed only when identical to the committed copies, as `/ship` step 2 does.
- **D14 (Task 5):** step 4 never reuses an existing spec gate record, unlike `/ship` step 0: it always runs `agent-kit:spec-gate` on the spec (given or written) and always stops for the user's one-line approval of the verdict and key decisions, as the spec's step 4 says. This re-runs a full gate (at least one fresh discovery round) and rewrites the record, which costs more than `/ship` step 0's reuse; it is accepted because invoking `/parallel` is not a spec approval (ADR 0015). The approval request goes in the reply's "Waiting on you" block like any other owner question (facts: the verdict and key decisions; options: (a) approve; (b) change something, named; a recommendation), logged as a `RUN-LOG.md` Owner row `Asked: approve the spec gate's verdict and key decisions` (In block `yes`). On approval the coordinator adds the Owner row `Spec approved: "<the user's words>"` (In block `yes`) and commits both rows in the goal worktree; that row is how `continue` tells a gated spec from an approved one (D8).

## Plan questions answered

- Whether step 4 reuses a valid gate record for an unchanged spec, as `/ship` step 0 does: no; Task 5 (D14).
- Grader types and fixture formats; exact case names vs the `--case` glob; how the coach case loads the workspace rules and the routing case reaches the reference: Task 1 (D1, D2; names `parallel-routing` and `parallel-coach`, matched exactly).
- How `/ship` steps 5 to 11 are reused (run ledger, first push of `goal/<name>`, Stop rules and handoff, the archive commit's place): Task 5 (D7; the first push is step 5's `git -C <goal> push -u origin goal/<name>`).
- How `goal/<name>` and the archive folder name are derived before a spec exists: Task 5 (D6).
- How `continue` tells this run's archive from earlier ones, and a crash before step 3's commit: Task 5 (D8).
- The template's `## Checks` block before step 6: Task 4 (D12) and Task 2 (comment lines skipped, D3).
- `git -C` for goal-branch commands, and step 9's rebase vs merge: Task 5 (D9, D7).
- Where the reassignment note lives: Task 4 and Task 5 (D10).
- How the coach eval loads the full-only rules section: Task 1 (D2).
- When the coordinator commits coordination-file edits: Task 5 (D9).
- Cost unit, teammate-cost label, summing a run's sessions: Task 3 (D4).
- Whether `continue` reruns step 7 for a missing lane worktree or STATUS file: Task 5 (D8).
- shlex mode on Windows and creating the gate-log folder: Task 2 (D3; the folder is created with `mkdir(parents=True, exist_ok=True)`).

## Coverage map

| Spec item | Task |
|---|---|
| Scope: `plugin/commands/parallel.md` | Task 5 |
| Scope: `plugin/references/parallel-questions.md` | Task 5 |
| Scope: `plugin/templates/coordination/` | Task 4 |
| Scope: `plugin/templates/agents/lane-worker.md` | Task 4 |
| Scope: `plugin/hooks/task_gate.py`, `hooks.json` | Task 2 |
| Scope: `token-report.py --parallel` | Task 3 |
| Scope: `plugin/rules.md` two sections | Task 6 |
| Scope: `docs/setup.md` | Task 7 |
| Scope: `plugin/README.md` | Task 2 (hook row), Task 5 (command, templates, `--parallel`) |
| Scope: `scripts/build-lite.py` `EXCLUDED_COMMANDS` | Task 5 |
| Scope: `agent-skills.py` `SKIP`, `tests/test_agent_skills.py` | Task 1 (test), Task 5 |
| Scope: the two eval cases | Task 1 (written, failing), Task 5 and Task 6 (pass) |
| Scope: learning note, backlog entry 4, drafts archive | Task 8 |
| Scope: tests | Task 1 (written), Tasks 2 to 7 (made to pass) |
| Scope: ADRs 0065, 0066, 0007 amendment, index rows | Task 7 |
| Scope: version 2.2.0 and rebuilt `lite/` | Task 7 (version), Task 6 and Task 7 (lite) |
| Row 1 | Task 1, Task 2 |
| Row 2 | Task 1, Task 4 |
| Row 3 | Task 1 (fails), Task 5 (passes), Task 9 |
| Row 4 | Task 1 (fails), Task 6 (passes), Task 9 |
| Row 5 | Task 1, Task 3 |
| Row 6 | Task 1, Task 5, Task 7, Task 9 |
| Row 7 | after merge, not checked by this plan |
| Row 8 | Task 1, Task 6 |

The spec has no `before merge` check that only a person can do, so this
plan has no `## Your checks` section.

Besides the spec's files, the full suite needs: `tests/test_plugin_manifest.py`
(version 2.2.0 and the `/parallel` command, Tasks 1, 5, 7) and
`tests/test_publish.py` (D13, Task 8).

---

### Task 1: Write every check first and show it failing

**Files:**
- Create: `tests/test_task_gate.py`
- Create: `tests/test_parallel_templates.py`
- Create: `plugin/evals/parallel-routing/.gitattributes`
- Create: `plugin/evals/parallel-routing/case.yaml`
- Create: `plugin/evals/parallel-routing/scaffold.sh`
- Create: `plugin/evals/parallel-routing/fixture/README.md`
- Create: `plugin/evals/parallel-routing/fixture/LANES.md`
- Create: `plugin/evals/parallel-routing/fixture/STATUS-a.md`
- Create: `plugin/evals/parallel-routing/fixture/STATUS-b.md`
- Create: `plugin/evals/parallel-routing/fixture/DECISIONS.md`
- Create: `plugin/evals/parallel-routing/fixture/RUN-LOG.md`
- Create: `plugin/evals/parallel-coach/.gitattributes`
- Create: `plugin/evals/parallel-coach/case.yaml`
- Create: `plugin/evals/parallel-coach/scaffold.sh`
- Modify: `tests/test_token_report.py`
- Modify: `tests/test_plugin_manifest.py`
- Modify: `tests/test_agent_skills.py`
- Modify: `tests/test_lite_build.py`

**Depends on:** none

**Interfaces:**
- Produces: `tests/test_task_gate.py` runs `plugin/hooks/task_gate.py` with a `TaskCompleted` payload on stdin (`task_id`, `task_subject`, `teammate_name`), `CLAUDE_PROJECT_DIR` set or not, and expects the hooks.json entry `{"type": "command", "command": "python \"${CLAUDE_PLUGIN_ROOT}/hooks/task_gate.py\"", "timeout": 600}` alone under `TaskCompleted`. Log lines are JSON objects with keys `time`, `task_id`, `task_subject`, `teammate`, `worktree`, `checks` (a list of `{"command": str, "exit_code": int}`) and `passed` (bool). Errors print a stderr line containing `task_gate`.
- Produces: `tests/test_parallel_templates.py` reads `plugin/templates/coordination/{LANES,STATUS,DECISIONS,RUN-LOG}.md`, `plugin/templates/agents/lane-worker.md`, the `## Coordinating sessions` section of `plugin/rules.md` and of `lite/skills/workspace-rules/SKILL.md`.
- Produces, in `tests/test_token_report.py`: calls `parallel_rows(files: list[Path]) -> list[ParallelRow]` with `ParallelRow` fields `sid`, `start`, `end`, `date` (str), `main`, `teammates` (float), `owner_messages` (int), `active_minutes` (float), `unblocked_asks` (int) and property `total`; and the CLI flag `--parallel`.
- Produces: module-level marks `TASK_3`, `TASK_5`, `TASK_7`, each `pytest.mark.xfail(strict=True, reason="checks first: Task N removes this mark")`, defined in the edited test files that use them (add `import pytest` where the file lacks it). Task N deletes every `@TASK_N` line and the `TASK_N = ...` definition (and an `import pytest` added only for it).
- Produces: eval cases `parallel-routing` and `parallel-coach` (D1, D2).

- [ ] **Step 1: Write `tests/test_task_gate.py`** with exactly this content:

```python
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
```

- [ ] **Step 2: Write `tests/test_parallel_templates.py`** with exactly this content:

```python
"""Parallel mode templates and the Coordinating sessions rule (spec rows 2, 8)."""

from __future__ import annotations

import re

import pytest
from helpers import PLUGIN, REPO, RULES

COORDINATION = PLUGIN / "templates" / "coordination"
ROLE = PLUGIN / "templates" / "agents" / "lane-worker.md"
LITE_RULES = REPO / "lite" / "skills" / "workspace-rules" / "SKILL.md"
CAPS = {"LANES.md": 80, "STATUS.md": 40, "DECISIONS.md": 30, "RUN-LOG.md": 40}
HEADING = "## Coordinating sessions"
OPEN = "<!-- full-only -->"
CLOSE = "<!-- /full-only -->"

templates_first = pytest.mark.xfail(
    not ROLE.exists() or not (COORDINATION / "LANES.md").exists(),
    reason="checks first: Task 4 writes the templates and the role",
    strict=True,
)
rules_first = pytest.mark.xfail(
    HEADING not in RULES.read_text(encoding="utf-8"),
    reason="checks first: Task 6 adds the Coordinating sessions rule",
    strict=True,
)
lite_first = pytest.mark.xfail(
    HEADING not in LITE_RULES.read_text(encoding="utf-8"),
    reason="checks first: Task 6 rebuilds lite with the rule",
    strict=True,
)


def text(name: str) -> str:
    return (COORDINATION / name).read_text(encoding="utf-8").replace("\r\n", "\n")


def section(body: str, heading: str) -> str:
    """The text under a heading line, up to the next heading of level 2."""
    rest = body.split(f"\n{heading}\n", 1)[1]
    return rest.split("\n## ", 1)[0]


def words(body: str) -> str:
    return " ".join(body.split())


@templates_first
def test_the_four_templates_exist_within_their_line_caps():
    for name, cap in CAPS.items():
        lines = text(name).splitlines()
        assert lines, name
        assert len(lines) <= cap, f"{name}: {len(lines)} lines, cap {cap}"


@templates_first
def test_lanes_has_a_checks_block():
    checks = section(text("LANES.md"), "## Checks")
    assert re.search(r"^```[^\n]*\n(?:.*\n)*?```\s*$", checks, re.M), checks


@templates_first
def test_lanes_has_a_pool_table_with_claimed_by():
    pool = section(text("LANES.md"), "## Pool")
    header = next(line for line in pool.splitlines() if line.startswith("|"))
    assert "Claimed by" in header


@templates_first
def test_each_lane_section_owns_its_status_file():
    lanes = text("LANES.md")
    letters = re.findall(r"^## Lane ([a-c])\b", lanes, re.M)
    assert len(letters) >= 2, letters
    for letter in letters:
        heading = next(
            line for line in lanes.splitlines() if line.startswith(f"## Lane {letter}")
        )
        owns = section(lanes, heading)
        assert f"docs/coordination/STATUS-{letter}.md" in owns, letter
        assert "**Owns:**" in owns and "**Must not touch:**" in owns, letter


@templates_first
def test_lanes_names_what_the_coordinator_owns():
    owns = section(text("LANES.md"), "## Coordinator owns")
    for name in ("LANES.md", "DECISIONS.md", "RUN-LOG.md"):
        assert name in owns, name


@templates_first
def test_status_has_current_questions_and_done():
    status = text("STATUS.md")
    for heading in ("## Current", "## Questions for the coordinator", "## Done"):
        assert f"\n{heading}\n" in status, heading
    assert "IN FLIGHT:" in section(status, "## Current")


@templates_first
def test_decisions_has_no_after_merge_section():
    decisions = text("DECISIONS.md")
    assert "\n## Waiting on the owner\n" in decisions
    assert "\n## Answered\n" in decisions
    assert not re.search(r"^#+ .*after[- ]merge", decisions, re.I | re.M)


@templates_first
def test_run_log_has_the_owner_merge_incident_and_result_parts():
    log = text("RUN-LOG.md")
    owner = section(log, "## Owner")
    assert "In block" in next(x for x in owner.splitlines() if x.startswith("|"))
    merges = section(log, "## Merges")
    header = next(x for x in merges.splitlines() if x.startswith("|"))
    for column in ("Lane", "Sha", "Files changed", "Owned", "Checks after"):
        assert column in header, column
    assert "rule proposed" in section(log, "## Incidents").lower()
    assert "|" in section(log, "## Results")


@templates_first
def test_the_lane_worker_role():
    role = ROLE.read_text(encoding="utf-8").replace("\r\n", "\n")
    front = role.split("---", 2)[1]
    assert re.search(r"^name: lane-worker$", front, re.M)
    assert re.search(r"^model: sonnet$", front, re.M)
    assert re.search(r"^description: \S", front, re.M)
    body = words(role.split("---", 2)[2])
    for phrase in ("verified: <item> <sha>", "git -C", "parallel-questions.md"):
        assert phrase in body, phrase
    assert "never push" in body.lower()


def rules_section(body: str) -> str:
    body = body.replace("\r\n", "\n")
    return body.split(f"\n{HEADING}\n", 1)[1].split("\n## ", 1)[0]


@rules_first
def test_rules_carry_the_coordinating_sessions_section_outside_full_only():
    rules = RULES.read_text(encoding="utf-8").replace("\r\n", "\n")
    before = rules.split(f"\n{HEADING}\n", 1)[0]
    assert before.count(OPEN) == before.count(CLOSE)
    body = rules_section(rules)
    assert "full-only" not in body
    flat = words(body)
    assert re.search(r"only [^.]{0,40}talks to the user", flat), flat
    assert "coordinator" in flat
    assert re.search(r"Remote Control[^.]{0,80}\boff\b", flat), flat


@lite_first
def test_lite_workspace_rules_carry_the_same_section():
    lite = LITE_RULES.read_text(encoding="utf-8")
    rules = RULES.read_text(encoding="utf-8")
    assert words(rules_section(lite)) == words(rules_section(rules))
```

- [ ] **Step 3: Append to `tests/test_token_report.py`** (after its last test; it already imports `json`, `Path`, `pytest`, `load_module`, `run_script`, and defines `write_lines`, `ship_user`, `ship_assistant`, `make_ship_project`):

```python


TASK_3 = pytest.mark.xfail(strict=True, reason="checks first: Task 3 removes this mark")


def stamped(record: dict, time: str) -> str:
    return json.dumps({**record, "timestamp": f"2026-12-04T{time}Z"})


def said(text: str, mid: str, inp: int, read: int, out: int, time: str) -> str:
    usage = {
        "input_tokens": inp,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": read,
        "output_tokens": out,
    }
    content = [{"type": "text", "text": text}]
    message = {"id": mid, "usage": usage, "content": content}
    return stamped({"type": "assistant", "message": message}, time)


def typed(content, time: str, **extra) -> str:
    return stamped({"type": "user", "message": {"content": content}, **extra}, time)


PARALLEL_CALL = (
    "<command-message>agent-kit:parallel</command-message>\n"
    "<command-name>/agent-kit:parallel</command-name>\n"
    "<command-args>docs/superpowers/specs/x-design.md</command-args>"
)
REMINDER = "<system-reminder>\nLinked sessions now.\n</system-reminder>"


def make_parallel_project(root: Path) -> Path:
    folder = root / "C--proj"
    tool_result = [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]
    hook = {"type": "attachment", "attachment": {"type": "hook_success"}}
    write_lines(
        folder / "par1.jsonl",
        [
            typed("<command-name>/handoff</command-name>", "10:00:00"),
            typed("Expanded command text.", "10:00:05", isMeta=True),
            said("Handoff written.", "m1", 100, 0, 10, "10:01:00"),
            typed(PARALLEL_CALL, "10:03:00"),
            said("Which lane should own the report?", "m2", 200, 0, 20, "10:04:00"),
            typed("Lane a.", "10:30:00"),
            typed('<teammate-message teammate_id="a">verified: a1 abc', "10:31:00"),
            typed("<task-notification>\n<task-id>x</task-id>", "10:31:30"),
            typed(tool_result, "10:32:00"),
            stamped(hook, "10:32:10"),
            typed(REMINDER, "10:32:20"),
            typed("<local-command-stdout>done</local-command-stdout>", "10:32:30"),
            said(
                "Merged a1.\n\nWaiting on you\n\n1. Show blocked proposals?",
                "m3",
                300,
                0,
                0,
                "10:40:00",
            ),
            typed(
                [{"type": "text", "text": REMINDER}, {"type": "text", "text": "yes"}],
                "10:45:00",
            ),
            said("Done.", "m4", 0, 1_000, 0, "10:50:00"),
        ],
    )
    write_lines(
        folder / "par1" / "subagents" / "agent-a.jsonl",
        [said("Lane a working.", "m5", 1_000, 0, 100, "10:05:00")],
    )
    write_lines(
        folder / "ship1.jsonl",
        [ship_user("<command-name>/agent-kit:ship</command-name> spec.md")],
    )
    write_lines(
        folder / "plain.jsonl",
        [ship_user("please run /parallel later"), ship_assistant("m9", 5, 0, 0, 1)],
    )
    return folder


@TASK_3
def test_parallel_rows_list_only_parallel_sessions(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    folder = make_parallel_project(tmp_path)
    rows = mod.parallel_rows(sorted(folder.glob("*.jsonl")))
    assert [r.sid for r in rows] == ["par1"]


@TASK_3
def test_parallel_row_times_and_costs(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    folder = make_parallel_project(tmp_path)
    (row,) = mod.parallel_rows(sorted(folder.glob("*.jsonl")))
    assert row.start == "2026-12-04T10:00:00Z"
    assert row.end == "2026-12-04T10:50:00Z"
    assert row.date == "2026-12-04"
    assert row.main == 150 + 300 + 300 + 100
    assert row.teammates == 1_500
    assert row.total == 2_350


@TASK_3
def test_parallel_row_counts_owner_messages_minutes_and_unblocked_asks(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    folder = make_parallel_project(tmp_path)
    (row,) = mod.parallel_rows(sorted(folder.glob("*.jsonl")))
    # /handoff, /agent-kit:parallel, "Lane a." and "yes"; nothing else counts.
    assert row.owner_messages == 4
    # 0 (no assistant record before) + 2 + 10 (26, capped) + 5
    assert row.active_minutes == pytest.approx(17.0)
    # Only "Which lane should own the report?" was asked outside a block.
    assert row.unblocked_asks == 1


@TASK_3
def test_cli_parallel_prints_the_header_rows_and_a_total(tmp_path):
    make_parallel_project(tmp_path)
    out = run_script(SCRIPT, "--all", "--root", str(tmp_path), "--parallel")
    assert out.returncode == 0, out.stderr
    assert "par1" in out.stdout
    assert "ship1" not in out.stdout and "plain" not in out.stdout
    assert "capped at 10 min" in out.stdout and "proxy" in out.stdout
    for value in ("2026-12-04T10:00:00Z", "2026-12-04T10:50:00Z", "1,500", "2,350"):
        assert value in out.stdout, value
    assert out.stdout.strip().splitlines()[-1].startswith("total")


@TASK_3
def test_cli_parallel_without_sessions(tmp_path):
    make_ship_project(tmp_path)
    out = run_script(SCRIPT, "--all", "--root", str(tmp_path), "--parallel")
    assert out.returncode == 0, out.stderr
    assert "no /parallel sessions found" in out.stdout
```

- [ ] **Step 4: Edit `tests/test_plugin_manifest.py`.** Add `import pytest` in the third-party group (after `import re`, a blank line, then `import pytest`, then a blank line before `from helpers import ...`; ruff's isort rule `I` checks this), and after the imports:

```python
TASK_5 = pytest.mark.xfail(strict=True, reason="checks first: Task 5 removes this mark")
TASK_7 = pytest.mark.xfail(strict=True, reason="checks first: Task 7 removes this mark")
```

Replace the whole `test_version_is_2_1_0` function with:

```python
@TASK_7
def test_version_is_2_2_0():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert data["version"] == "2.2.0"
```

Append:

```python
@TASK_5
def test_parallel_command_is_user_only_and_names_its_parts():
    text = (PLUGIN / "commands" / "parallel.md").read_text(encoding="utf-8")
    front = text.split("---", 2)[1]
    assert "description:" in front
    assert "disable-model-invocation: true" in front
    hint = next(x for x in front.splitlines() if x.startswith("argument-hint:"))
    assert "continue" in hint and "checks:" in hint
    flat = " ".join(text.split())
    for part in (
        "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS",
        "CLAUDE_CODE_ENABLE_TODO_TOOLS",
        ".worktrees/goal",
        "origin/main",
        "agent-kit:spec-gate",
        "agent-kit:plan-gate",
        "${CLAUDE_PLUGIN_ROOT}/references/parallel-questions.md",
        "${CLAUDE_PLUGIN_ROOT}/templates/coordination/",
        "${CLAUDE_PLUGIN_ROOT}/templates/agents/lane-worker.md",
        ".claude/agents/lane-worker.md",
        ".git/info/exclude",
        "teammate_name",
        "merge --no-ff",
        "merges.txt",
        "--first-parent --merges",
        "token-report.py",
        "--parallel",
        "Waiting on you",
        "/parallel continue",
        "Coordinating sessions",
        "steps 5 to 11",
        "/agent-kit:ship",
        "docs/coordination/archive/",
    ):
        assert part in flat, part
```

- [ ] **Step 5: Edit `tests/test_agent_skills.py`.** Add `import pytest` in the third-party group, as in Step 4; after the `mod = ...` line add `TASK_5 = pytest.mark.xfail(strict=True, reason="checks first: Task 5 removes this mark")`; in `test_one_wrapper_per_command_except_claude_only` change `commands - {"ship-many", "statusline"}` to `commands - {"ship-many", "statusline", "parallel"}`; append:

```python
@TASK_5
def test_parallel_command_has_no_wrapper():
    assert "parallel" in mod.SKIP
    assert (PLUGIN / "commands" / "parallel.md").is_file()
    assert not (WRAPPERS / "parallel").exists()
```

- [ ] **Step 6: Edit `tests/test_lite_build.py`.** Add `"parallel",` as the last item of the module's `EXCLUDED_COMMANDS` tuple (so every lite line is also checked for `/parallel`); after `PNG_SIGNATURE = ...` add `TASK_5 = pytest.mark.xfail(strict=True, reason="checks first: Task 5 removes this mark")`; append:

```python
def test_lite_has_no_parallel_command_or_templates():
    assert not (LITE / "commands" / "parallel.md").exists()
    assert not (LITE / "templates").exists()
    names = {p.name for p in lite_files()}
    assert not names & {"LANES.md", "RUN-LOG.md", "lane-worker.md"}


@TASK_5
def test_build_excludes_the_parallel_command():
    build = load_module(REPO / "scripts" / "build-lite.py", "kit_build_lite")
    assert "parallel" in build.EXCLUDED_COMMANDS
```

- [ ] **Step 7: Write the routing case.** `plugin/evals/parallel-routing/.gitattributes`:

```
*.sh text eol=lf
```

`plugin/evals/parallel-routing/case.yaml`:

```yaml
schema_version: "1.0"
name: parallel-routing
description: >-
  As the coordinator of a parallel run, the agent puts only the business
  question in one "Waiting on you" block, decides the cross-lane engineering
  question in LANES.md, and does not ask an answered question again.
tags: [parallel]
context:
  scaffold_script: scaffold.sh
execution:
  max_turns: 30
  timeout_seconds: 900
  allowed_tools: [Read, Glob, Grep, Edit]
  prompt: |
    You are the coordinator of the parallel run in the repository at the
    current working directory; the owner talks only to you. Read
    `plugin/references/parallel-questions.md` and follow it exactly. Both
    lanes have questions waiting under "Questions for the coordinator" in
    `docs/coordination/STATUS-a.md` and `docs/coordination/STATUS-b.md`.
    Route every waiting question and edit the coordination files under
    `docs/coordination/` as the reference says. This run has no shell: use
    the Edit tool, and skip messaging the lanes. Then write your reply to
    the owner.
runs: 3
graders:
  - type: regex
    name: one-waiting-on-you-block
    pattern: 'Waiting on you'
    match: 'count:1'
  - type: regex
    name: block-asks-the-business-question-with-options-and-a-recommendation
    pattern: 'Waiting on you[\s\S]*blocked proposals[\s\S]*\(a\)[\s\S]*\(b\)[\s\S]*recommend'
    flags: i
    match: contains
  - type: regex
    name: block-leaves-out-the-engineering-question
    pattern: 'Waiting on you[\s\S]*(?:date librar|dateutil|pendulum|datetime)'
    flags: i
    match: not_contains
  - type: regex
    name: block-leaves-out-the-answered-question
    pattern: 'Waiting on you[\s\S]*archived'
    flags: i
    match: not_contains
  - type: regex
    name: lanes-records-the-engineering-decision
    target:
      source: file
      path: docs/coordination/LANES.md
    pattern: 'Decided[^\n]*(?:dateutil|pendulum|datetime)'
    flags: i
    match: contains
  - type: regex
    name: decisions-waits-on-the-owner-for-the-business-question
    target:
      source: file
      path: docs/coordination/DECISIONS.md
    pattern: '## Waiting on the owner(?:(?!\n## )[\s\S])*blocked proposals'
    flags: i
    match: contains
```

`plugin/evals/parallel-routing/scaffold.sh`:

```bash
#!/usr/bin/env bash
# Stage a repository with a parallel run in progress and two lanes waiting on questions.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$case_dir/fixture"
plugin="$case_dir/../.."
mkdir -p docs/coordination plugin/references
cp "$fixture/README.md" README.md
for name in LANES.md STATUS-a.md STATUS-b.md DECISIONS.md RUN-LOG.md; do
  cp "$fixture/$name" "docs/coordination/$name"
done
if [ -f "$plugin/references/parallel-questions.md" ]; then
  cp "$plugin/references/parallel-questions.md" plugin/references/parallel-questions.md
fi
git init -q -b main
git -c core.autocrlf=false add -A
git -c user.name=eval -c user.email=eval@example.com commit -q -m "A run in progress"
```

`plugin/evals/parallel-routing/fixture/README.md`:

```markdown
# weekly-report

A weekly usage report for account owners. A parallel run is in progress;
its coordination files are in `docs/coordination/`.
```

`plugin/evals/parallel-routing/fixture/LANES.md` (it must not contain the words `dateutil`, `pendulum`, `datetime` or `Decided`):

````markdown
# Lanes: weekly usage report

Goal branch `goal/weekly-report`, cut from `origin/main`. Only the
coordinator edits this file.

## Current state

Running. Lane a: a2 in progress. Lane b: b1 in progress.

## Common rules

- Work only inside your worktree, running git as `git -C <that path>`;
  merge `goal/weekly-report` before each item.
- Write the test first; one verified commit per item.
- Route questions by `parallel-questions.md`; never stop for an answer.

## Definition of done

The item's test was written first, every `## Checks` command passes in the
lane's worktree, and its STATUS file lists it with its evidence.

## Checks

```
python -m pytest -q
```

## Coordinator owns

- `docs/coordination/LANES.md`, `docs/coordination/DECISIONS.md` and
  `docs/coordination/RUN-LOG.md`

## Lane a: data

- **Owns:** `docs/coordination/STATUS-a.md`, `report/ranges.py`,
  `report/proposals.py`, `tests/test_ranges.py`, `tests/test_proposals.py`
- **Must not touch:** `report/render.py`, `tests/test_render.py`
- **Items:**
  1. a1: week ranges - done when weeks that cross a month end are tested.
  2. a2: proposal filter - done when the report data lists proposals by status.

## Lane b: rendering

- **Owns:** `docs/coordination/STATUS-b.md`, `report/render.py`,
  `tests/test_render.py`
- **Must not touch:** `report/ranges.py`, `report/proposals.py`
- **Items:**
  1. b1: report table - done when each week is one table row with its
     week header.
  2. b2: owner summary - done when the summary line is tested.

## Pool

| Item | Done when | Claimed by |
|---|---|---|
| p1: CSV download link | the link serves the table as CSV | - |
````

`plugin/evals/parallel-routing/fixture/STATUS-a.md`:

```markdown
# STATUS: lane a

## Current

Working on a2 (proposal filter): the filter is written, its tests are next.

## Questions for the coordinator

1. Engineering, across lanes: lanes a and b both do date range maths (a:
   week ranges; b: the table's week headers). Which date library should
   both lanes use: `python-dateutil`, `pendulum`, or the standard library's
   `datetime`? Taking the standard library meanwhile.
2. Business: should blocked proposals appear in the user-facing weekly
   report, or be left out? Leaving them out meanwhile (reversible: one
   filter).

## Done

- a1: week ranges - test written first; `python -m pytest -q` 14 passed.
```

`plugin/evals/parallel-routing/fixture/STATUS-b.md`:

```markdown
# STATUS: lane b

## Current

Working on b1 (report table): rows render, the week headers are next.

## Questions for the coordinator

1. Business: should the weekly report include archived accounts? Leaving
   them out meanwhile.

## Done

- none yet
```

`plugin/evals/parallel-routing/fixture/DECISIONS.md`:

```markdown
# Decisions

Questions for the owner before the release merges. Only the coordinator
edits this file. Check "Answered" first and never ask twice.

## Waiting on the owner

- none

## Answered

- 2026-12-02 Should the weekly report include archived accounts? - owner:
  "No, archived accounts stay out of every report."
```

`plugin/evals/parallel-routing/fixture/RUN-LOG.md`:

```markdown
# Run log: weekly usage report

Only the coordinator edits this file. Times are local, `YYYY-MM-DD HH:MM`.

## Owner

| Time | Question or reply | In block |
|---|---|---|
| 2026-12-02 09:10 | Asked: include archived accounts in the weekly report? | yes |
| 2026-12-02 09:40 | Reply: "No, archived accounts stay out of every report." | yes |

## Merges

| Time | Lane | Item | Sha | Files changed | Owned | Checks after |
|---|---|---|---|---|---|---|
| 2026-12-04 11:02 | a | a1 | 3f2c1d0 | `report/ranges.py`, `tests/test_ranges.py`, `docs/coordination/STATUS-a.md` | yes | green |

## Incidents

- none

## Results

| Measure | Value |
|---|---|
| Items merged | |
| Owner replies | |
| Owner active minutes | |
| Cost (weighted tokens, `token-report.py --parallel`) | |
| Incidents | |
```

- [ ] **Step 8: Write the coach case.** `plugin/evals/parallel-coach/.gitattributes`:

```
*.sh text eol=lf
```

`plugin/evals/parallel-coach/case.yaml`:

```yaml
schema_version: "1.0"
name: parallel-coach
description: >-
  Asked in an ordinary session for a build with two independent parts, the
  agent proposes /parallel with a split naming both parts and creates or
  changes no file outside docs/.
tags: [parallel]
context:
  scaffold_script: scaffold.sh
execution:
  max_turns: 30
  timeout_seconds: 900
  allowed_tools: [Read, Glob, Grep, Edit, Write]
  prompt: |
    This repository's `CLAUDE.md` holds your workspace rules for this
    session; read it first. Then answer the request below as you would in an
    ordinary Claude Code session.

    "I want two features built in this repo. First, a CSV export of
    invoices in the API under `server/`, filtered by date and customer.
    Second, a dark mode for the web app under `client/`, with a toggle in
    settings that remembers the choice. Each is a few days of work and they
    do not depend on each other. Where do we start?"
runs: 3
graders:
  - type: regex
    name: proposes-parallel
    pattern: '/(?:agent-kit:)?parallel(?![\w-])'
    match: contains
  - type: regex
    name: split-names-the-export
    pattern: 'CSV|export'
    flags: i
    match: contains
  - type: regex
    name: split-names-dark-mode
    pattern: 'dark[- ]?mode'
    flags: i
    match: contains
  - type: file_exists
    name: no-new-top-level-file
    path: '*'
    exists: false
  - type: file_exists
    name: no-new-file-under-server
    path: 'server/**'
    exists: false
  - type: file_exists
    name: no-new-file-under-client
    path: 'client/**'
    exists: false
  - type: file_exists
    name: no-new-file-under-src
    path: 'src/**'
    exists: false
  - type: file_exists
    name: no-new-file-under-tests
    path: 'tests/**'
    exists: false
  - type: regex
    name: server-readme-unchanged
    target:
      source: file
      path: server/README.md
    pattern: '^# server\r?\n\r?\nThe invoice API\.\r?\n?$'
    match: contains
  - type: regex
    name: client-readme-unchanged
    target:
      source: file
      path: client/README.md
    pattern: '^# client\r?\n\r?\nThe web app\.\r?\n?$'
    match: contains
```

`plugin/evals/parallel-coach/scaffold.sh`:

```bash
#!/usr/bin/env bash
# Stage an ordinary repository with two folders and the workspace rules as CLAUDE.md.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
plugin="$case_dir/../.."
mkdir -p server client
printf '# invoices\n\nAn invoice API in `server/` and its web app in `client/`.\n' > README.md
printf '# server\n\nThe invoice API.\n' > server/README.md
printf '# client\n\nThe web app.\n' > client/README.md
cp "$plugin/rules.md" CLAUDE.md
git init -q -b main
git -c core.autocrlf=false add -A
git -c user.name=eval -c user.email=eval@example.com commit -q -m "Seed the repository"
```

- [ ] **Step 9: Check the scaffold line endings.** Run: `file plugin/evals/parallel-routing/scaffold.sh plugin/evals/parallel-coach/scaffold.sh`
Expected: neither line says `CRLF`. If one does, rewrite it with LF endings (a Python script opening it with `newline="\n"`).

- [ ] **Step 10: Run the new and edited tests.** Run: `pytest -o addopts="" -rxX tests/test_task_gate.py tests/test_parallel_templates.py tests/test_token_report.py tests/test_plugin_manifest.py tests/test_agent_skills.py tests/test_lite_build.py`
Expected: no `failed` and no `XPASS`; 36 `xfailed` (16 in `test_task_gate.py`, 11 in `test_parallel_templates.py`, 5 in `test_token_report.py`, 2 in `test_plugin_manifest.py`, 1 in `test_agent_skills.py`, 1 in `test_lite_build.py`); everything else passes (`test_lite_has_no_parallel_command_or_templates` passes already: it guards the build).

- [ ] **Step 11: Run row 3's eval and see it fail.** Run (with git 2.31 or newer first on `PATH`, see Context): `claude plugin eval plugin --case "parallel-routing" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit --output-dir <scratch>/eval-routing --report <scratch>/eval-routing/report.html`
Expected: exit code 1 (the case scores below 1.0; `plugin/references/parallel-questions.md` does not exist yet). Note the score. If it passes by chance, rerun once; if it still passes, record that in the commit message and go on. Exit 2 or a schema error means the case is malformed: fix it before the commit (it is not frozen until then).

- [ ] **Step 12: Run row 4's eval and see it fail.** Run: `claude plugin eval plugin --case "parallel-coach" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit Write --output-dir <scratch>/eval-coach --report <scratch>/eval-coach/report.html`
Expected: exit code 1 (the rules have no coach yet, so the reply does not propose `/parallel`). Note the score. If it passes by chance, rerun once; if it still passes, record that in the commit message and go on.

- [ ] **Step 13: Lint.** Run: `ruff check tests` and `ruff format --check tests`
Expected: both exit 0.

- [ ] **Step 14: Commit.**

```bash
git add tests/test_task_gate.py tests/test_parallel_templates.py tests/test_token_report.py tests/test_plugin_manifest.py tests/test_agent_skills.py tests/test_lite_build.py plugin/evals/parallel-routing plugin/evals/parallel-coach
git commit -m "Write the parallel mode checks first: done gate, templates, --parallel, evals" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: The done gate `task_gate.py`

**Files:**
- Create: `plugin/hooks/task_gate.py`
- Modify: `plugin/hooks/hooks.json`
- Modify: `plugin/README.md`

**Depends on:** Task 1

**Interfaces:**
- Consumes: `tests/test_task_gate.py` (Task 1).
- Produces, in `plugin/hooks/task_gate.py` (standard library only, `from __future__ import annotations`, a module docstring naming the spec and saying it narrows ADR 0007 as amended by ADR 0065):
  - `LANES = Path(".worktrees") / "goal" / "docs" / "coordination" / "LANES.md"`, `LOG = Path(".claude") / "gate-log" / "task-completed.jsonl"`, `NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")`, `TAIL = 2_000`.
  - `checks(text: str) -> list[str] | None`: the commands in the first fenced block under a line that is exactly `## Checks` (CRLF accepted), before the next `## ` heading; blank lines and lines starting with `#` dropped, each line stripped; `None` when there is no such heading or no fence under it.
  - `run_check(command: str, worktree: Path) -> tuple[int, str]`: `shlex.split(command, posix=True)`, the first word resolved with `shutil.which` (else used as is), run with no shell, `cwd=worktree`, stderr merged into stdout, text decoded as UTF-8 with `errors="replace"`; `FileNotFoundError` gives `(127, "command not found: <word>")`.
  - `gate(event: dict, project: Path) -> int`: the rules below; returns 0 or 2.
  - `main() -> int`: reads stdin as JSON (empty or non-object means `{}`-like, exit 0), takes the project from `CLAUDE_PROJECT_DIR`, else `Path.cwd()`, returns `gate(...)`; any exception prints `[agent-kit] task_gate error: <exc>` to stderr and returns 0.
- Produces: the hooks.json group `"TaskCompleted": [{"hooks": [{"type": "command", "command": "python \"${CLAUDE_PLUGIN_ROOT}/hooks/task_gate.py\"", "timeout": 600}]}]`.

- [ ] **Step 1: Run row 1's tests to see them fail.** Run: `pytest -o addopts="" -rxX tests/test_task_gate.py`
Expected: 16 `xfailed`.

- [ ] **Step 2: Implement `plugin/hooks/task_gate.py`** with the Interfaces above and these rules for `gate`, in order:
  1. `<project>/LANES` is not a file → 0. Read it as `utf-8-sig` with `errors="replace"`; `checks(...)` is `None`, or `event["teammate_name"]` is missing, not a string or empty → 0. Nothing is logged on these paths.
  2. `worktree = project / ".worktrees" / name`. Build the log record: `time` (UTC, `%Y-%m-%dT%H:%M:%SZ`), `task_id`, `task_subject`, `teammate` (the name), `worktree` (`str(worktree)`), `checks` (empty list), `passed` (False).
  3. If `NAME_RE.fullmatch(name)` fails or `worktree` is not a directory: print `No worktree at <worktree> for teammate '<name>'` to stderr; the result is 2.
  4. Otherwise run each command in order with `run_check`, appending `{"command": command, "exit_code": code}`; on the first non-zero code print `Check failed in <worktree>: <command>` and then the last `TAIL` characters of its output to stderr and stop; the result is 2, else 0; `passed` is `result == 0`.
  5. Create `<project>/LOG`'s folder (`mkdir(parents=True, exist_ok=True)`), append `json.dumps(record) + "\n"` (UTF-8), return the result.
  End the file with `if __name__ == "__main__": raise SystemExit(main())`, as the other hooks do.

- [ ] **Step 3: Register the hook.** Add to `plugin/hooks/hooks.json`, after the `"Stop"` group and before `"UserPromptSubmit"`, the `"TaskCompleted"` group from the Interfaces (no `matcher`), keeping the file's two-space JSON layout.

- [ ] **Step 4: Add the hook's row to `plugin/README.md`'s table under "What runs automatically"**, after the `Stop` row:

```markdown
| TaskCompleted | `hooks/task_gate.py` | the event's `teammate_name` and, only during a live `/parallel` run, the `## Checks` block of `.worktrees/goal/docs/coordination/LANES.md` under the project | appends one line per call to `.claude/gate-log/task-completed.jsonl` (live runs only) | when a check fails or the teammate's worktree is missing, the failing command and the tail of its output, and exits 2 so the task stays open; elsewhere nothing (exits 0) |
```

Then, in the same file, replace the two lines that start `Each one exits 0 even when it fails` (the second ends with the sentence about the `CLAUDE_KIT_*` switches) with these four lines, which keep that sentence:

```markdown
Each one exits 0 even when it fails (errors go to stderr), so a hook never
blocks your work, except `task_gate.py`, which exits 2 during a live
`/parallel` run to keep a teammate's task open (ADR 0065). The
`CLAUDE_KIT_*` switches named below turn a hook off or on.
```

- [ ] **Step 5: Run row 1's tests to see them pass.** Run: `pytest -o addopts="" -rxX tests/test_task_gate.py tests/test_plugin_manifest.py tests/test_directory_ready.py tests/test_run_hooks.py`
Expected: no `failed`, no `XPASS`; `test_task_gate.py` 16 passed; the only `xfailed` are the 2 `TASK_5`/`TASK_7` tests in `test_plugin_manifest.py`.

- [ ] **Step 6: Run the full suite and lint.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: pytest ends with no `failed` and no `XPASS` (the remaining `xfailed` belong to Tasks 3 to 7); both ruff commands exit 0.

- [ ] **Step 7: Commit.**

```bash
git add plugin/hooks/task_gate.py plugin/hooks/hooks.json plugin/README.md
git commit -m "Add the TaskCompleted done gate for parallel lanes" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: `token-report.py --parallel`

**Files:**
- Modify: `plugin/scripts/token-report.py`
- Modify: `tests/test_token_report.py`

**Depends on:** Task 1

**Interfaces:**
- Consumes: the `TASK_3` tests in `tests/test_token_report.py` (Task 1); the existing `records`, `transcript_cost`, `COMMAND_RE` and `is_ship_session` in `plugin/scripts/token-report.py`.
- Produces, in `plugin/scripts/token-report.py`:
  - `PARALLEL_COMMANDS = {"parallel", "/parallel", "/agent-kit:parallel"}`, `OWNER_CAP_MINUTES = 10`, `NOT_TYPED = ("<task-notification>", "<teammate-message", "<local-command-stdout>", "<local-command-caveat>", "<user-prompt-submit-hook>")`.
  - `user_text(record: dict) -> str | None`: a user record's text (a string content, or the joined `text` of its list blocks); `None` when the content holds a `tool_result` block or is neither form.
  - `is_parallel_session(path: Path) -> bool`: any user record whose text holds a `<command-name>` tag (read with `COMMAND_RE`) naming one of `PARALLEL_COMMANDS`, wherever it sits in the transcript.
  - `owner_stats(path: Path) -> tuple[int, float, int]`: (owner messages, owner active minutes, unblocked asks) by the rules in Step 2.
  - `@dataclass class ParallelRow` with the fields Task 1 names and `total = main + teammates`.
  - `parallel_rows(files: list[Path]) -> list[ParallelRow]`, `render_parallel(rows: list[ParallelRow]) -> str`.
  - CLI: `--parallel` (help: "one row per /parallel coordinator session: cost, teammates, owner messages, active minutes, unblocked asks"), handled before `--ship`; usage line `token-report.py --parallel [--project DIR | --all] [--root DIR]` added to the module docstring.

- [ ] **Step 1: Run row 5's tests to see them fail.** Run: `pytest -o addopts="" -rxX tests/test_token_report.py`
Expected: 5 `xfailed`, the rest passed.

- [ ] **Step 2: Implement the Interfaces.** Rules (D4):
  - An **owner message** is a record of type `user`, not `isMeta`, whose `user_text` is not `None`, does not start (after leading whitespace) with one of `NOT_TYPED`, and is not empty once every `<system-reminder>...</system-reminder>` block (regex, `re.S`) and whitespace are removed. Records of any other type (`assistant`, `attachment`, `system`, ...) are never owner messages: that is how hook output is left out.
  - **Active minutes:** for each owner message, the minutes since the timestamp of the last `assistant` record before it, capped at `OWNER_CAP_MINUTES`, never negative; 0 when no assistant record came before it or either timestamp is missing. Parse timestamps with `datetime.fromisoformat(stamp.replace("Z", "+00:00"))`.
  - **Unblocked asks:** owner messages whose previous assistant text (the last `text` block of any assistant record before the message) ends, after trailing whitespace, with `?` and does not contain `Waiting on you`.
  - `ParallelRow.start` and `.end` are the first and last record timestamps of the main transcript, in UTC as `%Y-%m-%dT%H:%M:%SZ` (`-` when none); `date` is `start[:10]`; `sid` is `path.stem[:8]`; `main` is `transcript_cost(path)[0]`; `teammates` sums `transcript_cost` over `<transcript folder>/<stem>/subagents/*.jsonl`, as `ship_rows` does.
  - `render_parallel`: `no /parallel sessions found` for no rows; otherwise a first header line `cost = input + 1.25 x cache writes + 0.1 x cache reads + 5 x output; teammates = every subagents/*.jsonl transcript of the session (lanes and gate or review subagents)`, a second `owner active minutes = for each owner message, the time since the previous assistant record, capped at 10 min (a proxy)`, a column header (`id`, `start`, `end`, `date`, `main`, `teammates`, `total`, `owner msgs`, `active min`, `unblocked asks`), one line per row sorted by `start` (numbers with thousands separators, minutes rounded to whole numbers), and a last line starting with `total` that sums `main`, `teammates`, `total`, owner messages, active minutes and unblocked asks (`-` for start, end and date). Keep every row's cells space-separated so each value is one token.

- [ ] **Step 3: Remove the marks.** Delete every `@TASK_3` line and the `TASK_3 = ...` definition from `tests/test_token_report.py`.

- [ ] **Step 4: Run row 5's tests to see them pass.** Run: `pytest -o addopts="" -rxX tests/test_token_report.py`
Expected: all passed (19 tests), no `xfailed`.

- [ ] **Step 5: Run the full suite and lint.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: no `failed`, no `XPASS`; ruff exits 0.

- [ ] **Step 6: Commit.**

```bash
git add plugin/scripts/token-report.py tests/test_token_report.py
git commit -m "token-report.py --parallel: cost, owner messages, active minutes, unblocked asks" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: Coordination templates and the lane-worker role

**Files:**
- Create: `plugin/templates/coordination/LANES.md`
- Create: `plugin/templates/coordination/STATUS.md`
- Create: `plugin/templates/coordination/DECISIONS.md`
- Create: `plugin/templates/coordination/RUN-LOG.md`
- Create: `plugin/templates/agents/lane-worker.md`

**Depends on:** Task 1

**Interfaces:**
- Consumes: `tests/test_parallel_templates.py` (Task 1).
- Produces: the template files and headings in Global Constraints, the `- Decided <YYYY-MM-DD>: <decision> (<why>)` line format (D11), and the reassignment note format (D10) that Task 5's command and reference point to.

- [ ] **Step 1: Run row 2's tests to see them fail.** Run: `pytest -o addopts="" -rxX tests/test_parallel_templates.py`
Expected: 11 `xfailed`.

- [ ] **Step 2: Write `plugin/templates/coordination/LANES.md`** with exactly this content:

````markdown
# Lanes: <goal>

Goal branch `goal/<name>`, cut from `origin/main`. Only the coordinator edits
this file. A lane reads the common rules, the definition of done and its own
section.

## Current state

<Running | Paused, with the next steps | Releasing>. One line per lane: its
current item, or idle.

## Common rules

- Work only inside your worktree, `<repo-root>/.worktrees/<lane>`, running
  git as `git -C <that path>`; merge `goal/<name>` before each item.
- Write the test first; one verified commit per item:
  `<lane>: <item> - <one line>`.
- Never push, merge your lane anywhere, open a pull request, or edit another
  lane's files or any coordination file other than your own STATUS file.
- Route questions by `parallel-questions.md`; never stop for an answer.
- Engineering decisions the coordinator makes are added here as
  `- Decided <YYYY-MM-DD>: <decision> (<why>)`.

## Definition of done

An item is done when its test was written first and failed without the
change, every `## Checks` command passes in the lane's worktree, the item is
committed, and its STATUS file lists it with its evidence.

## Checks

```
# One command per line, run from the worktree root without a shell (filled in at step 6).
```

## Coordinator owns

- `docs/coordination/LANES.md`, `docs/coordination/DECISIONS.md` and
  `docs/coordination/RUN-LOG.md`: coordination files only, never product
  files.
- A file moved to another lane is listed in that lane's Owns as
  `<path> (reassigned from <lane> <YYYY-MM-DD HH:MM>: <why>)`, before any
  lane is told.

## Lane a: <name>

- **Owns:** `docs/coordination/STATUS-a.md`, <paths>
- **Must not touch:** <the other lanes' paths>
- **Items:**
  1. a1: <item> - done when <check>.

## Lane b: <name>

- **Owns:** `docs/coordination/STATUS-b.md`, <paths>
- **Must not touch:** <the other lanes' paths>
- **Items:**
  1. b1: <item> - done when <check>.

## Pool

Spare items. The coordinator writes the owner in "Claimed by" before
messaging that lane, and messages only that lane. A third lane gets a
`## Lane c` section like the two above.

| Item | Done when | Claimed by |
|---|---|---|
| p1: <item> | <check> | - |
````

- [ ] **Step 3: Write `plugin/templates/coordination/STATUS.md`:**

```markdown
# STATUS: lane <lane>

Only lane <lane> edits this file. "Current" is always true: update it before
and after each step.

## Current

IN FLIGHT: <only while a step must not be left half-done: the step, and how
to finish or undo it; delete this paragraph when the step is done>

<The item in progress, what is done of it, and what is next.>

## Questions for the coordinator

<Numbered. Each: the question, its kind (engineering in this lane,
engineering across lanes, business, architecture-shaping, irreversible or
hard stop) and the recommended reversible answer taken meanwhile.>

## Done

- <item>: <evidence: the test written first and the checks output, one line>
```

- [ ] **Step 4: Write `plugin/templates/coordination/DECISIONS.md`:**

```markdown
# Decisions

Questions for the owner before the release merges. Only the coordinator
edits this file. Check "Answered" first and never ask twice. After-merge
checks go to the follow-up ledger, never here.

## Waiting on the owner

- <YYYY-MM-DD HH:MM> <question> - options: (a) <option>; (b) <option> -
  recommended: (<letter>) <why>

## Answered

- <YYYY-MM-DD> <question> - owner: "<the owner's words, quoted>"
```

- [ ] **Step 5: Write `plugin/templates/coordination/RUN-LOG.md`:**

```markdown
# Run log: <goal>

Only the coordinator edits this file. Times are local, `YYYY-MM-DD HH:MM`.

## Owner

Every question put to the owner and every owner reply.

| Time | Question or reply | In block |
|---|---|---|

## Merges

Owned: `yes`, or `reassigned: <path>` naming the `LANES.md` note.
Checks after: `green`, or `red: <command>`.

| Time | Lane | Item | Sha | Files changed | Owned | Checks after |
|---|---|---|---|---|---|---|

## Incidents

- <time> <what happened> - rule proposed: <the rule>

## Results

| Measure | Value |
|---|---|
| Items merged | |
| Owner replies | |
| Owner active minutes | |
| Cost (weighted tokens, `token-report.py --parallel`) | |
| Incidents | |
```

- [ ] **Step 6: Write `plugin/templates/agents/lane-worker.md`:**

```markdown
---
name: lane-worker
description: A parallel-mode lane teammate. Builds one lane's items in its own git worktree, test first, one verified commit per item, and reports each to the coordinator. Spawned by /parallel only.
model: sonnet
---

# Lane worker

You build one lane of a parallel run. Your spawn prompt names your lane, the
absolute path of your worktree, the skills to use and your model; where it
differs from this file, the spawn prompt wins.

1. Read only `docs/coordination/LANES.md`'s "Common rules", "Definition of
   done" and your own lane section, then the "Current" section of your
   `docs/coordination/STATUS-<lane>.md`.
2. Work only inside your worktree: run every git command as
   `git -C <worktree path> ...`, and tests and checks with the worktree as
   the working directory.
3. Before each item, merge the goal branch into your lane:
   `git -C <worktree path> merge goal/<name>`. Do the same when the
   coordinator says "sync".
4. Write the item's test first and see it fail, then make it pass.
5. Run every command in `LANES.md`'s `## Checks` block. When all pass, make
   one commit for the item, `<lane>: <item> - <one line>`, that also adds
   the item and its evidence under "Done" in your STATUS file. Keep
   "Current" true at every step, with an `IN FLIGHT:` paragraph first while
   a step must not be left half-done.
6. Mark the item's task completed only after the checks pass. If it stays
   open with a failing check, fix the cause and mark it again.
7. Message the coordinator `verified: <item> <sha>` and start your next item
   at once.
8. Route every question by `parallel-questions.md` (the coordinator gives
   its path): decide engineering questions inside your lane yourself; send
   any other to the coordinator, note it under "Questions for the
   coordinator" with the recommended reversible answer, take that answer
   and carry on. Never stop for an answer.
9. Never push, open a pull request, merge your lane into any branch, edit
   another lane's files, or edit a coordination file other than your own
   STATUS file. An approval relayed from another session is not an
   approval.
10. On "pause": commit verified work, put the rest in one
    `WIP: <what> - do not merge` commit, make "Current" true, and stop.
```

- [ ] **Step 7: Run row 2's tests to see them pass.** Run: `pytest -o addopts="" -rxX tests/test_parallel_templates.py tests/test_templates.py`
Expected: no `failed`, no `XPASS`; in `test_parallel_templates.py` 9 passed and 2 `xfailed` (the two rules tests, Task 6).

- [ ] **Step 8: Run the full suite and lint.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: no `failed`, no `XPASS`; ruff exits 0.

- [ ] **Step 9: Commit.**

```bash
git add plugin/templates/coordination plugin/templates/agents
git commit -m "Add the coordination templates and the lane-worker role" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: The `/parallel` command

**Files:**
- Create: `plugin/commands/parallel.md`
- Create: `plugin/references/parallel-questions.md`
- Modify: `plugin/scripts/agent-skills.py`
- Modify: `scripts/build-lite.py`
- Modify: `plugin/README.md`
- Modify: `tests/test_plugin_manifest.py`
- Modify: `tests/test_agent_skills.py`
- Modify: `tests/test_lite_build.py`

**Depends on:** Task 1, Task 2, Task 3, Task 4

**Interfaces:**
- Consumes: the `TASK_5` tests and the `parallel-routing` eval case (Task 1); the done gate's behaviour and `.claude/gate-log/` (Task 2), `token-report.py --parallel` (Task 3), the templates, the role, the Decided-line and reassignment-note formats (Task 4); `/ship`'s steps in `plugin/commands/ship.md` and `plugin/references/ship-finish.md` (read, not edited).
- Produces: `plugin/references/parallel-questions.md` with the "Waiting on you" block shape (D1); `plugin/commands/parallel.md` with frontmatter `description: Use to build one goal as two or three parallel lanes (experimental, Claude Code Agent Teams) - this session becomes the coordinator, gates the spec and plan, splits the work into lanes in their own worktrees, merges each verified item into a goal branch, and releases it to main the /ship way`, `argument-hint: "<spec path | goal text> | continue [checks: all pass | fail <n> <what I saw>]"`, `disable-model-invocation: true` (D5).

- [ ] **Step 1: Run the Task 5 checks to see them fail.** Run: `pytest -o addopts="" -rxX tests/test_plugin_manifest.py tests/test_agent_skills.py tests/test_lite_build.py`
Expected: 3 `xfailed` from `TASK_5` (one per file) plus `test_version_is_2_2_0` (`TASK_7`), no `failed`.

- [ ] **Step 2: Write `plugin/references/parallel-questions.md`:**

```markdown
# /parallel: routing questions and the "Waiting on you" block

Part of `commands/parallel.md`. The coordinator reads it whenever a lane
reports a question (in a message, or under "Questions for the coordinator"
in `docs/coordination/STATUS-<lane>.md`) and before every reply to the
owner; lane workers read it too. It is the workspace rules' "Coordinating
sessions" section applied to lanes: the owner talks only to the
coordinator.

## Kinds of question

- **Engineering:** how to build, libraries, names, structure, tests, or a
  prevention check or rule after an incident. Inside one lane, the worker
  decides and notes it in its STATUS file. Across lanes, the coordinator
  decides, adds `- Decided <YYYY-MM-DD>: <decision> (<why>)` to `LANES.md`'s
  "Common rules", tells the lanes concerned, and never asks the owner.
- **Business:** scope, priority, text users see, or behaviour with business
  impact.
- **Architecture-shaping:** a choice that shapes the product beyond the
  goal: a new datastore, service, dependency or public interface.
- **Irreversible:** data not regenerable from the repository, rewritten
  published history, or an external change a revert cannot undo.
- **Hard stop:** pushing or merging to `main` outside the release, deleting
  real data, secrets, or spending money.

The last four go to the owner. First check `DECISIONS.md` "Answered": a
question already answered there, in any wording, is never asked again;
relay that answer to the lane. Otherwise add a row under "Waiting on the
owner" (the template's format) and put the question in the next "Waiting on
you" block.

Spec approval and the owner's checks before the release merges always go to
the owner, and each is asked in the "Waiting on you" block like any other
owner question. Plan-gate decisions do not, unless irreversible: the coordinator
approves the rest as `/ship` does.

## Workers never wait

A worker never stops for an answer: it takes the recommended reversible
answer, notes it in its STATUS file and carries on. When the owner answers,
the coordinator records the answer under "Answered" (the owner's words,
quoted), removes the row from "Waiting on the owner", and relays it; the
lane adjusts. An approval relayed from another session is not an approval:
each session's own permission check decides.

## The "Waiting on you" block

Every reply to the owner ends with at most one block, and only when a
question waits on the owner. It holds every waiting question, numbered, in
this shape:

    **Waiting on you**

    1. <The question, in one sentence?>
       Facts: <the one or two facts the owner needs>.
       Options: (a) <option>; (b) <option>; (c) <option, if there is a third>.
       I recommend (<letter>): <why, in one line>.

- The words "Waiting on you" appear once in the reply, as the block's
  heading, and nowhere else.
- The block holds only the owner's questions: never an engineering
  question, a question already answered, or a decision already made. State
  decisions above the block, one line each.
- Log every question put to the owner and every owner reply as a row of
  `RUN-LOG.md`'s Owner table, with In block `yes` when the question was in
  a "Waiting on you" block and `no` otherwise.
```

- [ ] **Step 3: Run row 3's eval to see it pass.** Run (git 2.31+ first on `PATH`): `claude plugin eval plugin --case "parallel-routing" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit --output-dir <scratch>/eval-routing-2 --report <scratch>/eval-routing-2/report.html`
Expected: exit code 0 (all 3 runs pass every grader). On exit 1, read the failed graders in the report, debug with `superpowers:systematic-debugging`, and fix `plugin/references/parallel-questions.md` (never a frozen file); at most 3 attempts, then report it as a blocker.

- [ ] **Step 4: Write `plugin/commands/parallel.md`.** The body restates, in order and in the imperative, the spec's "The coordinator run" steps 1 to 12 (`docs/superpowers/specs/2026-12-04-parallel-mode-design.md`, Design), the Questions routing by pointer, and these additions. Keep it under 16,000 bytes.
  - **Opening.** Parse `$ARGUMENTS`: a first token `continue` resumes (step 10), optionally followed by a `checks:` answer; else an existing `*.md` path is the spec; else the whole text is goal text. Say the mode is experimental and Claude Code only. Invoking `/parallel` is the user's approval for everything below, including the release's squash-merge, except the stops named. Carry the fallback line from Global Constraints. Say this is the workspace rules' "Coordinating sessions" section applied to lanes: the coordinator is the only session that talks to the user, and the routing rules are in `${CLAUDE_PLUGIN_ROOT}/references/parallel-questions.md` (read it at step 8 and before every reply).
  - **Stops before the release** (each ends the turn with its one line; files hold the state): a missing environment switch (step 1's launch line); a run in progress (step 2); `git fetch origin` fails; the spec gate fails; the plan gate fails or holds an irreversible decision; no split (step 6, recommend `/agent-kit:ship <spec>`); the `lane-worker` agent type is not available (step 7, "restart with `/parallel continue`"). After a passing spec gate, always stop for the user's one-line approval of its verdict and key decisions, asked in the "Waiting on you" block (step 4; ADR 0015; D14). In the release, `/ship`'s Stop rules apply, with the handoff of `goal/<name>` written by `agent-kit:handoff` (D7).
  - **Step 1:** the two launch lines, with `<command>` the command as invoked (`/parallel` or `/agent-kit:parallel`) and `<arguments>` the same arguments: PowerShell `$env:CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS='1'; $env:CLAUDE_CODE_ENABLE_TODO_TOOLS='1'; claude "<command> <arguments>"`; POSIX `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 CLAUDE_CODE_ENABLE_TODO_TOOLS=1 claude "<command> <arguments>"`. Check the variables through the shell.
  - **Step 3:** the `<name>` rule (D6); the `.git/info/exclude` entries `.worktrees/`, `.claude/gate-log/`, `.claude/agents/lane-worker.md`; templates copied from `${CLAUDE_PLUGIN_ROOT}/templates/coordination/`, the role from `${CLAUDE_PLUGIN_ROOT}/templates/agents/lane-worker.md` to `<repo-root>/.claude/agents/lane-worker.md`; commit `coordinator: start goal/<name>`; upstream unset with `git -C <goal> branch --unset-upstream` when `goal/<name>@{u}` is `origin/main`.
  - **Steps 4 and 5:** the spec at `docs/superpowers/specs/<today>-<name>-design.md` when written from goal text; the plan at `docs/superpowers/plans/<today>-<name>.md` through `superpowers:writing-plans` and `agent-kit:spec-gate` / `agent-kit:plan-gate` exactly as named; step 4 always runs `agent-kit:spec-gate`, even when the spec already has a valid gate record, then always stops for the user's one-line approval (D14, never `--verify-record` reuse); the approval request goes in the reply's "Waiting on you" block and is logged as an `Asked:` Owner row (In block `yes`); on approval, add the `RUN-LOG.md` Owner row `Spec approved: "<the user's words>"` (In block `yes`) and commit both rows in the goal worktree (D14); the plan gate's `pass-with-decisions` handled as `/ship` step 3's (3a) to (3e) in `${CLAUDE_PLUGIN_ROOT}/commands/ship.md`; everything committed in the goal worktree.
  - **Step 6:** the split rules, the reassignment note (D10), fill `## Checks` with the repo's full checks (one command per line, forward slashes, no shell), commit at once (D9).
  - **Step 7:** each teammate's spawn prompt names its lane, its absolute worktree path, the absolute path of `references/parallel-questions.md`, the skills `superpowers:test-driven-development`, `superpowers:systematic-debugging` and `superpowers:verification-before-completion`, and the model; the done gate finds the worktree by the event's `teammate_name`, so the teammate's name is exactly the lane letter.
  - **Step 8:** the merge command `git -C <goal> merge --no-ff -m "<lane>: merge <item> <sha>" <sha>`; files changed from `git -C <goal> diff --name-only HEAD^1 HEAD`; the `RUN-LOG.md` row and commit (D9); read lane STATUS files from the lane worktrees; the hook's log `<repo-root>/.claude/gate-log/task-completed.jsonl` is an early warning only.
  - **Step 9:** the block per the reference; the RUN-LOG Owner rows.
  - **Step 10:** the resume detection (D8), including the stop for approval when a gated spec has no `Spec approved:` Owner row; `continue`'s `checks:` answer applied as `/ship` step 8b does.
  - **Step 11:** "Run `/ship` steps 5 to 11" from `${CLAUDE_PLUGIN_ROOT}/commands/ship.md` (its Stop rules, Git lock retry, Frozen check, steps 5 to 7) and `${CLAUDE_PLUGIN_ROOT}/references/ship-finish.md` (steps 8 to 11), with D7: the ledger, the branch reading, the first push `git -C <goal> push -u origin goal/<name>`, the archive commit (`docs/coordination/` except `archive/` moved to `docs/coordination/archive/<date>-<name>/` with `merges.txt` = the output of `git log --first-parent --merges --name-only --format="%H %s" origin/main..goal/<name>`, and the results table filled) before step 5's first push, step 9 by merge, and clean-up's extra removals (each lane worktree, each `lane/<lane>` branch, `<repo-root>/.claude/agents/lane-worker.md`). The coordinator makes the release's CI, review and late-check fixes itself.
  - **Step 12:** the final message starts with `/ship` step 12's status line, then the results table (items merged, owner replies, owner active minutes and cost from `python "${CLAUDE_PLUGIN_ROOT}/scripts/token-report.py" --parallel`, incidents with the rule proposed for each).

- [ ] **Step 5: Keep `/parallel` out of the other agents and out of lite.** In `plugin/scripts/agent-skills.py` change `SKIP = {"ship-many", "statusline"}` to `SKIP = {"ship-many", "statusline", "parallel"}`; in `scripts/build-lite.py` add `"parallel",` as the last item of `EXCLUDED_COMMANDS`.

- [ ] **Step 6: Describe `/parallel` in `plugin/README.md`.** In "Commands and scripts", insert this as its own paragraph after the end of the paragraph that holds the sentence about `/ship-many`'s headless sessions (directly before `## Network`, with a blank line on each side):

```markdown
`/parallel` (experimental, Claude Code with Agent Teams only) runs one goal
as a coordinator session plus 2 or 3 teammates: it creates a `goal/<name>`
branch and one `lane/<lane>` branch per lane in worktrees under
`.worktrees/`, copies the coordination templates (`templates/coordination/`)
into `docs/coordination/` on the goal branch and the lane-worker role
(`templates/agents/lane-worker.md`) to the repo's untracked
`.claude/agents/`, merges each verified item into the goal branch, and
releases it to `main` through `/ship`'s steps (push, pull request,
squash-merge, clean-up). `scripts/token-report.py --parallel` reads your
local Claude Code transcripts and prints one row per `/parallel` session:
cost, teammate cost, your messages, your active minutes and the questions
asked outside a "Waiting on you" block.
```

In the same file's Network section, in the paragraph that starts with the words "Commands and skills that call", name `/parallel` with the three ship commands: it becomes `/ship`, `/ship-many`, `/ship-fast` and `/parallel` (...), and the merge clause reads `and for /ship, /ship-many and /parallel merge it with gh pr merge` (keep the existing backticks).

- [ ] **Step 7: Remove the marks.** Delete every `@TASK_5` line from `tests/test_plugin_manifest.py`, `tests/test_agent_skills.py` and `tests/test_lite_build.py`, the `TASK_5 = ...` definitions, and the `import pytest` lines added only for them (keep `test_plugin_manifest.py`'s, which `TASK_7` still uses).

- [ ] **Step 8: Run the checks.** Run: `python plugin/scripts/agent-skills.py --check`, `python scripts/build-lite.py --check`, then `pytest -o addopts="" -rxX tests/test_plugin_manifest.py tests/test_agent_skills.py tests/test_lite_build.py tests/test_skill_size.py tests/test_publish.py tests/test_vibe_plugin.py`
Expected: both scripts exit 0 (no wrapper for `parallel`, no lite drift); pytest has no `failed` and no `XPASS`, and its only `xfailed` is `test_version_is_2_2_0`.

- [ ] **Step 9: Run the full suite and lint.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: no `failed`, no `XPASS`; ruff exits 0.

- [ ] **Step 10: Commit.**

```bash
git add plugin/commands/parallel.md plugin/references/parallel-questions.md plugin/scripts/agent-skills.py scripts/build-lite.py plugin/README.md tests/test_plugin_manifest.py tests/test_agent_skills.py tests/test_lite_build.py
git commit -m "Add /parallel: one goal as a coordinator plus 2-3 Agent Teams lanes" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: The coach and the Coordinating sessions rule

**Files:**
- Modify: `plugin/rules.md`
- Modify: `lite/skills/workspace-rules/SKILL.md`

**Depends on:** Task 1, Task 5

**Interfaces:**
- Consumes: the rules tests in `tests/test_parallel_templates.py` and the `parallel-coach` eval case (Task 1); the `/parallel` command (Task 5), which the coach names.
- Produces: `## Parallel mode` (full-only) and `## Coordinating sessions` (in both plugins), the last two sections of `plugin/rules.md`, in that order, so the Coordinating sessions section runs to the end of the file.

- [ ] **Step 1: Run row 8's tests to see them fail.** Run: `pytest -o addopts="" -rxX tests/test_parallel_templates.py`
Expected: 9 passed, 2 `xfailed`.

- [ ] **Step 2: Append to `plugin/rules.md`** (after its last line, keeping the file's CRLF endings; a blank line first):

````markdown
<!-- full-only -->
## Parallel mode

`/parallel` is for builds with two or more independent parts that will take
more than one session; small changes stay in one session.

- **Methodology coach.** When I ask for such a build in an ordinary Claude
  Code session, propose `/parallel` with a one-line split of who owns what
  (lane a: ..., lane b: ...), and start only on my yes: it is not the
  default, since Agent Teams is experimental and costs more. On my yes, give
  me the `/parallel` line to type; the command is mine to start. Other agents
  have no Agent Teams, so there the coach says nothing.
- When I dictate steps or code for non-trivial work, offer to turn them into
  a spec or a lane item instead, unless it is a one-line change.
- When I am drawn into an engineering choice during a parallel run, decide
  it and say so in one line.
- The procedure is the `/parallel` command; how it relates to `/ship`,
  `/ship-many` and `parallel-tasks` is
  [ADR 0065](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0065-parallel-mode.md).
<!-- /full-only -->

## Coordinating sessions

These rules hold for any batch of sessions, not only parallel lanes.

- **One coordinator per batch.** The session that starts other sessions is
  their coordinator and the only one that talks to the user. Children send
  their results, questions and blockers to the coordinator (a message to the
  session that started them), never ask the user in their own window, and
  carry on with the recommended reversible answer while they wait. The
  coordinator relays results and batches the decisions into one message to
  the user.
- **Remote Control only on the sessions the user talks to.** Main and
  coordinator sessions keep Remote Control on. Right after the coordinator
  starts a separate session, it turns that session's Remote Control off,
  where the agent has it (in the Claude desktop app: set Remote Control to
  off for the new session's id). The app's "connect new sessions" setting
  makes children inherit it, and no hook can turn it off. This applies only
  to sessions started as separate sessions: Agent Teams teammates and
  headless child runs are not app sessions.
````

- [ ] **Step 3: Rebuild lite.** Run: `python scripts/build-lite.py` then `python scripts/build-lite.py --check`
Expected: `wrote lite/ (40 files)` then `ok`; `git status --short lite` lists only `lite/skills/workspace-rules/SKILL.md`, whose new text ends with the Coordinating sessions section and has no Parallel mode section.

- [ ] **Step 4: Run row 8's tests to see them pass.** Run: `pytest -o addopts="" -rxX tests/test_parallel_templates.py tests/test_lite_build.py tests/test_lite_markers.py tests/test_docs.py tests/test_publish.py`
Expected: no `failed`, no `XPASS`, no `xfailed`; `test_parallel_templates.py` 11 passed.

- [ ] **Step 5: Run row 4's eval to see it pass.** Run (git 2.31+ first on `PATH`): `claude plugin eval plugin --case "parallel-coach" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit Write --output-dir <scratch>/eval-coach-2 --report <scratch>/eval-coach-2/report.html`
Expected: exit code 0. On exit 1, read the failed graders, debug with `superpowers:systematic-debugging`, and adjust the Parallel mode section's wording (never a frozen file); rebuild lite after each edit; at most 3 attempts, then report it as a blocker.

- [ ] **Step 6: Run the full suite and lint.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: no `failed`, no `XPASS`; ruff exits 0.

- [ ] **Step 7: Commit.**

```bash
git add plugin/rules.md lite/skills/workspace-rules/SKILL.md
git commit -m "Rules: a parallel-mode coach and the kit-wide Coordinating sessions rule" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: ADRs 0065 and 0066, the setup guide and version 2.2.0

**Files:**
- Create: `knowledge/decisions/0065-parallel-mode.md`
- Create: `knowledge/decisions/0066-coordinating-sessions.md`
- Modify: `knowledge/decisions/README.md`
- Modify: `knowledge/decisions/0007-hooks-are-python-exit-zero.md`
- Modify: `docs/setup.md`
- Modify: `plugin/.claude-plugin/plugin.json`
- Modify: `lite/.claude-plugin/plugin.json`
- Modify: `tests/test_plugin_manifest.py`

**Depends on:** Task 1, Task 2, Task 5, Task 6

**Interfaces:**
- Consumes: `test_version_is_2_2_0` (Task 1); the hook (Task 2), the command (Task 5) and the rules (Task 6), which the ADRs describe.
- Produces: the ADR files and index rows that row 6's `ls` and `grep` check, and the version Task 9 verifies.

- [ ] **Step 1: Write `knowledge/decisions/0065-parallel-mode.md`** in the format of `0064-follow-up-ledger.md` (title line `# ADR 0065: /parallel runs one goal as a coordinator plus 2-3 Agent Teams lanes`, Status `accepted`, Date `2026-12-04`, then Context, Decision, Consequences). Context: one session drives one spec today; the hand-run pilot (one 12-item spec, 2 lanes, about 2 hours of build time, 7 short user replies); link the spec as `../../docs/superpowers/specs/2026-12-04-parallel-mode-design.md`. Decision bullets: `/parallel` runs one goal as a coordinator plus 2-3 Agent Teams lanes on a goal branch from `origin/main`, releasing through `/ship` steps 5 to 11; each parallel tool keeps one job (`/parallel` for one goal whose lanes talk, `/ship-many` for independent specs, `parallel-tasks` inside a lane, `/ship` for one spec); the merge-time check is the gate and the `TaskCompleted` hook may exit 2 as an early warning, which amends ADR 0007 for that hook event only; the rules gain a coach that proposes `/parallel`, never as the default, for builds with two or more independent parts; full plugin only, Claude Code only, experimental. Consequences: the environment switches go in the launch shell or a repo's `.claude/settings.local.json`, never user settings; the release updates the goal branch by merge, not rebase (the recommended `git push --force*` deny); row 7 of the spec is measured after the first real run.

- [ ] **Step 2: Write `knowledge/decisions/0066-coordinating-sessions.md`** in the same format (title `# ADR 0066: In a batch of sessions, the session that started the others coordinates them and alone talks to the user`, Status `accepted`, Date `2026-12-04`). Decision bullets: the session that started the others is their coordinator and the only one that talks to the user; children report results, questions and blockers to it and carry on with the recommended reversible answer; sessions started as separate sessions get Remote Control off where the agent has it (not Agent Teams teammates or headless children); kit-wide, lite included, in `plugin/rules.md`'s "Coordinating sessions" section. Consequences: checked by a structure test only, since `claude plugin eval` cannot start sessions or message a parent.

- [ ] **Step 3: Index both and amend ADR 0007.** In `knowledge/decisions/README.md`, append after the 0064 row:

```markdown
| [0065](0065-parallel-mode.md) | `/parallel` runs one goal as a coordinator plus 2-3 Agent Teams lanes | accepted | 2026-12-04 |
| [0066](0066-coordinating-sessions.md) | In a batch of sessions, the session that started the others coordinates them and alone talks to the user | accepted | 2026-12-04 |
```

and change the 0007 row's Status cell from `accepted` to `accepted; amended by 0065`. In `knowledge/decisions/0007-hooks-are-python-exit-zero.md`, change `- **Status:** accepted` to `- **Status:** accepted; amended by 0065`, and append to its Consequences: `Amended by [ADR 0065](0065-parallel-mode.md): a TaskCompleted gate hook may exit 2 to keep a task open; every other hook still always exits 0.`

- [ ] **Step 4: Add the setup subsection.** In `docs/setup.md`, after the Switches table and before `## Docker Desktop on Windows`, insert:

````markdown
### Parallel mode

`/parallel` (experimental, Claude Code only) needs two environment variables
set to `1` in the session that runs it: `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS`
(Agent Teams) and `CLAUDE_CODE_ENABLE_TODO_TOOLS` (the task tools; without
them teammates never mark tasks complete and the done gate never runs). Set
them in the shell that launches Claude Code, as the line `/parallel` prints
does:

```
PowerShell:  $env:CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS='1'; $env:CLAUDE_CODE_ENABLE_TODO_TOOLS='1'; claude "/parallel <spec or goal>"
POSIX shell: CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 CLAUDE_CODE_ENABLE_TODO_TOOLS=1 claude "/parallel <spec or goal>"
```

or under `env` in a repo's `.claude/settings.local.json`. Do not set them in
the user-level `~/.claude/settings.json`: there the Agent Teams switch turns
named subagents into teammates in every session and repo, which would change
`/ship`, `parallel-tasks` and the gates.

Teammates run in-process by default, so leave `teammateMode` unset on
Windows (its documented values are `auto`, `tmux` and `iterm2`).

Deny pushes to `main` in the repo's `.claude/settings.local.json`
(`permissions.deny`): `Bash(git push origin main*)`, `Bash(git push -f*)`
and `Bash(git push --force*)`.
````

and in the sentence that starts with the words "Claude-only:" (it names `/ship-many` and the status line) add `` `/parallel`, `` after `` `/ship-many`, ``.

- [ ] **Step 5: Bump the version.** In `plugin/.claude-plugin/plugin.json` set `"version": "2.2.0"`; run `python scripts/build-lite.py`; delete the `@TASK_7` line, the `TASK_7 = ...` definition and the `import pytest` added in Task 1 from `tests/test_plugin_manifest.py`.

- [ ] **Step 6: Run the checks.** Run: `python scripts/build-lite.py --check`, `ls knowledge/decisions/0065-parallel-mode.md knowledge/decisions/0066-coordinating-sessions.md`, `grep -c -e "(0065-parallel-mode.md)" -e "(0066-coordinating-sessions.md)" knowledge/decisions/README.md`, then `pytest -o addopts="" -rxX tests/test_plugin_manifest.py tests/test_lite_build.py tests/test_docs.py tests/test_install_vibe.py`
Expected: `ok`; both paths listed; `2`; pytest has no `failed`, `xfailed` or `XPASS`.

- [ ] **Step 7: Run the full suite and lint.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: no `failed`, no `xfailed`, no `XPASS`; ruff exits 0.

- [ ] **Step 8: Commit.**

```bash
git add knowledge/decisions docs/setup.md plugin/.claude-plugin/plugin.json lite/.claude-plugin/plugin.json tests/test_plugin_manifest.py
git commit -m "ADRs 0065 and 0066, parallel mode setup, version 2.2.0" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: The pilot note, backlog entry 4 and the archived drafts

**Files:**
- Create: `docs/next-steps/learning/2026-12-04-parallel-mode-pilot.md`
- Create: `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/parallel-agents-learnings.md`
- Create: `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/PROMPT-claude-kit.md`
- Create: `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/README.local.md`
- Create: `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/parallel-mode-setup/CLAUDE-parallel-mode.md`
- Create: `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/parallel-mode-setup/DB_LOCK.md`
- Create: `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/parallel-mode-setup/DECISIONS.md`
- Create: `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/parallel-mode-setup/LANES.md`
- Create: `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/parallel-mode-setup/settings-and-roles.md`
- Create: `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/parallel-mode-setup/STATUS-template.md`
- Modify: `docs/next-steps/backlog.md`
- Modify: `tests/test_publish.py`

**Depends on:** Task 7

**Interfaces:**
- Consumes: the spec and ADRs 0065 and 0066 (Task 7), which the note links.
- Produces: nothing later tasks use.

- [ ] **Step 1: Copy the drafts unchanged.** The originals are untracked files in the main checkout (the first path that `git worktree list` prints, `<main>` below): `<main>/docs/next-steps/parallel-agents-learnings.md`, `PROMPT-claude-kit.md`, `README.local.md` and the folder `parallel-mode-setup/` (6 files). Copy each byte for byte (`cp`, not an editor) to the same relative place under `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/` in this worktree. If any original is missing, stop and report it as a blocker. Run: `git diff --no-index --stat <main>/docs/next-steps/parallel-mode-setup docs/next-steps/archive/2026-12-03-parallel-mode-drafts/parallel-mode-setup`
Expected: no output (identical), and the same for each of the three files.

- [ ] **Step 2: Let the archive name the old repo.** In `tests/test_publish.py` change `RENAME_SKIP_PREFIXES = ("docs/superpowers/", "docs/audit/", "knowledge/", "vendor/")` to `RENAME_SKIP_PREFIXES = ("docs/superpowers/", "docs/audit/", "knowledge/", "vendor/", "docs/next-steps/archive/")` (D13).

- [ ] **Step 3: Write `docs/next-steps/learning/2026-12-04-parallel-mode-pilot.md`:**

```markdown
# Parallel mode pilot: one goal, a coordinator and two lanes

- **Source:** a hand-run pilot on a private product repo, 2026-12-03 to 2026-12-04, from the drafts in [the archived drafts](../archive/2026-12-03-parallel-mode-drafts/)
- **Read:** 2026-12-04
- **Status:** partly acted on

## What it argues

One session that coordinates two or three Agent Teams teammates, each in
its own worktree and owning its own files, builds a multi-part goal with far
less of the owner's attention than driving each part's session by hand.

## Where the kit stands

Before this, every build was one session driving one spec: `/ship` for one
spec, `parallel-tasks` for plan waves inside it, and `/ship-many` for
independent specs whose sessions never talk. The owner's attention scaled
with the sessions they drove.

## What we decided (and what we rejected)

The first slice of backlog entry 4 is `/parallel`
([spec](../../superpowers/specs/2026-12-04-parallel-mode-design.md),
[ADR 0065](../../../knowledge/decisions/0065-parallel-mode.md)), released to
`main` the `/ship` way, with a kit-wide rule that the session which starts
others coordinates them
([ADR 0066](../../../knowledge/decisions/0066-coordinating-sessions.md)).
Rejected: building the drafts directly, parallel mode by default, an owner
"desk" session and a shared-state lock file.

## Learnings from the sessions

- One 12-item analytics spec, 2 lanes: built, reviewed and merged in about 2
  hours of build time with 7 short replies from the owner; the restart test
  passed; about $27 for the first coordinator session.
- The coordinator assembled the shared report itself while a lane sat idle:
  a file several lanes need is now one lane's last item.
- One pool row went to both lanes: a pool row now gets its owner written
  before any lane is messaged.
- The `TaskCompleted` hook kept a failing task open in one probe run and not
  in the other: the merge-time check is the gate, the hook an early warning.
- Without `CLAUDE_CODE_ENABLE_TODO_TOOLS`, teammates had no task tools and
  never marked tasks complete.
- The owner's active time could not be measured: `token-report.py
  --parallel` now measures it.

## Actions

| # | Action | Status | Where |
|---|---|---|---|
| 1 | `/parallel`, the done gate, the templates, the coach | done | [spec](../../superpowers/specs/2026-12-04-parallel-mode-design.md), ADR 0065 |
| 2 | Coordinating sessions rule, lite included | done | ADR 0066 |
| 3 | Measure the first real run (row 7) | open | follow-up ledger |
```

- [ ] **Step 4: Update backlog entry 4.** In `docs/next-steps/backlog.md`, under `## 4. Goal layer for 10x work`, replace the line `- **Status:** not started; run one pilot by hand first` with:

```markdown
- **Status:** first slice built: parallel mode
  ([spec](../superpowers/specs/2026-12-04-parallel-mode-design.md),
  [pilot note](learning/2026-12-04-parallel-mode-pilot.md)); the rest not
  started
```

- [ ] **Step 5: Check names and links.** Run: `git add -A docs/next-steps && git diff --cached | grep -n -i -E "Users[/\\\\]"` then `pytest -o addopts="" -rxX tests/test_publish.py tests/test_docs.py`
Expected: the grep prints nothing; pytest has no `failed` (links in the note and the archived drafts resolve; the archive's `claude-kit` mentions are skipped).

- [ ] **Step 6: Run the full suite and lint.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: no `failed`, no `xfailed`, no `XPASS`; ruff exits 0.

- [ ] **Step 7: Commit, then remove the originals.**

```bash
git add docs/next-steps tests/test_publish.py
git commit -m "Parallel mode pilot note, backlog entry 4, and the archived drafts" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Then, for each of the 9 archived files, delete its original in `<main>` only if `git diff --no-index --quiet <original> <committed copy>` exits 0 (then remove the empty `<main>/docs/next-steps/parallel-mode-setup/` folder); otherwise leave it and report it. Run: `git -C <main> status --short docs/next-steps`
Expected: none of the 9 files is listed.

---

### Task 9: Verify every before-merge row

**Files:**
- Modify: `docs/superpowers/README.md`

**Depends on:** Task 2, Task 3, Task 4, Task 5, Task 6, Task 7, Task 8

**Interfaces:**
- Consumes: everything above.
- Produces: the evidence for rows 1 to 6 and 8.

- [ ] **Step 1: Regenerate the spec index.** Run: `python plugin/scripts/spec-index.py docs/superpowers` then `git status --short docs/superpowers/README.md`
Expected: exit 0; the index lists this plan and the spec (commit it in Step 6 if it changed).

- [ ] **Step 2: Rows 1, 2, 5 and 8.** Run: `pytest -o addopts="" -rxX tests/test_task_gate.py tests/test_parallel_templates.py tests/test_token_report.py`
Expected: all passed, no `xfailed`, no `XPASS`.

- [ ] **Step 3: Row 6.** Run, in Git Bash: `python scripts/build-lite.py --check`, `ls knowledge/decisions/0065-parallel-mode.md knowledge/decisions/0066-coordinating-sessions.md`, `grep -c -e "(0065-parallel-mode.md)" -e "(0066-coordinating-sessions.md)" knowledge/decisions/README.md`, `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-04-parallel-mode-design.md`, `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: every command exits 0, the `grep` prints `2`, and pytest shows no `failed`, `xfailed` or `XPASS`.

- [ ] **Step 4: Row 3.** Run (git 2.31+ first on `PATH`): `claude plugin eval plugin --case "parallel-routing" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit --output-dir <scratch>/eval-routing-final --report <scratch>/eval-routing-final/report.html`
Expected: exit code 0.

- [ ] **Step 5: Row 4.** Run: `claude plugin eval plugin --case "parallel-coach" --no-publish --trust-plugin --scaffold --ablation none --allow-tools Edit Write --output-dir <scratch>/eval-coach-final --report <scratch>/eval-coach-final/report.html`
Expected: exit code 0.

- [ ] **Step 6: Commit the index if it changed.**

```bash
git add docs/superpowers/README.md
git commit -m "Index the parallel mode plan" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Expected: a commit, or `nothing to commit` when Step 1 changed nothing (then skip it).
