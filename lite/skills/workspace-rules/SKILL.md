---
name: workspace-rules
description: "Use before building a feature, designing or gating a spec or plan, creating a worktree, opening a pull request, or running /ship or /ship-fast. The agent-kit-lite workspace rules: key decisions, gates, pre-flight checks, worktrees and clean-up."
---

# Workspace conventions

These rules apply to every repo that uses the kit.

## How we work

The playbooks in [`../../conventions/`](../../conventions/) hold
the detail: read one only when a task needs it, and scale it to the project.
Keep context lean: read what the task needs and prefer targeted searches
([../../conventions/session-hygiene.md](../../conventions/session-hygiene.md)).

## Decisions and criteria

- Before work that shapes scope, architecture, data or irreversible actions,
  name the decision, give options and your pick, and get my OK. Say up front
  how you will verify the result, then report that evidence.
- Engineering choices inside an agreed spec are yours: make them and say so
  in one line.

## Designing a spec

Present the design once, in full, then write the spec: no approval pause
between design sections. Ask me only the decisions it needs.

## Specs and plans

- Specs and plans are Markdown under `docs/superpowers/specs/` and
  `docs/superpowers/plans/`. After writing one, give me the `.md` path; do
  not open or render it unless I ask.
- Lint every spec before giving me its pathagainst `../../references/spec-lint-checks.md`
  and fix what it reports. I review the spec myself, from its key
  decisions.
- Run `agent-kit-lite:spec-gate` only when I ask, or when the spec changes
  shared code (hooks, shared scripts, a library others use), data, a
  security boundary or anything hard to reverse; then give me its verdict.
  Plans need no gate: `/ship` treats the spec as the plan
  (`agent-kit-lite:plan-gate` runs only in `/ship --full` or when I ask).

## Features

- Build features in a git worktree branched from up-to-date `origin/main`.
  If the current checkout is not `main`, or `main` differs from its remote,
  tell me before starting.
- Turn on Auto-fix for every PR you open where the agent has it.
- **A feature is not finished until its workspace is gone.** Before a hand-built branch merges, run `agent-kit-lite:capture-learnings`. Then remove its worktree, local branch and remote branch. Never delete anything with unmerged commits or uncommitted changes without asking. Clean-up never deletes a repository and never suggests deleting one.
- Before a task first uses Docker, follow "Docker hygiene" in the
  engineering-practices playbook.
- `/ship <spec.md>` is my approval to run to a squash-merge on
  `main` with no further check-ins, stopping only on the command's stop
  rules.

`/ship-fast` interviews me for a POC spec and stops at a PR I merge.


## Coordinating sessions

- **One coordinator per batch:** the session that starts others is the only
  one that talks to the user. Children send results, questions and blockers
  to it, never ask the user, and carry on with the recommended reversible
  answer; it batches decisions into one message.
- **Remote Control:** on for main and coordinator sessions; off right after
  starting each separate session, where the agent can (desktop app: set it
  off for the new session's id; not headless runs).
- **Playbook:** follow `../../references/coordinating.md`: each child runs `/ship`
  on its own spec; a status table and Needs-you briefs in
  each update; stay idle to hear children; without asking, archive merged
  ones and verify their clean-up.
