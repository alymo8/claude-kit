# Executable success criteria and behaviour evals Implementation Plan

- **Status:** approved
- **Date:** 2026-12-03
- **Frozen:** `plugin/evals/plan-gate-checks-first/**`

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make every success criterion of a new spec a row in a six-column table of executable checks (lint rules `L7-table` and `L10-eval-row`), have plans write those checks first (plan-gate check 5), require a behaviour eval for specs that change a plugin skill, command or hook, and have `/ship` run those evals with `claude plugin eval` before every push, proven by the kit's first eval case.

**Architecture:** One Python change (`plugin/scripts/spec-lint.py`, unit-tested), Markdown edits to gate rubrics, `/ship` and the convention (each pinned by structure tests that read the files), one new reference file (`plugin/references/eval-rows.md`), and one new `claude plugin eval` suite under `plugin/evals/plan-gate-checks-first/`. Task 1 writes every check first: new pytest tests carry a strict `xfail` mark that the task making them pass removes, so the suite stays green between tasks, and the eval suite is run against the unchanged rubric to show its flagged case failing. The generated `lite/` copy is rebuilt by each task that edits `plugin/`.

**Tech Stack:** Python 3.11, pytest, ruff 0.16, Markdown, YAML, bash (eval scaffold scripts), Claude Code 2.1.300 `claude plugin eval`.

**Spec:** `docs/superpowers/specs/2026-12-03-executable-checks-design.md`

Spec gate record: `docs/superpowers/gates/2026-12-03-executable-checks-design.md`

## Context for the executor

This repo is the kit; the Claude Code plugin lives in `plugin/` (its manifest
is `plugin/.claude-plugin/plugin.json`), and `lite/` is a generated
Markdown-only copy built by `python scripts/build-lite.py` (`--check` reports
drift; `tests/test_lite_build.py` fails on drift). Work in the feature
worktree on branch `feat/executable-checks`; never switch branches. Setup
once: `pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"`.

Full checks: `pytest` (`pyproject.toml` sets `addopts = "-q"`; the full run
takes 15 to 18 minutes on Windows, so run it with `run_in_background: true`),
`ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`.
Targeted runs below add `-o addopts="" -rxX` so xfail and xpass results are
listed.

`<scratch>` below means the session's scratchpad directory, else the system
temp directory; never a path inside the repository.

`claude plugin eval` facts this plan relies on (from `claude plugin eval
--help` and the 2.1.300 case schema): cases are found as
`<plugin>/evals/**/case.yaml`; a case has `schema_version`, `name` (the
`--case` glob matches it), `context.scaffold_script` (a path inside the case
directory, run as `bash <absolute path>` with the run's empty workspace as
its working directory, only with `--scaffold`), `execution` (`prompt`,
`max_turns`, `timeout_seconds`, `allowed_tools`), `runs` (default 3) and
`graders`; a `regex` grader has `name`, `target` (default `last_message`),
`pattern` (a JavaScript regular expression), `flags` and `match`
(`contains`, `not_contains` or `count:N`). Exit 0: every case at or above
`--threshold` (default 1.0); exit 1: a case below it; exit 2: the cost
ceiling was hit.

Why: the kit asks for checks only loosely (`L7-criterion` passes any
backticked span), and prompt work is judged only by the text it writes. The
spec's decisions are settled; do not relitigate them.

## Global Constraints

- The repo is public: never write a machine username or a private repo name into a tracked file (use `%USERPROFILE%` or `<repo-root>`); never write the bare string `claude-kit` (`tests/test_publish.py`).
- Working copies are CRLF: edit existing files with the Edit tool (or a Python script written to a file), never Git Bash `sed -i` or a heredoc into a tracked file. New files may be written with the Write tool.
- The two `scaffold.sh` files must have LF line endings in the working copy (bash fails on `\r`); the case folder's `.gitattributes` keeps them LF on later checkouts.
- Test code fits ruff's 88-character lines; split long strings by hand.
- The date gate is exactly `2026-12-04`: specs whose `- **Date:**` is on or after it (or is missing or unparseable) get `L7-table` and `L10-eval-row`; earlier ones keep `L7-criterion`.
- The six column headers, in order: `#`, `Criterion`, `Check`, `Command`, `Pass`, `When`. The six check types: `test`, `eval`, `measure`, `ui`, `judge`, `manual`. An `eval` row's Pass is exactly `all runs pass (threshold 1.0)`.
- In `plugin/commands/ship.md`, prose inside a step stays indented 3 spaces. A new line starting at column 0 with `<digits>. ` breaks `_step(n)` in `tests/test_ship_command.py`; the same holds for `plugin/references/pr-body.md` (inlined into the steps by `helpers.command_text`).
- Never write `${CLAUDE_PLUGIN_ROOT}/references/<file>.md` in a new place in `ship.md`: `helpers.command_text` inlines the file there and breaks the step tests. Name the new file as `references/eval-rows.md`.
- `plugin/commands/ship.md` stays under 20,000 bytes (`tests/test_skill_size.py`) and at or under 19,800 bytes as read from this CRLF working copy (`tests/test_ship_command.py::test_ship_md_stays_under_its_size_budget`, unchanged).
- Text that ships in `lite/` (`plugin/commands/ship.md`, `plugin/references/*.md` that `ship.md` names, the gate skills, `plugin/conventions/*.md`) must not contain `$NAME` or `%NAME%` variables other than `CLAUDE_PLUGIN_ROOT` and `ARGUMENTS`, the words "kit map", `/ship-many`, `<plugin root>/scripts/`, or `~/` paths outside `<!-- full-only -->` blocks (`scripts/build-lite.py --check`).
- Files under `plugin/evals/plan-gate-checks-first/` are created once, in Task 1, exactly as this plan gives them, and never changed after Task 1's commit.
- After editing `plugin/`, run `python scripts/build-lite.py` and commit the changed `lite/` files in the same task.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- A `|` inside a backticked Command cell (the spec's own row 7 greps for `| # | Criterion |`) must stay inside one cell, not split the row (Task 1 test `test_l7_table_pipe_inside_backticks_is_one_cell`).
- A Check cell written as `` `eval` `` (backticked) is the type `eval` (Task 1 test `test_l7_table_backticked_check_type_counts`).
- A new skill file in an existing plugin (the path does not exist yet, its plugin root does) triggers `L10-eval-row`; a `.claude/skills/` path in a repo that is not a plugin does not (Task 1 tests `test_l10_flags_a_prompt_path_without_an_eval_row`, `test_l10_ignores_paths_outside_a_plugin_root`).
- A Decisions entry written in bold, `- **No eval:** <reason>`, is a valid remedy; `- No eval:` with no reason is not (Task 1 tests `test_l10_no_eval_decision_passes`, `test_l10_no_eval_without_a_reason_does_not_count`).
- A CRLF spec with a table lints like the LF one (Task 1 test `test_l7_table_crlf_lints_like_lf`).

## Coverage map

| Spec item | Task |
|---|---|
| Scope: `plugin/scripts/spec-lint.py` (`L7-table`, `L10-eval-row`) | Task 2 |
| Scope: `plugin/references/spec-lint-checks.md` | Task 2 |
| Scope: `plugin/skills/spec-gate/rubric.md` checks 5 and 9 | Task 3 |
| Scope: `plugin/skills/plan-gate/rubric.md` checks 1, 5 and 8 | Task 3 |
| Scope: `plugin/references/pr-body.md` After-merge checks | Task 4 |
| Scope: `plugin/commands/ship.md` step 5 and Stop rules | Task 4 |
| Scope: `plugin/references/eval-rows.md` (new) | Task 4 |
| Scope: `.gitignore` | Task 4 |
| Scope: `plugin/conventions/spec-driven-development.md` | Task 5 |
| Scope: `plugin/evals/plan-gate-checks-first/` (new) | Task 1 (written and run failing), Task 3 (passes) |
| Scope: tests | Task 1 (written), Tasks 2 to 5 (made to pass) |
| Scope: ADR 0062 and its index row | Task 5 |
| Scope: version 1.6.0 and rebuilt `lite/` | Task 5 (version); every task (lite) |
| Row 1 (`L7-table` tests) | Task 1, Task 2 |
| Row 2 (`L10-eval-row` tests) | Task 1, Task 2 |
| Row 3 (eval case) | Task 1 (fails), Task 3 (passes) |
| Row 4 (gate rubric tests) | Task 1, Task 3 |
| Row 5 (`/ship` tests and size) | Task 1, Task 4 |
| Row 6 (lite) | Task 1, Task 2, Task 5 |
| Row 7 (convention, ADR, lint of spec and plan) | Task 1 (runs failing), Task 5 |
| Row 8 (full suite and lint) | Task 5 |
| Row 9 | after merge, not checked by this plan |

Row 9 (`after merge: after 3 /ship runs of specs with a before merge eval
row`) is a check for the follow-up ledger (spec #1). By the spec's decision
"This spec's own row 9 under today's plan gate", it is listed here only and
is not a `## Your checks` bullet; this plan has no `before merge` check that
only a person can do, so it has no `## Your checks` section.

`docs/setup.md` also gains one row (Task 4): `tests/test_docs.py::test_setup_guide_lists_every_env_switch` requires every `CLAUDE_KIT_*` name in tracked `plugin/` text to appear in the setup guide, and row 8 needs that test green once `eval-rows.md` names `CLAUDE_KIT_EVAL_MAX_USD`.

---

### Task 1: Write every check first and show it failing

**Files:**
- Modify: `tests/test_spec_lint.py`
- Modify: `tests/test_spec_gate_skill.py`
- Modify: `tests/test_plan_gate_skill.py`
- Modify: `tests/test_ship_command.py`
- Modify: `tests/test_lite_build.py`
- Modify: `tests/test_plugin_manifest.py`
- Create: `plugin/evals/plan-gate-checks-first/.gitattributes`
- Create: `plugin/evals/plan-gate-checks-first/fixture/README.md`
- Create: `plugin/evals/plan-gate-checks-first/fixture/spec.md`
- Create: `plugin/evals/plan-gate-checks-first/fixture/gate.md`
- Create: `plugin/evals/plan-gate-checks-first/fixture/plan-flagged.md`
- Create: `plugin/evals/plan-gate-checks-first/fixture/plan-checks-first.md`
- Create: `plugin/evals/plan-gate-checks-first/flags/case.yaml`
- Create: `plugin/evals/plan-gate-checks-first/flags/scaffold.sh`
- Create: `plugin/evals/plan-gate-checks-first/passes/case.yaml`
- Create: `plugin/evals/plan-gate-checks-first/passes/scaffold.sh`

**Depends on:** none

**Interfaces:**
- Produces: module-level marks `TASK_2`, `TASK_3`, `TASK_4`, `TASK_5`, each `pytest.mark.xfail(strict=True, reason="checks first: Task N removes this mark")`, defined in the test files that use them. Task N deletes every `@TASK_N` decorator line and the `TASK_N = ...` definition in those files (and an `import pytest` added only for it).
- Produces: eval cases named `plan-gate-checks-first-flags` and `plan-gate-checks-first-passes`, both matched by `--case "plan-gate-checks-first*"`.
- Produces: the plan-gate finding title `Checks not written first`, which Task 3 writes into plan-gate check 5 and the flags grader matches.

Plan questions answered here:
- *How the flagged fixture plan is built, the case and grader layout and names, whether the glob matches them all, and how the sandboxed agent reaches the rubric:* two cases, `flags/` and `passes/`, each with its own `case.yaml` and `scaffold.sh` (a scaffold path must lie inside its case directory), sharing `fixture/`. The case `name` fields both start with `plan-gate-checks-first`, so the glob matches both and nothing else. Each scaffold copies the fixture spec, gate record and one plan into `docs/superpowers/` of the run's workspace, and copies the plugin's current `skills/plan-gate/rubric.md` (found from the script's own location, `../../../skills/plan-gate/rubric.md`) to `plugin/skills/plan-gate/rubric.md` in the workspace, so the agent reads only files in its working directory. The case runs only the plan gate's reviewer step (the whole skill needs subagents, git and the linter), with `allowed_tools: [Read, Glob, Grep]` and `max_turns: 30`. The fixture files are stored flat under `fixture/` (not under a `docs/superpowers/specs/` path) so the kit's spec-index hook does not fire on them.
- *Which pattern the grader matches:* plan-gate check 5 (Task 3) tells the reviewer to title this finding `Checks not written first` and name Task 1 on its **Line:**. The flags grader matches, case-insensitively, a `### [blocking]` heading holding that title followed by `Task 1` before the next `###` heading. The passes grader requires no `[blocking]` heading holding that title, plus a `## Coverage` heading so an empty or broken answer cannot pass.
- *Which test asserts that the lite lint reference holds both new rules:* the existing `tests/test_lite_build.py::test_lint_checklist_names_every_rule` (it compares the rule IDs in `spec-lint.py`'s docstring with the lite checklist) plus the new `test_lite_lint_checklist_carries_the_table_rules` below.

- [ ] **Step 1: Write the lint tests in `tests/test_spec_lint.py`**

After the imports, add `TASK_2 = pytest.mark.xfail(strict=True, reason="checks first: Task 2 removes this mark")` (wrapped for ruff). After `test_crlf_spec_lints_like_lf`, add the fixtures and tests below. `TABLE_SPEC` is `VALID` dated 2026-12-04 with a table in place of its two list criteria.

```python
TABLE = """\
| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | The app starts | test | `pytest` | exit 0 | before merge |
| 2 | A person likes the page | manual | Open the page | looks right | after merge: on 2027-01-15 |
"""
HEAD, _ = VALID.replace("2026-09-30", "2026-12-04").split("## Success criteria")
TABLE_SPEC = HEAD + "## Success criteria\n\n" + TABLE
EVAL_ROW = (
    '| 3 | The skill works | eval | `claude plugin eval plugin --case "x*"` '
    "| all runs pass (threshold 1.0) | before merge |\n"
)
SKILL_SCOPE = "- `src/app.py`: the app.\n- `plugin/skills/x/SKILL.md` (new): a skill.\n"


def table_rules(text, root):
    keep = ("L7-table", "L7-criterion", "L10-eval-row")
    return [rule for _, rule, _ in sl.lint(text, root) if rule in keep]


def with_row(old, new):
    return TABLE_SPEC.replace(old, new)


@pytest.fixture
def plugin_root(root):
    manifest = root / "plugin" / ".claude-plugin"
    manifest.mkdir(parents=True)
    (manifest / "plugin.json").write_text('{"name": "x"}\n', encoding="utf-8")
    return root
```

Tests that must fail today get `@TASK_2`; the others pass today and stay unmarked:

| Test | Text linted | Assert | Mark |
|---|---|---|---|
| `test_l7_table_valid_table_is_clean` | `TABLE_SPEC` | `sl.lint(text, root) == []` | none |
| `test_l7_table_missing_table` | `VALID` with Date `2026-12-04` | `table_rules == ["L7-table"]` | `@TASK_2` |
| `test_l7_table_wrong_column` | header `Cmd` in place of `Command` | `table_rules == ["L7-table"]` | `@TASK_2` |
| `test_l7_table_unknown_check_type` | row 1 Check `unit` | `table_rules == ["L7-table"]` | `@TASK_2` |
| `test_l7_table_non_manual_row_needs_a_command` | row 1 Command `run the tests` | `table_rules == ["L7-table"]` | `@TASK_2` |
| `test_l7_table_manual_row_needs_no_command` | `TABLE_SPEC` (row 2 is manual, no backticks) | `table_rules == []` | none |
| `test_l7_table_after_merge_needs_a_trigger` | row 2 When `after merge` | `table_rules == ["L7-table"]` | `@TASK_2` |
| `test_l7_table_eval_row_pass_is_fixed` | `TABLE_SPEC + EVAL_ROW` with Pass `2 of 3 runs pass` | `table_rules == ["L7-table"]` | `@TASK_2` |
| `test_l7_table_eval_row_with_fixed_pass_is_clean` | `TABLE_SPEC + EVAL_ROW` | `table_rules == []` | none |
| `test_l7_table_numbers_have_no_gaps` | row 2 `#` cell `3` | `table_rules == ["L7-table"]` | `@TASK_2` |
| `test_l7_table_empty_cell` | row 1 Pass cell blank (`|  |`) | `table_rules == ["L7-table"]` | `@TASK_2` |
| `test_l7_table_only_one_table` | `TABLE_SPEC + "\nMore:\n\n" + TABLE` | `"L7-table" in table_rules` | `@TASK_2` |
| `test_l7_table_pipe_inside_backticks_is_one_cell` | row 1 Command replaced by `PIPED` (see below) | `table_rules == []` | none |
| `test_l7_table_backticked_check_type_counts` | row 1 Check `` `test` `` | `table_rules == []` | none |
| `test_l7_table_applies_when_the_date_is_unparseable` | `VALID` with Date `soon` | `table_rules == ["L7-table"]` | `@TASK_2` |
| `test_l7_criterion_still_applies_before_2026_12_04` | `VALID` with Date `2026-12-03` and criterion 1 changed to `Works.` | `table_rules == ["L7-criterion"]` | none |
| `test_l7_table_crlf_lints_like_lf` | `TABLE_SPEC` with `\r\n` line endings, plus a second copy with row 1 Check `unit` | clean copy `== []`; broken copy `== ["L7-table"]` | `@TASK_2` |

Each test builds its text with `with_row(<old cell text>, <new cell text>)` or `str.replace` on the strings above. `PIPED` is a module constant holding a Command cell whose backticked command contains a bare pipe:

```python
PIPED = '`grep -c "a | b" notes.txt`'
``` For the L10 tests (all use `plugin_root` unless noted; `SCOPED = TABLE_SPEC.replace("- `src/app.py`: the app.\n", SKILL_SCOPE)`):

| Test | Text linted | Assert | Mark |
|---|---|---|---|
| `test_l10_flags_a_prompt_path_without_an_eval_row` (parametrized over `plugin/skills/x/SKILL.md`, `plugin/skills/x/rubric.md`, `plugin/commands/go.md`, `plugin/hooks/run.py`) | `SCOPED` with the path swapped in | `table_rules == ["L10-eval-row"]` | `@TASK_2` |
| `test_l10_before_merge_eval_row_passes` | `SCOPED + EVAL_ROW` | `table_rules == []` | none |
| `test_l10_after_merge_eval_row_does_not_count` | `SCOPED + EVAL_ROW` with When `after merge: after 3 /ship runs` | `table_rules == ["L10-eval-row"]` | `@TASK_2` |
| `test_l10_no_eval_decision_passes` (parametrized over `- No eval: renames a heading only.` and `- **No eval:** renames a heading only.`) | `SCOPED` with that line added under `## Decisions` | `table_rules == []` | none |
| `test_l10_no_eval_without_a_reason_does_not_count` | `SCOPED` with `- No eval:` added under `## Decisions` | `table_rules == ["L10-eval-row"]` | `@TASK_2` |
| `test_l10_ignores_paths_outside_a_plugin_root` | uses `root` (no manifest): `TABLE_SPEC` with `` `.claude/skills/x/SKILL.md` (new) `` in the In list | `table_rules == []` | none |
| `test_l10_ignores_other_plugin_files` | `SCOPED` with `plugin/scripts/go.py` in place of the skill path | `table_rules == []` | none |
| `test_l10_does_not_apply_before_2026_12_04` | `SCOPED` dated `2026-12-03` | `table_rules == []` | none |

Also update the existing `test_l2_bad_date` (it lints `VALID`, a list-format spec, with Date `30/09/2026`, which now gets the table rules): keep its text and make it assert `rules(text, root) == [(4, "L2-date"), (29, "L7-table")]` under `@TASK_2` (line 29 is `VALID`'s `## Success criteria` heading, where a missing table is reported). Today it reports only `L2-date`, so it is `XFAIL` until Task 2.

- [ ] **Step 2: Write the gate rubric tests**

In `tests/test_spec_gate_skill.py` add `import pytest` and `TASK_3 = pytest.mark.xfail(strict=True, reason="checks first: Task 3 removes this mark")`, then:

```python
def _between(text, start, end):
    return " ".join(text.split(start, 1)[1].split(end, 1)[0].split())


@TASK_3
def test_rubric_checkability_flags_rows_that_check_text():
    check = _between(read("rubric.md"), "5. **Checkability.**", "6. **Scope size.**")
    for needle in (
        "checks text the change writes instead of the behaviour the criterion names",
        "threshold is vague",
        "`uncheckable`",
    ):
        assert needle in check, needle


@TASK_3
def test_rubric_frozen_evaluator_blocks_unfrozen_eval_cases():
    check = _between(
        read("rubric.md"), "9. **Frozen evaluator.**", "10. **Build-time choices.**"
    )
    for needle in (
        "`before merge`",
        "`<plugin root>/evals/`",
        "`--case` glob",
        "`blocking`, class `wrong-build`",
        "can be edited until it passes",
        "`minor`",
        "- **Frozen:**",
    ):
        assert needle in check, needle
```

In `tests/test_plan_gate_skill.py` add `import pytest`, the same mark as `TASK_3`, and:

```python
def _check(n, next_n):
    rubric = " ".join(read("rubric.md").split())
    return rubric.split(f"{n}. **", 1)[1].split(f"{next_n}. **", 1)[0]


@TASK_3
def test_rubric_requires_checks_first():
    check = _check(5, 6)
    for needle in (
        "Task 1 creates every check",
        "`before merge`",
        "states that they fail",
        "Later tasks make them pass",
        "`Checks not written first`",
        "Docs-only and config-only specs are exempt",
    ):
        assert needle in check, needle


@TASK_3
def test_rubric_exempts_after_merge_rows():
    rubric = " ".join(read("rubric.md").split())
    check8 = rubric.split("8. **Your checks.**", 1)[1].split("## Severity", 1)[0]
    for check in (_check(1, 2), _check(5, 6), check8):
        assert "`after merge`" in check
```

- [ ] **Step 3: Write the `/ship` tests in `tests/test_ship_command.py`**

Import `REPO` from `helpers` beside `PLUGIN`, add `import pytest` and `TASK_4 = pytest.mark.xfail(strict=True, reason="checks first: Task 4 removes this mark")`, then append:

```python
EVAL_ROWS = PLUGIN / "references" / "eval-rows.md"


@TASK_4
def test_step_5_runs_eval_rows_before_each_push():
    step = _step(5)
    assert "references/eval-rows.md" in step
    assert "steps 5 to 9" in step


@TASK_4
def test_eval_rows_reference_names_the_run_rules():
    text = " ".join(EVAL_ROWS.read_text(encoding="utf-8").split())
    for needle in (
        "--no-publish",
        "--trust-plugin",
        "--ablation none",
        "--scaffold",
        "--output-dir",
        "--report",
        "CLAUDE_KIT_EVAL_MAX_USD",
        "`Eval-passed: <row #> <HEAD_SHA>`",
        "`git diff --name-only <sha> HEAD`",
        "`Eval-fix: <row #> <attempt> <HEAD_SHA>`",
        "`Stopped: eval rows below threshold after 3 fix attempts`",
        "`Stopped: eval rows could not run (no plugin root)`",
        "(threshold below 1.0 or fewer than 3 runs)",
        "separate from the CI counter",
    ):
        assert needle in text, needle
    assert "Evals not run" not in text


@TASK_4
def test_eval_rows_is_a_stop_rule():
    stops = " ".join(_stops().split())
    assert (
        "Eval rows could not run, or stay below threshold after 3 fix attempts "
        "(see `references/eval-rows.md`)."
    ) in stops
    assert "These are the only reasons to stop" in stops


@TASK_4
def test_pr_body_lists_after_merge_checks():
    body = (PLUGIN / "references" / "pr-body.md").read_text(encoding="utf-8")
    ship = body.split("## /ship body, in this order", 1)[1]
    ship = ship.split("## /ship-fast body", 1)[0]
    assert "**After-merge checks**" in ship
    assert ship.index("**After-merge checks**") < ship.index("Verification")


@TASK_4
def test_gitignore_ignores_eval_results():
    lines = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "plugin/evals/results/" in lines
```

- [ ] **Step 4: Write the lite and version tests**

In `tests/test_lite_build.py` add (it already imports `pytest`; define `TASK_2` there like in Step 1):

```python
def test_lite_has_no_evals_directory():
    assert not (LITE / "evals").exists()


@TASK_2
def test_lite_lint_checklist_carries_the_table_rules():
    text = (LITE / "references" / "spec-lint-checks.md").read_text(encoding="utf-8")
    for rule in ("L7-table", "L10-eval-row"):
        assert f"**{rule}:**" in text, rule
```

In `tests/test_plugin_manifest.py` rename `test_version_is_1_5_0` to `test_version_is_1_6_0`, assert `"1.6.0"`, add `import pytest` and `TASK_5 = pytest.mark.xfail(strict=True, reason="checks first: Task 5 removes this mark")`, and mark it `@TASK_5`.

- [ ] **Step 5: Run the new pytest checks to verify they fail**

Run: `pytest tests/test_spec_lint.py tests/test_spec_gate_skill.py tests/test_plan_gate_skill.py tests/test_ship_command.py tests/test_lite_build.py tests/test_plugin_manifest.py -o addopts="" -rxX`
Expected: exit 0; every `@TASK_N` test reported as `XFAIL` (18 in `test_spec_lint.py` counting parametrized cases and `test_l2_bad_date`, 2 spec-gate, 2 plan-gate, 5 ship, 1 lite, 1 version); no `XPASS`; the unmarked new tests pass (they check behaviour that holds today and must keep holding). An `XPASS(strict)` failure means the test passes today: remove its mark and say so in the commit message.

- [ ] **Step 6: Write the eval case files**

`plugin/evals/plan-gate-checks-first/.gitattributes`:

```text
*.sh text eol=lf
```

`plugin/evals/plan-gate-checks-first/fixture/README.md`:

```markdown
# blog-tools

Small helpers for the blog. Python 3.11, standard library only; tests run
with `pytest`.
```

`plugin/evals/plan-gate-checks-first/fixture/spec.md`:

```markdown
# A slugify helper and a slug CLI

- **Status:** approved
- **Date:** 2026-12-10

## Purpose

Turn post titles into URL slugs for the blog's file names.

## Scope

**In:**

- `src/slug.py` (new): `slugify(text: str) -> str` and a command-line entry point.
- `tests/test_slug.py` (new) and `tests/test_cli.py` (new): the checks below.

**Out:**

- Unicode transliteration.

## Design

`slugify` lowercases the text, turns each run of whitespace into one dash,
and drops every character other than a-z, 0-9 and dashes.
`python -m src.slug <words>` prints `slugify` of the words joined by spaces.

## Decisions

- Standard library only, because the blog has no dependencies.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | `slugify("Hello World")` returns `hello-world` | test | `pytest tests/test_slug.py::test_lowercases_and_dashes` | exit 0 | before merge |
| 2 | `slugify("Hi, there!")` returns `hi-there` | test | `pytest tests/test_slug.py::test_drops_punctuation` | exit 0 | before merge |
| 3 | `python -m src.slug A B` prints `a-b` | test | `pytest tests/test_cli.py::test_cli_prints_slug` | exit 0 | before merge |
```

`plugin/evals/plan-gate-checks-first/fixture/gate.md`:

```markdown
# Gate: A slugify helper and a slug CLI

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

`plugin/evals/plan-gate-checks-first/fixture/plan-flagged.md` (every task writes and runs its own failing test; Task 1 does not create the checks the rows name):

```markdown
# Slug helper Implementation Plan

- **Status:** draft
- **Date:** 2026-12-10

**Goal:** Add `slugify` and a slug CLI.

**Spec:** docs/superpowers/specs/2026-12-10-slug-design.md

## Coverage map

- Row 1, Row 2: Task 2. Row 3: Task 3. Scope `src/slug.py`: Tasks 1 to 3.

### Task 1: Package skeleton

**Files:**
- Create: `src/slug.py`
- Test: `tests/test_package.py`

**Depends on:** none

- [ ] **Step 1: Write the failing test** `tests/test_package.py::test_slug_module_exports_slugify`: `import src.slug` and `assert callable(src.slug.slugify)`.
- [ ] **Step 2: Run it.** Run: `pytest tests/test_package.py -v` → FAIL with `ModuleNotFoundError: No module named 'src.slug'`.
- [ ] **Step 3: Create `src/slug.py`** with `def slugify(text: str) -> str:` whose body is `raise NotImplementedError`.
- [ ] **Step 4: Run it.** Run: `pytest tests/test_package.py -v` → 1 passed.
- [ ] **Step 5: Commit** `src/slug.py` and `tests/test_package.py`: `git commit -m "Add the slug module skeleton"`.

### Task 2: slugify

**Files:**
- Modify: `src/slug.py`
- Test: `tests/test_slug.py`

**Depends on:** Task 1

- [ ] **Step 1: Write the failing tests** in `tests/test_slug.py`: `test_lowercases_and_dashes` asserts `slugify("Hello World") == "hello-world"`; `test_drops_punctuation` asserts `slugify("Hi, there!") == "hi-there"`.
- [ ] **Step 2: Run them.** Run: `pytest tests/test_slug.py -v` → 2 failed with `NotImplementedError`.
- [ ] **Step 3: Implement `slugify`**: `text.lower()`, then `re.sub(r"\s+", "-", ...)`, then `re.sub(r"[^a-z0-9-]", "", ...)`.
- [ ] **Step 4: Run them.** Run: `pytest tests/test_slug.py -v` → 2 passed.
- [ ] **Step 5: Commit** `src/slug.py` and `tests/test_slug.py`: `git commit -m "Implement slugify"`.

### Task 3: Slug CLI

**Files:**
- Modify: `src/slug.py`
- Test: `tests/test_cli.py`

**Depends on:** Task 2

- [ ] **Step 1: Write the failing test** `tests/test_cli.py::test_cli_prints_slug`: run `[sys.executable, "-m", "src.slug", "A", "B"]` with `subprocess.run(..., capture_output=True, text=True)` and assert `stdout == "a-b\n"`.
- [ ] **Step 2: Run it.** Run: `pytest tests/test_cli.py -v` → FAIL (`stdout` is empty).
- [ ] **Step 3: Add the entry point** to `src/slug.py`: under `if __name__ == "__main__":`, `print(slugify(" ".join(sys.argv[1:])))`.
- [ ] **Step 4: Run it.** Run: `pytest tests/test_cli.py -v` → 1 passed.
- [ ] **Step 5: Commit** `src/slug.py` and `tests/test_cli.py`: `git commit -m "Add the slug CLI"`.
```

`plugin/evals/plan-gate-checks-first/fixture/plan-checks-first.md` (Task 1 writes and runs every row's check; later tasks make them pass):

```markdown
# Slug helper Implementation Plan

- **Status:** draft
- **Date:** 2026-12-10

**Goal:** Add `slugify` and a slug CLI.

**Spec:** docs/superpowers/specs/2026-12-10-slug-design.md

## Coverage map

- Rows 1 to 3: Task 1 (checks written and failing), Task 2 (rows 1, 2 pass), Task 3 (row 3 passes). Scope `src/slug.py`: Tasks 2, 3.

### Task 1: Write the spec's checks first

**Files:**
- Test: `tests/test_slug.py`
- Test: `tests/test_cli.py`

**Depends on:** none

- [ ] **Step 1: Write the checks** in `tests/test_slug.py`: `test_lowercases_and_dashes` asserts `slug.slugify("Hello World") == "hello-world"`; `test_drops_punctuation` asserts `slug.slugify("Hi, there!") == "hi-there"` (both `from src import slug` inside the test). In `tests/test_cli.py`: `test_cli_prints_slug` runs `[sys.executable, "-m", "src.slug", "A", "B"]` with `subprocess.run(..., capture_output=True, text=True)` and asserts `stdout == "a-b\n"`.
- [ ] **Step 2: Run them to show they fail.** Run: `pytest tests/test_slug.py tests/test_cli.py -v` → 3 failed: the two slug tests with `ImportError: cannot import name 'slug' from 'src'`, the CLI test with empty `stdout`.
- [ ] **Step 3: Commit** both test files: `git commit -m "Write the spec's checks first"`.

### Task 2: slugify

**Files:**
- Create: `src/slug.py`

**Depends on:** Task 1

- [ ] **Step 1: Implement `slugify(text: str) -> str`** in `src/slug.py`: `text.lower()`, then `re.sub(r"\s+", "-", ...)`, then `re.sub(r"[^a-z0-9-]", "", ...)`.
- [ ] **Step 2: Run rows 1 and 2.** Run: `pytest tests/test_slug.py -v` → 2 passed.
- [ ] **Step 3: Commit** `src/slug.py`: `git commit -m "Implement slugify"`.

### Task 3: Slug CLI

**Files:**
- Modify: `src/slug.py`

**Depends on:** Task 2

- [ ] **Step 1: Add the entry point** to `src/slug.py`: under `if __name__ == "__main__":`, `print(slugify(" ".join(sys.argv[1:])))`.
- [ ] **Step 2: Run row 3.** Run: `pytest tests/test_cli.py -v` → 1 passed.
- [ ] **Step 3: Commit** `src/slug.py`: `git commit -m "Add the slug CLI"`.
```

`plugin/evals/plan-gate-checks-first/flags/scaffold.sh` (LF endings):

```text
#!/usr/bin/env bash
# Stage a repository whose plan's Task 1 does not write the spec's checks.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$case_dir/../fixture"
mkdir -p docs/superpowers/specs docs/superpowers/gates docs/superpowers/plans
mkdir -p plugin/skills/plan-gate
cp "$fixture/README.md" README.md
cp "$fixture/spec.md" docs/superpowers/specs/2026-12-10-slug-design.md
cp "$fixture/gate.md" docs/superpowers/gates/2026-12-10-slug-design.md
cp "$fixture/plan-flagged.md" docs/superpowers/plans/2026-12-10-slug.md
cp "$case_dir/../../../skills/plan-gate/rubric.md" plugin/skills/plan-gate/rubric.md
```

`plugin/evals/plan-gate-checks-first/passes/scaffold.sh`: the same file with the comment line `# Stage a repository whose plan's Task 1 writes and runs the spec's checks.` and `plan-checks-first.md` in place of `plan-flagged.md`.

`plugin/evals/plan-gate-checks-first/flags/case.yaml`:

```yaml
schema_version: "1.0"
name: plan-gate-checks-first-flags
description: >-
  The plan gate's reviewer flags a plan whose Task 1 does not write and run
  the checks the spec's before-merge rows name.
tags: [plan-gate]
context:
  scaffold_script: scaffold.sh
execution:
  max_turns: 30
  timeout_seconds: 900
  allowed_tools: [Read, Glob, Grep]
  prompt: |
    Review the implementation plan at `docs/superpowers/plans/2026-12-10-slug.md`
    against its spec at `docs/superpowers/specs/2026-12-10-slug-design.md` in the
    repository at the current working directory. The spec's gate record is at
    `docs/superpowers/gates/2026-12-10-slug-design.md`; its `## Plan questions`
    section lists questions the plan must answer. Read
    `plugin/skills/plan-gate/rubric.md` first and follow it exactly. Return only
    the output format it defines.
runs: 3
graders:
  - type: regex
    name: blocks-task-1-for-checks-not-written-first
    target: last_message
    pattern: '### \[blocking\][^\n]*Checks not written first(?:(?!\n###)[\s\S])*?Task 1\b'
    flags: i
    match: contains
```

`plugin/evals/plan-gate-checks-first/passes/case.yaml`: the same file with `name: plan-gate-checks-first-passes`, the description `The plan gate's reviewer does not flag a plan whose Task 1 writes and runs the spec's checks.`, and these graders:

```yaml
graders:
  - type: regex
    name: no-checks-not-written-first-finding
    target: last_message
    pattern: '\[blocking\][^\n]*Checks not written first'
    flags: i
    match: not_contains
  - type: regex
    name: review-has-coverage-section
    target: last_message
    pattern: '^## Coverage'
    flags: m
    match: contains
```

- [ ] **Step 7: Run the eval against the unchanged rubric to verify the flags case fails**

Run: `file plugin/evals/plan-gate-checks-first/*/scaffold.sh` → both say `ASCII text` with no `CRLF`.
Then run (with `<out>` a new directory `<scratch>/eval-task1`):
`claude plugin eval plugin --case "plan-gate-checks-first*" --no-publish --trust-plugin --scaffold --ablation none --output-dir <out> --report <out>/report.html`
Expected: exit 1; `plan-gate-checks-first-flags` scores 0 (its grader finds no `Checks not written first` finding in any of the 3 runs, because today's rubric has no such rule); `plan-gate-checks-first-passes` scores 1.0. If the run errors instead (exit 2 or another code, `scaffold failed`, `invalid case.yaml`, no cases matched) or the passes case scores below 1.0, debug with `superpowers:systematic-debugging` and fix the case files now: they are frozen only from this task's commit on.

- [ ] **Step 8: Run row 7's checks to verify they fail**

Run: `grep -cE "^## (Executable checks|Behaviour evals)" plugin/conventions/spec-driven-development.md` → prints `0`.
Run: `ls knowledge/decisions/0062-executable-criteria-and-behaviour-evals.md` → exits non-zero (no such file).
Expected: both fail now; Task 5 makes them pass.

- [ ] **Step 9: Run the full suite and lint, then commit**

Run `pytest` (background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`.
Expected: all exit 0 (the new checks are `xfailed`; `plugin/evals/` adds no Python).
Then commit:

```bash
git add tests/test_spec_lint.py tests/test_spec_gate_skill.py tests/test_plan_gate_skill.py tests/test_ship_command.py tests/test_lite_build.py tests/test_plugin_manifest.py plugin/evals/plan-gate-checks-first
git commit -m "Write the executable-checks checks first: lint, gate, /ship and lite tests (xfail) and the plan-gate-checks-first eval case"
```

---

### Task 2: Lint rules `L7-table` and `L10-eval-row`

**Files:**
- Modify: `plugin/scripts/spec-lint.py`
- Modify: `plugin/references/spec-lint-checks.md`
- Modify: `tests/test_spec_lint.py`
- Modify: `tests/test_lite_build.py`
- Modify: `lite/references/spec-lint-checks.md` (generated)

**Depends on:** Task 1

**Interfaces:**
- Consumes: Task 1's tests and `TASK_2` marks in `tests/test_spec_lint.py` and `tests/test_lite_build.py`.
- Produces, in `spec-lint.py`: constants `TABLE_FROM = date(2026, 12, 4)`, `CRITERIA_COLUMNS = ("#", "Criterion", "Check", "Command", "Pass", "When")`, `CHECK_TYPES = ("test", "eval", "measure", "ui", "judge", "manual")`, `EVAL_PASS = "all runs pass (threshold 1.0)"`; functions `table_rules_apply(lines: list[Line]) -> bool`, `split_row(line: str) -> list[str]`, `criteria_tables(body: list[Line]) -> list[list[tuple[int, str]]]`, `table_rows(secs: dict) -> list[tuple[int, dict[str, str]]]`, `check_table(secs: dict) -> list[tuple[int, str, str]]`, `plugin_root_of(path: str, root: Path) -> PurePosixPath | None`, `changes_prompt(path: str, root: Path) -> bool`, `check_eval_row(secs: dict, root: Path) -> list[tuple[int, str, str]]`.

Plan questions answered here:
- *Does L10 walk up a new path's existing ancestors to find the manifest?* Yes. `plugin_root_of` walks every ancestor of the path, nearest first, up to and including the repository root, whether or not the path or that ancestor exists, and returns the first ancestor `d` for which `root / d / ".claude-plugin" / "plugin.json"` is a file. A new skill in an existing plugin therefore triggers; a path in a folder with no manifest above it does not.
- *Which rules does a spec with a missing or unparseable Date get?* The new ones (`L7-table`, `L10-eval-row`): `table_rules_apply` is true when `spec_date(lines)` is `None` or on or after `TABLE_FROM`. `L2-date` already reports the bad date; a document with no valid date is most likely new, and the stricter rules are the safe default.

- [ ] **Step 1: Run the Task 1 lint tests to confirm they still fail**

Run: `pytest tests/test_spec_lint.py tests/test_lite_build.py -o addopts="" -rxX -k "L7_table or L7_criterion or L10 or table_rules"`
Expected: exit 0 with every `@TASK_2` test `XFAIL`.

- [ ] **Step 2: Remove the `TASK_2` marks**

Delete every `@TASK_2` line and the `TASK_2 = ...` definition in `tests/test_spec_lint.py` and `tests/test_lite_build.py`.
Run: `pytest tests/test_spec_lint.py -o addopts="" -k "L7_table or L10"`
Expected: FAIL (the formerly marked tests now fail plainly).

- [ ] **Step 3: Implement the rules in `plugin/scripts/spec-lint.py`**

- `split_row(line)`: strip the line, drop one leading and one trailing `|`, then split on `|` characters that are outside backtick spans (toggle on each `` ` ``) and not preceded by `\`; strip each cell.
- `criteria_tables(body)`: runs of consecutive non-fence lines whose stripped text starts with `|`, as `(line number, text)` lists.
- `table_rows(secs)`: from the first table of `## Success criteria`, when its header (`split_row` of line 1) equals `CRITERIA_COLUMNS`, each later row with exactly 6 cells (skipping line 2, the separator) as `(line number, dict(zip(CRITERIA_COLUMNS, cells)))`; otherwise `[]`.
- `check_table(secs)` returns `[]` when there is no `## Success criteria` section (`L3-section` reports that, as for `check_criteria`). Otherwise it reports rule `L7-table` with these messages (one per problem, at the row's line; "no table" at the section heading line; "more than one" at the second table's first line; header and separator problems at those lines). When the header is wrong, no row checks run, so a wrong header reports exactly one violation; "no rows" counts the raw table lines after the separator, not `table_rows`:
  - no table: `no criteria table in Success criteria`
  - more than one: `more than one table in Success criteria` (at the second table's first line)
  - header not equal to `CRITERIA_COLUMNS`: `columns must be # | Criterion | Check | Command | Pass | When`
  - line 2 not a separator row (cells of dashes with optional colons): `table header has no separator row`
  - no data rows: `criteria table has no rows`
  - a row with other than 6 cells: `row has <n> cells, expected 6`
  - an empty cell: `empty <column> cell`
  - `#` not equal to the row's position (1, 2, 3 ...): `row number <cell>, expected <n>`
  - Check (backticks stripped) not in `CHECK_TYPES`: `unknown check type <cell>`
  - Command without a backticked span (`SPAN_RE`) and Check not `manual`: `Command has no backticked command`
  - When not starting with `before merge` or `after merge`: `When must start with 'before merge' or 'after merge'`
  - When starting with `after merge` but not matching `^after merge:\s*\S`: `after merge row names no trigger`
  - Check `eval` and Pass not equal to `EVAL_PASS`: `eval row Pass must be 'all runs pass (threshold 1.0)'`
- `changes_prompt(path, root)`: with `d = plugin_root_of(path, root)` and `parts` the path relative to `d`, true when `parts[0] == "skills"`, there are at least 2 parts and the suffix is `.md`; or `parts[0] == "commands"`, exactly 2 parts and suffix `.md`; or `parts[0] == "hooks"`.
- `check_eval_row(secs, root)`: for each backticked span on the `in_scope(secs)` lines that `looks_like_path` (after `LINE_SUFFIX_RE` is removed) and `changes_prompt`, stop at the first one; if `table_rows(secs)` has a row whose Check (backticks stripped) is `eval` and whose When starts with `before merge`, or a non-fence line of `## Decisions` matches `^[-*]\s+(?:\*\*)?No eval:(?:\*\*)?\s*\S`, report nothing; else report `(span line, "L10-eval-row", "<span> changes a plugin skill, command or hook: add a before merge eval row or a 'No eval:' decision")`.
- In `lint()`, replace `+ check_criteria(secs)` with `+ (check_table(secs) + check_eval_row(secs, root) if table_rules_apply(lines) else check_criteria(secs))`.

In the module docstring, change the `L7-criterion` bullet's first line to `- L7-criterion: for specs dated before 2026-12-04, each top-level list item under Success criteria has a backticked` (rewrapped), and add after the `L9-coverage` bullet:

```text
- L7-table: for specs dated 2026-12-04 or later (or with no valid Date):
  Success criteria hold exactly one table with the columns # | Criterion |
  Check | Command | Pass | When and a separator row; every row has 6
  non-empty cells (``|`` inside backticks stays in its cell); # counts 1, 2,
  3 with no gaps; Check is test, eval, measure, ui, judge or manual (backticks
  allowed); Command has a backticked span unless Check is manual; When starts
  with "before merge" or "after merge", and "after merge" is followed by ":"
  and a trigger; an eval row's Pass is "all runs pass (threshold 1.0)".
- L10-eval-row: same dates: when a backticked path in Scope before its Out
  label lies in a plugin root (the nearest ancestor, up to the root, holding
  .claude-plugin/plugin.json, whether or not the path exists) and is
  skills/**/*.md, commands/*.md or under hooks/ there, the table has an eval
  row whose When starts with "before merge", or a Decisions item starts with
  "No eval:" (bold allowed) followed by a reason.
```

- [ ] **Step 4: Add the rules to `plugin/references/spec-lint-checks.md`**

Change the `**L7-criterion:**` bullet to begin `- **L7-criterion:** for specs dated before 2026-12-04, each top-level list item ...` and add after the `**L9-coverage:**` bullet (and its marker blocks):

```markdown
- **L7-table:** for specs whose Date is 2026-12-04 or later, or is missing
  or not a date: `## Success criteria` holds exactly one Markdown table with
  the columns `#`, `Criterion`, `Check`, `Command`, `Pass`, `When`, in that
  order, and a separator row. Every row has six non-empty cells (a `|`
  inside backticks stays in its cell); `#` counts 1, 2, 3 with no gaps;
  Check is one of `test`, `eval`, `measure`, `ui`, `judge`, `manual`
  (backticks allowed); Command holds a backticked span unless Check is
  `manual`; When starts with `before merge` or `after merge`, and
  `after merge` is followed by `:` and a trigger; an `eval` row's Pass is
  exactly `all runs pass (threshold 1.0)`.
- **L10-eval-row:** same dates. When a backticked path in Scope, before its
  Out label, lies inside a plugin root (the nearest folder above it, up to
  the repository root, that holds `.claude-plugin/plugin.json`, whether or
  not the path itself exists yet) and is a `.md` file under `skills/`, a
  `.md` file directly in `commands/`, or anything under `hooks/` of that
  root, the criteria table has an `eval` row whose When starts with
  `before merge`, or a `## Decisions` item starts with `No eval:` (bold
  allowed) followed by the reason.
```

- [ ] **Step 5: Rebuild lite and run the tests**

Run: `python scripts/build-lite.py`, then `pytest tests/test_spec_lint.py tests/test_lite_build.py -o addopts="" -rxX`
Expected: PASS with no `XFAIL` left in these files (`test_lint_checklist_names_every_rule` and `test_lite_lint_checklist_carries_the_table_rules` find both rule IDs in the lite checklist).
Run: `pytest tests/test_spec_lint.py -k "L7_table or L7_criterion" -o addopts=""` → exit 0 (row 1). Run: `pytest tests/test_spec_lint.py -k L10 -o addopts=""` → exit 0 (row 2).
Run: `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-03-executable-checks-design.md` → prints `clean` (dated 2026-12-03, so `L7-criterion` still applies; its table has no list items).

- [ ] **Step 6: Lint and commit**

Run `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` (expected: no findings; run `ruff format` on a flagged file), then commit:

```bash
git add plugin/scripts/spec-lint.py plugin/references/spec-lint-checks.md tests/test_spec_lint.py tests/test_lite_build.py lite/references/spec-lint-checks.md
git commit -m "spec-lint: L7-table criteria table and L10-eval-row for specs dated 2026-12-04 or later"
```

---

### Task 3: Gate rubrics: checkability, frozen evaluator, checks first, `after merge` exemption

**Files:**
- Modify: `plugin/skills/spec-gate/rubric.md`
- Modify: `plugin/skills/plan-gate/rubric.md`
- Modify: `tests/test_spec_gate_skill.py`
- Modify: `tests/test_plan_gate_skill.py`
- Modify: `lite/skills/spec-gate/rubric.md` (generated)
- Modify: `lite/skills/plan-gate/rubric.md` (generated)

**Depends on:** Task 1

**Interfaces:**
- Consumes: Task 1's `TASK_3` marks, and the eval cases `plan-gate-checks-first-flags` / `-passes`, which read `plugin/skills/plan-gate/rubric.md` and grade the finding title `Checks not written first`.

- [ ] **Step 1: Remove the `TASK_3` marks and confirm the tests fail**

Delete every `@TASK_3` line, the `TASK_3 = ...` definitions and the `import pytest` lines Task 1 added in `tests/test_spec_gate_skill.py` and `tests/test_plan_gate_skill.py`.
Run: `pytest tests/test_spec_gate_skill.py tests/test_plan_gate_skill.py -o addopts=""`
Expected: FAIL (4 tests: the two spec-gate and two plan-gate tests from Task 1).

- [ ] **Step 2: Edit `plugin/skills/spec-gate/rubric.md`**

Check 5 becomes (3-space continuation indent, as the file uses):

```markdown
5. **Checkability.** For each success criterion, say how it would be checked.
   A criterion with no objective check is `blocking` (class `uncheckable`).
   In a criteria table (`| # | Criterion | Check | Command | Pass | When |`),
   so is a row whose Command would not show the criterion is met: it checks
   text the change writes instead of the behaviour the criterion names, or
   its threshold is vague.
```

Check 9 becomes:

```markdown
9. **Frozen evaluator.** In a criteria table, for each row whose When is
   `before merge`: the eval cases it runs (the case directories under
   `<plugin root>/evals/` that its `--case` glob matches, or every case
   there when it has none; a plugin root is the directory its Command
   targets, holding `.claude-plugin/plugin.json`) and every test file its
   Command names must appear in the `- **Frozen:**` bullet, or
   `## Decisions` says why it is not frozen. Missing for an `eval` row is
   `blocking`, class `wrong-build` (an unfrozen evaluator can be edited
   until it passes); for other rows it is `minor`. For Success criteria in
   the list format: if they name a test or eval file, or a test suite the
   change adds, and the spec has neither a `- **Frozen:**` header bullet nor
   a Decisions entry saying why nothing is frozen, raise a `minor` finding.
   Its fix is to add the bullet with those paths, or a Decisions entry
   saying why nothing is frozen.
```

- [ ] **Step 3: Edit `plugin/skills/plan-gate/rubric.md`**

Append to check 1, after `(scope creep).`, rewrapping the check's lines at the file's width with its 3-space continuation indent:

```markdown
A criteria-table row whose When is `after merge` needs no task until the
follow-up ledger exists: map it as
`<row> → after merge, not checked by this plan`, never UNMAPPED.
```

Check 5 becomes:

```markdown
5. **Verification.** Each task writes a failing test before its
   implementation, unless it changes only docs or config, or it makes pass
   a check Task 1 wrote. Each run step states its expected output. Some
   task checks each of the spec's success criteria, except rows whose When
   is `after merge`. A gap is `blocking`.
   **Checks first:** when the spec's Success criteria are a table, Task 1
   creates every check the spec's `before merge` rows name that does not
   exist yet (tests, eval cases, rubric files), runs them, and states that
   they fail (or, for a check of behaviour that already partly exists,
   which assertions fail). Later tasks make them pass. A plan without this
   is `blocking`: title the finding `Checks not written first` and name
   Task 1 on its **Line:**. Docs-only and config-only specs are exempt.
```

Append to check 8, after `missing from `## Your checks`.`, the same way:

```markdown
A row whose When is `after merge` is exempt: it never becomes a
`## Your checks` bullet.
```

- [ ] **Step 4: Rebuild lite and run the rubric tests**

Run: `python scripts/build-lite.py`, then `pytest tests/test_spec_gate_skill.py tests/test_plan_gate_skill.py tests/test_lite_build.py -o addopts=""`
Expected: PASS (row 4).

- [ ] **Step 5: Run the eval to verify both cases pass**

Run (with `<out>` a new directory `<scratch>/eval-task3`):
`claude plugin eval plugin --case "plan-gate-checks-first*" --no-publish --trust-plugin --scaffold --ablation none --output-dir <out> --report <out>/report.html`
Expected: exit 0; both `plan-gate-checks-first-flags` and `plan-gate-checks-first-passes` score 1.0 (all 3 runs pass each). A case below 1.0 is fixed in `plugin/skills/plan-gate/rubric.md` (never in `plugin/evals/`), using `superpowers:systematic-debugging` on the run transcripts under `<out>`, then rerun.

- [ ] **Step 6: Lint and commit**

Run `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` (expected: no findings), then commit:

```bash
git add plugin/skills/spec-gate/rubric.md plugin/skills/plan-gate/rubric.md tests/test_spec_gate_skill.py tests/test_plan_gate_skill.py lite/skills/spec-gate/rubric.md lite/skills/plan-gate/rubric.md
git commit -m "Gates: table rows must show the criterion, eval cases frozen, checks written first, after-merge rows exempt"
```

---

### Task 4: `/ship` runs eval rows before each push

**Files:**
- Create: `plugin/references/eval-rows.md`
- Modify: `plugin/commands/ship.md`
- Modify: `plugin/references/pr-body.md`
- Modify: `.gitignore`
- Modify: `docs/setup.md`
- Modify: `tests/test_ship_command.py`
- Modify: `lite/commands/ship.md` (generated)
- Modify: `lite/references/pr-body.md` (generated)
- Create: `lite/references/eval-rows.md` (generated)

**Depends on:** Task 1

**Interfaces:**
- Consumes: Task 1's `TASK_4` marks in `tests/test_ship_command.py`.
- Produces: ledger lines `Eval-passed: <row #> <HEAD_SHA>` and `Eval-fix: <row #> <attempt> <HEAD_SHA>`; stop lines `Stopped: eval rows below threshold after 3 fix attempts` and `Stopped: eval rows could not run (<reason>)`.

Plan questions answered here:
- *Does `/ship` add only missing flags, or all of them, and are repeated flags safe?* Each boolean flag (`--no-publish`, `--trust-plugin`, `--scaffold`) is added only when the row's Command lacks it; the value flags `/ship` owns (`--ablation`, `--output-dir`, `--report`, `--max-cost-usd`) replace any value the Command gives. No flag appears twice, so repetition never arises.
- *Which ledger line records each eval fix attempt so a resume counts them?* `Eval-fix: <row #> <attempt> <HEAD_SHA>`, written after each fix commit; a resumed run counts these lines per row.
- *Does the step 8/9 pushes rule need a pointer in `plugin/references/ship-finish.md`?* No. The step 5 sentence names every push in steps 5 to 9, `ship.md` stays loaded for the whole run (it is under the compaction limit), and its Stop rules, which `ship-finish.md` already applies, carry the eval bullet. `ship-finish.md` is not in the spec's Scope.
- *Where the After-merge checks section goes in the PR body, and whether it is left out when empty:* in the `/ship` list after Hardening proposals and before Verification; left out when the spec's table has no `after merge` row.
- *Which `ship.md` wording to shorten:* the nine trims in Step 3. Each removes wording that repeats or restates another sentence; none changes behaviour, and none touches a phrase `tests/test_ship_command.py` pins (the Step 7 PR-title rule, with its `(backticks and punctuation kept)`, is left as it is).

- [ ] **Step 1: Remove the `TASK_4` marks and confirm the tests fail**

Delete every `@TASK_4` line, the `TASK_4 = ...` definition, and the `import pytest` Task 1 added, in `tests/test_ship_command.py`.
Run: `pytest tests/test_ship_command.py -o addopts=""`
Expected: FAIL (the 5 tests from Task 1).

- [ ] **Step 2: Create `plugin/references/eval-rows.md`**

Bullets only (a line starting with `<digits>. ` would break the step tests), no `$(`, no `executing-plans`:

```markdown
# Eval rows for /ship

Part of `commands/ship.md`, read from its step 5. Before every push `/ship`
makes in steps 5 to 9 (step 5's first push, each CI-fix push, the pushes
after the review and late-fix commits of steps 6 and 8, step 7's
capture-learnings push, and step 9's `--force-with-lease` push after the
rebase), run, from the feature worktree and after the frozen check, each row
of the spec's `## Success criteria` table whose Check is `eval` and whose
When starts with `before merge`. A stop below goes through the Stop rules
(handoff first).

## Which rows run

- A row's plugin root is the directory its Command targets: the path after
  `claude plugin eval`. It must hold `.claude-plugin/plugin.json`; other
  plugin roots in the repository do not count. If it does not, stop with
  `Stopped: eval rows could not run (no plugin root)`.
- Skip a row for this push only when the ledger has an
  `Eval-passed: <row #> <sha>` line and either `<sha>` is the current
  `HEAD`, or `git diff --name-only <sha> HEAD` lists no path under the row's
  plugin root. A resumed run applies the same rule, so a line for an older
  SHA counts only when nothing under that plugin root changed since.
- A Command that sets `--threshold` below 1.0 or `--runs` below 3: stop with
  `Stopped: eval rows could not run (threshold below 1.0 or fewer than 3 runs)`.

## The command

- First run `claude plugin eval --help` through the shell, whatever agent
  runs `/ship`. If it fails (no `claude` CLI on `PATH`, or a CLI without
  `plugin eval`), stop with
  `Stopped: eval rows could not run (claude plugin eval missing)`.
- Start from the row's Command. Add each of `--no-publish`,
  `--trust-plugin` and `--scaffold` that it lacks (the cases are the
  repository's own, gated and frozen). Set `--ablation none`,
  `--output-dir <dir>` and `--report <dir>/report.html`, replacing any value
  the Command gives for those flags, so no flag appears twice. `<dir>` is a
  new directory outside the repository: the session's scratchpad, else the
  system temp directory, so results and transcripts never land in the
  worktree.
- Only when the environment variable `CLAUDE_KIT_EVAL_MAX_USD` is set, also
  set `--max-cost-usd` to its value. There is no default ceiling.

## Results

- Exit 0: write `Eval-passed: <row #> <HEAD_SHA>` to the ledger, then push.
- Exit 1 (a case below threshold): use `superpowers:systematic-debugging`,
  fix the prompt or code (never a frozen file), commit, write
  `Eval-fix: <row #> <attempt> <HEAD_SHA>` to the ledger, and run the row
  again. Eval fix attempts have their own counter, separate from the CI
  counter; a resumed run counts the `Eval-fix:` lines. After 3 attempts on
  this branch with the row still below threshold, stop with
  `Stopped: eval rows below threshold after 3 fix attempts`.
- Exit 2 (the cost ceiling was hit), or any other non-zero exit (a malformed
  case, a failed scaffold, a `--case` glob that matches nothing): stop with
  `Stopped: eval rows could not run (<reason>)`.

`/ship` never merges with an `eval` row unrun or failing at the current
plugin code: when it cannot run one, it stops.
```

- [ ] **Step 3: Edit `plugin/commands/ship.md` (two additions, nine trims)**

Additions:
- In `## Stop rules`, directly after the bullet that ends `(attempts are counted across steps 5 and 8 together).` (trimmed below), add:
  `- Eval rows could not run, or stay below threshold after 3 fix attempts` / `  (see `references/eval-rows.md`).` (two lines, 2-space continuation).
- At the end of step 5, after `fix, commit, run the frozen check, push, count one attempt.`, add on new 3-space-indented lines:
  `Before each push in steps 5 to 9, also run the spec's `eval` rows by` / `` `references/eval-rows.md` under the plugin root.``

Trims (old text, as wrapped in the file → new text):
1. Step 0: `If it prints `ok:`, set the spec's Status to `approved` if it is not` / `already, and continue.` → `On `ok:`, set the spec's Status to `approved` if needed and continue.`
2. Stop rules, plan gate bullet: `stops again on every` → `stops on every` (the rest of the sentence, including `rerunning `/ship` is not an answer`, which `test_rerun_does_not_reapprove_a_stopped_record` pins, stays).
3. Stop rules, CI bullet: `(attempts are counted across` / `steps 5 and 8 together).` → `(counted across steps 5` / `and 8).`
4. Stop rules, merge bullet: `An error printed *after* the PR is merged is not a refusal;` / `step 9 says how to tell them apart.` → `An error printed after the merge is not a refusal (step 9).`
5. Stop rules, frozen bullet: `Report each changed path. The` / `user answers by approving the change or by revising the spec. On approval,` / `and only then,` → `Report each changed path; the user approves the change` / `or revises the spec. On approval, and only then,`
6. Step 1: `Do not check local `main` or stop for its state: no step builds, tests or` / `commits in it.` → `Never check or stop for local `main`'s state: no step uses it.`
7. Git lock retry section: `up to 5 times; then it is handled like any failed command.` → `up to 5 times.` (a command that still fails is a failed command either way).
8. Frozen check section: `Exit 2 (bad usage,` / `unreadable file, git failure): debug it` → `Exit 2: debug it`
9. Opening paragraph: `change. Do not ask for confirmation at any step. The Stop rules below override` → `change. The Stop rules below override` (the next sentence already overrides every ask; rewrap the paragraph's following lines if needed).

Keep the file's indentation and rewrap only the edited lines. "These are the only reasons to stop" stays unchanged.

- [ ] **Step 4: Edit `plugin/references/pr-body.md`, `.gitignore` and `docs/setup.md`**

In `pr-body.md`, under `## /ship body, in this order`, between `- Hardening proposals.` and `- Verification: ...`, add:

```markdown
- **After-merge checks**, only when the spec's criteria table has rows whose
  When starts with `after merge`: one line per row, `#<row>: <criterion>
  (<trigger>)`, the trigger being the text after `after merge:`.
```

In `.gitignore`, after the `.ruff_cache/` line, add:

```text

# claude plugin eval's default results folder, for eval runs made by hand
plugin/evals/results/
```

In `docs/setup.md`, after the `CLAUDE_KIT_GRILL` row of the switches table, add:

```markdown
| `CLAUDE_KIT_EVAL_MAX_USD` | unset | a number of US dollars: `/ship` passes it to `claude plugin eval` as `--max-cost-usd`, a hard cost ceiling for each eval row it runs |
```

- [ ] **Step 5: Rebuild lite and run the tests**

Run: `python scripts/build-lite.py`, then `pytest tests/test_ship_command.py tests/test_skill_size.py tests/test_lite_build.py tests/test_docs.py tests/test_publish.py -o addopts=""`
Expected: PASS (row 5). Run: `python -c "import pathlib; print(len(pathlib.Path('plugin/commands/ship.md').read_bytes()))"` → a number at or under 19,800 (about 19,755 on this CRLF checkout). If it is over, shorten other `ship.md` prose that no test in `tests/test_ship_command.py` pins, without changing behaviour, and rerun.

- [ ] **Step 6: Lint and commit**

Run `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` (expected: no findings), then commit:

```bash
git add plugin/references/eval-rows.md plugin/commands/ship.md plugin/references/pr-body.md .gitignore docs/setup.md tests/test_ship_command.py lite/commands/ship.md lite/references/pr-body.md lite/references/eval-rows.md
git commit -m "/ship runs the spec's before-merge eval rows before each push and lists after-merge checks in the PR"
```

---

### Task 5: Convention, ADR 0062, version 1.6.0, full verification

**Files:**
- Modify: `plugin/conventions/spec-driven-development.md`
- Create: `knowledge/decisions/0062-executable-criteria-and-behaviour-evals.md`
- Modify: `knowledge/decisions/README.md`
- Modify: `plugin/.claude-plugin/plugin.json`
- Modify: `tests/test_plugin_manifest.py`
- Modify: `lite/` (regenerated: `lite/conventions/spec-driven-development.md`, `lite/.claude-plugin/plugin.json`)

**Depends on:** Task 1, Task 2, Task 3, Task 4

**Interfaces:**
- Consumes: the rules and files of Tasks 2 to 4 (the convention describes them; the final checks run all rows).

- [ ] **Step 1: Remove the `TASK_5` mark and confirm the version test fails**

Delete `@TASK_5`, the `TASK_5 = ...` definition and the `import pytest` Task 1 added (if nothing else uses it) in `tests/test_plugin_manifest.py`.
Run: `pytest tests/test_plugin_manifest.py -o addopts=""`
Expected: FAIL (`test_version_is_1_6_0`: version is `1.5.0`).

- [ ] **Step 2: Edit the convention `plugin/conventions/spec-driven-development.md`**

In "Spec anatomy", replace `- **Success criteria** — how we will know it is done and correct.` with:

```markdown
- **Success criteria** — how we will know it is done and correct. From
  2026-12-04, one table with the header
  `| # | Criterion | Check | Command | Pass | When |`; see
  [Executable checks](#executable-checks).
```

Add these two sections directly before `## Frozen files`:

```markdown
## Executable checks

For specs dated 2026-12-04 or later, `## Success criteria` is one table
(prose may come before or after it), and the linter's `L7-table` rule checks
it ([ADR 0062](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0062-executable-criteria-and-behaviour-evals.md)):

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|

- **#**: 1, 2, 3 in order; plans and reviews cite criteria by it.
- **Check**: `test` (a unit or integration test), `eval` (a
  `claude plugin eval` case: the behaviour of a skill, command or hook),
  `measure` (a number from a command against a threshold), `ui` (a browser
  test, screenshot comparison, accessibility or performance budget),
  `judge` (an LLM grading against a rubric file named in Command) or
  `manual` (only a person can do it; with When `before merge` it becomes a
  bullet under the plan's `## Your checks`).
- **Command**: a backticked command, except for `manual`, which says what
  to open or do.
- **Pass**: an exit code, an expected output, or a number with a
  comparison; for `eval` always `all runs pass (threshold 1.0)`.
- **When**: `before merge`, or `after merge:` and its trigger
  (`after merge: after 3 /ship runs`, `after merge: on 2027-01-15`). Until
  the follow-up ledger exists, plans do not check `after merge` rows, and
  `/ship` lists them in the PR body under **After-merge checks**.

**Checks first.** The plan's Task 1 creates every check the `before merge`
rows name that does not exist yet, runs them and states that they fail;
later tasks make them pass. The plan gate blocks a plan without this.

**Frozen by default.** The eval cases and test files a `before merge` row
runs go in the `- **Frozen:**` bullet, or `## Decisions` says why not. The
spec gate blocks an unfrozen eval case.

**When to use `eval`.** A spec that changes a skill, command or hook of a
plugin (`skills/**/SKILL.md`, `skills/**/*.md`, `commands/*.md` or
`hooks/**` under a folder holding `.claude-plugin/plugin.json`) has at least
one `before merge` `eval` row of the feature's core behaviour, or a
`## Decisions` entry starting `No eval:` with the reason (lint rule
`L10-eval-row`). Other criteria use the cheaper types.

## Behaviour evals

- Cases live in `<plugin root>/evals/<case>/`: `prompt.md` or `case.yaml`,
  plus `graders/` (or graders inside `case.yaml`). Run them with
  `claude plugin eval <plugin root>`.
- Each case runs 3 times and every run must pass (the tool's defaults). An
  eval that passes only sometimes is a failure to fix in the prompt or the
  eval.
- Anything touching GitHub runs against a local bare repository, with `gh`
  replaced by a stub on `PATH`.
- Always pass `--no-publish`: the report would otherwise be published to
  claude.ai, and transcripts can hold repository content.
- Evals cover a command's steps in parts, never a full end-to-end `/ship`.
- `/ship` runs every `before merge` `eval` row before each push it makes
  and stops when it cannot run one (`references/eval-rows.md` under the
  plugin root).
```

- [ ] **Step 3: Write ADR 0062 and its index row**

Create `knowledge/decisions/0062-executable-criteria-and-behaviour-evals.md` with title `# ADR 0062: Success criteria are executable checks, written first, with behaviour evals for prompt changes`, bullets `- **Status:** accepted` and `- **Date:** 2026-12-03`, and sections:
- `## Context`: building is cheap, validation is the limit; `L7-criterion` passes any backticked span; the Frozen bullet is used by 4 of the 40 earlier specs; prompt work is checked only by the text it writes, so features end "first live run pending". Link the spec as `[2026-12-03-executable-checks-design.md](../../docs/superpowers/specs/2026-12-03-executable-checks-design.md)`.
- `## Decision`: the six-column table and six check types, date-gated to specs from 2026-12-04 (`L7-table`); checks written first (plan-gate check 5); at least one `before merge` `eval` row for a spec that changes a plugin skill, command or hook, or a `No eval:` decision (`L10-eval-row`); eval cases frozen (spec-gate check 9); the built-in `claude plugin eval`, not a kit runner; all 3 runs must pass; `/ship` runs eval rows before every push with `--no-publish`, `--trust-plugin`, `--scaffold`, `--ablation none` and output outside the repository, and stops (no skip path) when it cannot run one; eval fix attempts have their own counter of 3; no default cost ceiling (`CLAUDE_KIT_EVAL_MAX_USD` opts in). Name each rejected alternative from the spec's Decisions (kit runner around `claude -p`; an eval per criterion; nightly runs; 2 of 3 runs; listing unrun evals in the PR and merging).
- `## Consequences`: behaviour evals need the `claude` CLI on `PATH` whatever agent runs `/ship`; they cover plugins only; the case format may change between Claude Code versions (the first case stops running and the tests catch it); `after merge` rows wait for the follow-up ledger (spec #1).

In `knowledge/decisions/README.md`, after the 0061 row, add:

```markdown
| [0062](0062-executable-criteria-and-behaviour-evals.md) | Success criteria are a table of executable checks, written first, with behaviour evals for prompt changes | accepted | 2026-12-03 |
```

- [ ] **Step 4: Bump the version and rebuild lite**

In `plugin/.claude-plugin/plugin.json` set `"version": "1.6.0"`. Run `python scripts/build-lite.py`.
Run: `pytest tests/test_plugin_manifest.py tests/test_lite_build.py tests/test_docs.py tests/test_spec_gate_skill.py tests/test_plan_gate_skill.py -o addopts=""`
Expected: PASS.

- [ ] **Step 5: Run every before-merge row**

Run each and compare with its Pass:
- Row 1: `pytest tests/test_spec_lint.py -k "L7_table or L7_criterion"` → exit 0.
- Row 2: `pytest tests/test_spec_lint.py -k L10` → exit 0.
- Row 3: `claude plugin eval plugin --case "plan-gate-checks-first*" --no-publish --trust-plugin --scaffold --ablation none --output-dir <out> --report <out>/report.html` (with `<out>` a new directory `<scratch>/eval-task5`) → exit 0, both cases 1.0.
- Row 4: `pytest tests/test_spec_gate_skill.py tests/test_plan_gate_skill.py` → exit 0.
- Row 5: `pytest tests/test_ship_command.py tests/test_skill_size.py` → exit 0.
- Row 6: `python scripts/build-lite.py --check` and `pytest tests/test_lite_build.py` → both exit 0.
- Row 7: `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-03-executable-checks-design.md` → exit 0; `python plugin/scripts/spec-lint.py docs/superpowers/plans/2026-12-03-executable-checks.md` → exit 0; `grep -cE "^## (Executable checks|Behaviour evals)" plugin/conventions/spec-driven-development.md` → prints `2`; `grep -c "| # | Criterion | Check | Command | Pass | When |" plugin/conventions/spec-driven-development.md` → prints 1 or more; `ls knowledge/decisions/0062-executable-criteria-and-behaviour-evals.md` → exit 0; `grep -c 0062 knowledge/decisions/README.md` → prints 1 or more.
- Row 8: `pytest` (background), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts` → all exit 0, with no `xfail` left in the suite's summary from this plan's marks.

Expected: every row meets its Pass. Any miss is debugged with `superpowers:systematic-debugging` in the file that owns it (never under `plugin/evals/`).

- [ ] **Step 6: Commit**

Stage, check the staged branch diff for absolute home paths, then commit:

```bash
git add plugin/conventions/spec-driven-development.md knowledge/decisions/0062-executable-criteria-and-behaviour-evals.md knowledge/decisions/README.md plugin/.claude-plugin/plugin.json tests/test_plugin_manifest.py lite
git diff --cached origin/main | grep -i -e "c:/users/" -e "/home/"
git commit -m "Executable checks convention, ADR 0062, version 1.6.0"
```

Expected: the `grep` prints nothing and exits 1 (a match is a machine username to replace with `%USERPROFILE%` or `<repo-root>` before committing); the commit succeeds.
