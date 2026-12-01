# `/ship` review: full repo rules, no generated files, approved plan decisions, and a bug check on late fixes

- **Status:** approved
- **Date:** 2026-11-30
- **Frozen:** none

## Purpose

`/ship` step 6 runs `agent-kit:review` (ADR 0041): a standards reviewer and
a spec reviewer, as two fresh subagents, after the superpowers final
whole-branch review from step 4. A read of the stage and of the Review
sections of PRs #66 to #78 (2026-11-30) found four gaps:

1. **The standards reviewer can miss the repo's rules.** Step 3 of
   `plugin/skills/review/SKILL.md` passes the root `CLAUDE.md` and does not
   follow its imports. In this repo `CLAUDE.md` is the single line
   `@AGENTS.md`, and `AGENTS.md` imports `plugin/rules.md`, so the reviewer
   may see one line instead of the workspace rules. `CLAUDE.md` files in
   folders the diff touches are not passed either. `knowledge/review-standards.md`
   already holds the rule that a step reading the root `CLAUDE.md` must
   handle one that is only `@AGENTS.md`; the review skill breaks it.
2. **Fixes made after the bug hunt are never bug-checked.** The superpowers
   final review (end of step 4) is the only review that hunts correctness
   bugs. Its own fix pass, CI fixes in step 5 and the fixes step 6 makes
   for the two-axis review land after it, and are checked only by the
   standards and spec reviewers, which look for rule breaches and spec
   drift, not bugs.
3. **Generated files flood the reviewers.** In #78, 46 of 95 changed files
   were the generated `lite/` copy (about half of 8,021 added lines), and
   both reviewers read it all under a 400-word answer limit.
4. **Approved plan decisions can be flagged as scope creep.** The spec
   reviewer reads the plan but is not told that decisions approved in the
   plan gate record are in scope; #72's PR body had to argue one by hand.

Goal: each reviewer gets the inputs it needs and no noise, and every commit
that reaches the PR after the final review has had one bug-focused look.
Anti-goals: a review loop that can run without bound; a change to what
`/ship-fast` does; dropping files from the frozen check.

## Scope

**In:**

- `plugin/skills/review/SKILL.md`: standards inputs (Design 1), generated
  paths (Design 3), plan gate record (Design 4).
- `plugin/skills/review/standards-reviewer.md` and
  `plugin/skills/review/spec-reviewer.md`: the new placeholders, the
  left-out paths line, the ranking rule (Design 3), and the approved
  decisions rule (Design 4, spec reviewer only).
- `plugin/commands/ship.md` step 6: the delta bug check (Design 2).
- `plugin/references/pr-body.md` and `plugin/references/ship-finish.md`:
  a `Delta review` line in the `/ship` PR body and in step 12's report.
- `.gitattributes` (new): `lite/** linguist-generated=true`.
- `tests/test_review_skill.py` and `tests/test_ship_command.py`: phrase
  tests pinning each change.
- `knowledge/decisions/0059-review-inputs-and-delta-check.md` (new) and its
  row in `knowledge/decisions/README.md`: amends ADR 0041, which stays
  `accepted` and gets a one-line `Amended by ADR 0059` note.
- `plugin/.claude-plugin/plugin.json` and `tests/test_plugin_manifest.py`:
  version 1.3.0.
- `lite/`: rebuilt with `python scripts/build-lite.py`.

**Out:**

- `/ship-fast` (its step 6 uses the `code-review` skill, not
  `agent-kit:review`) and `/ship-many` beyond what it inherits from `/ship`.
- Reviewing PRs merged by hand, outside `/ship`.
- A prose-specific standards baseline, folding the standards reviewer into
  the spec reviewer, turning recurring `judgement` findings into rules, and
  a behaviour eval of the reviewers (items 4, 7, 8, 9 of the 2026-11-30
  review read).
- Moving `agent-kit:capture-learnings` before the review (its commit stays
  unreviewed; item 6).

## Design

### 1. Standards files (review skill, step 3)

The standards files are, keeping only files that exist:

- the root `CLAUDE.md` and the root `AGENTS.md`;
- every file those import with an `@<path>` reference outside code spans and
  code fences, resolved against the importing file's folder, followed
  recursively up to 5 import hops (Claude Code's own limit), each file
  listed once;
- for each folder between the repo root (excluded) and a changed file's
  folder (included), its `CLAUDE.md` and `AGENTS.md`, with their imports
  followed the same way;
- `knowledge/review-standards.md`, `CONTRIBUTING.md`, any
  `CODING_STANDARDS.md`, and the engineering-practices playbook, as today.

"Changed file" means a path in `git diff --name-only <base>...HEAD` that is
not a generated path (Design 3). In this repo the list starts `CLAUDE.md`,
`AGENTS.md`, `plugin/rules.md`.

### 2. Delta bug check (`/ship` step 6)

**Reviewed commit.** The main session notes `<reviewed-sha>`: the
`HEAD_SHA` it gave the last whole-branch bug review of this run. That is the
step 4 final review (SDD's, or `parallel-tasks`'), or, on a run where step 6
runs its own `superpowers:requesting-code-review` on `origin/main..HEAD`
because no step 4 report reached this session, that review's head.

**When it runs.** After the `agent-kit:review` fixes are committed and the
full test suite and lint are green, step 6 lists
`git diff --name-only <reviewed-sha>..HEAD` and drops process files (the
list in the review skill's step 5) and generated paths (Design 3). If
nothing is left, it skips the check and the PR body says
`Delta review: skipped (no code changed after the final review)`.

**What it does.** Otherwise it uses `superpowers:requesting-code-review`
with `BASE_SHA` = `<reviewed-sha>`, `HEAD_SHA` = `git rev-parse HEAD`, the
spec and plan as requirements, and a description that names the dropped
paths as not to be reviewed. It then uses `superpowers:receiving-code-review`
and fixes every Critical and Important finding it can verify; Minor findings
go to the PR body and the report. A finding that needs a scope, product or
behaviour decision the spec does not settle is the existing stop rule.

**One round.** The check runs once per `/ship` run. Fixes it makes are not
reviewed again. Then, as today: commit, full test suite and lint, frozen
check, push.

**Reporting.** `references/pr-body.md`'s Review item and step 12 in
`references/ship-finish.md` add one line:
`Delta review: <n> fixed, <n> left (<reviewed-sha short>..<head short>)`, or
the skipped line above.

### 3. Generated paths (review skill)

A changed path is **generated** when
`git check-attr linguist-generated -- <path>` (run in the worktree) prints
`set` or `true`. This repo's new `.gitattributes` marks `lite/**`.

- The skill computes the list once, after step 1, from
  `git diff --name-only <base>...HEAD`.
- Both reviewers' `<diff command>` becomes
  `git diff <base>...HEAD -- . ':(exclude)<path>' ...`, one exclude per
  generated path, or the plain command when there are none.
- Both prompts get a `Left out (generated): <paths, or none>` line, with:
  "These changed, but are build output: do not review them, and do not
  report them as missing or unregenerated."
- The frozen check (step 4) is unchanged and still covers every path.

**Ranking under the word limit.** Both prompts keep "Under 400 words" and
add: list `hard` findings (standards) or (a) and (c) findings (spec) first;
if findings do not fit, end with `Left out: <n> lower-priority findings`.

### 4. Approved plan decisions (spec reviewer)

When a plan is given, the skill passes `<plan record>`:
`docs/superpowers/gates/plans/<plan file name>` if it exists, else `none`.
The spec reviewer prompt adds: "When the plan record has a
`Decisions approved:` line, behaviour that a decision under its
`## Plan-introduced decisions` adds is not scope creep (b)." Unapproved
decisions are reviewed as today.

## Decisions

- **Generated paths come from `.gitattributes` `linguist-generated`**, read
  with `git check-attr` (user, 2026-11-30). It is a standard git attribute
  that GitHub also uses to collapse those files in PR views. Rejected: a
  `## Generated paths` list in `knowledge/review-standards.md` (kit-only, no
  other tool sees it); reading both (more to document and test).
- **The delta check is one round on everything after the last bug review**
  (user, 2026-11-30): final-review fixes, CI fixes and two-axis fixes.
  Rejected: looping up to 2 rounds like the gates (more tokens, for fix
  diffs that are usually small); running it only after CI fixes (misses the
  final review's and step 6's own fixes).
- **The 400-word limit stays, with ranking** (user, 2026-11-30). Rejected:
  doubling the limit on diffs over 1,000 lines (the exclusion of generated
  files already removes most of the size seen so far).
- **The delta check reuses `superpowers:requesting-code-review`** rather than
  a new reviewer prompt: it already takes a `BASE_SHA`/`HEAD_SHA` range and
  is what step 6 uses on resumed runs (agent's call).
- **Nested `CLAUDE.md`/`AGENTS.md` only for folders the diff touches**, not
  every one in the repo, to keep the reviewer's input small (agent's call).

## Success criteria

1. `pytest` and `ruff check plugin tests scripts; ruff format --check plugin
   tests scripts` pass. New phrase tests fail on today's files and pass after
   the change: the import and nested-file rule in `review/SKILL.md`; the
   `linguist-generated` check, the exclude pathspec and the `Left out
   (generated):` line; the ranking rule in both prompts; `<plan record>` and
   the approved-decisions rule in `spec-reviewer.md`; `<reviewed-sha>`, the
   skip line and the one-round rule in `ship.md` step 6, placed after
   `agent-kit:review`; the `Delta review` line in `pr-body.md` and
   `ship-finish.md`.
2. `python scripts/build-lite.py` followed by `git status --porcelain lite`
   prints nothing, and `pytest tests/test_lite_markers.py` passes.
3. Live check after merge, in a throwaway detached worktree at `19f7c4c`
   (#78's squash commit) with this repo's `.gitattributes` copied in
   untracked, running the merged `review/SKILL.md` (read from the file) with
   base `19f7c4c^`, spec `docs/superpowers/specs/2026-11-27-directory-lite-design.md`
   and plan `docs/superpowers/plans/2026-11-28-directory-lite.md`. The filled
   prompts (kept for the report) show: the standards files list `AGENTS.md`
   and `plugin/rules.md`; the left-out line names all 46 `lite/` paths and
   the diff command excludes them; the spec reviewer's `<plan record>` is
   `docs/superpowers/gates/plans/2026-11-28-directory-lite.md`. The worktree
   is removed afterwards.
4. Post-merge, on the next real `/ship` run: its PR body has a `Delta review:`
   line, either with counts and a commit range or the skipped text. Checked by
   reading that PR's body; recorded in auto-memory until then.
