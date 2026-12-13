# /ship: step 3's plan subagents

Part of `references/ship-full.md` (`/ship --full`), which reads this file at step 3 when there is no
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
  > `<plan>`. Run the `agent-kit-lite:plan-gate` skill on the plan, steps 1 to 6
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
