# `/ship` asks nothing mid-run Implementation Plan

- **Status:** approved
- **Date:** 2026-12-01
- **Frozen:** none

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Keep `/ship` from waiting on the user mid-run: build-time choices are settled in the spec (spec-gate check 10), plans carry no waiting steps (lint rule P12) and put user-only checks in one `## Your checks` list that `/ship` asks for once, just before the merge (step 8b); other open questions take the recommended reversible answer; and every `/ship` and `/ship-fast` final message opens with one `Done:`, `Ready:` or `Stopped:` status line.

**Architecture:** Mostly Markdown edits to the kit's command, reference, rubric and convention files, each pinned by structure tests that read those files; one new lint rule in `plugin/scripts/spec-lint.py` (pure Python, unit-tested). The generated `lite/` copy is rebuilt by each task that edits `plugin/`. ADR 0061 and the minor version bump (1.4.0 to 1.5.0) close it out.

**Tech Stack:** Markdown, Python 3.11, pytest, ruff 0.16, git, `gh`.

**Spec:** `docs/superpowers/specs/2026-12-01-ship-without-midrun-waits-design.md`

Spec gate record: `docs/superpowers/gates/2026-12-01-ship-without-midrun-waits-design.md`

## Context for the executor

This repo is the kit; the Claude Code plugin lives in `plugin/`, and `lite/`
is a generated Markdown-only copy built by `python scripts/build-lite.py`
(`--check` reports drift; `tests/test_lite_build.py` fails on drift). Work in
the feature worktree on branch `feat/ship-without-midrun-waits`; never switch
branches. Setup once: `pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"`.

Full checks: `pytest` (plain: `pyproject.toml` sets `addopts = "-q"`; the
full run takes 15 to 18 minutes on Windows, so run it with
`run_in_background: true`), `ruff check plugin tests scripts`,
`ruff format --check plugin tests scripts`.

Why: the 2026-11-28 `/ship` run waited 5.5 and 4.5 hours on plan steps that
needed the user (approving an icon, a sign-in for a manual check), and in 3
of the last 4 runs the user had to ask whether the run had finished. The
decisions D1 to D7 in the spec are settled; do not relitigate them.

## Global Constraints

- The repo is public: never write a machine username or a private repo name into a tracked file (use `%USERPROFILE%` or `<repo-root>`); never write the bare string `claude-kit` (`tests/test_publish.py`).
- Working copies are CRLF: edit files with the Edit tool (or a Python script written to a file), never Git Bash `sed -i` or a heredoc into a test file.
- Test code fits ruff's 88-character lines; split long strings by hand.
- In `plugin/commands/ship.md`, prose inside a step stays indented 3 spaces; in `plugin/references/ship-finish.md`, steps 10 to 12 continue with 4 spaces. A new line starting at column 0 with `<digits>. ` breaks `_step(n)` in `tests/test_ship_command.py`.
- Never write `${CLAUDE_PLUGIN_ROOT}/references/<file>.md` in a new place in `ship.md`: `helpers.command_text` inlines the file there and breaks the step tests. Name it as `references/ship-finish.md`.
- `plugin/commands/ship.md` stays under 20,000 bytes (`tests/test_skill_size.py`) and under the budget in `tests/test_ship_command.py::test_ship_md_stays_under_its_size_budget` (raised to 19,800 in Task 3).
- After editing `plugin/`, run `python scripts/build-lite.py` and commit the changed `lite/` files in the same task.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Status line forms, verbatim: `Done: merged #<PR> (<short sha>), cleaned up, no questions for you.`; `Done: merged #<PR> (<short sha>), cleaned up; <N> question(s) for you below.`; `Ready: PR #<PR> is yours to merge.`; `Stopped: <the stop rule, in a few words>; handoff at <path>.`; `Stopped: <the stop rule, in a few words>; no handoff written.`
- P12 message, verbatim: `step waits for the user; move it to '## Your checks'`.

## Review Focus

- A P12 phrase inside a longer word (`task the user list`, `unmask the user`) is not a waiting step: P12 matches whole words only (Task 1 test `test_p12_needs_whole_words`).
- A P12 phrase in a fenced block or code span inside a task (a step that writes the phrase into a file) is not flagged (Task 1 tests `test_p12_code_span_is_skipped`, `test_p12_code_fence_is_skipped`).
- A plan with a `## Your checks` heading but no bullet under it must not stop the run: step 8b says "no bullet" (Task 3 test `test_step_8b_sits_between_green_ci_and_merge` pins `no bullet under`).
- A `Checks-passed:` commit followed by a fix commit must not count: step 8b's coverage check names both git commands (Task 3, same test pins `<c>..HEAD`).
- A `checks:` rerun whose local worktree is not at the PR's head must not jump: step 1 requires `HEAD` at `headRefOid` (Task 3 test `test_rerun_carries_the_checks_answer`).

---

### Task 1: Lint rule P12-waits-on-user

**Files:**
- Modify: `plugin/scripts/spec-lint.py`
- Modify: `plugin/references/spec-lint-checks.md`
- Modify: `tests/test_spec_lint.py`
- Modify: `lite/references/spec-lint-checks.md` (generated)

**Depends on:** none

**Interfaces:**
- Produces: `WAITS_RE: re.Pattern` and `waits_on_user(tasks: list[tuple[int, int, list[Line]]]) -> list[tuple[int, str]]` in `spec-lint.py`, returning `(line number, message)`; `lint_plan` reports each as rule `P12-waits-on-user`.
- Consumes: the existing `task_spans` (a task body ends at the next heading of level 3 or less, so `## Your checks` ends the last task), `parse`'s fence flag (third tuple item), and `SPAN_RE` (backticked spans).

Plan question answered here: P12 reuses `task_spans` for the task split and `parse`'s fence flag for fences; code-span stripping is `SPAN_RE.sub("", line)` inside `waits_on_user` (not `strip_spans`, which also drops double-quoted text; the spec exempts only fences and code spans).

- [ ] **Step 1: Write the failing tests**

Add to the parametrize list of `test_each_plan_rule_alone` in `tests/test_spec_lint.py`, after the P11 row:

```python
        ("Done.", "Ask the user to approve the icon.", True, 49, "P12-waits-on-user"),
```

If that line passes 88 characters after `ruff format`, let ruff wrap it. Then append, after `test_p11_message_names_src_and_dst`:

```python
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
```

(`PLAN` line 49 is Task 2's last line, `Done.`; line 6 is `**Goal:** Build the thing.`, outside the tasks.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `pytest tests/test_spec_lint.py -k "p12 or each_plan_rule" -o addopts=""`
Expected: FAIL (the P12 cases report no `P12-waits-on-user`; the whole-word, span, fence, section and outside-task cases already pass).

- [ ] **Step 3: Implement P12 in `plugin/scripts/spec-lint.py`**

Add, next to the other module constants:

```python
WAITS_RE = re.compile(
    r"\b(?:asks? the user|waits? for the user|wait for their"
    r"|the user (?:approves|confirms|chooses|picks|signs in|logs in)"
    r"|AskUserQuestion)\b",
    re.IGNORECASE,
)
```

Add `waits_on_user(tasks)` after `git_mv_add_problems`: for each task body, each line not inside a fence, test `WAITS_RE.search(SPAN_RE.sub("", line))`; a hit yields `(number, "step waits for the user; move it to '## Your checks'")`. One violation per line at most. Add to `lint_plan`'s `found` list, after the P11 entry:

```python
        + [(n, "P12-waits-on-user", m) for n, m in waits_on_user(tasks)]
```

In the module docstring, the P11 sentence ends with `).`; change that ending to `);` and continue the same rule list with this text, wrapped to the docstring's width:

```text
P12-waits-on-user (inside a task, no line outside fences and backtick spans
contains, as whole words in any case: ask(s) the user, wait(s) for the user,
wait for their, the user approves/confirms/chooses/picks/signs in/logs in,
or AskUserQuestion; ``## Your checks`` and text outside tasks are not
checked).
```

- [ ] **Step 4: Add the checklist entry**

In `plugin/references/spec-lint-checks.md`, after the `**P11-git-mv-add:**` bullet, add:

```markdown
- **P12-waits-on-user:** inside a task (from its `### Task N:` heading to
  the next heading of level 3 or less), no line outside code fences and
  backtick spans contains, as whole words in any case, `ask the user`,
  `asks the user`, `wait for the user`, `waits for the user`,
  `wait for their`, `the user approves`, `the user confirms`,
  `the user chooses`, `the user picks`, `the user signs in`,
  `the user logs in` or `AskUserQuestion`. Message:
  `step waits for the user; move it to '## Your checks'`. Text under
  `## Your checks`, or anywhere outside the tasks, is not checked.
```

- [ ] **Step 5: Rebuild lite and run the tests**

Run: `python scripts/build-lite.py`, then `pytest tests/test_spec_lint.py tests/test_lite_build.py -o addopts=""`
Expected: PASS (the lite test `test_lint_checklist_names_every_rule` finds `P12-waits-on-user` in the lite checklist).

- [ ] **Step 6: Lint and commit**

Run `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` (expected: no findings), then commit:

```bash
git add plugin/scripts/spec-lint.py plugin/references/spec-lint-checks.md tests/test_spec_lint.py lite/references/spec-lint-checks.md
git commit -m "spec-lint: plan rule P12-waits-on-user"
```

### Task 2: Spec-gate check 10 and the "no waiting steps" plan convention

**Files:**
- Modify: `plugin/skills/spec-gate/rubric.md`
- Modify: `plugin/conventions/spec-driven-development.md`
- Modify: `tests/test_spec_gate_skill.py`
- Modify: `lite/skills/spec-gate/rubric.md` (generated)
- Modify: `lite/conventions/spec-driven-development.md` (generated)

**Depends on:** none

**Interfaces:**
- Produces: rubric heading `10. **Build-time choices.**`; convention bullet starting `No step waits for the user.`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_spec_gate_skill.py`:

```python
def test_rubric_checks_build_time_choices():
    rubric = read("rubric.md")
    item9 = rubric.index("9. **Frozen evaluator.**")
    item10 = rubric.index("10. **Build-time choices.**")
    severity = rubric.index("## Severity")
    assert item9 < item10 < severity
    check = " ".join(rubric[item10:severity].split())
    for needle in ("`blocking`", "`open-what`", "`## Your checks`", "icon"):
        assert needle in check, needle
    tail = " ".join(rubric[severity:].split())
    assert (
        "that the spec does not answer, including a choice deferred to the "
        "build (check 10)."
    ) in tail


def test_convention_keeps_waiting_steps_out_of_plans():
    path = REPO / "plugin" / "conventions" / "spec-driven-development.md"
    sdd = " ".join(path.read_text(encoding="utf-8").split())
    plans = sdd.split("## Self-contained plans", 1)[1]
    plans = plans.split("## Rendered views", 1)[0]
    for needle in (
        "No step waits for the user.",
        "the plan's `## Your checks` section, after the last task",
        "`/ship` asks for all of them at once, before the merge.",
    ):
        assert needle in plans, needle
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `pytest tests/test_spec_gate_skill.py -o addopts=""`
Expected: FAIL in the two new tests (`ValueError: substring not found` and an assertion on `No step waits for the user.`).

- [ ] **Step 3: Add check 10 to `plugin/skills/spec-gate/rubric.md`**

After item 9 (before `## Severity`), add a blank line and:

```markdown
10. **Build-time choices.** Find any requirement that leaves a choice for
    the user to make while the feature is built, such as approving a
    generated asset (icon, image, copy), picking a name, colour or wording,
    or "the user decides during implementation". Each one is a `blocking`
    finding of class `open-what`. Its **Fix** settles the choice in the
    spec or, when it can only be judged on the built result, turns it into
    a check under the plan's `## Your checks` section.
```

In `## Severity`, change item 5 to end: `that the spec does not answer, including a choice deferred to the build (check 10).` (it now reads `... (behaviour, scope, interface, data) that the spec does not answer.`). The six classes do not change.

- [ ] **Step 4: Add the convention bullet**

In `plugin/conventions/spec-driven-development.md`, under `## Self-contained plans`, after the bullet `- Ordered, independently checkable steps with review checkpoints.`, add:

```markdown
- No step waits for the user. A check only the user can do (a sign-in,
  looking at the result in a browser, approving a generated asset) goes in
  the plan's `## Your checks` section, after the last task: one bullet per
  check, giving what to run or open, the expected result, and the success
  criterion it covers. `/ship` asks for all of them at once, before the
  merge.
```

- [ ] **Step 5: Rebuild lite and run the tests**

Run: `python scripts/build-lite.py`, then `pytest tests/test_spec_gate_skill.py tests/test_lite_build.py tests/test_docs.py -o addopts=""`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add plugin/skills/spec-gate/rubric.md plugin/conventions/spec-driven-development.md tests/test_spec_gate_skill.py lite/skills/spec-gate/rubric.md lite/conventions/spec-driven-development.md
git commit -m "spec-gate: check 10 build-time choices; plans keep user checks in one list"
```

### Task 3: `/ship` open questions, Your checks stop (step 8b), status lines

**Files:**
- Modify: `plugin/commands/ship.md`
- Modify: `plugin/references/ship-finish.md`
- Modify: `plugin/references/pr-body.md`
- Modify: `tests/test_ship_command.py`
- Modify: `lite/commands/ship.md` (generated)
- Modify: `lite/references/ship-finish.md` (generated)
- Modify: `lite/references/pr-body.md` (generated)

**Depends on:** none

**Interfaces:**
- Produces: the `Question:` ledger line (written by any `/ship` step that takes an open question; read by step 9 and step 12); the `Checks-passed: <YYYY-MM-DD>` trailer on an empty commit with subject `Your checks passed`; the `checks:` rerun argument; the PR body part `Your questions`.

Plan questions answered here:
- A taken open question is recorded as a `Question:` ledger line (the same SDD ledger that holds `Ruling:` and `Reviewed:` lines), so a resumed run and step 12 read it from there; a stop's handoff carries it like any ledger state.
- A question taken after step 7 reaches the PR body: step 9 adds every `Question:` line not yet in the body to its `Your questions` part with `gh pr edit --body-file` before `gh pr merge`.
- A fix for a failed check gets no delta review (as with CI fixes in step 8; step 6 already says its fixes are not reviewed again): fix, full suite and lint, frozen check, push, step 8, step 8b.
- On a `checks:` rerun, step 1 checks the PR's remote head (`headRefOid` from `gh pr view`) for green CI, re-adds the `feat/<slug>` worktree from `origin/feat/<slug>` if gone, and jumps only when the worktree's `HEAD` equals `headRefOid`; otherwise it runs as a normal resumed run and applies the answer at step 8b.
- What stays in `ship.md`: everything a run needs before step 8 (the argument rule, the open-question sentence, the `Stopped:` intro, the stop rule, the step 1 jump). Step 8b, the rebase rule, the PR-body update and the `Done:` lines go in `ship-finish.md`. The additions bring `ship.md` to about 19,660 working-copy bytes (CRLF), past the old 18,500 budget, so this task raises that budget to 19,800; `tests/test_skill_size.py`'s 20,000 stays the hard limit.

- [ ] **Step 1: Write the failing tests**

In `tests/test_ship_command.py`, change `test_ship_md_stays_under_its_size_budget`'s bound from `18_500` to `19_800`. Append:

```python
def _invoking():
    start = SHIP.index("Invoking `/ship`")
    return " ".join(SHIP[start : SHIP.index("\n\n", start)].split())


def test_open_questions_take_the_recommended_answer():
    para = _invoking()
    for needle in (
        "recommended (else the simplest) answer",
        "keeps the change reversible",
        "`Question:` ledger line",
        "**Your questions**",
    ):
        assert needle in para, needle


def test_your_checks_is_a_stop_rule():
    stops = " ".join(_stops().split())
    assert "`## Your checks` section has at least one bullet" in stops
    assert "no `Checks-passed:` trailer covers `HEAD` (step 8b)" in stops


def test_stop_message_starts_with_a_status_line():
    stops = " ".join(_stops().split())
    needle = "`Stopped: <the stop rule, in a few words>; handoff at <path>.`"
    assert needle in stops


def test_step_8b_sits_between_green_ci_and_merge():
    green = SHIP.index("8. **Green CI.**")
    checks = SHIP.index("8b. **Your checks.**")
    merge = SHIP.index("9. **Merge.**")
    assert green < checks < merge
    step = " ".join(SHIP[checks:merge].split())
    for needle in (
        "no bullet under `## Your checks`",
        "`Checks-passed: <YYYY-MM-DD>`",
        "touches no file (`git commit --allow-empty`)",
        "no commit after it touches a file",
        "`git log --format= --name-only <c>..HEAD`",
        "--grep='^Checks-passed: ' origin/main..HEAD`",
        "prints nothing, no trailer covers `HEAD`",
        "every check as written in the plan, numbered",
        "`/ship <spec> checks: all pass`",
        "never a subagent",
        "returns to step 8",
        "no delta review",
    ):
        assert needle in step, needle


def test_rebase_with_conflicts_drops_checks_passed_commits():
    step = _step(9)
    assert "resolved at least one conflict" in step
    assert "drop every `Checks-passed:` commit" in step
    assert "`git rebase --onto <c>^ <c>`" in step


def test_questions_reach_the_pr_body_before_the_merge():
    step = _step(9)
    assert "`Question:` ledger line" in step
    assert step.index("gh pr edit") < step.index("gh pr merge --squash")


def test_rerun_carries_the_checks_answer():
    front = SHIP.split("---", 2)[1]
    hint = '"[path-to-spec.md] [checks: all pass | fail <n> <seen>]"'
    assert f"argument-hint: {hint}" in front
    head = " ".join(SHIP.split("## Stop rules", 1)[0].split())
    assert "first token of `$ARGUMENTS`" in head
    assert "`checks: all pass`" in head and "`checks: fail" in head
    step = _step(1)
    for needle in ("`checks:` answer", "headRefOid", "step 8b", "steps 2 to 8"):
        assert needle in step, needle


def test_report_opens_with_a_status_line():
    step = _step(12)
    for needle in (
        "nothing before it",
        "`Done: merged #<PR> (<short sha>), cleaned up, no questions for you.`",
        "question(s) for you below.",
        "first 7 characters of the squash commit",
        "**Your questions**",
    ):
        assert needle in step, needle


def test_pr_body_lists_your_questions_after_plan_decisions():
    body = (PLUGIN / "references" / "pr-body.md").read_text(encoding="utf-8")
    part = body.split("## /ship body", 1)[1].split("## /ship-fast body", 1)[0]
    assert part.index("Plan decisions") < part.index("`Your questions`")
    assert part.index("`Your questions`") < part.index("Merge danger")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `pytest tests/test_ship_command.py -o addopts=""`
Expected: FAIL in each new test (missing strings; `ValueError: substring not found` for `8b. **Your checks.**`).

- [ ] **Step 3: Edit `plugin/commands/ship.md`**

Five edits, exact text:

(a) Frontmatter: `argument-hint: "[path-to-spec.md]"` becomes

```markdown
argument-hint: "[path-to-spec.md] [checks: all pass | fail <n> <seen>]"
```

(b) The first paragraph becomes:

```markdown
Ship the approved spec named by the first token of `$ARGUMENTS` (if empty:
the newest `*.md` under `docs/superpowers/specs/`; name it in one line and
continue). A `checks:` answer may follow it: `checks: all pass` or
`checks: fail <numbers> <what was seen>` (step 1, step 8b).
```

(c) In the paragraph starting "Invoking `/ship`", insert before its last sentence `Report once, at the end.`:

```markdown
A question the spec, the plan and the Stop rules do not settle takes the
recommended (else the simplest) answer that keeps the change reversible:
write a `Question:` ledger line (the question, the answer taken, how to
reverse it) and continue; step 12 lists each under **Your questions**.
```

(d) The Stop rules intro becomes:

```markdown
These are the only reasons to stop. When one fires: write the handoff with the
`agent-kit:handoff` skill, start the stop message with
`Stopped: <the stop rule, in a few words>; handoff at <path>.`, then state
the blocker and what you tried, and end your turn.
```

and append this bullet as the last Stop rule (after the frozen-check bullet and its continuation lines):

```markdown
- The plan's `## Your checks` section has at least one bullet and no
  `Checks-passed:` trailer covers `HEAD` (step 8b). Report the checks.
```

(e) Step 1 begins (the existing text from `If you are already in a worktree` on stays as it is, indented 3 spaces):

```markdown
1. **Pre-flight.** With a `checks:` answer, first: `git fetch origin`; if
   `gh pr view feat/<slug> --json state,headRefOid` shows `OPEN`,
   `gh pr checks feat/<slug>` exits 0, and the `feat/<slug>` worktree
   (re-added from `origin/feat/<slug>` if gone) has `HEAD` at `headRefOid`,
   enter that worktree, read `references/ship-finish.md` under the plugin
   root and go straight to its step 8b, skipping steps 2 to 8; otherwise go
   on as below and apply the answer at step 8b.
   If you are already in a worktree on a feature branch created
```

(Note to the executor, not text for `ship.md`: `<slug>` is the one step 2 defines.)

- [ ] **Step 4: Edit `plugin/references/ship-finish.md`**

(a) After step 8 and before step 9, insert (indented 3 spaces, like `/ship-fast`'s `3b.`):

```markdown
   8b. **Your checks.** If the plan has no bullet under `## Your checks`, go
   to step 9. A `Checks-passed: <YYYY-MM-DD>` trailer covers `HEAD` when it
   sits on a commit that touches no file (`git commit --allow-empty`) and no
   commit after it touches a file: with `<c>` the output of
   `git log -1 --format=%H --grep='^Checks-passed: ' origin/main..HEAD`,
   both `git show --format= --name-only <c>` and
   `git log --format= --name-only <c>..HEAD` print nothing. If that search
   prints nothing, no trailer covers `HEAD`. If one covers
   `HEAD`, go to step 9. Otherwise the Your checks stop rule fires: the stop
   message and the handoff list every check as written in the plan,
   numbered, plus the PR link, and say how to answer: "all pass", or the
   numbers that fail and what was seen; after the session ends, by rerunning
   `/ship <spec> checks: all pass` or
   `/ship <spec> checks: fail <numbers> <what was seen>` (a rerun's
   `checks:` answer counts as the user's answer). When the user says all
   pass, the main session, never a subagent, runs `git commit --allow-empty`
   with the subject `Your checks passed` and the trailer line
   `Checks-passed: <today>`, runs the frozen check, pushes, and returns to
   step 8, so CI runs on the new `HEAD` before the merge. A failed check is
   fixed like a review finding: fix, run the full suite and lint, run the
   frozen check, push, then step 8, then step 8b again; like a CI fix, it
   gets no delta review. The fix commit touches files, so no earlier trailer
   covers the new `HEAD` and the stop fires again with every check. A
   failure that needs a scope, product or behaviour decision the spec does
   not settle is the review stop rule.
```

(b) In step 9, replace `other files as before), then `git rebase --continue`, re-run` (and its line break) so the sentence reads:

```markdown
   other files as before), then `git rebase --continue`. If that rebase
   resolved at least one conflict, drop every `Checks-passed:` commit from
   the branch: until `git log --format=%H --grep='^Checks-passed: '
   origin/main..HEAD` prints nothing, run `git rebase --onto <c>^ <c>` with
   `<c>` its first line, so step 8b stops again. Then re-run
```

(the rest, `tests, run the frozen check, `git push --force-with-lease`, return to step 8.`, stays). Then replace the old text `step 8. Then\n   `gh pr merge --squash --delete-branch`.` (the end of the `return to` / `step 8. Then` lines) with this new text, which itself starts with `step 8.`, so `step 8.` appears once:

```markdown
   step 8. Then add each `Question:` ledger line not yet in the PR body to
   its `Your questions` part (`gh pr edit --body-file <file>`), and run
   `gh pr merge --squash --delete-branch`.
```

(c) Step 12's opening, `12. **Report.** One message: the PR link,`, becomes:

```markdown
12. **Report.** One message, starting with one status line and nothing
    before it: `Done: merged #<PR> (<short sha>), cleaned up, no questions for you.`
    or, with at least one item under Your questions,
    `Done: merged #<PR> (<short sha>), cleaned up; <N> question(s) for you below.`
    (`<short sha>` is the first 7 characters of the squash commit; `<N>`
    and "no questions" count only Your questions items). Then
    **Your questions**, when there is any: each `Question:` ledger line,
    with the answer taken and how to reverse it. Then the PR link,
```

and the rest of step 12 continues unchanged from `the squash commit on `main``.

- [ ] **Step 5: Edit `plugin/references/pr-body.md`**

In `## /ship body, in this order`, after the `Plan decisions` bullet (and before `- Merge danger.`), add:

```markdown
- `Your questions`, only when the run took at least one open question: each
  `Question:` ledger line, with the answer taken and how to reverse it.
```

- [ ] **Step 6: Rebuild lite, check sizes, run the tests**

Run: `python scripts/build-lite.py`, then `python -c "print(len(open('plugin/commands/ship.md','rb').read()))"`, then `pytest tests/test_ship_command.py tests/test_skill_size.py tests/test_lite_build.py tests/test_plugin_manifest.py -o addopts=""`
Expected: the size prints under 19,800, and all tests PASS. If the size is over, shorten only the new `ship.md` text (never the tests' needles), and rerun.

- [ ] **Step 7: Commit**

```bash
git add plugin/commands/ship.md plugin/references/ship-finish.md plugin/references/pr-body.md tests/test_ship_command.py lite/commands/ship.md lite/references/ship-finish.md lite/references/pr-body.md
git commit -m "/ship: take recommended answers, stop once for Your checks before the merge, status lines"
```

### Task 4: `/ship-fast` status lines and an optional Your checks list

**Files:**
- Modify: `plugin/commands/ship-fast.md`
- Modify: `plugin/references/ship-fast-finish.md`
- Modify: `tests/test_ship_fast_command.py`
- Modify: `lite/commands/ship-fast.md` (generated)
- Modify: `lite/references/ship-fast-finish.md` (generated)

**Depends on:** none

**Interfaces:**
- Produces: the optional `## Your checks` section of a `/ship-fast` task list, listed in step 9's report.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_ship_fast_command.py`:

```python
def test_report_opens_with_ready_and_lists_your_checks():
    step = _step(9)
    assert "`Ready: PR #<PR> is yours to merge.`" in step
    assert "nothing before it" in step
    assert "**Your checks**" in step


def test_stop_messages_start_with_a_status_line():
    stops = " ".join(SHIP_FAST.split("## Stop rules", 1)[1].split())
    for needle in (
        "`Stopped: <the stop rule, in a few words>; handoff at <path>.`",
        "`Stopped: <the stop rule, in a few words>; no handoff written.`",
    ):
        assert needle in stops, needle


def test_task_list_may_end_with_your_checks():
    assert "optional `## Your checks` section" in _step(3)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `pytest tests/test_ship_fast_command.py -o addopts=""`
Expected: FAIL in the three new tests.

- [ ] **Step 3: Edit `plugin/commands/ship-fast.md`**

(a) The whole first paragraph under `## Stop rules` (four lines, from `These are the only reasons to stop.` to `gives its stop command.`) becomes:

```markdown
These are the only reasons to stop. When one fires: write the handoff with
the `agent-kit:handoff` skill, start the stop message with
`Stopped: <the stop rule, in a few words>; handoff at <path>.`, then state
the blocker and what you tried, and end your turn. A stop after step 5
launched the app leaves it running and gives its stop command.
```

(b) The paragraph `The first three stops below happen before any repository or branch exists: ...` becomes:

```markdown
The first three stops below happen before any repository or branch exists:
they end the run without a handoff. The stop message starts with
`Stopped: <the stop rule, in a few words>; no handoff written.`, then
prints the blocker and the corrected invocation (for example
`/ship-fast <path to an existing spec.md>`).
```

(c) In step 3, after `Commit the task list. No gate runs.` add (indented 3 spaces):

```markdown
   The task list may end with an optional `## Your checks` section, after
   its last task: one bullet per check only the user can do, giving what to
   run or open, the expected result, and the acceptance criterion it
   covers. The step 9 report lists them.
```

- [ ] **Step 4: Edit `plugin/references/ship-fast-finish.md`**

Step 9's opening `9. **Report.** One message: the PR link;` becomes `9. **Report.** One message, starting with the status line `Ready: PR #<PR> is yours to merge.` and nothing before it: the PR link;`, and after `the wall-clock minutes of steps 2 to 7 (each, and in total);` insert:

```markdown
   **Your checks**: the bullets of the task list's `## Your checks`
   section, since the user merges this PR (none when it has no such
   section);
```

(keep the 3-space indentation; rewrap the sentence so no line starts at column 0 with `<digits>. `).

- [ ] **Step 5: Rebuild lite and run the tests**

Run: `python scripts/build-lite.py`, then `pytest tests/test_ship_fast_command.py tests/test_skill_size.py tests/test_lite_build.py -o addopts=""`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add plugin/commands/ship-fast.md plugin/references/ship-fast-finish.md tests/test_ship_fast_command.py lite/commands/ship-fast.md lite/references/ship-fast-finish.md
git commit -m "/ship-fast: Ready and Stopped status lines, optional Your checks list"
```

### Task 5: ADR 0061, version 1.5.0, full verification

**Files:**
- Create: `knowledge/decisions/0061-ship-runs-without-midrun-waits.md`
- Modify: `knowledge/decisions/README.md`
- Modify: `plugin/.claude-plugin/plugin.json`
- Modify: `tests/test_plugin_manifest.py`
- Modify: `lite/.claude-plugin/plugin.json` (generated)

**Depends on:** Task 1, Task 2, Task 3, Task 4

**Interfaces:**
- Consumes: the finished behaviour of Tasks 1 to 4 (the ADR describes it; the full suite checks all of it).

- [ ] **Step 1: Bump the version test**

In `tests/test_plugin_manifest.py`, rename `test_version_is_1_4_0` to `test_version_is_1_5_0` and change its expected value to `"1.5.0"`.

Run: `pytest tests/test_plugin_manifest.py -o addopts=""`
Expected: FAIL (`'1.4.0' == '1.5.0'`).

- [ ] **Step 2: Bump the manifest and rebuild lite**

Set `"version": "1.5.0"` in `plugin/.claude-plugin/plugin.json`, then run `python scripts/build-lite.py`.

- [ ] **Step 3: Write ADR 0061**

Create `knowledge/decisions/0061-ship-runs-without-midrun-waits.md` with the headings of `knowledge/decisions/0000-template.md`: title `# ADR 0061: /ship runs without mid-run waits`, `- **Status:** accepted`, `- **Date:** 2026-12-01`, then `## Context`, `## Decision`, `## Consequences`.

- Context: the 2026-11-28 `/ship` run waited 5.5 h and 4.5 h on plan steps that needed the user (approving a generated icon, a sign-in for a manual check), though `ship.md` already said not to ask; and in 3 of the last 4 runs the user asked whether the run had finished.
- Decision, one bullet each with its rejected alternatives: D1 one stop just before the merge for every user-only check (rejected: merge first and list the checks afterwards, which lets an unchecked change reach `main`); D3 build-time choices are an `open-what` finding under spec-gate check 10 (rejected: a seventh blocking class, since ADR 0020's tests pin six); the `No step waits for the user` plan convention with D6, its P12 phrase-list lint (rejected: fuzzy matching, which flags legitimate text; a step that must hold a phrase quotes it in a code span); D4 the `Checks-passed:` empty-commit trailer, valid while no later commit touches a file, after the `Frozen-change-approved:` pattern (rejected: a line in the plan, which changes its hash and fails the plan gate record check); D5 open questions take the recommended reversible answer, as a `Question:` ledger line listed under Your questions (rejected: stopping; leaving the work undone); D7 the `checks: all pass | fail <n> <seen>` rerun argument, which jumps to step 8b with an open PR and green CI (rejected: asking again at step 8b; reading the answer from the handoff). Also: every `/ship` and `/ship-fast` final message opens with a `Done:`, `Ready:` or `Stopped:` status line.
- Consequences: a run needing user checks still pauses, but once, at the end, with every check in one list; `/ship-many` children that reach the stop end as `stopped` with no runner change; P12 misses rephrasings (the gates' reviewers still read every step); `ship.md`'s size budget in `tests/test_ship_command.py` moves from 18,500 to 19,800 bytes, under the 20,000 compaction limit.

Add its row at the end of the table in `knowledge/decisions/README.md`:

```markdown
| [0061](0061-ship-runs-without-midrun-waits.md) | /ship asks nothing mid-run: one stop for your checks before the merge, recommended answers to open questions, a status line first | accepted | 2026-12-01 |
```

- [ ] **Step 4: Run the targeted checks**

Run each, from the worktree root:
- `pytest tests/test_plugin_manifest.py tests/test_lite_build.py tests/test_docs.py -o addopts=""` → PASS
- `python scripts/build-lite.py --check` → exit 0
- `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-01-ship-without-midrun-waits-design.md` → exit 0
- `python plugin/scripts/spec-lint.py docs/superpowers/plans/2026-12-01-ship-without-midrun-waits.md` → exit 0 (P12 included)
- `ls knowledge/decisions/0061-*.md` → one file; `grep -c 0061 knowledge/decisions/README.md` → 1 or more
- `git show HEAD:plugin/commands/ship.md | wc -c` → under 20000 (after this task's commit)

- [ ] **Step 5: Run the full suite and lint**

Run: `pytest` (with `run_in_background: true`; 15 to 18 minutes), `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`
Expected: all tests pass; ruff reports no findings.

- [ ] **Step 6: Check the diff for private names, then commit**

Run: `git diff origin/main --stat` and grep the diff for a machine username or private repo name (expected: none), then:

```bash
git add knowledge/decisions/0061-ship-runs-without-midrun-waits.md knowledge/decisions/README.md plugin/.claude-plugin/plugin.json tests/test_plugin_manifest.py lite/.claude-plugin/plugin.json
git commit -m "ADR 0061 and version 1.5.0: /ship runs without mid-run waits"
```

If `build-lite.py` changed other `lite/` files (for example its generated README), add them to the same commit.
