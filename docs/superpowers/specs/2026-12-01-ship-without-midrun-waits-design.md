# `/ship` asks nothing mid-run, batches your checks before the merge, and opens its report with one status line

- **Status:** approved
- **Date:** 2026-12-01
- **Frozen:** none

## Purpose

`/ship` is meant to run unattended once it is invoked, and `ship.md` already
says "Do not ask for confirmation at any step". The 2026-11-28 `/ship` run
still waited 5.5 hours, then 4.5 hours, for the user. Neither wait broke that
rule: both came from plan steps that needed the user (approving a generated
icon, and signing in once so a manual check could run). Nothing in the spec
gate, the plan rules or `/ship` keeps such a step out of a plan or batches
it, so the run stops wherever the step falls.

Separately, in 3 of the last 4 `/ship` runs the user came back and asked
whether the run was finished: the final report gives the PR, commit and
verification, but no single line that says the outcome.

This change:

1. moves build-time choices into the spec, where the user is present;
2. keeps waiting steps out of plans and gathers what truly needs the user
   into one list of checks;
3. has `/ship` stop once, just before the merge, for that list (the user
   chose this over merging first, 2026-12-01);
4. has `/ship` take its recommended answer to any other open question,
   list it for the user, and keep going;
5. opens every `/ship` and `/ship-fast` final report with one status line.

## Scope

**In:**

- `plugin/skills/spec-gate/rubric.md`: check 10, "Build-time choices"
  (Design).
- `plugin/conventions/spec-driven-development.md`: one bullet under
  "Self-contained plans" (Design, Plans).
- `plugin/scripts/spec-lint.py`: plan rule `P12-waits-on-user` and its
  docstring line.
- `plugin/references/spec-lint-checks.md`: the P12 checklist entry (the
  lite plugin applies the linter's rules by reading this file).
- `plugin/commands/ship.md`: the open-question rule in the opening
  paragraph and the "Your checks" stop rule.
- `plugin/references/ship-finish.md`: step 8b, "Your checks", and the
  status line and "Your questions" list in step 12.
- `plugin/commands/ship-fast.md`: the `Stopped:` form in the Stop rules
  intro, and an optional `## Your checks` section in step 3's task list.
- `plugin/references/ship-fast-finish.md`: the `Ready:` status line and the
  "Your checks" list in step 9.
- `plugin/references/pr-body.md`: a "Your questions" part in the `/ship`
  body.
- `knowledge/decisions/0061-ship-runs-without-midrun-waits.md` (new)
  and its row in `knowledge/decisions/README.md`.
- Tests: `tests/test_spec_lint.py`, `tests/test_spec_gate_skill.py`,
  `tests/test_ship_command.py`, `tests/test_ship_fast_command.py`.
- `plugin/.claude-plugin/plugin.json` and `tests/test_plugin_manifest.py`:
  minor version bump.
- `lite/`: regenerated with `python scripts/build-lite.py`.

**Out:**

- `/ship-fast`'s inline questions. `/ship-fast` interviews the user by design
  and its smoke run has the user present; its questions stay as they are.
  Only its status lines and its task list's optional checks section change.
- `/ship-many`. A child that reaches the new stop ends like any stopped
  child: `/ship-many` already reports it as `stopped` and its handoff gives
  the reason. No change to `ship-many.md` or `ship-child.py`.
- The existing stop rules, including "a review finding needs a scope,
  product, or behaviour decision the spec does not settle". They are not
  open questions under item 4 and still stop the run.
- Plans already written. P12 applies to plans linted after the change.

## Design

### Spec gate: build-time choices

`rubric.md` gets check 10, **Build-time choices**: find any requirement
that leaves a choice for the user to make while the feature is built, such
as approving a generated asset (icon, image, copy), picking a name, colour
or wording, or "the user decides during implementation". Each one is an
`open-what` finding (blocking): its **Fix** settles the choice in the spec,
or turns it into a check under the plan's "Your checks" (below) when it can
only be judged on the built result. The six blocking classes do not change;
the `open-what` line in Severity gains "including a choice deferred to the
build (check 10)".

### Plans: no waiting steps, one checks list

The "Self-contained plans" list in `spec-driven-development.md` gains:

> No step waits for the user. A check only the user can do (a sign-in,
> looking at the result in a browser, approving a generated asset) goes in
> the plan's `## Your checks` section, after the last task: one bullet per
> check, giving what to run or open, the expected result, and the success
> criterion it covers. `/ship` asks for all of them at once, before the
> merge.

`spec-lint.py` adds plan rule **P12-waits-on-user**: inside a task (between
one `### Task N:` heading and the next heading of level 3 or less), a line
outside code fences and inline code spans that matches, case-insensitively,
any of:

- `ask the user`, `asks the user`
- `wait for the user`, `waits for the user`, `wait for their`
- `the user approves`, `the user confirms`, `the user chooses`,
  `the user picks`, `the user signs in`, `the user logs in`
- `AskUserQuestion`

is a violation with the message `step waits for the user; move it to
'## Your checks'`. Text in `## Your checks` or any section outside the tasks
is not checked. The rule is added to the docstring rule list and to
`spec-lint-checks.md` with the same ID.

### `/ship`: open questions take the recommended answer

`ship.md`'s paragraph starting "Invoking `/ship`" already overrides every ask inside invoked
skills. It gains one sentence: a question that the spec, the plan and the
Stop rules do not settle takes the recommended (else the simplest) answer
that keeps the change reversible; the run notes it and continues, and step
12 lists it under **Your questions** with the answer taken and how to
reverse it. `pr-body.md`'s `/ship` body gains a `Your questions` part, after
`Plan decisions`, written only when there is at least one.

### `/ship`: one stop for your checks, before the merge

`ship.md`'s Stop rules gain:

> - The plan has a `## Your checks` section with at least one bullet, and no
>   `Checks-passed:` trailer covers `HEAD` (step 8b). Report the checks.

`ship-finish.md` gains step **8b. Your checks**, after step 8 (Green CI)
and before step 9 (Merge):

- If the plan has no `## Your checks` bullets, continue to step 9.
- A `Checks-passed: <YYYY-MM-DD>` trailer covers `HEAD` when it sits on a
  commit that touches no file (`git commit --allow-empty`) and no commit
  after it touches a file. If one covers `HEAD`, continue to step 9.
- Otherwise the stop rule fires. The stop message and the handoff list every
  check as written in the plan, numbered, plus the PR link, and say how to
  answer: "all pass", or the numbers that fail and what was seen.
- When the user says all pass, the main session (never a subagent) runs
  `git commit --allow-empty` with the trailer line
  `Checks-passed: <today>`, pushes, and returns to step 8, so CI runs on
  the new `HEAD` before the merge.
- When a check fails, it is fixed like a review finding: fix, run the full
  suite and lint, run the frozen check, push, then step 8, then step 8b
  again. The fix commit touches files, so no earlier trailer covers the new
  `HEAD` and the stop fires again with every check. A failure that needs a
  scope, product or behaviour decision the spec does not settle is the
  existing review stop rule.
- **The answer after the session ended.** The user answers in the same
  session when they can. If the session ended, the user reruns `/ship`
  with the answer after the spec path: `/ship <spec> checks: all pass`, or
  `/ship <spec> checks: fail <numbers> <what was seen>`. On a run whose
  invocation carries `checks:`, when the PR for `feat/<slug>` is open and
  its CI on `HEAD` is green, the run goes from step 1 straight to step 8b
  and applies that answer as above (skipping steps 2 to 8). Otherwise the
  run proceeds as a normal resumed run and applies the answer when it
  reaches step 8b. ship.md's first paragraph, which reads `$ARGUMENTS` as
  the spec path, states this: the spec path is the first token, and a
  `checks:` answer may follow it. Its `argument-hint` becomes
  `"[path-to-spec.md] [checks: all pass | fail <n> <seen>]"`.
- **A rebase that resolved conflicts voids the checks.** This rule is
  written in step 9, which owns the rebase: when its rebase resolved at
  least one conflict, step 9 drops every `Checks-passed:` commit from the
  branch before `git push --force-with-lease`, so when it returns to step
  8 and then 8b, no trailer exists and the stop fires again with every
  check. A rebase without conflicts keeps the trailer commit.

### ADR 0061

ADR 0061, "`/ship` runs without mid-run waits", records D1 (one stop
before the merge, not merging first), D3 (build-time choices are a
spec-gate `open-what` finding under check 10), the "No step waits for the
user" plan convention with D6 (its P12 phrase-list lint), D4 (the
`Checks-passed:` empty-commit trailer), D5 (open questions take the
recommended, reversible answer and are listed) and D7 (the `checks:`
rerun argument), each with its rejected alternatives.

### Status line

Every final message of a `/ship` or `/ship-fast` run, a stop included,
starts with one status line, with nothing before it.

The finished forms live in the finish steps: step 12 of `ship-finish.md`
(`/ship`) and step 9 of `ship-fast-finish.md` (`/ship-fast`):

- `/ship`, finished, nothing pending:
  `Done: merged #<PR> (<short sha>), cleaned up, no questions for you.`
- `/ship`, finished, with at least one item under Your questions:
  `Done: merged #<PR> (<short sha>), cleaned up; <N> question(s) for you below.`

`<N>` and "no questions" count only Your questions items; the rest of the
report (judgement findings left, local `main` not fast-forwarded, anything
left out) follows as today.
- `/ship-fast`, finished:
  `Ready: PR #<PR> is yours to merge.`

The stop form lives in the Stop rules intro of `ship.md` and of
`ship-fast.md`, since a stop can fire before either finish file is read.
Each intro says: the stop message starts with
`Stopped: <the stop rule, in a few words>; handoff at <path>.`, then states
the blocker and what was tried. For `/ship-fast`'s three stops that end
without a handoff, the line is
`Stopped: <the stop rule, in a few words>; no handoff written.`, followed
by the corrected invocation as today.

`<short sha>` is the first 7 characters of the squash commit; `<path>` is
the handoff file the stop wrote. `/ship`'s step 12 lists **Your questions**
after the status line when there is any.

`/ship-fast`'s step 3 task list may end with a `## Your checks` section,
after its last task, holding the checks only the user can do (same bullet
shape as a plan's). Its step 9 report lists those bullets under
**Your checks**, since the user merges that PR; a task list without the
section lists none.

## Decisions

- **D1 (user, 2026-12-01): checks that need the user stop the run once,
  just before the merge.** Rejected: merging first and listing the checks
  afterwards (nothing waits, but an unchecked change reaches `main`).
- **D2 (user, 2026-12-01): `/ship-many` and `/ship-fast`'s interview are
  out of scope**; only the report status line and checks list reach
  `/ship-fast`.
- **D3: build-time choices are a spec-gate `open-what` finding, not a new
  blocking class.** Rejected: a seventh class (the six-class list is pinned
  by ADR 0020's tests and the existing class already means "what to build
  is not settled").
- **D4: the checks confirmation is an empty-commit trailer,
  `Checks-passed:`.** It follows the `Frozen-change-approved:` pattern.
  Rejected: a line in the plan (it changes the plan's hash and fails the
  plan gate record check in step 4).
- **D5: an open question takes the recommended, reversible answer and is
  listed under Your questions.** Rejected: stopping (what this change
  removes); leaving the work undone (the feature ships incomplete).
- **D6: P12 is a phrase list.** A phrase list misses rephrasings, but the
  spec gate's check 10 and the plan gate's reviewer still read every step;
  a fuzzy match would flag legitimate text such as a step that writes the
  phrase into a file. A step that must contain a phrase (writing it into a
  file, describing what a subagent does when a skill would ask, or
  describing product behaviour such as "when the user confirms, the dialog
  saves") quotes it in a code span or uses other wording.
- **D7: a rerun gives the checks answer as `checks: ...` after the spec
  path**, and with an open PR and green CI goes straight to step 8b.
  Rejected: asking again at step 8b (a rerun already knows the answer);
  reading it from the handoff (the user would edit a generated file).

## Success criteria

1. `pytest tests/test_spec_lint.py` passes and covers P12: a plan whose
   task step says "Ask the user to approve the icon" yields
   `P12-waits-on-user`; the same text under `## Your checks`, or inside a
   code span in a step, yields none; every phrase in the P12 list is
   caught.
2. `pytest tests/test_spec_gate_skill.py` passes and asserts that
   `rubric.md` has check 10 "Build-time choices" and that the `open-what`
   severity line names check 10.
3. `pytest tests/test_ship_command.py` passes and asserts: the Stop rules
   hold the "Your checks" rule; step 8b exists between steps 8 and 9 with
   the `Checks-passed:` trailer, the empty-commit and no-later-file-commit
   coverage rule, and the return to step 8; the paragraph starting "Invoking
   `/ship`" holds the recommended-answer sentence; step 12 holds the two `Done:` forms,
   asserted by the strings `Done: merged #`, `no questions for you.` and
   `question(s) for you below.`, and **Your questions**; the Stop rules intro
   holds `Stopped: ` and `handoff at`; step 9 says that a rebase which
   resolved a conflict drops every `Checks-passed:` commit; the run's
   input rules name `checks: all pass` and `checks: fail` and the jump to
   step 8b.
4. `pytest tests/test_ship_fast_command.py` passes and asserts: step 9
   holds `Ready: PR #` and **Your checks**; the Stop rules intro holds
   `Stopped: `, `handoff at` and `no handoff written`; step 3 names the
   optional `## Your checks` section.
5. `python plugin/scripts/spec-lint.py` exits 0 on this spec and on the
   plan written for it (P12 included). Plans written before this change are
   not re-linted (Scope Out).
6. `python scripts/build-lite.py --check` exits 0, and `pytest` (full
   suite) and `ruff check plugin tests scripts` and
   `ruff format --check plugin tests scripts` pass.
7. `git show HEAD:plugin/commands/ship.md | wc -c` is under 20,000
   (`tests/test_skill_size.py` passes).
8. ADR 0061 exists and has its index row: `ls knowledge/decisions/0061-*.md`
   lists one file whose headings match `knowledge/decisions/0000-template.md`,
   and `grep -c 0061 knowledge/decisions/README.md` prints 1 or more.
