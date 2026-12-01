# Review inputs and delta check Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give `/ship`'s two reviewers the repo's full rules (imports and nested files), keep generated files out of their diffs, tell the spec reviewer which plan decisions are approved, and add one bug-focused review of every commit made after the final whole-branch review.

**Architecture:** All changes are Markdown instructions plus phrase tests. The `agent-kit:review` skill (`plugin/skills/review/`) gets new inputs and placeholders; `/ship` step 6 (`plugin/commands/ship.md`) gets a one-round delta check through `superpowers:requesting-code-review`; the PR body and step 12 report get a `Delta review` line. A new `.gitattributes` marks `lite/**` as generated. ADR 0059 records it; the plugin goes to 1.3.0 and `lite/` is rebuilt.

**Tech Stack:** Markdown, Python 3 + pytest (phrase tests), ruff, git (`check-attr`, pathspec excludes).

**Spec:** `docs/superpowers/specs/2026-11-30-review-inputs-and-delta-check-design.md`

- **Status:** approved
- **Date:** 2026-11-30
- **Frozen:** none

## Global Constraints

- Every repo command runs from the worktree root `<repo-root>` (the feature worktree), never the main checkout.
- Full check: `pytest` and `ruff check plugin tests scripts; ruff format --check plugin tests scripts` (plain `pytest` prints the pass count; `pytest -q` prints none).
- Test code must fit ruff's 88-character line limit; split long string literals by hand.
- The repo is public: no private repo names or machine usernames in tracked files; use `<repo-root>` or `%USERPROFILE%`.
- `tests/test_ship_command.py::test_ship_md_stays_under_its_size_budget` caps `plugin/commands/ship.md` at 18,500 bytes (measured on the working copy, which is checked out with CRLF and reads about 280 bytes larger than the stored file). Do not raise the budget. Today the file is 17,676 bytes; Task 2's exact text brings it to about 18,454.
- Prose added inside a numbered step of `ship.md` stays indented 3 spaces (4 in `ship-finish.md` steps 10 to 12); a line starting at column 0 with `<digits>. ` splits the step and breaks `_step(n)` tests.
- Text added to files that `scripts/build-lite.py` copies (`review/` skill, `ship.md`, `references/*.md`) goes outside `<!-- full-only -->` / `<!-- lite-only` blocks, so both plugins get it.
- Plugin version: `1.3.0` in `plugin/.claude-plugin/plugin.json`.
- New ADR number: `0059`, file `knowledge/decisions/0059-review-inputs-and-delta-check.md`, date `2026-11-30`, status `accepted`. ADR 0041 stays `accepted`.
- Exact strings fixed by the spec (copy verbatim):
  - `Left out (generated):` line text: "These changed, but are build output: do not review them, and do not report them as missing or unregenerated."
  - `Left out: <n> lower-priority findings`
  - `Delta review: skipped (no code changed after the final review)`
  - `Delta review: <n> fixed, <n> left (<reviewed-sha short>..<head short>)`
  - Spec reviewer rule: "When the plan record has a `Decisions approved:` line, behaviour that a decision under its `## Plan-introduced decisions` adds is not scope creep (b)."
  - `.gitattributes` line: `lite/** linguist-generated=true`

## Answers to the spec gate's plan questions

- **`@~/`, absolute and out-of-repo imports (Design 1):** skipped, not read and not listed. The standards reviewer reviews against the repo's rules; a file outside the repo root (home-directory instructions included) is personal or machine-specific, and the engineering-practices playbook, the one outside file the reviewer needs, is already listed by path. Applied in Task 1.
- **Pushes in step 6 (Design 2):** one push, at the end of step 6, after the delta check's fixes (spec: "Then, as today: commit, full test suite and lint, frozen check, push"). The `agent-kit:review` fixes are committed and tested but not pushed before the delta check. Applied in Task 2.
- **What "left" means (Design 2):** every delta-check finding not fixed: Minor findings, and Critical or Important findings that could not be verified. The PR body lists each left finding under the `Delta review:` line, the unverified ones marked `unverified`. Applied in Task 2.
- **`<plan record>` without a plan, or with a stale record (Design 4):** `none` when no plan is given. A record whose `Plan SHA-256` no longer matches is still passed: the spec's rule is "if it exists, else `none`", and under `/ship` step 4's `--verify-record` has already required a matching record. Applied in Task 1.

## Review Focus

1. A `CLAUDE.md` that imports a file which imports it back (a cycle), or the same file through two paths: the skill must stop and list each file once, not loop. Pinned by the "each listed once" and "5 import hops" phrases (Task 1).
2. An `@` token that is not an import (an email address, a backticked `@types/node`, an `@AGENTS.md` inside a code fence): not followed. Pinned by "outside code spans and code fences" and "Only files that exist" (Task 1).
3. A repo with no `.gitattributes` or no generated paths: the diff command stays the plain `git diff <base>...HEAD` and the left-out line says `none`. Pinned by "or the plain command when there are none" and "`none`" phrases (Task 1).
4. A `lite/` path that the attribute must mark, against a non-generated path: `git check-attr` must print `true` for one and `unspecified` for the other in this repo. Pinned by a test that runs `git check-attr` (Task 1).
5. A `/ship` run where nothing but process files or `lite/` changed after the final review: the delta check is skipped with the exact skip line, not run on an empty diff. Pinned by the skip-line phrase in step 6 (Task 2).

---

### Task 1: Review skill inputs (standards imports, generated paths, ranking, plan record)

**Files:**
- Create: `.gitattributes`
- Modify: `plugin/skills/review/SKILL.md` (steps 1, 3 and 5)
- Modify: `plugin/skills/review/standards-reviewer.md`
- Modify: `plugin/skills/review/spec-reviewer.md`
- Modify: `lite/` (regenerated by `python scripts/build-lite.py`)
- Test: `tests/test_review_skill.py`

**Depends on:** none

**Interfaces:**
- Produces: the term **generated path** (a changed path for which `git check-attr linguist-generated` prints `set` or `true`) and the process-file list in `SKILL.md` step 5, both referred to by name from `ship.md` step 6 in Task 2. Placeholders `<generated paths>` (both prompts) and `<plan record>` (spec prompt).

- [ ] **Step 1: Write the failing tests** (append to `tests/test_review_skill.py`, and make its import block `import subprocess`, a blank line, then the existing `from helpers import CONVENTIONS, PLUGIN, REPO`)

```python
def test_standards_follow_imports_and_nested_files():
    text = flat("SKILL.md")
    for phrase in (
        "root `CLAUDE.md` and `AGENTS.md`",
        "`@<path>`",
        "outside code spans and code fences",
        "importing file's folder",
        "5 import hops",
        "each listed once",
        "repo root (excluded)",
        "not a generated path",
        "outside the repo root",
        "Only files that exist",
    ):
        assert phrase in text, phrase
    assert text.index("generated paths") < text.index("**Find the standards.**")


def test_generated_paths_are_left_out_of_both_diffs():
    text = flat("SKILL.md")
    for phrase in (
        "git check-attr --stdin linguist-generated",
        "`set` or `true`",
        "git diff <base>...HEAD -- . ':(exclude)<path>'",
        "one exclude per generated path",
        "or the plain command when there are none",
        "<generated paths>",
        "never out of the frozen check",
    ):
        assert phrase in text, phrase
    assert text.index("linguist-generated") < text.index("in one message")
    for name in ("standards-reviewer.md", "spec-reviewer.md"):
        prompt = flat(name)
        assert "Left out (generated): `<generated paths>`" in prompt, name
        assert (
            "These changed, but are build output: do not review them, and do "
            "not report them as missing or unregenerated."
        ) in prompt, name


def test_both_prompts_rank_findings_under_the_word_limit():
    for name, first in (
        ("standards-reviewer.md", "List `hard` findings first"),
        ("spec-reviewer.md", "List (a) and (c) findings first"),
    ):
        prompt = flat(name)
        assert "Under 400 words" in prompt, name
        assert first in prompt, name
        assert "end with `Left out: <n> lower-priority findings`" in prompt, name


def test_spec_reviewer_gets_the_plan_record():
    skill = flat("SKILL.md")
    assert "`<plan record>`" in skill
    assert "`docs/superpowers/gates/plans/<plan file name>`" in skill
    assert "else `none`" in skill
    prompt = flat("spec-reviewer.md")
    for phrase in (
        "Plan record: `<plan record>`",
        "When the plan record has a `Decisions approved:` line, behaviour that "
        "a decision under its `## Plan-introduced decisions` adds is not scope "
        "creep (b).",
    ):
        assert phrase in prompt, phrase


def test_gitattributes_marks_lite_as_generated():
    attrs = (REPO / ".gitattributes").read_text(encoding="utf-8")
    assert "lite/** linguist-generated=true" in attrs.splitlines()
    out = subprocess.run(
        ["git", "check-attr", "linguist-generated", "--", "lite/README.md"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert out.strip().endswith(": true"), out
    out = subprocess.run(
        ["git", "check-attr", "linguist-generated", "--", "plugin/rules.md"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert out.strip().endswith(": unspecified"), out
```

- [ ] **Step 2: Run them to verify they fail**

Run: `pytest tests/test_review_skill.py -o addopts=""`
Expected: the five new tests FAIL (missing phrases; `.gitattributes` not found); the existing tests pass.

- [ ] **Step 3: Create `.gitattributes`** with the single line `lite/** linguist-generated=true` (LF line ending, trailing newline). It sets no `text`/`eol` attribute.

- [ ] **Step 4: Edit `plugin/skills/review/SKILL.md`**

  Keep the step numbers 1 to 6 (Task 2 points at "the list in the review skill's step 5"). Every new sentence goes outside the full-only and lite-only marker blocks.

  - **Step 1 (Pin the diff):** after the existing text, add: "Then find the **generated paths**: pipe `git diff --name-only <base>...HEAD` into `git check-attr --stdin linguist-generated` and keep each path whose value is `set` or `true` (the same answer as `git check-attr linguist-generated -- <path>`). They are left out of both reviewers' diffs, never out of the frozen check."
  - **Step 3 (Find the standards):** replace the opening list with this structure (keep the playbook sentence with its markers exactly as today, as the last item):
    - "Only files that exist, each listed once:"
    - "the root `CLAUDE.md` and `AGENTS.md`;"
    - "for each folder between the repo root (excluded) and the folder of a changed file (included), its `CLAUDE.md` and `AGENTS.md`; a changed file is a path in `git diff --name-only <base>...HEAD` that is not a generated path;"
    - "every file the files above import: an `@<path>` reference outside code spans and code fences, resolved against the importing file's folder, followed recursively up to 5 import hops. Skip an import that resolves outside the repo root (`@~/` and absolute paths included);"
    - "`knowledge/review-standards.md`, `CONTRIBUTING.md`, any `CODING_STANDARDS.md`, and the engineering-practices playbook (…unchanged marker text…)."
    Remove the old trailing "Only files that exist." sentence (now in the opening line).
  - **Step 5 (Dispatch):** change the `<diff command>` fill to: "`<diff command>` (`git diff <base>...HEAD -- . ':(exclude)<path>' ...`, one exclude per generated path, or the plain command when there are none: `git diff <base>...HEAD`)", add `<generated paths>` to the placeholders both prompts get ("the generated paths, or `none`"), and add for the spec reviewer "`<plan record>` (`docs/superpowers/gates/plans/<plan file name>` when a plan is given and that file exists, else `none`)". Keep the process-files sentence unchanged.
  - Step 4 (frozen check) and step 6 (report) stay unchanged.

- [ ] **Step 5: Edit `plugin/skills/review/standards-reviewer.md`**

  - After the `Frozen check:` header line add the line ``Left out (generated): `<generated paths>` `` and, on the next line, the spec's sentence "These changed, but are build output: do not review them, and do not report them as missing or unregenerated."
  - Replace the final "Under 400 words." with: "Under 400 words. List `hard` findings first; if findings do not fit, end with `Left out: <n> lower-priority findings`."

- [ ] **Step 6: Edit `plugin/skills/review/spec-reviewer.md`**

  - After `Plan: ` add the line ``Plan record: `<plan record>` ``; after `Commits:` add the same `Left out (generated):` line and sentence as in Step 5.
  - After the process-files paragraph add the spec's rule paragraph verbatim: "When the plan record has a `Decisions approved:` line, behaviour that a decision under its `## Plan-introduced decisions` adds is not scope creep (b)."
  - Replace the final "Under 400 words." with: "Under 400 words. List (a) and (c) findings first; if findings do not fit, end with `Left out: <n> lower-priority findings`."

- [ ] **Step 7: Run the tests to verify they pass**

Run: `pytest tests/test_review_skill.py -o addopts=""`
Expected: all PASS (the existing `test_skill_dispatches_both_reviewers_in_one_message` still finds `git diff <base>...HEAD`).

- [ ] **Step 8: Rebuild lite, full check and commit**

Run: `python scripts/build-lite.py` (the review skill is copied into `lite/skills/review/`; without the rebuild `tests/test_lite_build.py::test_build_check_finds_no_drift` fails), then `pytest` and `ruff check plugin tests scripts; ruff format --check plugin tests scripts`
Expected: all pass, ruff clean.

```bash
git add .gitattributes plugin/skills/review tests/test_review_skill.py lite
git commit -m "Review skill: follow rule imports, leave out generated paths, pass the plan record"
```

---

### Task 2: Delta bug check in `/ship` step 6 and its report lines

**Files:**
- Modify: `plugin/commands/ship.md` (step 6, last sentences)
- Modify: `plugin/references/pr-body.md` (`/ship` body, Review item)
- Modify: `plugin/references/ship-finish.md` (step 12)
- Modify: `lite/` (regenerated by `python scripts/build-lite.py`)
- Test: `tests/test_ship_command.py`

**Depends on:** Task 1

**Interfaces:**
- Consumes: "process files" (the list in `plugin/skills/review/SKILL.md` step 5) and "generated paths" (as defined in that skill's step 1, Task 1), referred to by name only.
- Produces: the `Delta review:` line read by `pr-body.md` and step 12.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_ship_command.py`)

```python
DELTA_SKIP = "Delta review: skipped (no code changed after the final review)"


def test_step_six_runs_one_delta_check_after_the_two_axis_review():
    step = _step(6)
    for needle in (
        "`<reviewed-sha>`",
        "once per run",
        "`git diff --name-only <reviewed-sha>..HEAD`",
        "process files and generated paths",
        DELTA_SKIP,
        "Its fixes are not reviewed again.",
        "Critical and Important",
    ):
        assert needle in step, needle
    two_axis = step.index("on every run, run the `agent-kit:review` skill")
    delta = step.index("`<reviewed-sha>`")
    assert two_axis < delta < step.rindex("run the frozen check, push")
    assert step.count("push") == 1


def test_pr_body_and_report_carry_the_delta_review_line():
    body = (PLUGIN / "references" / "pr-body.md").read_text(encoding="utf-8")
    body = " ".join(body.split())
    for needle in (
        "`Delta review: <n> fixed, <n> left (<reviewed-sha short>..<head short>)`",
        DELTA_SKIP,
        "`unverified`",
    ):
        assert needle in body, needle
    report = _step(12)
    assert "`Delta review:` line" in report
```

- [ ] **Step 2: Run them to verify they fail**

Run: `pytest tests/test_ship_command.py -o addopts=""`
Expected: the two new tests FAIL; all others pass.

- [ ] **Step 3: Edit `ship.md` step 6.** Replace the text "Commit, re-run the full test suite and lint, run the frozen check, push." (the sentence after "it is the frozen stop rule.") with exactly this text: its first line continues the existing line right after "it is the frozen stop rule. " (same line), and every following line uses the block's line breaks exactly, each indented 3 spaces. Then keep the existing final sentence ("A finding from any of these reviews that needs a scope, product or behaviour decision the spec does not settle is a stop rule.") unchanged after it: it follows on the same line after `push.`, with its own line breaks unchanged; do not re-wrap it. Copy it verbatim: the size budget leaves about 45 bytes of slack.

```text
Commit, re-run the full test suite and lint. Then,
once per run, the delta check: `<reviewed-sha>` is the `HEAD_SHA` of this
run's last whole-branch bug review (step 4's final review or the one
above). If `git diff --name-only <reviewed-sha>..HEAD` has no path left
once process files and generated paths (per `agent-kit:review`) are
dropped, skip it: `Delta review: skipped (no code changed after the final
review)`. Else use `superpowers:requesting-code-review` from
`<reviewed-sha>` to `HEAD`, with the spec and plan, the dropped paths
named as not to review, then `superpowers:receiving-code-review`; fix the
Critical and Important findings you can verify; the rest go to the PR
body and the report. Its fixes are not reviewed again. Commit, re-run the
full test suite and lint, run the frozen check, push.
```

  This makes the step's single push come after the delta check (plan question 2), and "the rest" covers Minor and unverified findings (plan question 3).

- [ ] **Step 4: Edit `plugin/references/pr-body.md`.** In the `/ship body` list, extend the Review item's text after "plus the findings the final whole-branch review fixed" with: "; plus one line `Delta review: <n> fixed, <n> left (<reviewed-sha short>..<head short>)` (`<head short>` the `HEAD` the delta check reviewed), or `Delta review: skipped (no code changed after the final review)`, with each left finding listed under it: Minor ones, and Critical or Important ones that could not be verified, marked `unverified`." Leave the `/ship-fast` list unchanged.

- [ ] **Step 5: Edit `plugin/references/ship-finish.md` step 12.** After "the findings fixed and the `judgement` findings left," insert "the `Delta review:` line from step 6 with its left findings," (indented 4 spaces, as the rest of step 12).

- [ ] **Step 6: Run the tests to verify they pass**

Run: `pytest tests/test_ship_command.py -o addopts=""`
Expected: all PASS, including `test_ship_md_stays_under_its_size_budget` (about 18,454 bytes on a CRLF checkout) and the existing step 6 tests.

- [ ] **Step 7: Rebuild lite, full check and commit**

Run: `python scripts/build-lite.py` (`ship.md`, `pr-body.md` and `ship-finish.md` are copied into `lite/`; without the rebuild `tests/test_lite_build.py::test_build_check_finds_no_drift` fails), then `pytest` and `ruff check plugin tests scripts; ruff format --check plugin tests scripts`
Expected: all pass, ruff clean.

```bash
git add plugin/commands/ship.md plugin/references/pr-body.md plugin/references/ship-finish.md tests/test_ship_command.py lite
git commit -m "/ship step 6: one delta bug check on commits after the final review"
```

---

### Task 3: ADR 0059, version 1.3.0 and the lite rebuild

**Files:**
- Create: `knowledge/decisions/0059-review-inputs-and-delta-check.md`
- Modify: `knowledge/decisions/README.md` (new last row)
- Modify: `knowledge/decisions/0041-two-axis-review-in-ship.md` (one note line)
- Modify: `plugin/.claude-plugin/plugin.json` (`version`)
- Modify: `lite/` (regenerated)
- Test: `tests/test_review_skill.py`, `tests/test_plugin_manifest.py`

**Depends on:** Task 1, Task 2

**Interfaces:**
- Consumes: the finished `plugin/` files from Tasks 1 and 2 (the lite build copies them).

- [ ] **Step 1: Write the failing tests**

  In `tests/test_review_skill.py`, add `"0059-review-inputs-and-delta-check.md",` as the last entry of the `ADRS` tuple, and append:

```python
def test_adr_0041_is_amended_by_0059():
    decisions = REPO / "knowledge" / "decisions"
    text = (decisions / ADRS[0]).read_text(encoding="utf-8")
    assert "- **Status:** accepted" in text
    assert "Amended by ADR 0059" in text
```

  In `tests/test_plugin_manifest.py`, replace the existing `test_version_is_1_2_0` (it asserts `== "1.2.0"` and would fail after the bump) with:

```python
def test_version_is_1_3_0():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert data["version"] == "1.3.0"
```

- [ ] **Step 2: Run them to verify they fail**

Run: `pytest tests/test_review_skill.py tests/test_plugin_manifest.py -o addopts=""`
Expected: `test_adrs_exist_and_are_indexed`, `test_adr_0041_is_amended_by_0059` and `test_version_is_1_3_0` FAIL.

- [ ] **Step 3: Write ADR 0059** in the format of `0058-directory-lite-plugin.md`: title `# ADR 0059: /ship review gets full repo rules, no generated files, approved plan decisions, and a delta bug check`, `- **Status:** accepted`, `- **Date:** 2026-11-30`, then `## Context` (the four gaps from the spec's Purpose, with the #78 numbers: 46 of 95 files generated), `## Decision` (one bullet per spec Decision, each with its rejected options, plus the four plan-question answers from this plan's "Answers" section), and `## Consequences` (one more reviewer dispatch per `/ship` run unless skipped; reviewers see fewer files; `/ship-fast` unchanged; amends ADR 0041, which stays accepted). Link ADR 0041 as `[ADR 0041](0041-two-axis-review-in-ship.md)`.

- [ ] **Step 4: Index row and ADR 0041 note.** Append to `knowledge/decisions/README.md`'s table: `| [0059](0059-review-inputs-and-delta-check.md) | /ship review reads imported and nested rules, leaves out generated files, and adds one delta bug check | accepted | 2026-11-30 |`. In ADR 0041, after the `- **Date:** 2026-11-10` line, add a blank line and the paragraph `Amended by ADR 0059 ([0059-review-inputs-and-delta-check.md](0059-review-inputs-and-delta-check.md)): the review skill reads imported and nested rule files and leaves out generated paths, and step 6 adds one delta bug check.` Leave its status `accepted`.

- [ ] **Step 5: Bump the version.** In `plugin/.claude-plugin/plugin.json` set `"version": "1.3.0"` (nothing else changes).

- [ ] **Step 6: Rebuild lite**

Run: `python scripts/build-lite.py`
Then: `git status --porcelain lite`
Expected: `lite/.claude-plugin/plugin.json` modified (version 1.3.0); any other changed path must be one the build generates (its README or manifest), since Tasks 1 and 2 already rebuilt the copied files. Grep the rebuilt `lite/skills/review/SKILL.md` for `linguist-generated` and `lite/commands/ship.md` for `<reviewed-sha>` to confirm the new text reached both plugins.

- [ ] **Step 7: Run the tests to verify they pass**

Run: `pytest` (full suite) and `ruff check plugin tests scripts; ruff format --check plugin tests scripts`
Expected: all pass, including `tests/test_lite_markers.py`; ruff clean.

- [ ] **Step 8: Commit, then confirm the lite build is clean**

```bash
git add knowledge/decisions plugin/.claude-plugin/plugin.json lite tests/test_review_skill.py tests/test_plugin_manifest.py
git commit -m "ADR 0059, agent-kit 1.3.0, rebuilt lite"
```

Run: `python scripts/build-lite.py` then `git status --porcelain lite`
Expected: no output (success criterion 2). Then grep the branch diff (`git diff origin/main...HEAD`) for private repo names and the machine username; expected: none.

---

## Post-merge checks (not plan tasks)

These run after the squash-merge and are owned by `/ship` (step 10's detached worktree and the step 12 report) or the session, not by an implementer:

- **Spec criterion 3:** in a throwaway detached worktree at `19f7c4c` with this repo's `.gitattributes` copied in untracked, follow the merged `plugin/skills/review/SKILL.md` (read from the file) with base `19f7c4c^`, spec `docs/superpowers/specs/2026-11-27-directory-lite-design.md` and plan `docs/superpowers/plans/2026-11-28-directory-lite.md`, up to the filled prompts (no dispatch needed). Keep the filled prompts for the report. Pass: the standards files list `AGENTS.md` and `plugin/rules.md`; the left-out line names all 46 `lite/` paths and the diff command excludes them; the spec reviewer's `<plan record>` is `docs/superpowers/gates/plans/2026-11-28-directory-lite.md`. Remove the worktree afterwards. Not a stop rule.
- **Spec criterion 4:** record in auto-memory that the next real `/ship` PR body must have a `Delta review:` line (counts and range, or the skipped text); check it by reading that PR's body.
