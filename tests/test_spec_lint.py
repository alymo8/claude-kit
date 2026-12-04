"""Tests for plugin/scripts/spec-lint.py."""

from __future__ import annotations

import shutil

import pytest
from helpers import PLUGIN, clean_env, load_module, run_script

SCRIPT = PLUGIN / "scripts" / "spec-lint.py"
sl = load_module(SCRIPT, "spec_lint")

VALID = """\
# Thing

- **Status:** draft
- **Date:** 2026-09-30

## Purpose

Why.

## Scope

**In:**

- `src/app.py`: the app.
- `src/new.py` (new): a new module.

**Out:**

- Anything else.

## Design

Text.

## Decisions

- A over B, because C.

## Success criteria

1. `pytest` passes.
2. A manual check shows the page.
"""


@pytest.fixture
def root(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    return tmp_path


@pytest.fixture(autouse=True)
def no_grill(monkeypatch):
    """Lint results never depend on the developer's CLAUDE_KIT_GRILL."""
    monkeypatch.delenv("CLAUDE_KIT_GRILL", raising=False)


@pytest.fixture
def grill(monkeypatch):
    monkeypatch.setenv("CLAUDE_KIT_GRILL", "1")


def rules(text, root):
    return [(line, rule) for line, rule, _ in sl.lint(text, root)]


def test_valid_spec_is_clean(root):
    assert sl.lint(VALID, root) == []


def test_l1_missing_status(root):
    text = VALID.replace("- **Status:** draft\n", "")
    assert rules(text, root) == [(1, "L1-status")]


def test_l1_bad_status_value(root):
    text = VALID.replace("**Status:** draft", "**Status:** done")
    assert rules(text, root) == [(3, "L1-status")]


def test_l1_superseded_with_link_is_fine(root):
    text = VALID.replace("**Status:** draft", "**Status:** superseded by x")
    assert sl.lint(text, root) == []


def test_l2_bad_date(root):
    text = VALID.replace("2026-09-30", "30/09/2026")
    assert rules(text, root) == [(4, "L2-date"), (29, "L7-table")]


def test_l3_missing_section(root):
    text = VALID.replace("## Decisions", "## Choices")
    found = sl.lint(text, root)
    assert [(line, rule) for line, rule, _ in found] == [(1, "L3-section")]
    assert "Decisions" in found[0][2]


def test_l3_structure_counts_as_design(root):
    text = VALID.replace("## Design", "## Structure / design")
    assert sl.lint(text, root) == []


def test_l4_missing_out_of_scope(root):
    text = VALID.replace("**Out:**\n\n- Anything else.\n\n", "")
    assert rules(text, root) == [(10, "L4-out-of-scope")]


def test_l4_separate_out_of_scope_section(root):
    text = VALID.replace("**Out:**\n\n- Anything else.\n\n", "").replace(
        "## Design", "## Out of scope\n\n- Anything else.\n\n## Design"
    )
    assert sl.lint(text, root) == []


def test_l5_placeholder(root):
    text = VALID.replace("Why.", "Why: TBD.")
    assert rules(text, root) == [(8, "L5-placeholder")]


def test_l5_as_discussed_is_case_insensitive(root):
    text = VALID.replace("Why.", "As discussed earlier.")
    assert rules(text, root) == [(8, "L5-placeholder")]


def test_l5_backticked_placeholder_is_fine(root):
    text = VALID.replace("Why.", "The linter bans `TBD` and `TODO`.")
    assert sl.lint(text, root) == []


def test_l5_etc_only_in_scope_and_criteria(root):
    in_purpose = VALID.replace("Why.", "Why, etc.")
    assert sl.lint(in_purpose, root) == []
    in_scope = VALID.replace("- Anything else.", "- Docs, etc.")
    assert rules(in_scope, root) == [(19, "L5-placeholder")]


def test_l6_empty_section(root):
    text = VALID.replace("Text.\n", "")
    assert rules(text, root) == [(21, "L6-empty")]


def test_l6_subsection_directly_under_section_is_fine(root):
    text = VALID.replace("Text.", "### Part\n\nText.")
    assert sl.lint(text, root) == []


def test_l6_empty_subsection_before_next_section(root):
    text = VALID.replace("Text.", "Text.\n\n### Part\n")
    assert rules(text, root) == [(25, "L6-empty")]


def test_l6_heading_at_end_of_file(root):
    text = VALID + "\n## Notes\n"
    assert rules(text, root) == [(34, "L6-empty")]


def test_l7_criterion_without_verification(root):
    text = VALID.replace("2. A manual check shows the page.", "2. It feels fast.")
    assert rules(text, root) == [(32, "L7-criterion")]


def test_l7_continuation_lines_count(root):
    text = VALID.replace(
        "2. A manual check shows the page.",
        "2. It feels fast,\n   which a test asserts.",
    )
    assert sl.lint(text, root) == []


def test_l8_missing_path(root):
    text = VALID.replace("`src/app.py`", "`src/gone.py`")
    assert rules(text, root) == [(14, "L8-path")]


def test_l8_new_path_marked_once_is_fine(root):
    text = VALID + "3. `src/new.py` imports without error.\n"
    assert sl.lint(text, root) == []


def test_l8_ignores_line_suffix_and_placeholders(root):
    spans = "`src/app.py:1-2`, `docs/<slug>.md`, `**/*.html`, `origin/main`"
    text = VALID.replace("`src/app.py`: the app.", spans + ": the app.")
    assert sl.lint(text, root) == []


def test_l8_only_checks_scope_before_out(root):
    in_design = VALID.replace("Text.", "Writes `src/gone.py` at runtime.")
    assert sl.lint(in_design, root) == []
    in_out = VALID.replace("- Anything else.", "- `src/gone.py`, a later spec.")
    assert sl.lint(in_out, root) == []


def test_l4_out_label_with_qualifier(root):
    text = VALID.replace("**Out:**", "**Out (later specs):**")
    assert sl.lint(text, root) == []


def test_l5_double_quoted_placeholder_is_fine(root):
    text = VALID.replace("Why.", 'Concrete paths, no "as discussed".')
    assert sl.lint(text, root) == []


def test_code_fences_are_ignored(root):
    fenced = "```\nTODO\n## Empty\n- **Status:** nonsense\n`src/gone.py`\n```"
    text = VALID.replace("Text.", fenced)
    assert sl.lint(text, root) == []


def test_cli_clean_exits_zero(root):
    spec = root / "spec.md"
    spec.write_text(VALID, encoding="utf-8")
    result = run_script(SCRIPT, str(spec), "--root", str(root))
    assert result.returncode == 0
    assert "clean" in result.stdout


def test_cli_violation_format_and_exit_one(root):
    spec = root / "spec.md"
    spec.write_text(VALID.replace("Why.", "TODO"), encoding="utf-8")
    result = run_script(SCRIPT, str(spec), "--root", str(root))
    assert result.returncode == 1
    assert f"{spec}:8: L5-placeholder" in result.stdout


def test_cli_missing_file_exits_two(root):
    result = run_script(SCRIPT, str(root / "nope.md"), "--root", str(root))
    assert result.returncode == 2


def test_cli_no_arguments_exits_two():
    assert run_script(SCRIPT).returncode == 2


def test_hash_ignores_status_line():
    approved = VALID.replace("**Status:** draft", "**Status:** approved")
    assert sl.spec_hash(VALID) == sl.spec_hash(approved)
    assert len(sl.spec_hash(VALID)) == 64


def test_hash_changes_on_any_other_edit():
    assert sl.spec_hash(VALID) != sl.spec_hash(VALID.replace("Why.", "Why!"))


def test_hash_ignores_line_endings():
    assert sl.spec_hash(VALID) == sl.spec_hash(VALID.replace("\n", "\r\n"))


def test_cli_hash_prints_digest(root):
    spec = root / "spec.md"
    spec.write_text(VALID, encoding="utf-8")
    result = run_script(SCRIPT, "--hash", str(spec))
    assert result.returncode == 0
    assert result.stdout.strip() == sl.spec_hash(VALID)


def gated(root, verdict="pass", digest=None):
    specs = root / "docs" / "superpowers" / "specs"
    specs.mkdir(parents=True)
    spec = specs / "2026-09-30-x-design.md"
    spec.write_text(VALID, encoding="utf-8")
    if verdict is not None:
        gates = root / "docs" / "superpowers" / "gates"
        gates.mkdir(parents=True)
        (gates / spec.name).write_text(
            "# Gate: Thing\n\n"
            f"- **Spec:** docs/superpowers/specs/{spec.name}\n"
            f"- **Spec SHA-256:** {digest or sl.spec_hash(VALID)}\n"
            f"- **Verdict:** {verdict}\n",
            encoding="utf-8",
        )
    return spec


@pytest.mark.parametrize(
    ("verdict", "digest", "code", "reason"),
    [
        ("pass", None, 0, "ok"),
        (None, None, 1, "missing"),
        ("fail", None, 1, "not passed"),
        ("pass", "0" * 64, 1, "stale"),
    ],
)
def test_verify_record(root, verdict, digest, code, reason):
    spec = gated(root, verdict, digest)
    result = run_script(SCRIPT, "--verify-record", str(spec), "--root", str(root))
    assert result.returncode == code
    assert result.stdout.startswith(reason + ":")


def test_verify_record_survives_approval(root):
    spec = gated(root)
    spec.write_text(VALID.replace("draft", "approved"), encoding="utf-8")
    result = run_script(SCRIPT, "--verify-record", str(spec), "--root", str(root))
    assert result.returncode == 0


def test_longer_fence_is_not_closed_by_a_shorter_inner_fence(root):
    fenced = "````markdown\n```python\nTODO = 1\n# comment\n```\n````"
    text = VALID.replace("Text.", fenced)
    assert sl.lint(text, root) == []


def test_backticks_in_info_string_do_not_open_a_fence(root):
    text = VALID.replace("Text.", "```x``` is inline.\n\nWhy: TBD.")
    assert rules(text, root) == [(25, "L5-placeholder")]


def test_lowercase_todo_in_prose_is_fine(root):
    text = VALID.replace("Why.", "A todo app stores todo items.")
    assert sl.lint(text, root) == []


def test_crlf_spec_lints_like_lf(root):
    text = VALID.replace("Why.", "TODO")
    assert sl.lint(text.replace("\n", "\r\n"), root) == sl.lint(text, root)


TABLE = (
    "| # | Criterion | Check | Command | Pass | When |\n"
    "|---|---|---|---|---|---|\n"
    "| 1 | The app starts | test | `pytest` | exit 0 | before merge |\n"
    "| 2 | A person likes the page | manual | Open the page | looks right "
    "| after merge: on 2027-01-15 |\n"
)
HEAD, _ = VALID.replace("2026-09-30", "2026-12-04").split("## Success criteria")
TABLE_SPEC = HEAD + "## Success criteria\n\n" + TABLE
EVAL_ROW = (
    '| 3 | The skill works | eval | `claude plugin eval plugin --case "x*"` '
    "| all runs pass (threshold 1.0) | before merge |\n"
)
SKILL_SCOPE = "- `src/app.py`: the app.\n- `plugin/skills/x/SKILL.md` (new): a skill.\n"
PIPED = '`grep -c "a | b" notes.txt`'
NO_TABLE = VALID.replace("2026-09-30", "2026-12-04")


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


def test_l7_table_valid_table_is_clean(root):
    assert sl.lint(TABLE_SPEC, root) == []


def test_l7_table_missing_table(root):
    assert table_rules(NO_TABLE, root) == ["L7-table"]


def test_l7_table_wrong_column(root):
    text = with_row("| Command |", "| Cmd |")
    assert table_rules(text, root) == ["L7-table"]


def test_l7_table_unknown_check_type(root):
    text = with_row("| test |", "| unit |")
    assert table_rules(text, root) == ["L7-table"]


def test_l7_table_non_manual_row_needs_a_command(root):
    text = with_row("`pytest`", "run the tests")
    assert table_rules(text, root) == ["L7-table"]


def test_l7_table_manual_row_needs_no_command(root):
    assert table_rules(TABLE_SPEC, root) == []


def test_l7_table_after_merge_needs_a_trigger(root):
    text = with_row("after merge: on 2027-01-15", "after merge")
    assert table_rules(text, root) == ["L7-table"]


def test_l7_table_eval_row_pass_is_fixed(root):
    row = EVAL_ROW.replace("all runs pass (threshold 1.0)", "2 of 3 runs pass")
    assert table_rules(TABLE_SPEC + row, root) == ["L7-table"]


def test_l7_table_eval_row_with_fixed_pass_is_clean(root):
    assert table_rules(TABLE_SPEC + EVAL_ROW, root) == []


def test_l7_table_numbers_have_no_gaps(root):
    text = with_row("| 2 | A person", "| 3 | A person")
    assert table_rules(text, root) == ["L7-table"]


def test_l7_table_empty_cell(root):
    text = with_row("| exit 0 |", "|  |")
    assert table_rules(text, root) == ["L7-table"]


def test_l7_table_only_one_table(root):
    text = TABLE_SPEC + "\nMore:\n\n" + TABLE
    assert "L7-table" in table_rules(text, root)


def test_l7_table_pipe_inside_backticks_is_one_cell(root):
    text = with_row("`pytest`", PIPED)
    assert table_rules(text, root) == []


def test_l7_table_backticked_check_type_counts(root):
    text = with_row("| test |", "| `test` |")
    assert table_rules(text, root) == []


def test_l7_table_applies_when_the_date_is_unparseable(root):
    text = VALID.replace("2026-09-30", "soon")
    assert table_rules(text, root) == ["L7-table"]


def test_l7_criterion_still_applies_before_2026_12_04(root):
    text = VALID.replace("2026-09-30", "2026-12-03")
    text = text.replace("1. `pytest` passes.", "1. Works.")
    assert table_rules(text, root) == ["L7-criterion"]


def test_l7_table_crlf_lints_like_lf(root):
    clean = TABLE_SPEC.replace("\n", "\r\n")
    broken = with_row("| test |", "| unit |").replace("\n", "\r\n")
    assert table_rules(clean, root) == []
    assert table_rules(broken, root) == ["L7-table"]


SCOPED = TABLE_SPEC.replace("- `src/app.py`: the app.\n", SKILL_SCOPE)


@pytest.mark.parametrize(
    "path",
    [
        "plugin/skills/x/SKILL.md",
        "plugin/skills/x/rubric.md",
        "plugin/commands/go.md",
        "plugin/hooks/run.py",
    ],
)
def test_l10_flags_a_prompt_path_without_an_eval_row(plugin_root, path):
    text = SCOPED.replace("plugin/skills/x/SKILL.md", path)
    assert table_rules(text, plugin_root) == ["L10-eval-row"]


def test_l10_before_merge_eval_row_passes(plugin_root):
    assert table_rules(SCOPED + EVAL_ROW, plugin_root) == []


def test_l10_after_merge_eval_row_does_not_count(plugin_root):
    row = EVAL_ROW.replace("| before merge |", "| after merge: after 3 /ship runs |")
    assert table_rules(SCOPED + row, plugin_root) == ["L10-eval-row"]


@pytest.mark.parametrize(
    "line",
    [
        "- No eval: renames a heading only.",
        "- **No eval:** renames a heading only.",
    ],
)
def test_l10_no_eval_decision_passes(plugin_root, line):
    text = SCOPED.replace("## Decisions\n\n", "## Decisions\n\n" + line + "\n")
    assert table_rules(text, plugin_root) == []


def test_l10_no_eval_without_a_reason_does_not_count(plugin_root):
    text = SCOPED.replace("## Decisions\n\n", "## Decisions\n\n- No eval:\n")
    assert table_rules(text, plugin_root) == ["L10-eval-row"]


def test_l10_ignores_paths_outside_a_plugin_root(root):
    text = TABLE_SPEC.replace(
        "- `src/app.py`: the app.\n", "- `.claude/skills/x/SKILL.md` (new): a skill.\n"
    )
    assert table_rules(text, root) == []


def test_l10_ignores_other_plugin_files(plugin_root):
    text = SCOPED.replace("plugin/skills/x/SKILL.md", "plugin/scripts/go.py")
    assert table_rules(text, plugin_root) == []


def test_l10_does_not_apply_before_2026_12_04(plugin_root):
    text = SCOPED.replace("2026-12-04", "2026-12-03")
    assert table_rules(text, plugin_root) == []


PLAN = """\
# X Implementation Plan

- **Status:** draft
- **Date:** 2026-09-30

**Goal:** Build the thing.

**Spec:** `docs/superpowers/specs/2026-09-30-x-design.md`

### Task 1: First

**Files:**
- Create: `src/new.py`
- Modify: `src/app.py`
- Test: `tests/test_new.py`

- [ ] **Step 1: Write the failing test**

```python
def test_x():
    assert True
```

- [ ] **Step 2: Run it**

Run: `pytest tests/test_new.py -q`
Expected: FAIL

- [ ] **Step 3: Commit**

```bash
git commit -m "x"
```

### Task 2: Second

**Files:**
- Modify: `src/new.py`

- [ ] **Step 1: Check it**

```bash
pytest -q
```
Expected: PASS

- [ ] **Step 2: Commit**

Done.
"""

PLAN_SPEC = "docs/superpowers/specs/2026-09-30-x-design.md"


def plan_root(root, record=True):
    """Gate a spec at PLAN_SPEC (record optional); return the plan's path."""
    gated(root, "pass" if record else None)
    plans = root / "docs" / "superpowers" / "plans"
    plans.mkdir(parents=True, exist_ok=True)
    return plans / "2026-09-30-x.md"


def plan_rules(text, root):
    return [(line, rule) for line, rule, _ in sl.lint_plan(text, root)]


def test_plan_has_49_lines():
    assert len(PLAN.splitlines()) == 49


def test_valid_plan_is_clean(root):
    plan_root(root)
    assert sl.lint_plan(PLAN, root) == []


@pytest.mark.parametrize(
    ("old", "new", "record", "line", "rule"),
    [
        ("- **Status:** draft\n", "", True, 1, "P1-status"),
        ("- **Date:** 2026-09-30", "- **Date:** 30/09/2026", True, 4, "P2-date"),
        ("**Goal:** Build the thing.\n\n", "", True, 1, "P3-header"),
        ("### Task 2: Second", "### Task 3: Second", True, 35, "P5-tasks"),
        ("Build the thing.", "TBD", True, 6, "P7-placeholder"),
        ("Done.", "## Notes", True, 49, "P8-empty"),
        ("Expected: PASS", "It passes.", True, 35, "P6-task-parts"),
        ("", "", False, 8, "P4-spec-gated"),
        ("- Modify: `src/new.py`", "- Modify: `src/other.py`", True, 38, "P9-path"),
        ("Done.", "```bash\ngit mv a b\ngit add a\n```", True, 51, "P11-git-mv-add"),
        ("Done.", "Ask the user to approve the icon.", True, 49, "P12-waits-on-user"),
    ],
)
def test_each_plan_rule_alone(root, old, new, record, line, rule):
    plan = plan_root(root, record)
    plan.write_text(PLAN.replace(old, new) if old else PLAN, encoding="utf-8")
    result = run_script(SCRIPT, str(plan), "--root", str(root))
    out = result.stdout.splitlines()
    assert result.returncode == 1
    assert out[-1] == "1 violation(s)"
    assert out[0].startswith(f"{plan}:{line}: {rule} ")


def test_plan_rules_apply_only_in_a_plans_folder(root):
    plan = plan_root(root)
    plan.write_text(PLAN, encoding="utf-8")
    assert run_script(SCRIPT, str(plan), "--root", str(root)).returncode == 0
    other = root / "docs" / "superpowers" / "specs" / "plan-shaped.md"
    other.write_text(PLAN, encoding="utf-8")
    result = run_script(SCRIPT, str(other), "--root", str(root))
    assert "L3-section" in result.stdout
    assert "P5-tasks" not in result.stdout


def test_p3_missing_spec_line(root):
    plan_root(root)
    text = PLAN.replace("**Spec:**", "**Source:**")
    assert plan_rules(text, root) == [(1, "P3-header")]


def test_p3_spec_line_with_two_paths(root):
    plan_root(root, record=False)
    text = PLAN.replace("x-design.md`", "x-design.md` and `docs/a/b.md`")
    assert plan_rules(text, root) == [(8, "P3-header")]


def test_p5_no_tasks(root):
    plan_root(root)
    text = PLAN[: PLAN.index("### Task 1")]
    assert plan_rules(text, root) == [(1, "P5-tasks")]


def test_p5_compares_with_the_previous_heading(root):
    plan_root(root)
    task2 = PLAN[PLAN.index("### Task 2") :]
    text = PLAN.replace("### Task 2: Second", "### Task 3: Second")
    text += "\n" + task2.replace("### Task 2: Second", "### Task 4: Fourth")
    found = [v for v in plan_rules(text, root) if v[1] == "P5-tasks"]
    assert found == [(35, "P5-tasks")]


def test_p5_task_heading_inside_a_fence_is_ignored(root):
    plan_root(root)
    text = PLAN.replace("Done.", "````markdown\n### Task 9: Not a task\n````")
    assert sl.lint_plan(text, root) == []


def test_p7_has_no_etc_rule(root):
    plan_root(root)
    text = PLAN.replace("Build the thing.", "Build the thing, etc.")
    assert sl.lint_plan(text, root) == []


def test_crlf_plan_lints_like_lf(root):
    plan = plan_root(root)
    plan.write_bytes(PLAN.replace("\n", "\r\n").encode("utf-8"))
    assert run_script(SCRIPT, str(plan), "--root", str(root)).returncode == 0


def test_p6_missing_files_line(root):
    plan_root(root)
    text = PLAN.replace("**Files:**\n- Modify: `src/new.py`", "Files below.")
    assert plan_rules(text, root) == [(35, "P6-task-parts")]


def test_p6_missing_commit_step(root):
    plan_root(root)
    text = PLAN.replace("- [ ] **Step 2: Commit**", "- [ ] **Step 2: Push**")
    assert plan_rules(text, root) == [(35, "P6-task-parts")]


def test_p6_file_content_fence_is_not_a_command(root):
    plan_root(root)
    text = PLAN.replace(
        "```bash\npytest -q\n```", "```python file=x.py\npytest -q\n```"
    )
    assert plan_rules(text, root) == [(35, "P6-task-parts")]


def test_p6_run_and_expected_inside_a_fence_do_not_count(root):
    plan_root(root)
    text = PLAN.replace(
        "Run: `pytest tests/test_new.py -q`\nExpected: FAIL",
        "```text\nRun: x\nExpected: FAIL\n```",
    )
    assert plan_rules(text, root) == [(10, "P6-task-parts")]


def test_p6_ticked_steps_and_lowercase_commit_count(root):
    plan_root(root)
    text = PLAN.replace("- [ ] **Step 3: Commit**", "- [x] **Step 3: Lint and commit**")
    assert sl.lint_plan(text, root) == []


def test_p4_names_the_spec_reason(root):
    plan_root(root, record=False)
    found = sl.lint_plan(PLAN, root)
    assert [(n, r) for n, r, _ in found] == [(8, "P4-spec-gated")]
    assert "missing" in found[0][2]


def test_p4_spec_not_found(root):
    plan_root(root)
    found = sl.lint_plan(PLAN.replace("x-design.md", "y-design.md"), root)
    assert [(n, r) for n, r, _ in found] == [(8, "P4-spec-gated")]
    assert "spec not found" in found[0][2]


def test_p9_test_paths_are_not_checked_and_line_suffix_is_stripped(root):
    plan_root(root)
    text = PLAN.replace("- Modify: `src/app.py`", "- Modify: `src/app.py:1-3`")
    text = text.replace("- Test: `tests/test_new.py`", "- Test: `tests/missing.py`")
    assert sl.lint_plan(text, root) == []


def test_p9_test_path_counts_as_new_for_a_later_modify(root):
    plan_root(root)
    text = PLAN.replace("- Modify: `src/new.py`", "- Modify: `tests/test_new.py`")
    assert sl.lint_plan(text, root) == []


def test_p9_create_in_a_later_task_does_not_count(root):
    plan_root(root)
    text = PLAN.replace("- Modify: `src/app.py`", "- Modify: `src/late.py`")
    text = text.replace("- Modify: `src/new.py`", "- Create: `src/late.py`")
    assert plan_rules(text, root) == [(14, "P9-path")]


def test_p9_checks_a_path_on_a_wrapped_bullet_line(root):
    plan_root(root)
    wrapped = "- Modify: the helper in\n  `src/missing.py`"
    text = PLAN.replace("- Modify: `src/app.py`", wrapped)
    assert plan_rules(text, root) == [(14, "P9-path")]


def test_p9_accepts_an_existing_path_on_a_wrapped_bullet_line(root):
    plan_root(root)
    wrapped = "- Modify: the helper in\n  `src/app.py`"
    assert sl.lint_plan(PLAN.replace("- Modify: `src/app.py`", wrapped), root) == []


def test_p9_wrapped_create_counts_as_new_for_a_later_modify(root):
    plan_root(root)
    wrapped = "- Create: a module at\n  `src/late.py`"
    text = PLAN.replace("- Modify: `src/app.py`", wrapped)
    text = text.replace("- Modify: `src/new.py`", "- Modify: `src/late.py`")
    assert sl.lint_plan(text, root) == []


def test_plan_hash_ignores_status_and_ticks():
    base = sl.plan_hash(PLAN)
    assert len(base) == 64
    assert (
        sl.plan_hash(PLAN.replace("**Status:** draft", "**Status:** approved")) == base
    )
    assert sl.plan_hash(PLAN.replace("- [ ] **Step 1", "- [x] **Step 1")) == base
    nested = PLAN + "\n  - [ ] nested\n"
    assert sl.plan_hash(
        nested.replace("  - [ ] nested", "  - [X] nested")
    ) == sl.plan_hash(nested)


def test_plan_hash_changes_on_other_edits_and_ticks_in_fences():
    assert sl.plan_hash(PLAN) != sl.plan_hash(
        PLAN.replace("Build the thing.", "Build it.")
    )
    fenced = PLAN.replace("Done.", "```\n- [ ] in a fence\n```")
    ticked = fenced.replace("- [ ] in a fence", "- [x] in a fence")
    assert sl.plan_hash(fenced) != sl.plan_hash(ticked)


def test_plan_hash_ignores_line_endings():
    assert sl.plan_hash(PLAN) == sl.plan_hash(PLAN.replace("\n", "\r\n"))


def test_cli_hash_uses_plan_hash_for_plans(root):
    plan = plan_root(root)
    plan.write_text(PLAN.replace("- [ ] **Step 1", "- [x] **Step 1"), encoding="utf-8")
    result = run_script(SCRIPT, "--hash", str(plan))
    assert result.returncode == 0
    assert result.stdout.strip() == sl.plan_hash(PLAN)


def plan_gated(
    root, verdict="pass", plan_digest=None, spec_digest=None, approved=False
):
    plan = plan_root(root)
    plan.write_text(PLAN, encoding="utf-8")
    if verdict is not None:
        records = root / "docs" / "superpowers" / "gates" / "plans"
        records.mkdir(parents=True, exist_ok=True)
        lines = [
            "# Plan gate: X",
            "",
            f"- **Plan:** docs/superpowers/plans/{plan.name}",
            f"- **Plan SHA-256:** {plan_digest or sl.plan_hash(PLAN)}",
            f"- **Spec:** {PLAN_SPEC}",
            f"- **Spec SHA-256:** {spec_digest or sl.spec_hash(VALID)}",
            f"- **Verdict:** {verdict}",
        ]
        if approved:
            lines.append("- **Decisions approved:** 2026-09-30")
        (records / plan.name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return plan


@pytest.mark.parametrize(
    ("verdict", "plan_digest", "spec_digest", "approved", "code", "reason"),
    [
        ("pass", None, None, False, 0, "ok"),
        ("pass-with-decisions", None, None, True, 0, "ok"),
        (None, None, None, False, 1, "missing"),
        ("fail", None, None, False, 1, "not passed"),
        ("pass", "0" * 64, None, False, 1, "stale"),
        ("pass", None, "0" * 64, False, 1, "stale"),
        ("pass-with-decisions", None, None, False, 1, "decisions not approved"),
        ("pass-with-decisions", "0" * 64, None, False, 1, "stale"),
    ],
)
def test_verify_plan_record(
    root, verdict, plan_digest, spec_digest, approved, code, reason
):
    plan = plan_gated(root, verdict, plan_digest, spec_digest, approved)
    result = run_script(SCRIPT, "--verify-record", str(plan), "--root", str(root))
    assert result.returncode == code
    assert result.stdout.startswith(reason + ":")
    assert "plans" in result.stdout.split(":", 1)[1]


def test_verify_plan_record_goes_stale_when_the_spec_changes(root):
    plan = plan_gated(root)
    (root / PLAN_SPEC).write_text(VALID.replace("Why.", "Why not."), encoding="utf-8")
    result = run_script(SCRIPT, "--verify-record", str(plan), "--root", str(root))
    assert result.stdout.startswith("stale:")


def test_verify_plan_record_survives_ticks_and_approval(root):
    plan = plan_gated(root)
    text = PLAN.replace("- [ ] **Step 1", "- [x] **Step 1").replace("draft", "approved")
    plan.write_text(text, encoding="utf-8")
    result = run_script(SCRIPT, "--verify-record", str(plan), "--root", str(root))
    assert result.returncode == 0


def test_verify_plan_record_accepts_auto_approval(root):
    plan = plan_gated(root, "pass-with-decisions", approved=True)
    record = root / "docs" / "superpowers" / "gates" / "plans" / plan.name
    text = record.read_text(encoding="utf-8")
    record.write_text(text + "- **Approved by:** /ship (auto)\n", encoding="utf-8")
    result = run_script(SCRIPT, "--verify-record", str(plan), "--root", str(root))
    assert result.returncode == 0
    assert result.stdout.startswith("ok:")


# Back-test loosenings: shapes sound existing plans use that the rules misread.


def test_p9_ignores_paths_in_parentheses(root):
    plan_root(root)
    text = PLAN.replace(
        "- Modify: `src/app.py`",
        "- Modify: `src/app.py` (verify `tools/x.sh` is still relative)",
    )
    assert sl.lint_plan(text, root) == []


def test_p6_arrow_states_the_expected_output(root):
    plan_root(root)
    text = PLAN.replace(
        "Run: `pytest tests/test_new.py -q`\nExpected: FAIL",
        "Run: `pytest tests/test_new.py -q` → FAIL",
    )
    assert sl.lint_plan(text, root) == []


def test_p6_run_without_a_colon(root):
    plan_root(root)
    text = PLAN.replace("Run: `pytest", "Run\n`pytest")
    assert sl.lint_plan(text, root) == []


def test_p6_commit_in_step_text_or_command_fence(root):
    plan_root(root)
    text = PLAN.replace(
        "- [ ] **Step 2: Commit**", "- [ ] **Step 2:** Suite, then commit."
    )
    text = text.replace("- [ ] **Step 3: Commit**", "- [ ] **Step 3: Save**")
    assert sl.lint_plan(text, root) == []


def test_p6_no_commit_needed_when_files_are_none(root):
    plan_root(root)
    text = PLAN.replace(
        "**Files:**\n- Modify: `src/new.py`", "**Files:** none changed."
    )
    text = text.replace("- [ ] **Step 2: Commit**", "- [ ] **Step 2: Report**")
    assert sl.lint_plan(text, root) == []


def test_p6_expected_on_the_run_line(root):
    plan_root(root)
    text = PLAN.replace(
        "Run: `pytest tests/test_new.py -q`\nExpected: FAIL",
        "Run: `pytest tests/test_new.py -q`, Expected: FAIL",
    )
    assert sl.lint_plan(text, root) == []


def test_p6_run_without_a_command_does_not_count(root):
    plan_root(root)
    text = PLAN.replace(
        "Run: `pytest tests/test_new.py -q`\nExpected: FAIL",
        "Run the tests.\nExpected: FAIL",
    )
    assert plan_rules(text, root) == [(10, "P6-task-parts")]


def with_depends(value, before="- [ ] **Step 1: Check it**"):
    """PLAN with a Depends line inserted before a step (default: Task 2's)."""
    return PLAN.replace(before, f"**Depends on:** {value}\n\n{before}", 1)


TASK3 = """

### Task 3: Third

**Files:**
- Modify: `src/new.py`

**Depends on:** {value}

- [ ] **Step 1: Check it again**

Run: `pytest -q`
Expected: PASS

- [ ] **Step 2: Commit**
"""


def three(value):
    """PLAN plus a Task 3 whose Depends line (line 56) holds ``value``."""
    return PLAN.rstrip("\n") + TASK3.format(value=value)


def p10(text, root):
    return [(n, r) for n, r in plan_rules(text, root) if r == "P10-depends"]


def test_p10_none_and_earlier_tasks_pass(root):
    plan_root(root)
    assert sl.lint_plan(with_depends("none"), root) == []
    assert sl.lint_plan(with_depends("Task 1"), root) == []
    assert sl.lint_plan(three("Task 1, Task 2"), root) == []
    assert sl.lint_plan(three("Task 1,Task 2"), root) == []


def test_p10_bulleted_line_is_read(root):
    plan_root(root)
    text = PLAN.replace(
        "- [ ] **Step 1: Check it**",
        "- **Depends on:** Task 2\n\n- [ ] **Step 1: Check it**",
    )
    assert p10(text, root) == [(40, "P10-depends")]


def test_p10_forward_unknown_and_self_fail(root):
    plan_root(root)
    assert p10(
        three("none").replace(
            "- [ ] **Step 1: Check it**",
            "**Depends on:** Task 3\n\n- [ ] **Step 1: Check it**",
            1,
        ),
        root,
    ) == [(40, "P10-depends")]
    assert p10(three("Task 9"), root) == [(56, "P10-depends")]
    assert p10(with_depends("Task 2"), root) == [(40, "P10-depends")]


def test_p10_malformed_values_fail(root):
    plan_root(root)
    for value in ("Task 1, Task 1", "Task 1 and Task 2", "none.", "task 1", ""):
        assert p10(three(value), root) == [(56, "P10-depends")], value


def test_p10_second_line_fails(root):
    plan_root(root)
    text = with_depends("none").replace(
        "**Depends on:** none\n", "**Depends on:** none\n**Depends on:** Task 1\n"
    )
    assert p10(text, root) == [(41, "P10-depends")]


def test_p10_line_inside_a_fence_is_ignored(root):
    plan_root(root)
    text = PLAN.replace("Done.", "```text\n**Depends on:** Task 9\n```")
    assert p10(text, root) == []


def test_depends_value_parses():
    assert sl.depends_value("none") == []
    assert sl.depends_value("Task 1, Task 3") == [1, 3]
    assert sl.depends_value("Task 1 and Task 2") is None


def task2_fence(*commands):
    """PLAN with Task 2's last line (49) replaced by a bash fence (lines 50+)."""
    return PLAN.replace("Done.", "```bash\n" + "\n".join(commands) + "\n```")


def p11(text, root):
    return [n for n, r in plan_rules(text, root) if r == "P11-git-mv-add"]


@pytest.mark.parametrize(
    ("commands", "lines"),
    [
        (["git mv old new", "git add old"], [51]),  # flagged
        (["git mv old new", "git add -A new"], []),  # new path: fine
        (["git mv dir/ new", "git add dir"], [51]),  # trailing slash
        (["git mv -f a b", "git add a"], [51]),  # flag before the source
        (["git mv a b && git add a"], [50]),  # joined with &&
        (["git add a", "git mv a b"], []),  # add before mv: not checked
        (["git mv a b", 'git add "a'], []),  # shlex cannot split: skipped
        (['run("git mv a b")', "git add a"], []),  # quoted: no command
        (["git mv a b", "git mv b a", "git add a"], []),  # moved back
    ],
    ids=[
        "flag",
        "new",
        "slash",
        "force",
        "and",
        "before",
        "unsplit",
        "quoted",
        "back",
    ],
)
def test_p11_cases(root, commands, lines):
    plan_root(root)
    assert p11(task2_fence(*commands), root) == lines


def test_p11_other_task_not_flagged(root):
    plan_root(root)
    text = PLAN.replace('git commit -m "x"', 'git mv a b\ngit commit -m "x"')
    text = text.replace("Done.", "```bash\ngit add a\n```")
    assert p11(text, root) == []


def test_p11_inline_spans_count(root):
    plan_root(root)
    text = PLAN.replace("Done.", "Run `git mv a b`, then `git add a`.")
    assert p11(text, root) == [49]


def test_p11_message_names_src_and_dst(root):
    plan_root(root)
    text = task2_fence("git mv old new", "git add old")
    messages = [m for _, r, m in sl.lint_plan(text, root) if r == "P11-git-mv-add"]
    assert len(messages) == 1
    assert "`git add` names `old`" in messages[0]
    assert "`git add -A new ...`" in messages[0]


P12_PHRASES = [
    "ask the user",
    "asks the user",
    "wait for the user",
    "waits for the user",
    "wait for their",
    "the user approves",
    "the user confirms",
    "the user chooses",
    "the user picks",
    "the user signs in",
    "the user logs in",
    "AskUserQuestion",
]


def p12(text, root):
    return [n for n, r in plan_rules(text, root) if r == "P12-waits-on-user"]


@pytest.mark.parametrize("phrase", P12_PHRASES)
def test_p12_catches_each_phrase(root, phrase):
    plan_root(root)
    assert p12(PLAN.replace("Done.", f"Then {phrase.upper()} here."), root) == [49]


def test_p12_message(root):
    plan_root(root)
    text = PLAN.replace("Done.", "Ask the user to approve the icon.")
    found = [m for _, r, m in sl.lint_plan(text, root) if r == "P12-waits-on-user"]
    assert found == ["step waits for the user; move it to '## Your checks'"]


def test_p12_your_checks_section_is_skipped(root):
    plan_root(root)
    text = PLAN + "\n## Your checks\n\n- Ask the user to approve the icon.\n"
    assert p12(text, root) == []


def test_p12_text_outside_tasks_is_skipped(root):
    plan_root(root)
    text = PLAN.replace("Build the thing.", "Build it; ask the user later.")
    assert p12(text, root) == []


def test_p12_code_span_is_skipped(root):
    plan_root(root)
    text = PLAN.replace("Done.", "Write `ask the user` into the file.")
    assert p12(text, root) == []


def test_p12_code_fence_is_skipped(root):
    plan_root(root)
    text = PLAN.replace("Done.", "```text\nAsk the user to approve the icon.\n```")
    assert p12(text, root) == []


def test_p12_needs_whole_words(root):
    plan_root(root)
    text = PLAN.replace("Done.", "Unmask the user list; task the user table.")
    assert p12(text, root) == []


AREAS = [
    "Purpose and success",
    "Scope boundary",
    "Interfaces",
    "Data and irreversible actions",
    "Failure modes",
    "Security and secrets",
    "Testing",
    "Rollout and compatibility",
    "Docs and decisions",
]
GRILLED = (
    VALID.replace("2026-09-30", "2026-10-01")
    + "\n## Coverage\n\n"
    + "".join(f"- **{area}:** Design.\n" for area in AREAS)
)
BARE = GRILLED.split("\n## Coverage")[0] + "\n"


def l9(text, root):
    return [line for line, rule in rules(text, root) if rule == "L9-coverage"]


def test_l9_reads_the_nine_areas():
    assert sl.coverage_areas() == AREAS


def test_l9_full_coverage_is_clean(root, grill):
    assert rules(GRILLED, root) == []


def test_l9_missing_section(root, grill):
    assert l9(BARE, root) == [1]


def test_l9_missing_area(root, grill):
    text = GRILLED.replace("- **Security and secrets:** Design.\n", "")
    assert len(l9(text, root)) == 1


def test_l9_empty_area(root, grill):
    text = GRILLED.replace("- **Testing:** Design.", "- **Testing:**")
    assert len(l9(text, root)) == 1


def test_l9_bare_na(root, grill):
    text = GRILLED.replace("- **Testing:** Design.", "- **Testing:** N/A -")
    assert len(l9(text, root)) == 1


def test_l9_na_with_reason_is_fine(root, grill):
    text = GRILLED.replace("- **Testing:** Design.", "- **Testing:** N/A: no code.")
    assert l9(text, root) == []


def test_l9_continuation_lines_count(root, grill):
    text = GRILLED.replace("- **Testing:** Design.", "- **Testing:**\n  Design.")
    assert l9(text, root) == []


def test_l9_unknown_area_ignored_and_first_duplicate_checked(root, grill):
    text = GRILLED.replace(
        "- **Testing:** Design.\n",
        "- **Testing:**\n- **Testing:** Design.\n- **Extra:** x.\n",
    )
    assert len(l9(text, root)) == 1


def test_l9_off_when_switch_unset(root):
    assert l9(BARE, root) == []


def test_l9_off_for_other_values(root, monkeypatch):
    monkeypatch.setenv("CLAUDE_KIT_GRILL", "true")
    assert l9(BARE, root) == []


def test_l9_skips_older_specs(root, grill):
    assert l9(BARE.replace("2026-10-01", "2026-09-30"), root) == []


def test_l9_skips_unparsable_date(root, grill):
    assert l9(BARE.replace("2026-10-01", "2026-02-30"), root) == []


def test_l9_never_checks_plans(root, grill):
    plan = "# P\n\n- **Status:** draft\n- **Date:** 2026-10-01\n"
    assert all(rule != "L9-coverage" for _, rule, _ in sl.lint_plan(plan, root))


def test_l9_coverage_file_without_areas_is_reported(root, tmp_path, grill):
    empty = tmp_path / "coverage.md"
    empty.write_text("# Coverage checklist\n\nNo areas.\n", encoding="utf-8")
    lines = sl.parse(GRILLED)
    found = sl.check_coverage(lines, sl.sections(lines), empty)
    assert [rule for _, rule, _ in found] == ["L9-coverage"]


def test_l9_missing_coverage_file_is_reported(root, tmp_path):
    # A copy of the plugin's scripts/ folder with no skills/grill/ beside it.
    install = tmp_path / "install"
    (install / "scripts").mkdir(parents=True)
    copy = install / "scripts" / "spec-lint.py"
    shutil.copy(SCRIPT, copy)
    spec = root / "spec.md"
    spec.write_text(GRILLED, encoding="utf-8")
    result = run_script(
        copy, str(spec), "--root", str(root), env=clean_env(CLAUDE_KIT_GRILL="1")
    )
    assert result.returncode == 1
    assert "L9-coverage" in result.stdout
    assert "coverage.md" in result.stdout


def test_l9_undecodable_coverage_file_is_reported(tmp_path, grill):
    bad = tmp_path / "coverage.md"
    bad.write_bytes(b"\xff\xfe## Areas\n")
    lines = sl.parse(GRILLED)
    found = sl.check_coverage(lines, sl.sections(lines), bad)
    assert [rule for _, rule, _ in found] == ["L9-coverage"]


@pytest.mark.parametrize("value", ["N/A.", "**N/A**", "_N/A_ -", "n/a"])
def test_l9_na_without_reason_variants(root, grill, value):
    text = GRILLED.replace("- **Testing:** Design.", f"- **Testing:** {value}")
    assert len(l9(text, root)) == 1


def test_l7_table_bad_when_value(root):
    text = with_row("| before merge |", "| someday |")
    assert table_rules(text, root) == ["L7-table"]


def test_l7_table_missing_separator_row(root):
    text = TABLE_SPEC.replace("|---|---|---|---|---|---|\n", "")
    assert table_rules(text, root) == ["L7-table"]


def test_l7_table_separator_row_cell_count(root):
    text = TABLE_SPEC.replace("|---|---|---|---|---|---|\n", "|---|---|---|\n")
    assert table_rules(text, root) == ["L7-table"]


def test_l7_table_unbalanced_backtick_is_named(root):
    text = with_row("| The app starts |", "| it's `x |")
    messages = [m for _, rule, m in sl.lint(text, root) if rule == "L7-table"]
    assert any("unbalanced backtick" in m for m in messages)


def test_l10_ignores_a_prompt_path_listed_under_out(plugin_root):
    text = TABLE_SPEC.replace(
        "- Anything else.\n", "- `plugin/skills/x/SKILL.md`: not touched.\n"
    )
    assert table_rules(text, plugin_root) == []


def test_l10_plugin_root_at_the_repository_root(root):
    manifest = root / ".claude-plugin"
    manifest.mkdir()
    (manifest / "plugin.json").write_text('{"name": "x"}\n', encoding="utf-8")
    text = TABLE_SPEC.replace("`src/app.py`", "`skills/x/SKILL.md` (new)")
    assert table_rules(text, root) == ["L10-eval-row"]
