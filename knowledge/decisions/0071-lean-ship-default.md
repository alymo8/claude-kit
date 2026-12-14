# ADR 0071: `/ship` defaults to a lean flow and the workspace rules are cut to their essentials

- **Status:** accepted; amended by 0074 ([ADR 0074](0074-opt-in-spec-review.md): spec and plan gates outside `/ship` become opt-in)
- **Date:** 2026-12-10

## Context

The harness had grown to about 57,600 words of Markdown. `/ship` alone ran
spec and plan gates, a subagent per plan task, a two-axis review, a delta
check and capture-learnings. `rules.md` (about 1,300 words) was injected into
every session. With current models, we wanted to know which parts still earn
their cost. The harness bench in
[`bench/harness/`](../../bench/harness/RESULTS.md) ran 9 harness variants
headless on 11 synthetic tasks, each with a spec and hidden acceptance tests.
It scored them as 50% hidden-test quality, 25% cost and 25% wall time, over
110 valid runs with repeats.

## Decision

- **`/ship` is the lean flow.** It asks nothing. Steps: worktree, build
  test-first in one session (the spec is the plan), one fresh-context
  review, PR, green CI, squash-merge, verify `origin/main`, clean up. It
  stops on three cases: red tests after 3 fixes, a finding that needs a
  product decision, or a refused merge.
- **The gated pipeline stays opt-in** as `/ship --full`
  (`references/ship-full.md`, the former `commands/ship.md` unchanged).
  `/parallel`'s release still uses it.
- **`rules.md` keeps only what changes behaviour:**
  - decisions and criteria;
  - spec and plan gates outside `/ship`;
  - the worktree, Auto-fix and clean-up rules;
  - `/ship` approval;
  - the coordinating-sessions section.
  The rest lives in the playbooks the kit map points to.
- **Rejected: the light-gates variant** (gates capped at one round, no
  two-axis review). It cost the same as the base and made the run stop for
  the user more often.
- **Rejected: Agent Teams in `/ship` for now.** In headless runs the teams
  variant never created a team. It fell back to background subagents, which
  were no better than the lean flow.
- **Not applied: dropping five session hooks**
  (`worktree_audit`, `lean_context_inject`, `handoff_inject`,
  `followups_due`, `handoff_snapshot`). The measured slim-rules variant
  removed them, but they serve multi-session flows the bench cannot
  exercise.

## Consequences

- Every variant, the base included, landed every task with 100% hidden-test
  quality, so the bench cannot show what the gates add. It shows what they
  cost: the base `/ship` used a median $8.92 and 29.6 minutes a task,
  against $1.10 and 3.8 minutes for slim rules plus lean `/ship`.
- A plain prompt with no kit scored highest of all ($0.68, 2.3 minutes).
  The kit's remaining value is in what the bench does not measure:
  - worktree and clean-up discipline;
  - the review subagent;
  - the user's design loop with the gates outside `/ship`.
- `/ship` no longer writes gate records, ADRs or learnings. Use
  `/ship --full`, or the gates and `agent-kit:capture-learnings` by hand,
  when a change needs them.
- Amends [ADR 0018](0018-ship-many-headless-children.md) (children run the
  lean flow), [ADR 0036](0036-ship-auto-approves-plan-decisions.md) and
  [ADR 0067](0067-lean-ship-per-plan-task.md) (both now describe
  `/ship --full`). All three stay accepted.
