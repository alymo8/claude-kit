---
description: Use after a spec is approved to land it on main without further check-ins — plan, implement, CI, review, PR, green CI, squash-merge, verify main, clean up
argument-hint: "[path-to-spec.md] [checks: all pass | fail <n> <seen>]"
disable-model-invocation: true
---

Ship the approved spec named by the first token of `$ARGUMENTS` (if empty:
the newest `*.md` under `docs/superpowers/specs/`; name it in one line and
continue). A `checks:` answer may follow it: `checks: all pass` or
`checks: fail <numbers> <what was seen>` (step 1, step 8b).

Invoking `/ship` is the user's approval for everything below, including the merge:
the human-approval gate in `${CLAUDE_PLUGIN_ROOT}/conventions/engineering-practices.md` is waived for this
change. The Stop rules below override
every ask, menu, option list, or checkpoint inside the skills this command
invokes: where a skill says "ask" or "wait for the answer", take the path this
command names and continue.
A question the spec, the plan and the Stop rules do not settle takes the
recommended (else the simplest) answer that keeps the change reversible:
write a `Question:` ledger line (the question, the answer taken, how to
reverse it) and continue; step 12 lists each under **Your questions**.
Report once, at the end.

<!-- full-only -->
Where `${CLAUDE_PLUGIN_ROOT}` is not expanded, use the plugin root stated in the kit map, else `~/.claude/skills/agent-kit`, in its place.
<!-- /full-only -->
<!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
Where `${CLAUDE_PLUGIN_ROOT}` is not expanded, use the plugin root in its place:
the folder one level above the `commands/` folder that holds this command.
-->

## Stop rules

These are the only reasons to stop. When one fires: write the handoff with the
`agent-kit:handoff` skill, start the stop message with
`Stopped: <the stop rule, in a few words>; handoff at <path>.`, then state
the blocker and what you tried, and end your turn.

- CI is red after 3 fix attempts on this branch (counted across steps 5
  and 8).
- Eval rows could not run, or stay below threshold after 3 fix attempts
  (see `references/eval-rows.md`).
- A review finding needs a scope, product, or behaviour decision the spec does not
  settle. (Bugs, missing tests, style, naming: fix them yourself.)
- `gh pr merge` refuses to merge (branch protection, required reviews, failed
  required checks). An error printed after the merge is not a refusal (step 9).
- `git fetch origin` fails in step 1.
- The spec gate fails in step 0. Report the gate record's Open items.
- The plan gate in step 3 returns `fail`, or a record at `pass-with-decisions`
  or `decisions not approved` holds an irreversible plan-introduced decision
  (step 3a). Report the record's Plan-introduced decisions and Open items as
  questions (if the gate stopped at `P4-spec-gated` with no record: that
  reason, and that the spec must pass `agent-kit:spec-gate`). Besides a
  `fail`'s Open items, only irreversible plan-introduced decisions need the
  user. A record with a `Stopped on irreversible` line stops on every
  resumed run: rerunning `/ship` is not an answer. When the user answers:
  on approval, do (3c) and (3d), add `- **Decisions approved:** <today>` to
  the record and set the plan's Status to `approved`; otherwise update the
  plan (or the spec, which is gated again) and rerun the plan gate through
  step 3's subagent dispatch. Commit, and continue from step 4.
- The PR title does not match the spec's title after one fix in step 7.
- <!-- full-only -->`frozen-check.py` exits 1<!-- /full-only --><!-- lite-only (agent-kit-lite only; agent-kit ignores this block) The frozen check finds a changed path --> (see Frozen check). Report each changed path; the user approves the change
  or revises the spec. On approval, and only then, the main session runs `git commit --allow-empty` after the
  change commit, with one `Frozen-change-approved: <path>` trailer line per
  approved path, and continues from the push it stopped before. Implementers
  and subagents never write that trailer.
- The plan's `## Your checks` section has at least one bullet and no
  `Checks-passed:` trailer covers `HEAD` (step 8b). Report the checks.

## Git lock retry

A git command (any checkout or worktree of this repository) that fails with
`Unable to create '...lock': File exists` or `cannot lock ref` is retried
after 5 seconds, up to 5 times; then handled like any failed command.

## Frozen check

Before every `git push` in steps 5 to 9 (step 7's push, step 8's fix loop and
step 9's rebase included), run
<!-- full-only -->
`python "${CLAUDE_PLUGIN_ROOT}/scripts/frozen-check.py" <spec> <plan>` in the
feature worktree. Exit 0: push. Exit 1: the frozen stop rule. Exit 2: debug it with
`superpowers:systematic-debugging` and rerun before pushing; it is not a stop
rule.
<!-- /full-only -->
<!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
the Frozen check in `${CLAUDE_PLUGIN_ROOT}/references/spec-lint-checks.md` with
`<spec>` and `<plan>` in the feature worktree. `frozen: ok` or
`frozen: none declared`: push. A `frozen: changed` line: the frozen stop rule.
A git command that fails: debug it with `superpowers:systematic-debugging` and
rerun before pushing; it is not a stop rule.
-->
Then run the spec's `before merge` eval rows (`references/eval-rows.md`) before pushing.

## Steps

0. **Gate.**
   <!-- full-only -->
   Run
   `python "${CLAUDE_PLUGIN_ROOT}/scripts/spec-lint.py" --verify-record <spec>`.
   <!-- /full-only -->
   <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
   Run the Gate record check in
   `${CLAUDE_PLUGIN_ROOT}/references/spec-lint-checks.md` on `<spec>`.
   -->
   On `ok:`, set the spec's Status to `approved` if needed and continue.
   Otherwise run the `agent-kit:spec-gate` skill on
   the spec, steps 1–6 (skip step 7's question: invoking `/ship` is the
   approval), then set the Status to `approved`; a fail verdict is a stop
   rule.
1. **Pre-flight.** With a `checks:` answer (`<slug>` as in step 2), first:
   `git fetch origin`; if `gh pr view feat/<slug> --json state,headRefOid`
   shows `OPEN`, `gh pr checks feat/<slug>` exits 0, and the `feat/<slug>`
   worktree (re-added from `origin/feat/<slug>` if gone) has `HEAD` at
   `headRefOid`, enter that worktree, read `references/ship-finish.md`
   under the plugin root and go to its step 8b, skipping steps 2 to 8;
   otherwise go on as below and apply the answer at step 8b.
   If you are already in a worktree on a feature branch created
   for this spec, do only step 2's spec hand-off, then go to step 3.
   Otherwise: `git fetch origin`.
   Never check or stop for local `main`'s state.
2. **Worktree.** Use `superpowers:using-git-worktrees`. Branch `feat/<slug>` from
   `origin/main`, not local `main` (the git fallback is
   `git worktree add <path> -b feat/<slug> origin/main`). `<slug>` is the
   spec's file name without `.md`, a leading `YYYY-MM-DD-` and a trailing
   `-design` (`2026-11-15-user-config-audit-design.md` → `user-config-audit`)<!-- full-only -->; `/ship-many`'s runner finds the branch by this rule<!-- /full-only -->.
   If the spec or its
   gate record (`docs/superpowers/gates/<spec file name>`) is missing from
   `origin/main` or differs from it, copy each to the same path in the
   worktree and commit them there. Then delete each from the main checkout
   only if its copy there is untracked and identical to the committed one
   (`git diff --no-index --quiet`), so the merge can later reach local
   `main`; otherwise leave it and report it. Run the full test
   suite from the repo's `CLAUDE.md` and confirm it is green before changing
   anything.
3. **Plan.** First look for an existing plan: a `*.md` under
   `docs/superpowers/plans/` on this branch whose `**Spec:**` line names this
   spec (the newest by file name if several match). If there is one, run
   <!-- full-only -->`spec-lint.py --verify-record <plan>`<!-- /full-only --><!-- lite-only (agent-kit-lite only; agent-kit ignores this block) the Gate record check on `<plan>` -->. On `ok:`, go to step 4. On
   `decisions not approved`, do not rerun the gate: if the record has a
   `Stopped on irreversible` line, the plan-gate stop rule fires; otherwise
   continue from (3a) below. On any other reason, or with no plan, `/ship`
   neither writes the plan nor runs the gate itself: it dispatches one
   **new** general-purpose subagent on the session's own model (no `model`
   override), with no conversation, summary or other context, and only this
   prompt:

   > In the git worktree at `<feature worktree root>`, the approved spec is
   > `<spec>` and its gate record is `<spec gate record>`. Existing plan:
   > `<plan>` (or `none`).
   >
   > If the existing plan is `none`, write the implementation plan for the
   > spec using the `superpowers:writing-plans` skill, saved as
   > `docs/superpowers/plans/<YYYY-MM-DD>-<slug>.md`. Where the spec leaves a
   > choice open, prefer one the spec, its ADRs or the existing code
   > imply. Answer every question under `## Plan questions` in the spec gate
   > record in the task it affects (none if the section is missing). Copy the
   > spec's `- **Frozen:**` bullet (with the `- `) into the plan header,
   > adding any test or eval file whose full content the plan writes and
   > that a success criterion depends on. A value starting with `none`
   > freezes nothing, even with backticked paths after it; to freeze files,
   > replace `none` with the backticked list. Add a
   > `**Depends on:**` line under each task's `**Files:**` block: `none`, or
   > the earlier tasks whose results it uses (`Task 1, Task 3`); a task whose
   > only link to earlier tasks is shared files gets `none`. Do not write a
   > new plan over an existing one; the plan gate's own fixes to it are
   > expected. A check only the user can do goes under a closing
   > `## Your checks` section, never in a task.
   >
   > Then run the `agent-kit:plan-gate` skill on the plan, steps 1–6 only (do
   > not run step 7 and do not ask anything). Do not commit and do not offer
   > an execution choice. Return exactly three lines: `Plan: <repo-relative
   > path>`, `Verdict: pass | pass-with-decisions | fail`, and `Record:
   > <repo-relative path of the plan gate record>` (`Record: none` when the
   > gate stopped at `P4-spec-gated` and wrote no record).

   All placeholders are absolute paths inside the feature worktree from
   step 2 (never the main checkout); `<spec gate record>` is
   `docs/superpowers/gates/<spec file name>`.
   Check the result: the plan file exists in that worktree, its `**Spec:**`
   line names the spec, and the reported verdict matches the record's
   `Verdict` line (for `Record: none`: no record was written). Before the
   first dispatch with an existing plan, copy it and its record (if any) to
   the scratchpad. On a failed check, delete what the subagent created,
   restore those copies, and dispatch once more with the same prompt; a
   second failure is debugged with `superpowers:systematic-debugging`, not a
   stop rule.
   **Plan gate:** `/ship` acts on the reported verdict, reading the
   Plan-introduced decisions and Open items from the record file, and makes
   every commit itself. On `pass`, set the plan's Status to `approved`,
   commit the plan and its record
   (`docs/superpowers/gates/plans/<plan file name>`), and continue. On
   `fail`, commit the plan and its record (the plan only, if the gate
   stopped at `P4-spec-gated`), then the plan-gate stop rule fires. On
   `pass-with-decisions`:
   (3a) Read the record's `## Plan-introduced decisions`. A decision is
   **irreversible** when carrying it out would delete, overwrite or migrate
   data not regenerable from the repo (user files, databases, remote state),
   rewrite published git history, or change something outside the
   repository that reverting the PR cannot undo (an external service, a
   published package, another repo); when unsure, treat it as irreversible.
   If any decision is irreversible, add
   `- **Stopped on irreversible:** <today>` below the record's `Verdict`
   line (it changes no hash), commit the plan and its record if they
   changed, then the plan-gate stop rule fires.
   (3b) Otherwise add, below the record's `Verdict` line,
   `- **Decisions approved:** <today>` and then
   `- **Approved by:** /ship (auto)`, and set the plan's Status to
   `approved` (neither changes a hash).
   (3c) For each approved decision that hits a MUST trigger of the
   decision-log playbook (the trigger list in the repo's decisions README,
   else <!-- full-only -->the decision-log playbook path from the kit map<!-- /full-only --><!-- lite-only (agent-kit-lite only; agent-kit ignores this block) `${CLAUDE_PLUGIN_ROOT}/conventions/decision-log.md` -->), write its ADR file and its decisions README row now. Do not edit
   the plan: any plan edit changes its hash and makes the record stale. A
   repo with no ADR folder and no trigger list skips this.
   (3d) Write a `Ruling:` ledger line naming the record and the number of
   decisions approved.
   (3e) Commit the plan, its record and any ADRs from (3c), and continue to
   step 4.
4. **Implement.**
   <!-- full-only -->
   `spec-lint.py --verify-record <plan>` on the plan from
   step 3 must print `ok:`; otherwise return to step 3. Then run
   `python "${CLAUDE_PLUGIN_ROOT}/scripts/parallel-plan.py" waves <plan>`.
   If it exits non-zero, write a `Ruling:` ledger line with its messages and
   implement with `superpowers:subagent-driven-development` (SDD); this is
   not a stop rule, because the plan still runs one task at a time. If every
   wave has one task, use SDD too. Otherwise use `agent-kit:parallel-tasks`
   with `<plan>` as its argument (under `/ship` its inline paths use SDD's
   task loop).
   <!-- /full-only -->
   <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
   The Gate record check on the plan from step 3 must report `ok:`; otherwise
   return to step 3. Implement with `superpowers:subagent-driven-development`
   (SDD), one task at a time in plan order (agent-kit-lite has no parallel
   task runner).
   -->
   An SDD stop reason that is not a `/ship` stop rule is settled
   with a `Ruling:` ledger line; a ruling on an irreversible, destructive or
   security-sensitive action declines the action and records why, unless
   the spec requires it. A task-review or final-review finding that needs a
   scope, product or behaviour decision the spec does not settle is never
   settled by a ruling: it is a stop rule, as in step 6. SDD's closing
   `superpowers:finishing-a-development-branch` is not run: step 11 does the
   clean-up. The plan's review checkpoints are progress notes, not pauses.
   When the final review returns, write a `Reviewed: <HEAD_SHA>` ledger line.
   After each task SDD marks complete, the main session runs the full test
   suite and lint from `CLAUDE.md` with quiet output and confirms the task's
   commit is on the branch; a red suite is debugged and fixed in the main
   session with `superpowers:systematic-debugging` (not by resuming the
   implementer) before the next task. Pass each implementer and task
   reviewer this global constraint, with <list> the plan's `**Frozen:**`
   paths (skip it when the plan has none): "Files under Frozen (`<list>`)
   that exist are read-only. One that does not exist yet is created once,
   exactly as the plan gives it, and never changed after that commit. Report
   any other needed change as a blocker." A failing test or an unclear
   instruction is debugged with `superpowers:systematic-debugging`, not
   escalated. Before every commit run the full test suite and lint; commit
   per task. Before the first
   Docker command, follow "Docker hygiene" in the engineering-practices
   playbook <!-- full-only -->(kit map)<!-- /full-only --><!-- lite-only (agent-kit-lite only; agent-kit ignores this block) (`${CLAUDE_PLUGIN_ROOT}/conventions/engineering-practices.md`) -->, with `<slug>` as the task name.
5. **CI.** Run the frozen check and `eval` rows (`references/eval-rows.md`,
   steps 5 to 9), then `git push -u origin feat/<slug>`. Find the run for the pushed commit:
   `gh run list --commit $(git rev-parse HEAD) --json databaseId,status,conclusion`
   (retry every 15 s until it appears), then `gh run watch <id> --exit-status`.
   On red: `gh run view <id> --log-failed`, use `superpowers:systematic-debugging`,
   fix, commit, run the frozen check and evals, push, count one attempt.
6. **Review.** If this session did not get, in step 4 of this run,
   the report of that step's final whole-branch review
   (SDD's<!-- full-only --> or `parallel-tasks`'<!-- /full-only -->), as on a resumed run, first
   use `superpowers:requesting-code-review` on `origin/main..HEAD`, then
   `superpowers:receiving-code-review`, fix every finding you can verify, and
   write a `Reviewed: <HEAD_SHA>` ledger line. Then, on every run, run the `agent-kit:review` skill with base
   `origin/main`, the spec and the plan. Fix every `hard` standards finding
   and every spec finding of kind (a) or (c) you can verify; remove scope
   creep (b) unless removing it breaks a requirement. Fix a `judgement`
   finding when the fix is small and clearly better; keep the rest for the PR
   body and the report. A `frozen: changed` finding is not fixed here: it is
   the frozen stop rule. Commit, re-run the full test suite and lint. Then,
   once per run, the delta check: `<reviewed-sha>` is the `HEAD_SHA` on the last
   `Reviewed:` ledger line. If `git diff --name-only <reviewed-sha>..HEAD` has no path left
   once process files and generated paths (per `agent-kit:review`) are
   dropped, skip it: `Delta review: skipped (no code changed after the final
   review)`. Else use `superpowers:requesting-code-review` from
   `<reviewed-sha>` to `HEAD`, with the spec and plan, the dropped paths
   marked not to review, then `superpowers:receiving-code-review`; fix the
   Critical and Important findings you can verify; the rest go to the PR
   body and report. Its fixes are not reviewed again. Either way: commit, re-run the
   full test suite and lint, run the frozen check, push. A finding from any of these reviews that needs a
   scope, product or behaviour decision the spec does not settle is a stop
   rule.
7. **PR.** First run the `agent-kit:capture-learnings` skill with the
   argument `--auto`. If it made a commit, run the full test suite and lint
   from `CLAUDE.md`, then run the frozen check and `git push`. The PR title
   is the spec's **title**: the first line outside code fences that starts
   with `# `, with the `# ` prefix and trailing whitespace removed (backticks
   and punctuation kept). Run, with the Bash tool (not PowerShell),
   `gh pr create --title '<title>' --body-file <file>`, with the title
   written out literally inside single quotes and each `'` in it written as
   `'\''` (no command substitution). Write the body by
   `${CLAUDE_PLUGIN_ROOT}/references/pr-body.md`: its shared parts and its
   `/ship` list. Then compare `gh pr view --json title` with the title; on a
   mismatch run `gh pr edit --title '<title>'` (same quoting) once and
   compare again. A title that still differs is a stop rule.
**Steps 8 to 12** (Green CI, Merge, Verify main, Cleanup, Report): once step 7
is done, read `${CLAUDE_PLUGIN_ROOT}/references/ship-finish.md` and follow it.
