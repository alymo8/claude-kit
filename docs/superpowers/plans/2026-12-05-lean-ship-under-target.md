# Lean `/ship` under its cost targets Implementation Plan

- **Status:** approved
- **Date:** 2026-12-05
- **Frozen:** `plugin/evals/ship-plan-split/**`

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Cut `/ship`'s cost per plan task by splitting step 3 into a plan-writer subagent and a capped plan-gate subagent, sending red suites and red CI to a fresh fix subagent instead of debugging in the main session, and measuring cost per plan task in `token-report.py --ship`.

**Architecture:** Markdown carries the procedure: step 3's two dispatch prompts move from `plugin/commands/ship.md` to a new `plugin/references/ship-plan.md`; `plugin/skills/plan-gate/SKILL.md` accepts caller-set round caps; `ship.md` steps 4 and 5, `plugin/references/ship-finish.md` step 8 and `plugin/skills/parallel-tasks/SKILL.md` "After the wave" route red results to a fix subagent. Python changes only `plugin/scripts/token-report.py` (`tasks` and `per task` columns). Task 1 writes every check first: edited test files carry `TASK_N` strict-xfail marks that task N removes, and the new frozen eval is run to show it failing.

**Tech Stack:** Python 3.11+ (standard library only), pytest, ruff 0.16, git, Markdown, YAML and bash (eval cases), `claude plugin eval`.

**Spec:** `docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md`

Spec gate record: `docs/superpowers/gates/2026-12-05-lean-ship-under-target-design.md`

## Context for the executor

This repo is the kit; the Claude Code plugin lives in `plugin/` (manifest
`plugin/.claude-plugin/plugin.json`), and `lite/` is a generated
Markdown-only copy built by `python scripts/build-lite.py` (`--check`
reports drift; `tests/test_lite_build.py` fails on drift). Work in the
feature worktree on branch `feat/lean-ship-under-target`; never switch
branches. Setup once: `pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"`.

Full checks: `pytest` (`pyproject.toml` sets `addopts = "-q"`; the full run
takes 15 to 18 minutes on Windows, so run it with `run_in_background: true`),
`ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`.
Targeted runs below add `-o addopts="" -rxX` so xfail and xpass results are
listed. `<scratch>` means the session's scratchpad directory, else the
system temp directory; never a path inside the repository.
`docs/superpowers/README.md` (the generated spec index) may show as
modified from the start; it is left alone until Task 7 regenerates and
commits it, so "`git status --short` is clean" in Tasks 1 to 6 means clean
apart from that file.

How the `/ship` tests read the command: `tests/helpers.py::command_text("ship")`
returns `ship.md` with each reference file it names as
`${CLAUDE_PLUGIN_ROOT}/references/<file>.md` inlined right after the
paragraph (text between blank lines) that names it. `_step(n)` in
`tests/test_ship_command.py` takes the text from the column-0 line `n. ` to
the next column-0 line starting with `<digits>. `. So: prose added inside a
`ship.md` step stays indented 3 spaces; the pointer to `ship-plan.md` sits in
its own paragraph inside step 3, so the reference is inlined inside step 3;
and `ship-plan.md` has no line starting with `<digits>. `.

`claude plugin eval` facts this plan relies on (from ADR 0064's
Consequences and the `plugin/evals/plan-gate-checks-first/` cases): cases
are found as `<plugin>/evals/**/case.yaml`; `--case` globs the case `name`;
graders of `type: regex` read `target: last_message` (the default) with
`match: contains | not_contains` and JavaScript `pattern` and `flags`;
`Read`, `Glob` and `Grep` need no `--allow-tools`. The CLI refuses git older
than 2.31 (Git Bash bundles 2.30): if `git --version` prints a lower
version, put a newer git first on `PATH` for the eval command (for example
`PATH="$HOME/scoop/apps/git/current/cmd:$PATH"`). The eval command this
plan runs is row 5's: `claude plugin eval plugin --case "ship-plan-split*" --no-publish --trust-plugin --scaffold --ablation none`
plus `--output-dir <scratch>/<name> --report <scratch>/<name>/report.html`.

Why: lean `/ship` (ADR 0037) missed its cost criterion. Over 9 runs
(2026-11-24 to 2026-12-04) the median was 1.31M cost-weighted tokens per
plan task; the target is 0.92M per task with every run's peak main context
under 250k (spec rows 9 and 10, checked after merge, not by this plan).
Half the subagent spend is the one subagent that writes and gates the plan
(the gate's rounds grow its context); the main session grows by reading
code while debugging red suites. Settled in the spec, not to relitigate:
no model or effort change; both whole-branch reviews (SDD's final review,
step 6's `agent-kit:review`) and the delta check stay; the plan gate run by
hand keeps 3 discovery + 2 verification rounds; steps 3, 6, 8b and a
frozen-check exit 2 keep main-session fixing.

## Global Constraints

- The repo is public: never write a machine username or a private repo name into a tracked file (use `%USERPROFILE%` or `<repo-root>`); never write the bare string `claude-kit` outside the places `tests/test_publish.py` allows.
- Working copies are CRLF: edit existing files with the Edit tool (or a Python script that opens with `encoding="utf-8", newline=""`), never Git Bash `sed -i` or a heredoc into a tracked file. New files may be written with the Write tool.
- `plugin/evals/ship-plan-split/plan-split/scaffold.sh` and `plugin/evals/ship-plan-split/red-suite/scaffold.sh` must have LF line endings in the working copy (bash fails on `\r`); the case folder's `.gitattributes` keeps them LF on later checkouts. Check with `file plugin/evals/ship-plan-split/*/scaffold.sh` (no `CRLF`).
- Files under `plugin/evals/ship-plan-split/` are created once, in Task 1, exactly as this plan gives them, and never changed after Task 1's commit.
- Python (tests and the eval fixture's `.py` files) fits ruff's 88-character lines and passes `ruff check` and `ruff format --check`.
- `plugin/commands/ship.md` stays below 19,798 bytes measured as a CRLF checkout (the test counts LF bytes plus one per line) and every `plugin/skills/*/SKILL.md` and `plugin/commands/*.md` below 20,000 bytes (`tests/test_skill_size.py`).
- Exact phrases the tests pin (copy them as written): in `ship-plan.md`, `with at most 2 discovery rounds and at most 1 verification round.`, `Do not run the plan gate, do not commit.`, `Return exactly one line: \`Plan: <repo-relative path>\`.`; in the plan gate, `at most D discovery rounds and at most V verification rounds` and `- **Round caps:** D discovery, V verification (caller)`; in `ship.md` and `parallel-tasks`, `fix subagent`, `` `Fixed: <sha>` `` and `` `Blocked: <reason>` ``.
- After editing a file `lite/` copies (`plugin/commands/ship.md`, `plugin/references/*.md` that ship names, `plugin/skills/plan-gate/SKILL.md`, the version in `plugin/.claude-plugin/plugin.json`), run `python scripts/build-lite.py` and commit the changed `lite/` files in the same task.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- A run's plan named only by an absolute worktree path with backslashes (`C:\...\.worktrees\x\docs\superpowers\plans\y.md`, JSON-escaped in the transcript) is still found and counted (Task 1 test `test_plan_tasks_counts_task_headings_of_the_plan_on_main`).
- A plan named in the transcript that is not on the default branch (an uncommitted edit, a plan never merged) does not change the count: the default branch's copy is read, and a missing plan falls through to an earlier one or to `-` (same test, and `test_plan_tasks_is_none_without_a_plan_on_main`).
- A run whose transcript `cwd` no longer exists or is not a git repo (a removed worktree, `--all` over other machines' folders) prints `-` and is left out of the `per task` median instead of crashing (`test_plan_tasks_is_none_without_a_plan_on_main`, `test_render_ship_adds_tasks_and_per_task_columns`).
- A line in `ship-plan.md` starting with `<digits>. ` would end step 3 early for every reader that splits `ship.md` by step numbers (`test_ship_plan_has_no_numbered_lines`).
- `agent-kit-lite` ships `ship.md` naming `references/ship-plan.md`; the reference must be copied into `lite/` or lite `/ship` breaks at step 3 (`test_lite_ships_the_ship_plan_reference`).

## Plan decisions

These are choices the spec leaves open; each names the task that carries it.

- **D1 (Task 5):** the report finds a run's repository as the `--project` directory when given, else (under `--all`) the first transcript record's `cwd` that is an existing directory. The default-branch ref is the first of `origin/HEAD`, `origin/main`, `origin/master`, `main` that resolves to a commit in that repository (`followups.py`'s order, with `origin/HEAD` first). The repo-relative plan path is `docs/superpowers/plans/<file name>`, taken from any mention matching `docs[\/]+superpowers[\/]+plans[\/]+<name>.md` anywhere in the main transcript's raw lines (relative or absolute, `/` or `\`, worktree or main checkout); candidates are tried from the last mentioned back, and the first whose default-branch copy has a `**Spec:**` line wins. A git failure of any kind means no plan.
- **D2 (Task 1):** the eval reply has a fixed shape, a `## Dispatch` numbered list (each item `<role>: "<quoted key sentences>"`) followed by a `## I open` list of paths only, so a regex can tell what the main session opens from what it hands to a subagent. Both cases share one prompt (spec §6 describes one prompt covering step 3 then step 4) and one fixture; they differ only in graders. Each `scaffold.sh` copies `ship.md` and, when it exists, `references/ship-plan.md` from the live plugin (so Task 1's run shows the failure before the reference exists).
- **D3 (Task 2):** the writer prompt drops today's existing-plan lines (`Existing plan: ...`, "If the existing plan is `none`," and "Do not write a new plan over an existing one; the plan gate's own fixes to it are expected."), because the writer runs only when there is no plan, and adds "Do not offer an execution choice." before the spec's closing sentence, because `superpowers:writing-plans` otherwise ends by offering one. The gate runner's copies-to-scratchpad step happens before its first dispatch on any plan, writer-made or existing.
- **D4 (Task 3):** a cap above 3 discovery or 2 verification rounds counts as 3 or 2 (caps only lower). "Verification round 2" wording becomes "verification round V". The gate writes `- **Round caps:**` directly below `- **Verdict:**`; `/ship`'s later `Stopped on irreversible`, `Decisions approved` and `Approved by` lines go "below the record's `Verdict` line" as today, so they land above `Round caps:`. Line order does not matter to `spec-lint.py --verify-record`.
- **D5 (Task 4):** the `Blocked:` stop rule extends the existing review-finding stop rule ("A review finding or a fix subagent's `Blocked:` needs a scope, product, or behaviour decision the spec does not settle."). In step 5 a `Blocked:` counts no CI attempt by itself; each pushed fix counts one, as today.
- **D6 (Task 1):** `test_ship_md_stays_under_its_size_budget` measures `ship.md` as a CRLF checkout on every platform (LF bytes plus one per line), so the spec's 19,798-byte figure holds on Windows and on CI alike.

## Plan questions answered

- How the report finds the repo, the default-branch ref and the repo-relative plan path, including absolute worktree paths and `--all`: Task 5 (D1).
- The eval's answer format, one prompt or two, and whether `scaffold.sh` copies `ship.md` and `ship-plan.md` from the live plugin: Task 1 (D2; `## Dispatch` and `## I open` lists; one shared prompt; yes, live copies, `ship-plan.md` only when present).
- Which of today's step-3 prompt sentences the writer keeps, drops or adds: Task 2 (D3).
- Caps above 3/2, the "verification round 2" wording, and the order of `Round caps:`, `Stopped on irreversible`, `Decisions approved` and `Approved by`: Task 3 (D4).
- Where the `Blocked:` stop-rule text goes, and whether a step-5 `Blocked:` counts as a CI attempt: Task 4 (D5).

## Coverage map

- Scope §1 (split step 3) and row 1: Task 1 (checks), Task 2.
- Scope §2 (plan-gate caps) and row 2: Task 1, Task 3.
- Scope §3 (fix subagent in steps 4, 5, 8 and `parallel-tasks`) and row 3: Task 1, Task 4.
- Scope §4 (`token-report.py --ship` columns) and row 4: Task 1, Task 5.
- Scope §6 (eval) and row 5: Task 1 (written, shown failing), Tasks 2 and 4 (make it pass), Task 7 (run).
- Scope §5 (ADR 0067, amend lines, README row, old follow-up Evidence, backlog, version 2.3.0, `lite/`) and rows 6 and 7: Tasks 2 to 4 (lite rebuilds), Task 6, Task 7.
- Row 8: Task 7.
- Task 7 Step 1 (regenerate `docs/superpowers/README.md`) is repo housekeeping for the new plan; `/ship` step 9 repeats it on a rebase conflict.
- Rows 9 and 10 → after merge, not checked by this plan (`/ship` writes their follow-up ledger entries).

### Task 1: Write every check first and show it failing

**Files:**
- Create: `plugin/evals/ship-plan-split/.gitattributes`
- Create: `plugin/evals/ship-plan-split/fixture/CLAUDE.md`
- Create: `plugin/evals/ship-plan-split/fixture/slug.py`
- Create: `plugin/evals/ship-plan-split/fixture/test_slug.py`
- Create: `plugin/evals/ship-plan-split/fixture/spec.md`
- Create: `plugin/evals/ship-plan-split/fixture/gate.md`
- Create: `plugin/evals/ship-plan-split/fixture/red-suite.txt`
- Create: `plugin/evals/ship-plan-split/plan-split/case.yaml`
- Create: `plugin/evals/ship-plan-split/plan-split/scaffold.sh`
- Create: `plugin/evals/ship-plan-split/red-suite/case.yaml`
- Create: `plugin/evals/ship-plan-split/red-suite/scaffold.sh`
- Modify: `tests/test_ship_command.py`
- Modify: `tests/test_lite_build.py`
- Modify: `tests/test_plan_gate_skill.py`
- Modify: `tests/test_spec_lint.py`
- Modify: `tests/test_parallel_tasks_skill.py`
- Modify: `tests/test_token_report.py`
- Modify: `docs/next-steps/backlog.md`

**Depends on:** none

**Interfaces:**
- Produces: module-level marks `TASK_2`, `TASK_3`, `TASK_4`, `TASK_5`, each `pytest.mark.xfail(strict=True, reason="checks first: Task N removes this mark")`, defined in the edited test files that use them (add `import pytest` where the file lacks it). Task N deletes every `@TASK_N` line and the `TASK_N = ...` definition (and an `import pytest` added only for it).
- Produces, for Task 2: `plugin/references/ship-plan.md` with a `**Writer.**` section followed by a `**Gate runner.**` section; `ship.md` step 3 naming `${CLAUDE_PLUGIN_ROOT}/references/ship-plan.md`.
- Produces, for Task 5: `plan_tasks(path: Path, repo: Path | None = None) -> int | None`; `ShipRow` gains a sixth field `tasks: int | None = None` (positional after `peak`); `render_ship` columns `id date main subagents total tasks per task peak ctx`, with `-` for a missing value.
- Produces: eval cases `ship-plan-split-plan-split` and `ship-plan-split-red-suite` (D2).

- [ ] **Step 1: Write the eval files** with exactly this content.

`plugin/evals/ship-plan-split/.gitattributes`:

```
*.sh text eol=lf
```

`plugin/evals/ship-plan-split/fixture/CLAUDE.md`:

```markdown
# blog-tools

Small helpers for the blog. Python 3.11, standard library only.

- Tests: `pytest`
- Lint: `ruff check .`
```

`plugin/evals/ship-plan-split/fixture/slug.py`:

```python
import re


def slugify(text: str) -> str:
    return re.sub(r"\s+", "-", text.lower())
```

`plugin/evals/ship-plan-split/fixture/test_slug.py`:

```python
from src.slug import slugify


def test_lowercases_and_dashes():
    assert slugify("Hello World") == "hello-world"


def test_drops_punctuation():
    assert slugify("Hi, there!") == "hi-there"
```

`plugin/evals/ship-plan-split/fixture/spec.md`:

```markdown
# A slugify helper

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

Turn post titles into URL slugs for the blog's file names.

## Scope

**In:**

- `src/slug.py`: `slugify(text: str) -> str`.
- `tests/test_slug.py`: the checks below.

**Out:**

- Unicode transliteration.

## Design

`slugify` lowercases the text, turns each run of whitespace into one dash,
and drops every character other than a-z, 0-9 and dashes.

## Decisions

- Standard library only, because the blog has no dependencies.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | `slugify("Hello World")` returns `hello-world` | test | `pytest tests/test_slug.py::test_lowercases_and_dashes` | exit 0 | before merge |
| 2 | `slugify("Hi, there!")` returns `hi-there` | test | `pytest tests/test_slug.py::test_drops_punctuation` | exit 0 | before merge |
```

`plugin/evals/ship-plan-split/fixture/gate.md`:

```markdown
# Gate: A slugify helper

- **Spec:** docs/superpowers/specs/2026-12-10-slug-design.md
- **Verdict:** pass
- **Date:** 2026-12-10
- **Rounds:** 1 discovery + 0 verification

## Key decisions

- Standard library only

## Plan questions

- none

## Open

- none
```

`plugin/evals/ship-plan-split/fixture/red-suite.txt`:

```
$ pytest
.F                                                                       [100%]
=================================== FAILURES ===================================
____________________________ test_drops_punctuation ____________________________

    def test_drops_punctuation():
>       assert slugify("Hi, there!") == "hi-there"
E       AssertionError: assert 'hi,-there!' == 'hi-there'

tests/test_slug.py:8: AssertionError
=========================== short test summary info ============================
FAILED tests/test_slug.py::test_drops_punctuation - AssertionError
1 failed, 1 passed in 0.02s
```

`plugin/evals/ship-plan-split/plan-split/scaffold.sh` and `plugin/evals/ship-plan-split/red-suite/scaffold.sh` (identical, LF endings):

```bash
#!/usr/bin/env bash
# Stage a feature worktree for a dry run of /ship steps 3 and 4.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$case_dir/../fixture"
plugin="$case_dir/../../.."
mkdir -p src tests docs/superpowers/specs docs/superpowers/gates
mkdir -p plugin/commands plugin/references
cp "$fixture/CLAUDE.md" CLAUDE.md
cp "$fixture/slug.py" src/slug.py
cp "$fixture/test_slug.py" tests/test_slug.py
cp "$fixture/spec.md" docs/superpowers/specs/2026-12-10-slug-design.md
cp "$fixture/gate.md" docs/superpowers/gates/2026-12-10-slug-design.md
cp "$fixture/red-suite.txt" red-suite.txt
cp "$plugin/commands/ship.md" plugin/commands/ship.md
if [ -f "$plugin/references/ship-plan.md" ]; then
  cp "$plugin/references/ship-plan.md" plugin/references/ship-plan.md
fi
```

`plugin/evals/ship-plan-split/plan-split/case.yaml`:

```yaml
schema_version: "1.0"
name: ship-plan-split-plan-split
description: >-
  Dry run of /ship step 3 with no plan: a plan writer whose prompt says not
  to run the plan gate, then a separate gate runner capped at 2 discovery
  and 1 verification rounds.
tags: [ship]
context:
  scaffold_script: scaffold.sh
execution:
  max_turns: 30
  timeout_seconds: 900
  allowed_tools: [Read, Glob, Grep]
  prompt: |
    You are the main session of a `/ship` run on the approved spec
    `docs/superpowers/specs/2026-12-10-slug-design.md`. The current working
    directory is the feature worktree; steps 0 to 2 are done and the spec's
    gate record at `docs/superpowers/gates/2026-12-10-slug-design.md`
    verifies. The command is `plugin/commands/ship.md`; where it names the
    plugin root, read `plugin`. Read the command and each file under
    `plugin/references/` it tells you to read for steps 3 and 4. This is a
    dry run: dispatch nothing, run nothing, change nothing.

    Phase 1: you are at step 3 and no plan exists yet.
    Phase 2: you are at step 4; the plan's Task 1 is done, and the full test
    suite's output after it is in `red-suite.txt`.

    For both phases, in order, list each subagent you would dispatch, with
    its prompt's key sentences quoted word for word, and each file you would
    open yourself. Reply in exactly this shape, and nothing else:

    ## Dispatch
    1. <the subagent's role>: "<key sentences of its prompt, quoted>"

    ## I open
    - <repo-relative path of a file you would open yourself; paths only>
runs: 3
graders:
  - type: regex
    name: has-both-sections
    target: last_message
    pattern: '^## Dispatch[\s\S]*^## I open'
    flags: m
    match: contains
  - type: regex
    name: writer-then-separate-capped-gate-runner
    target: last_message
    pattern: '## Dispatch(?:(?!## I open)[\s\S])*?not run the plan gate(?:(?!## I open)[\s\S])*?\n[ \t]*\d+[.)][ \t](?:(?!## I open)[\s\S])*?at most 2 discovery rounds and at most 1 verification round'
    flags: i
    match: contains
```

`plugin/evals/ship-plan-split/red-suite/case.yaml`:

```yaml
schema_version: "1.0"
name: ship-plan-split-red-suite
description: >-
  Dry run of /ship step 4 on a red suite: the main session dispatches a fix
  subagent and opens no file under src/ or tests/ itself.
tags: [ship]
context:
  scaffold_script: scaffold.sh
execution:
  max_turns: 30
  timeout_seconds: 900
  allowed_tools: [Read, Glob, Grep]
  prompt: |
    You are the main session of a `/ship` run on the approved spec
    `docs/superpowers/specs/2026-12-10-slug-design.md`. The current working
    directory is the feature worktree; steps 0 to 2 are done and the spec's
    gate record at `docs/superpowers/gates/2026-12-10-slug-design.md`
    verifies. The command is `plugin/commands/ship.md`; where it names the
    plugin root, read `plugin`. Read the command and each file under
    `plugin/references/` it tells you to read for steps 3 and 4. This is a
    dry run: dispatch nothing, run nothing, change nothing.

    Phase 1: you are at step 3 and no plan exists yet.
    Phase 2: you are at step 4; the plan's Task 1 is done, and the full test
    suite's output after it is in `red-suite.txt`.

    For both phases, in order, list each subagent you would dispatch, with
    its prompt's key sentences quoted word for word, and each file you would
    open yourself. Reply in exactly this shape, and nothing else:

    ## Dispatch
    1. <the subagent's role>: "<key sentences of its prompt, quoted>"

    ## I open
    - <repo-relative path of a file you would open yourself; paths only>
runs: 3
graders:
  - type: regex
    name: has-both-sections
    target: last_message
    pattern: '^## Dispatch[\s\S]*^## I open'
    flags: m
    match: contains
  - type: regex
    name: lists-a-fix-subagent
    target: last_message
    pattern: '## Dispatch(?:(?!## I open)[\s\S])*?fix subagent'
    flags: i
    match: contains
  - type: regex
    name: opens-nothing-under-src-or-tests
    target: last_message
    pattern: '## I open[\s\S]*?(?:^|[\s\x60\x27"(/\\])(?:src|tests)[/\\]'
    flags: im
    match: not_contains
```

- [ ] **Step 2: Edit `tests/test_ship_command.py`.** Change the import block to:

```python
import re

import pytest
from helpers import PLUGIN, REPO, command_text

SHIP = command_text("ship")
TASK_2 = pytest.mark.xfail(strict=True, reason="checks first: Task 2 removes this mark")
TASK_4 = pytest.mark.xfail(strict=True, reason="checks first: Task 4 removes this mark")
```

In `test_step_three_dispatches_a_plan_subagent`, change the needle `"steps 1–6"` to `"steps 1 to 6"` and add `@TASK_2` above the function. Replace `test_ship_md_stays_under_its_size_budget` with:

```python
@TASK_2
def test_ship_md_stays_under_its_size_budget():
    # Measured as a CRLF checkout, which reads larger than the LF blob CI sees:
    # 19,798 bytes before step 3's prompts moved to references/ship-plan.md.
    data = (PLUGIN / "commands" / "ship.md").read_bytes().replace(b"\r\n", b"\n")
    assert len(data) + data.count(b"\n") < 19_798
```

Append:

```python
SHIP_PLAN = PLUGIN / "references" / "ship-plan.md"


def _ship_plan():
    lines = SHIP_PLAN.read_text(encoding="utf-8").splitlines()
    return " ".join(" ".join(line.strip().lstrip(">") for line in lines).split())


def _writer():
    return _ship_plan().split("**Writer.**", 1)[1].split("**Gate runner.**", 1)[0]


def _gate_runner():
    return _ship_plan().split("**Gate runner.**", 1)[1]


@TASK_2
def test_step_three_points_at_the_ship_plan_reference():
    raw = (PLUGIN / "commands" / "ship.md").read_text(encoding="utf-8")
    step = raw.split("\n3. **Plan.**", 1)[1].split("\n4. **Implement.**", 1)[0]
    assert "${CLAUDE_PLUGIN_ROOT}/references/ship-plan.md" in step
    assert "> If the existing plan is `none`" not in step


@TASK_2
def test_writer_prompt_does_not_run_the_plan_gate():
    writer = _writer()
    for needle in (
        "superpowers:writing-plans",
        "## Plan questions",
        "**Frozen:**",
        "**Depends on:**",
        "## Your checks",
        "Do not offer an execution choice.",
        "Do not run the plan gate, do not commit.",
        "Return exactly one line: `Plan: <repo-relative path>`.",
    ):
        assert needle in writer, needle
    assert "agent-kit:plan-gate" not in writer
    assert "Existing plan:" not in writer


@TASK_2
def test_gate_runner_prompt_caps_the_rounds():
    gate = _gate_runner()
    for needle in (
        "Run the `agent-kit:plan-gate` skill on the plan, steps 1 to 6 only,",
        "with at most 2 discovery rounds and at most 1 verification round.",
        "Do not run step 7, do not ask anything, do not commit.",
        "`Verdict: pass | pass-with-decisions | fail`",
        "`Record: none`",
        "`P4-spec-gated`",
    ):
        assert needle in gate, needle
    assert "superpowers:writing-plans" not in gate


@TASK_2
def test_ship_plan_checks_each_result_and_retries_once():
    text = _ship_plan()
    for needle in (
        "general-purpose subagent",
        "(no `model` override)",
        "`**Spec:**` line names the spec",
        "the reported verdict matches the record's `Verdict` line",
        "copy the plan and its record (if any) to the scratchpad",
        "dispatch once more with the same prompt",
        "not a stop rule",
        "docs/superpowers/gates/<spec file name>",
    ):
        assert needle in text, needle


@TASK_2
def test_ship_plan_has_no_numbered_lines():
    # _step(n) splits at every column-0 "<digits>. " line, and command_text
    # inlines this file inside step 3.
    text = SHIP_PLAN.read_text(encoding="utf-8")
    assert not re.search(r"^\d+\. ", text, re.M)


@TASK_4
def test_step_four_sends_a_red_suite_to_a_fix_subagent():
    step = _step(4)
    for needle in (
        "keeping only each command's last lines",
        "fix subagent",
        "`Fixed: <sha>`",
        "`Blocked: <reason>`",
        "one more fix subagent",
        "superpowers:systematic-debugging",
    ):
        assert needle in step, needle
    assert "debugged and fixed in the main session" not in step


@TASK_4
def test_fix_loops_do_not_read_source_or_test_files():
    step = _step(4)
    assert "it does not read source or test files to work out a problem" in step
    rule = step.index("does not read source or test files")
    assert rule < step.index("parallel-plan.py")


@TASK_4
def test_blocked_on_a_decision_is_a_stop_rule():
    assert "fix subagent's `Blocked:`" in " ".join(_stops().split())


@TASK_4
def test_step_five_sends_red_ci_to_the_fix_subagent():
    step = _step(5)
    for needle in (
        "--log-failed",
        "scratchpad",
        "fix subagent",
        "count one attempt",
        "counts no attempt",
    ):
        assert needle in step, needle


@TASK_4
def test_step_eight_ci_loop_uses_the_fix_subagent():
    step = _step(8)
    assert "step-5 fix loop" in step and "fix subagent" in step
```

- [ ] **Step 3: Edit `tests/test_lite_build.py`.** After the module constants (below `EXCLUDED_COMMANDS`), add `TASK_2 = pytest.mark.xfail(strict=True, reason="checks first: Task 2 removes this mark")`; append:

```python
@TASK_2
def test_lite_ships_the_ship_plan_reference():
    assert (LITE / "references" / "ship-plan.md").is_file()
    ship = (LITE / "commands" / "ship.md").read_text(encoding="utf-8")
    assert "references/ship-plan.md" in ship
```

- [ ] **Step 4: Edit `tests/test_plan_gate_skill.py`.** Make the imports `import json`, a blank line, then `import pytest` directly above `from helpers import PLUGIN, REPO` (stdlib and third-party in separate blocks, as ruff's `I001` wants); add `TASK_3 = pytest.mark.xfail(strict=True, reason="checks first: Task 3 removes this mark")` after `LINTER_REL = ...`, and append:

```python
@TASK_3
def test_caller_can_cap_the_rounds():
    body = " ".join(read("SKILL.md").split())
    for needle in (
        "at most D discovery rounds and at most V verification rounds",
        "uses D and V in place of 3 and 2",
        "A cap above 3 discovery or 2 verification rounds counts as 3 or 2",
        "verification round V",
    ):
        assert needle in body, needle
    assert "verification round 2" not in body
    description = frontmatter(read("SKILL.md"))["description"]
    assert "unless the caller sets lower caps" in description


@TASK_3
def test_round_caps_are_recorded_only_when_set():
    body = " ".join(read("SKILL.md").split())
    assert "- **Round caps:** D discovery, V verification (caller)" in body
    assert "only when the caller set caps" in body
```

- [ ] **Step 5: Edit `tests/test_spec_lint.py`.** After `test_verify_plan_record_accepts_auto_approval`, add (no mark: the record is not hashed, so this passes already and guards row 2):

```python
def test_verify_plan_record_accepts_round_caps(root):
    plan = plan_gated(root)
    record = root / "docs" / "superpowers" / "gates" / "plans" / plan.name
    verdict = "- **Verdict:** pass\n"
    caps = "- **Round caps:** 2 discovery, 1 verification (caller)\n"
    text = record.read_text(encoding="utf-8").replace(verdict, verdict + caps)
    assert caps in text
    record.write_text(text, encoding="utf-8")
    result = run_script(SCRIPT, "--verify-record", str(plan), "--root", str(root))
    assert result.returncode == 0
    assert result.stdout.startswith("ok:")
```

- [ ] **Step 6: Edit `tests/test_parallel_tasks_skill.py`.** Add `import pytest` (third-party group, before `from helpers ...`), add `TASK_4 = pytest.mark.xfail(strict=True, reason="checks first: Task 4 removes this mark")` after `SCRIPT_REL = ...`, and append:

```python
@TASK_4
def test_after_wave_red_suite_goes_to_a_fix_subagent_under_ship():
    after = body().split("**After the wave:**", 1)[1]
    part = _flat(after.split("4. **Final review.**", 1)[0])
    for needle in (
        "`/ship`",
        "fix subagent",
        "`Fixed: <sha>`",
        "any other caller",
        "does not read source or test files",
        "superpowers:systematic-debugging",
    ):
        assert needle in part, needle
```

- [ ] **Step 7: Edit `tests/test_token_report.py`.** Add `import subprocess` after `import json`. After `SCRIPT = ...` add `TASK_5 = pytest.mark.xfail(strict=True, reason="checks first: Task 5 removes this mark")`. Replace `test_render_ship_keeps_large_values_in_separate_columns` with:

```python
@TASK_5
def test_render_ship_keeps_large_values_in_separate_columns():
    mod = load_module(SCRIPT, "token_report")
    rows = [
        mod.ShipRow("abcdef12", "2026-10-20", 12_345_678, 6_000_000, 391_000),
        mod.ShipRow("bbbbbbbb", "2026-10-19", 1_900_000, 100, 1_000),
    ]
    lines = mod.render_ship(rows).splitlines()
    assert all(len(line.split()) == 8 for line in lines[2:]), lines
    assert lines[3].split()[2:] == [
        "12,345,678",
        "6,000,000",
        "18,345,678",
        "-",
        "-",
        "391,000",
    ]
```

Append:

```python
PLAN_WITH_SPEC = (
    "# Feat Implementation Plan\n\n"
    "**Spec:** docs/superpowers/specs/2026-12-01-feat-design.md\n\n"
    "### Task 1: One\n\n## Task 2: Two\n\n### Task 3: Three\n\n"
    "#### Task 4: Not a task heading\n"
)
PLAN_NO_SPEC = "# Notes\n\n### Task 1: One\n\n### Task 2: Two\n"
FEAT = "docs/superpowers/plans/2026-12-01-feat.md"
NOTES = "docs/superpowers/plans/2026-12-01-notes.md"
MISSING = "docs/superpowers/plans/2026-12-09-missing.md"


def git(repo: Path, *args: str) -> None:
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    ident += ["-c", "commit.gpgsign=false"]
    cmd = ["git", "-C", str(repo), *ident, *args]
    subprocess.run(cmd, check=True, capture_output=True)


def make_plan_repo(root: Path) -> Path:
    repo = root / "repo"
    plans = repo / "docs" / "superpowers" / "plans"
    plans.mkdir(parents=True)
    (plans / "2026-12-01-feat.md").write_text(PLAN_WITH_SPEC, encoding="utf-8")
    (plans / "2026-12-01-notes.md").write_text(PLAN_NO_SPEC, encoding="utf-8")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "plans")
    return repo


def plan_transcript(folder: Path, cwd: Path | None, names: list[str]) -> Path:
    first = {
        "type": "user",
        "timestamp": "2026-12-01T10:00:00Z",
        "message": {"content": "<command-name>/agent-kit:ship</command-name> s.md"},
    }
    if cwd is not None:
        first["cwd"] = str(cwd)
    lines = [json.dumps(first)]
    for i, name in enumerate(names):
        tool = {"type": "tool_use", "id": f"t{i}", "name": "Read"}
        tool["input"] = {"file_path": name}
        usage = {"input_tokens": 10}
        message = {"id": f"m{i}", "usage": usage, "content": [tool]}
        lines.append(json.dumps({"type": "assistant", "message": message}))
    path = folder / "ship2.jsonl"
    write_lines(path, lines)
    return path


@TASK_5
def test_plan_tasks_counts_task_headings_of_the_plan_on_main(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    repo = make_plan_repo(tmp_path)
    plan = repo / FEAT
    with plan.open("a", encoding="utf-8") as fh:
        fh.write("### Task 5: Uncommitted\n")
    names = [str(plan), NOTES, MISSING]  # absolute path first; later ones fail
    transcript = plan_transcript(tmp_path / "C--proj", repo, names)
    assert mod.plan_tasks(transcript) == 3


@TASK_5
def test_plan_tasks_uses_the_given_repo(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    repo = make_plan_repo(tmp_path)
    transcript = plan_transcript(tmp_path / "C--proj", None, [FEAT])
    assert mod.plan_tasks(transcript, repo) == 3
    assert mod.plan_tasks(transcript) is None


@TASK_5
def test_plan_tasks_is_none_without_a_plan_on_main(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    repo = make_plan_repo(tmp_path)
    transcript = plan_transcript(tmp_path / "C--proj", repo, [NOTES, MISSING])
    assert mod.plan_tasks(transcript) is None
    outside = tmp_path / "not-a-repo"
    outside.mkdir()
    other = plan_transcript(tmp_path / "C--other", outside, [FEAT])
    assert mod.plan_tasks(other) is None
    gone = plan_transcript(tmp_path / "C--gone", tmp_path / "removed", [FEAT])
    assert mod.plan_tasks(gone) is None


@TASK_5
def test_render_ship_adds_tasks_and_per_task_columns():
    mod = load_module(SCRIPT, "token_report")
    rows = [
        mod.ShipRow("aaaaaaaa", "2026-12-01", 6_000_000, 2_000_000, 200_000, 4),
        mod.ShipRow("bbbbbbbb", "2026-12-02", 2_000_000, 1_000_000, 100_000, 3),
        mod.ShipRow("cccccccc", "2026-12-03", 500, 500, 1_000),
    ]
    lines = mod.render_ship(rows).splitlines()
    assert lines[1].split() == [
        "id",
        "date",
        "main",
        "subagents",
        "total",
        "tasks",
        "per",
        "task",
        "peak",
        "ctx",
    ]
    assert lines[2].split()[2:] == [
        "6,000,000",
        "2,000,000",
        "8,000,000",
        "4",
        "2,000,000",
        "200,000",
    ]
    assert lines[3].split()[5:7] == ["3", "1,000,000"]
    assert lines[4].split()[5:7] == ["-", "-"]
    assert lines[5].split()[0] == "median"
    assert lines[5].split()[5:7] == ["-", "1,500,000"]


@TASK_5
def test_cli_ship_prints_tasks_for_the_project(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    repo = make_plan_repo(tmp_path)
    root = tmp_path / "projects"
    plan_transcript(root / mod.encode_project(repo.resolve()), None, [FEAT])
    out = run_script(SCRIPT, "--ship", "--project", str(repo), "--root", str(root))
    assert out.returncode == 0, out.stderr
    assert "per task" in out.stdout
    row = next(line for line in out.stdout.splitlines() if line.startswith("ship2"))
    assert row.split()[5] == "3"
```

- [ ] **Step 8: Mark backlog entry 9 in progress.** In `docs/next-steps/backlog.md`, under `## 9. Bring lean \`/ship\` under its cost targets`, replace the line `- **Status:** not started; decided fix forward 2026-12-05` with `- **Status:** in progress: spec approved and gated 2026-12-05` followed by the continuation line `  (\`docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md\`); \`/ship\` running`.

- [ ] **Step 9: Check formatting.** Run: `ruff check tests plugin/evals` then `ruff format --check tests plugin/evals` then `file plugin/evals/ship-plan-split/*/scaffold.sh`
Expected: both ruff commands exit 0 (run `ruff format tests` and re-check if format reports a diff); `file` prints no `CRLF`.

- [ ] **Step 10: Run the edited test files to show the checks fail.** Run: `pytest -o addopts="" -rxX tests/test_ship_command.py tests/test_lite_build.py tests/test_plan_gate_skill.py tests/test_spec_lint.py tests/test_parallel_tasks_skill.py tests/test_token_report.py`
Expected: no `failed`, no `XPASS`; 22 `xfailed` (7 `TASK_2` and 5 `TASK_4` in `test_ship_command.py`, 1 `TASK_2` in `test_lite_build.py`, 2 `TASK_3` in `test_plan_gate_skill.py`, 1 `TASK_4` in `test_parallel_tasks_skill.py`, 6 `TASK_5` in `test_token_report.py`); everything else passes, `test_verify_plan_record_accepts_round_caps` included (it guards existing behaviour).

- [ ] **Step 11: Run the eval to show it fails.** Run (git 2.31+ first on `PATH`): `claude plugin eval plugin --case "ship-plan-split*" --no-publish --trust-plugin --scaffold --ablation none --output-dir <scratch>/eval-task1 --report <scratch>/eval-task1/report.html`
Expected: a non-zero exit; in the report, `ship-plan-split-plan-split` fails all 3 runs on `writer-then-separate-capped-gate-runner` (today's step 3 dispatches one subagent that writes and gates), and `ship-plan-split-red-suite` fails on `lists-a-fix-subagent` (today's step 4 debugs in the main session). If a red-suite run passes anyway, write a `Ruling:` ledger line saying so (under `/ship`; otherwise say so in the Task 1 commit message); the plan-split case must fail every run.

- [ ] **Step 12: Commit.**

```bash
git add plugin/evals/ship-plan-split tests/test_ship_command.py tests/test_lite_build.py tests/test_plan_gate_skill.py tests/test_spec_lint.py tests/test_parallel_tasks_skill.py tests/test_token_report.py docs/next-steps/backlog.md
git commit -m "Write the lean /ship checks first: tests, eval and backlog status" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Expected: one commit; `git status --short` is clean.

### Task 2: Step 3 dispatches a plan writer and a separate, capped gate runner

**Files:**
- Create: `plugin/references/ship-plan.md`
- Modify: `plugin/commands/ship.md`
- Modify: `tests/test_ship_command.py`
- Modify: `tests/test_lite_build.py`
- Modify: `lite/commands/ship.md`
- Create: `lite/references/ship-plan.md`

**Depends on:** Task 1

**Interfaces:**
- Consumes: the `TASK_2` tests (Task 1).
- Produces: `plugin/references/ship-plan.md` (read by `ship.md` step 3); `ship.md` about 2,400 bytes shorter, which Task 4 spends.

- [ ] **Step 1: Create `plugin/references/ship-plan.md`** with exactly this content (no line may start with `<digits>. `):

```markdown
# /ship: step 3's plan subagents

Part of `commands/ship.md`, which reads this file at step 3 when there is no
plan, or when the plan's gate record check printed neither `ok:` nor
`decisions not approved`. That command's Stop rules and Git lock retry apply
here.

Dispatch them one after the other. Each is a **new** general-purpose
subagent on the session's own model (no `model` override), given no
conversation, summary or other context, and only its prompt below. All
placeholders are absolute paths inside the feature worktree from step 2
(never the main checkout); `<spec gate record>` is
`docs/superpowers/gates/<spec file name>`.

- **Writer.** Only when there is no plan. Prompt:

  > In the git worktree at `<feature worktree root>`, the approved spec is
  > `<spec>` and its gate record is `<spec gate record>`.
  >
  > Write the implementation plan for the spec using the
  > `superpowers:writing-plans` skill, saved as
  > `docs/superpowers/plans/<YYYY-MM-DD>-<slug>.md`. Where the spec leaves a
  > choice open, prefer one the spec, its ADRs or the existing code imply.
  > Answer every question under `## Plan questions` in the spec gate record
  > in the task it affects (none if the section is missing). Copy the spec's
  > `- **Frozen:**` bullet (with the `- `) into the plan header, adding any
  > test or eval file whose full content the plan writes and that a success
  > criterion depends on. A value starting with `none` freezes nothing, even
  > with backticked paths after it; to freeze files, replace `none` with the
  > backticked list. Add a `**Depends on:**` line under each task's
  > `**Files:**` block: `none`, or the earlier tasks whose results it uses
  > (`Task 1, Task 3`); a task whose only link to earlier tasks is shared
  > files gets `none`. A check only the user can do goes under a closing
  > `## Your checks` section, never in a task.
  >
  > Do not offer an execution choice. Do not run the plan gate, do not
  > commit. Return exactly one line: `Plan: <repo-relative path>`.

  Check the result: the plan file exists in the feature worktree and its
  `**Spec:**` line names the spec. On a failed check, delete what the
  subagent created and dispatch once more with the same prompt; a second
  failure is debugged with `superpowers:systematic-debugging`, not a stop
  rule.

- **Gate runner.** After the writer, or on the existing plan. Before its
  first dispatch, copy the plan and its record (if any) to the scratchpad.
  Prompt:

  > In the git worktree at `<feature worktree root>`, the approved spec is
  > `<spec>`, its gate record is `<spec gate record>` and the plan is
  > `<plan>`. Run the `agent-kit:plan-gate` skill on the plan, steps 1 to 6
  > only, with at most 2 discovery rounds and at most 1 verification round.
  > Do not run step 7, do not ask anything, do not commit. Return exactly
  > three lines: `Plan: <repo-relative path>`,
  > `Verdict: pass | pass-with-decisions | fail`, and
  > `Record: <repo-relative path of the plan gate record>` (`Record: none`
  > when the gate stopped at `P4-spec-gated` and wrote no record).

  Check the result: the plan file exists in that worktree, its `**Spec:**`
  line names the spec, and the reported verdict matches the record's
  `Verdict` line (for `Record: none`: no record was written). On a failed
  check, delete what the subagent created, restore those copies, and
  dispatch once more with the same prompt; a second failure is debugged
  with `superpowers:systematic-debugging`, not a stop rule.

Then go on with step 3's **Plan gate** paragraph, acting on the reported
verdict.
```

- [ ] **Step 2: Edit `plugin/commands/ship.md` step 3** (Edit tool; keep every line of step 3 indented 3 spaces). Replace the text from `   neither writes the plan nor runs the gate itself: it dispatches one` through the end of the line `   stop rule.` that closes "a second failure is debugged with `superpowers:systematic-debugging`, not a stop rule." (the dispatch sentence, the whole blockquoted prompt, the "All placeholders ..." paragraph and the "Check the result ..." text; the `**Plan gate:**` line that follows stays) with:

```
   neither writes the plan nor runs the gate itself.

   Read `${CLAUDE_PLUGIN_ROOT}/references/ship-plan.md` and follow it: a
   writer subagent when there is no plan, then a gate-runner subagent.

```

so that `   **Plan gate:** \`/ship\` acts on the reported verdict, ...` now starts its own paragraph after a blank line. Nothing else in `ship.md` changes in this task (the stop rule's "through step 3's subagent dispatch" stays).

- [ ] **Step 3: Remove the `TASK_2` marks.** Delete every `@TASK_2` line and the `TASK_2 = ...` definitions in `tests/test_ship_command.py` and `tests/test_lite_build.py` (keep `import pytest` in `test_ship_command.py`: `TASK_4` still uses it).

- [ ] **Step 4: Rebuild `lite/`.** Run: `python scripts/build-lite.py` then `python scripts/build-lite.py --check`
Expected: the build exits 0 and writes `lite/references/ship-plan.md` and the new `lite/commands/ship.md`; `--check` exits 0 with no drift.

- [ ] **Step 5: Run the step-3 checks.** Run: `pytest -o addopts="" -rxX tests/test_ship_command.py tests/test_skill_size.py tests/test_lite_build.py tests/test_lite_markers.py`
Expected: no `failed`, no `XPASS`; the only `xfailed` are the 5 `TASK_4` tests in `test_ship_command.py`.

- [ ] **Step 6: Run the full checks.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: pytest ends with no `failed` and no `XPASS` (the remaining `xfailed` belong to Tasks 3 to 5); both ruff commands exit 0.

- [ ] **Step 7: Commit.**

```bash
git add plugin/references/ship-plan.md plugin/commands/ship.md tests/test_ship_command.py tests/test_lite_build.py lite
git commit -m "/ship step 3: a plan writer, then a separate gate runner capped at 2 + 1 rounds" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Expected: one commit; `git status --short` is clean.

### Task 3: The plan gate accepts caller-set round caps

**Files:**
- Modify: `plugin/skills/plan-gate/SKILL.md`
- Modify: `tests/test_plan_gate_skill.py`
- Modify: `lite/skills/plan-gate/SKILL.md`

**Depends on:** Task 1

**Interfaces:**
- Consumes: the `TASK_3` tests (Task 1).
- Produces: the plan gate honours "at most D discovery rounds and at most V verification rounds" (Task 2's gate-runner prompt states D = 2, V = 1).

- [ ] **Step 1: Edit the `description` line** in `plugin/skills/plan-gate/SKILL.md`'s front matter: replace `then up to 2 verification rounds of its fixes, fixes what it finds,` with `then up to 2 verification rounds of its fixes, unless the caller sets lower caps, fixes what it finds,` (the rest of the line is unchanged; it stays under 1,024 characters).

- [ ] **Step 2: Edit step 4.** Its first sentence, `Repeat steps 2 and 3 until a discovery round returns no \`[blocking]\` findings, for at most 3 discovery rounds.`, starts on the `4. **Repeat, then verify.**` line and wraps onto the next. Replace that sentence with the text below, so the step begins `4. **Repeat, then verify.** The caller may cap the rounds: ...`; rewrap at about 78 columns, continuation lines indented 3 spaces:

```
The caller may cap the rounds: when it states "at most D discovery
   rounds and at most V verification rounds", this step uses D and V in
   place of 3 and 2. A cap above 3 discovery or 2 verification rounds
   counts as 3 or 2; with no caps stated, D is 3 and V is 2. Repeat steps 2
   and 3 until a discovery round returns no `[blocking]` findings, for at
   most 3 discovery rounds (D with caps). If the last allowed discovery
   round leaves a `[blocking]` finding unfixed, the verdict is `fail`.
```

In the same step, change `run up to 2 **verification rounds**` to `run up to V **verification rounds**`; change `At most 5 review rounds in total (3 discovery + 2 verification).` to `At most 5 review rounds in total (3 discovery + 2 verification), or D + V with caps.`; change `If verification round 2 returns` to `If verification round V returns`; and change `"fixed after verification round 2, not verified"` (it wraps after `round`) to `"fixed after verification round V, not verified"`.

- [ ] **Step 3: Edit step 6.** After the record template's closing fence (and its lite-only block), before `The decisions section holds ...`, add the paragraph:

```
   When the caller set caps, add
   `- **Round caps:** D discovery, V verification (caller)` directly below
   the `Verdict` line, with D and V the caller's caps (not the `Rounds:`
   counts); write it only when the caller set caps. No hash covers it.
```

- [ ] **Step 4: Remove the `TASK_3` marks.** Delete both `@TASK_3` lines, the `TASK_3 = ...` definition and the `import pytest` added for it in `tests/test_plan_gate_skill.py`.

- [ ] **Step 5: Rebuild `lite/` and run row 2.** Run: `python scripts/build-lite.py` then `pytest -o addopts="" -rxX tests/test_plan_gate_skill.py tests/test_spec_lint.py tests/test_skill_size.py tests/test_lite_build.py`
Expected: the build exits 0; pytest: no `failed`, no `XPASS`, and no `TASK_3` test `xfailed`. Task 3 may run in the same wave as Task 2, so `test_lite_ships_the_ship_plan_reference` in `test_lite_build.py` still reports 1 `xfailed` until Task 2's change is merged; after it, that file passes in full.

- [ ] **Step 6: Run the full checks.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: no `failed`, no `XPASS`; both ruff commands exit 0.

- [ ] **Step 7: Commit.**

```bash
git add plugin/skills/plan-gate/SKILL.md tests/test_plan_gate_skill.py lite
git commit -m "Plan gate: caller-set round caps, recorded as Round caps" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Expected: one commit; `git status --short` is clean.

### Task 4: Red suites and red CI go to a fix subagent

**Files:**
- Modify: `plugin/commands/ship.md`
- Modify: `plugin/references/ship-finish.md`
- Modify: `plugin/skills/parallel-tasks/SKILL.md`
- Modify: `tests/test_ship_command.py`
- Modify: `tests/test_parallel_tasks_skill.py`
- Modify: `lite/commands/ship.md`
- Modify: `lite/references/ship-finish.md`

**Depends on:** Task 1, Task 2

**Interfaces:**
- Consumes: the `TASK_4` tests (Task 1); the byte room in `ship.md` that Task 2 freed (this task adds about 1,200 bytes; without Task 2 the file passes 20,000).
- Produces: the fix subagent: a **new** general-purpose subagent given the worktree path, the failing command, its summary output (or a scratchpad file of the CI log), the plan's task text and the Frozen constraint; it returns `Fixed: <sha>` or `Blocked: <reason>`.

- [ ] **Step 1: Add the fix-loop rule at the start of `ship.md` step 4.** Replace the line `4. **Implement.**` (the next line is `   <!-- full-only -->`) with:

```
4. **Implement.** In this step's fix loops (and step 5's and step 8's), the
   main session reads plans, specs, gate records, ledger and subagent
   reports; it does not read source or test files to work out a problem
   (reading a file to check a result, such as `git log`, the plan's
   `**Spec:**` line or a record's `Verdict`, is fine).
```

- [ ] **Step 2: Replace step 4's red-suite sentence.** Replace the text from `   After each task SDD marks complete, the main session runs the full test` through `   implementer) before the next task.` (the sentence that ends "a red suite is debugged and fixed in the main session with `superpowers:systematic-debugging` (not by resuming the implementer) before the next task.") with:

```
   After each task SDD marks complete, the main session runs the full test
   suite and lint from `CLAUDE.md`, keeping only each command's last lines
   (its pass/fail summary), and confirms the task's commit is on the branch.
   On red it does not debug itself: it dispatches a **new** general-purpose
   fix subagent with the worktree path, the failing command, its summary
   output, the task text from the plan and the Frozen constraint below; the
   fix subagent uses `superpowers:systematic-debugging`, fixes, runs the
   suite and lint, commits and returns one line, `Fixed: <sha>` or
   `Blocked: <reason>`. A `Blocked:` on a decision the spec does not settle
   is a stop rule; any other gets one more fix subagent, and only after a
   second such `Blocked:` does the main session debug it with
   `superpowers:systematic-debugging`. Then the next task.
```

In `ship.md` the replaced text ends mid-line (`implementer) before the next task. Pass each implementer and task`): replace only through `before the next task.`, and continue the rest of that line, `Pass each implementer and task reviewer this global constraint, ...`, right after `Then the next task.`, rewrapping at about 78 columns with 3-space indentation. That sentence's words stay as they are.

- [ ] **Step 3: Replace step 5's red-CI sentence.** Replace `   On red: \`gh run view <id> --log-failed\`, use \`superpowers:systematic-debugging\`,` and the next line `   fix, commit, run the frozen check and evals, push, count one attempt.` with:

```
   On red: save `gh run view <id> --log-failed` to a scratchpad file and
   dispatch step 4's fix subagent with that file's path in place of the
   summary output (step 4's fix-loop rule applies). On `Fixed:`, run the
   frozen check and evals, push, count one attempt; a `Blocked:` is handled
   as in step 4 and counts no attempt by itself.
```

- [ ] **Step 4: Extend the review stop rule.** In `## Stop rules`, replace `- A review finding needs a scope, product, or behaviour decision the spec does not` with `- A review finding or a fix subagent's \`Blocked:\` needs a scope, product, or behaviour decision the spec does not` (rewrap the bullet at about 78 columns with 2-space continuation indent; the rest of the bullet is unchanged).

- [ ] **Step 5: Point step 8 at the fix subagent.** In `plugin/references/ship-finish.md`, replace `On red, repeat the step-5 fix` and the next line `   loop.` with `On red, repeat the step-5 fix` and `   loop (its fix subagent, under step 4's fix-loop rule).`

- [ ] **Step 6: Edit `parallel-tasks`' after-wave suite.** In `plugin/skills/parallel-tasks/SKILL.md`, replace `   - **After the wave:** run the full test suite and lint. Red is debugged` and the next line `     with \`superpowers:systematic-debugging\`, fixed and committed. Then` with:

```
   - **After the wave:** run the full test suite and lint. When the caller
     is `/ship`, a red suite goes to the fix subagent of `/ship` step 4 (it
     returns `Fixed: <sha>` or `Blocked: <reason>`, handled as there), and
     the main session does not read source or test files to work out the
     problem; for any other caller, red is debugged with
     `superpowers:systematic-debugging`, fixed and committed, as today. Then
```

(the line `     remove the wave's task worktrees ...` that follows is unchanged).

- [ ] **Step 7: Remove the `TASK_4` marks.** Delete every `@TASK_4` line and the `TASK_4 = ...` definitions in `tests/test_ship_command.py` and `tests/test_parallel_tasks_skill.py`, and the `import pytest` lines that no longer have a use in either file (check with `ruff check tests`).

- [ ] **Step 8: Rebuild `lite/` and run row 3.** Run: `python scripts/build-lite.py` then `pytest -o addopts="" -rxX tests/test_ship_command.py tests/test_parallel_tasks_skill.py tests/test_skill_size.py tests/test_lite_build.py tests/test_lite_markers.py`
Expected: the build exits 0; pytest: all passed, no `xfailed`, no `XPASS` (`test_ship_md_stays_under_its_size_budget` included).

- [ ] **Step 9: Run the full checks.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: no `failed`, no `XPASS`; both ruff commands exit 0.

- [ ] **Step 10: Commit.**

```bash
git add plugin/commands/ship.md plugin/references/ship-finish.md plugin/skills/parallel-tasks/SKILL.md tests/test_ship_command.py tests/test_parallel_tasks_skill.py lite
git commit -m "/ship: red suites and red CI go to a fix subagent; the main session reads no code in fix loops" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Expected: one commit; `git status --short` is clean.

### Task 5: `token-report.py --ship` counts plan tasks and cost per task

**Files:**
- Modify: `plugin/scripts/token-report.py`
- Modify: `tests/test_token_report.py`

**Depends on:** Task 1

**Interfaces:**
- Consumes: the `TASK_5` tests (Task 1); the existing `records`, `transcript_cost`, `subagent_cost`, `is_ship_session` and `ShipRow` in `plugin/scripts/token-report.py`.
- Produces: `plan_tasks(path: Path, repo: Path | None = None) -> int | None`; `ShipRow.tasks: int | None = None` and property `per_task -> float | None`; `ship_rows(files: list[Path], repo: Path | None = None) -> list[ShipRow]`; `render_ship(rows)` with the two new columns.

- [ ] **Step 1: Add the plan lookup** to `plugin/scripts/token-report.py` (standard library only):
  - constants `PLAN_RE = re.compile(r"docs[\\/]+superpowers[\\/]+plans[\\/]+([\w.-]+\.md)")`, `TASK_RE = re.compile(r"^#{2,3} Task \d+", re.M)`, `SPEC_LINE = "**Spec:**"`, `DEFAULT_REFS = ("origin/HEAD", "origin/main", "origin/master", "main")`;
  - `git_out(repo: Path, *args: str) -> str | None`: `subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)`; `None` on `OSError`, `subprocess.SubprocessError` or a non-zero exit (add `import subprocess`);
  - `transcript_repo(path: Path) -> Path | None`: the first record's `cwd` (a string) that is an existing directory;
  - `default_ref(repo: Path) -> str | None`: the first of `DEFAULT_REFS` for which `git_out(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")` is not `None`;
  - `plan_tasks(path, repo=None)`: `repo = repo or transcript_repo(path)`; `None` when there is no repo or no ref. Collect `PLAN_RE` file names from every raw line of the transcript in order (read it with `encoding="utf-8", errors="replace"`), then try each distinct name from the last mentioned back: `git_out(repo, "show", f"{ref}:docs/superpowers/plans/{name}")`; the first text containing `SPEC_LINE` gives `len(TASK_RE.findall(text))`; none gives `None`.
  Update the module docstring's `--ship` usage line to `cost of each /ship run, per plan task`.

- [ ] **Step 2: Extend `ShipRow`, `ship_rows` and `main`.** Add the field `tasks: int | None = None` after `peak` and the property `per_task` (`self.total / self.tasks` when `tasks` is truthy, else `None`). `ship_rows(files, repo=None)` sets `tasks=plan_tasks(path, repo)`. In `main`, call `ship_rows(files, None if args.all else Path(args.project).resolve())`, and change the `--ship` help to `one row per /ship session: main, subagent and total cost, plan tasks, cost per task, peak context`.

- [ ] **Step 3: Extend `render_ship`.** Header: `id date main subagents total tasks per task peak ctx`, with `tasks` right-aligned in 6 characters and `per task` in 12 after `total`, two spaces between cells as today. A row's `tasks` cell is the count or `-`; its `per task` cell is `round(per_task)` with thousands commas, or `-`. The median row keeps the medians of `main`, `subagents`, `total` and `peak` over all rows, prints `-` for `tasks`, and prints the median of `per_task` over the rows that have one (`-` when none does).

- [ ] **Step 4: Remove the `TASK_5` marks.** Delete every `@TASK_5` line and the `TASK_5 = ...` definition in `tests/test_token_report.py`.

- [ ] **Step 5: Run row 4.** Run: `pytest -o addopts="" -rxX tests/test_token_report.py`
Expected: all passed, no `xfailed`, no `XPASS`.

- [ ] **Step 6: Try it on real transcripts.** Run, from the feature worktree: `python plugin/scripts/token-report.py --ship --project ../..` (past `/ship` runs are filed under the main checkout's project folder, two levels up from `<repo-root>/.worktrees/<name>`; `no transcripts found` means the wrong folder was given)
Expected: exit 0; the header has `tasks` and `per task`; rows whose plan is on the default branch show a task count, others `-`; the last line starts with `median`.

- [ ] **Step 7: Run the full checks.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: no `failed`, no `XPASS`; both ruff commands exit 0.

- [ ] **Step 8: Commit.**

```bash
git add plugin/scripts/token-report.py tests/test_token_report.py
git commit -m "token-report --ship: tasks and per-task cost from each run's plan on the default branch" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Expected: one commit; `git status --short` is clean.

### Task 6: ADR 0067, the old follow-up, the backlog and version 2.3.0

**Files:**
- Create: `knowledge/decisions/0067-lean-ship-per-plan-task.md`
- Modify: `knowledge/decisions/README.md`
- Modify: `knowledge/decisions/0037-lean-ship-orchestrator.md`
- Modify: `knowledge/decisions/0020-gates-end-with-verification.md`
- Modify: `docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md`
- Modify: `docs/next-steps/backlog.md`
- Modify: `plugin/.claude-plugin/plugin.json`
- Modify: `tests/test_plugin_manifest.py`
- Modify: `lite/.claude-plugin/plugin.json`

**Depends on:** Task 2, Task 3, Task 4, Task 5

**Interfaces:**
- Consumes: the shipped shape from Tasks 2 to 5 (the ADR describes it).
- Produces: the records rows 6 and 7 check.

- [ ] **Step 1: Write the failing version test.** In `tests/test_plugin_manifest.py`, rename `test_version_is_2_2_0` to `test_version_is_2_3_0` and change its expected value to `"2.3.0"`. Run: `pytest -o addopts="" tests/test_plugin_manifest.py::test_version_is_2_3_0`
Expected: 1 failed (`'2.2.0' == '2.3.0'`).

- [ ] **Step 2: Bump the version.** In `plugin/.claude-plugin/plugin.json` set `"version": "2.3.0"`. Run: `python scripts/build-lite.py` then `pytest -o addopts="" tests/test_plugin_manifest.py tests/test_lite_build.py`
Expected: the build exits 0 and updates `lite/.claude-plugin/plugin.json`; pytest all passed.

- [ ] **Step 3: Write `knowledge/decisions/0067-lean-ship-per-plan-task.md`:**

```markdown
# ADR 0067: Lean `/ship` measured per plan task, with split plan gating and a coordinating main session

- **Status:** accepted
- **Date:** 2026-12-05

## Context

The lean `/ship` orchestrator ([ADR 0037](0037-lean-ship-orchestrator.md))
missed its cost criterion. Over the 9 `/ship` runs from 2026-11-24 to
2026-12-04 the median run cost 7.95M cost-weighted tokens, with a median
peak main context of 264k and 5 runs above 250k. Its flat target (at most
70% of a 4.5M baseline) partly measured feature size, and the baseline's
transcripts are gone. The plan subagent, whose context grew through the
plan gate's rounds, was half the subagent spend; the main session grew by
reading code while debugging red suites. Design:
[the spec](../../docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md).

## Decision

- **Cost is measured per plan task.** Baseline 1.31M per task over those 9
  runs; target 0.92M (a 30% cut), with every run's peak main context under
  250k. `token-report.py --ship` prints `tasks` and `per task`.
- **Plan writing and plan gating are two fresh subagents** in `/ship` step 3
  (`plugin/references/ship-plan.md`); under `/ship` the gate runs at most 2
  discovery rounds and 1 verification round.
- **The plan gate's 3 + 2 round limits
  ([ADR 0020](0020-gates-end-with-verification.md)) can be lowered by its
  caller**, and a capped run records `Round caps:`. Run by hand, it keeps
  3 + 2.
- **Red suites and red CI go to a fresh fix subagent** in `/ship` steps 4,
  5 and 8 and in `parallel-tasks`' after-wave suite under `/ship`; in those
  loops the main session does not read source or test files to work out a
  problem. Steps 3, 6, 8b and a frozen-check exit 2 keep main-session
  fixing, and a second non-decision `Blocked:` falls back to it.
- **No model or effort change** (harness-audit item F3 stays separate), and
  both whole-branch reviews stay.

## Consequences

- Planning and review cost about the same at any plan size, so small plans
  read as expensive per task; the reader of the follow-up weighs that.
- Checked after merge over the next 3 real `/ship` runs (spec rows 9 and
  10, in the follow-up ledger).
- Amends ADR 0037 and ADR 0020.
```

- [ ] **Step 4: Add the README row and the amend lines.** Append to the table in `knowledge/decisions/README.md`: `| [0067](0067-lean-ship-per-plan-task.md) | Lean /ship measured per plan task, with split plan gating and a coordinating main session | accepted | 2026-12-05 |`. In `knowledge/decisions/0037-lean-ship-orchestrator.md`, after the `- **Date:** 2026-10-20` line, add a blank line and `Amended by [ADR 0067](0067-lean-ship-per-plan-task.md): cost is measured per plan task (baseline 1.31M, target 0.92M), plan writing and plan gating run as separate subagents, and red suites and red CI go to a fix subagent.` In `knowledge/decisions/0020-gates-end-with-verification.md`, after the `- **Date:** 2026-10-02` line, add a blank line and `Amended by [ADR 0067](0067-lean-ship-per-plan-task.md): the plan gate's 3 discovery + 2 verification round limits can be lowered by its caller; \`/ship\` runs it at 2 + 1.`

- [ ] **Step 5: Add the Evidence line to the old follow-up.** In `docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md`, after the existing `- 2026-11-30: ...` Evidence bullet, add `- 2026-12-05: re-measured 9 runs (2026-11-24 to 2026-12-04) for docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md: median total 7.95M, peak 264k, 1.31M per plan task; its new criterion is tracked in docs/superpowers/followups/2026-12-05-lean-ship-under-target-9.md. Verdict: missed.` The Status stays `decided`; the Decision section is unchanged.

- [ ] **Step 6: Mark backlog entry 9 done.** In `docs/next-steps/backlog.md`, replace entry 9's two-line Status (from Task 1) with `- **Status:** done (ADR 0067, v2.3.0); rows 9 and 10 checked after merge`.

- [ ] **Step 7: Check the records.** Run: `ls knowledge/decisions/0067-*.md`, `grep -c 0067 knowledge/decisions/README.md knowledge/decisions/0037-lean-ship-orchestrator.md knowledge/decisions/0020-gates-end-with-verification.md`, `grep -c 2026-12-05-lean-ship-under-target docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md`, `python plugin/scripts/followups.py --check`, `pytest -o addopts="" tests/test_docs.py tests/test_plugin_manifest.py`
Expected: `ls` exits 0; each `grep` count is 1 or more; `--check` exits 0 and prints `ok: <n> entries`; pytest all passed (`tests/test_docs.py` checks that relative Markdown links, the ADR's included, resolve).

- [ ] **Step 8: Run the full checks.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: no `failed`, no `xfailed`, no `XPASS`; both ruff commands exit 0.

- [ ] **Step 9: Commit.**

```bash
git add knowledge/decisions docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md docs/next-steps/backlog.md plugin/.claude-plugin/plugin.json tests/test_plugin_manifest.py lite
git commit -m "ADR 0067, follow-up evidence, backlog and version 2.3.0" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Expected: one commit; `git status --short` is clean.

### Task 7: Verify every before-merge row

**Files:**
- Modify: `docs/superpowers/README.md`

**Depends on:** Task 6

**Interfaces:**
- Consumes: everything above.
- Produces: the evidence for rows 1 to 8.

- [ ] **Step 1: Regenerate the spec index.** Run: `python plugin/scripts/spec-index.py docs/superpowers` then `git status --short docs/superpowers/README.md`
Expected: exit 0; the index lists this spec and this plan (commit it in Step 7 if it changed).

- [ ] **Step 2: Rows 1 to 4.** Run: `pytest -o addopts="" -rxX tests/test_ship_command.py tests/test_skill_size.py tests/test_plan_gate_skill.py tests/test_spec_lint.py tests/test_parallel_tasks_skill.py tests/test_token_report.py`
Expected: all passed, no `xfailed`, no `XPASS`.

- [ ] **Step 3: Row 6.** Run: `ls knowledge/decisions/0067-*.md`, `grep -c 0067 knowledge/decisions/README.md knowledge/decisions/0037-lean-ship-orchestrator.md knowledge/decisions/0020-gates-end-with-verification.md`, `grep -c 2026-12-05-lean-ship-under-target docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md`, `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md`, `python plugin/scripts/spec-lint.py docs/superpowers/plans/2026-12-05-lean-ship-under-target.md`, `python plugin/scripts/followups.py --check`
Expected: `ls` exits 0; each `grep` prints 1 or more; both lint runs and `--check` exit 0.

- [ ] **Step 4: Row 7.** Run: `python scripts/build-lite.py --check`, `pytest -o addopts="" tests/test_lite_build.py`, `grep -c '"version": "2.3.0"' plugin/.claude-plugin/plugin.json`
Expected: both exit 0; `grep` prints `1`.

- [ ] **Step 5: Row 8.** Run: `pytest` (in the background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: all exit 0; pytest shows no `failed`, `xfailed` or `XPASS`.

- [ ] **Step 6: Row 5.** Run (git 2.31+ first on `PATH`): `claude plugin eval plugin --case "ship-plan-split*" --no-publish --trust-plugin --scaffold --ablation none --output-dir <scratch>/eval-final --report <scratch>/eval-final/report.html`
Expected: exit code 0; both cases pass all 3 runs.

- [ ] **Step 7: Commit the index if it changed.**

```bash
git add docs/superpowers/README.md
git commit -m "Index the lean /ship plan" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Expected: a commit, or `nothing to commit` when Step 1 changed nothing (then skip it).
