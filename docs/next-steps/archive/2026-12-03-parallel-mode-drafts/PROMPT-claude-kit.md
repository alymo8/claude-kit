# Hand-off prompt: adopt parallel mode in claude-kit

Paste everything inside the block into a new Claude Code session at the claude-kit repo root.

```
Goal: make "parallel mode" the kit's default way of building. One coordinator session (the Agent
Teams lead, the only session I talk to) plans, decides engineering questions, reviews and merges.
2–3 worker teammates each build one lane in their own worktree and files. Workers never ask me
anything; only business questions reach me, batched by the coordinator. State lives in markdown
STATUS files. The kit's rules must push me toward this way of building instead of my old
one-session, step-by-step habit.

Use ready-made pieces, not new orchestration code. Use Claude Code Agent Teams, subagent
definitions as teammate roles, the TaskCompleted hook as the done gate, permissions.deny for
"never push to main", and the kit's existing skills (parallel-tasks, /ship-many, spec-gate,
plan-gate, handoff, capture-learnings, review). Do not port any launcher or watchdog scripts.

Read first, in this order:
1. docs/next-steps/README.md
2. docs/next-steps/parallel-agents-learnings.md (learnings, sources, ready-made items, mindset)
3. docs/next-steps/parallel-mode-setup/* (drafts: CLAUDE-parallel-mode.md, LANES.md, DB_LOCK.md,
   STATUS-template.md, DECISIONS.md, settings-and-roles.md)
4. This repo's AGENTS.md, plugin/rules.md, plugin/conventions/, knowledge/kit-dev-gotchas.md and the
   ADRs under knowledge/decisions/ that touch /ship, worktrees and parallel-tasks.

Then:
A. Brainstorm and write a spec (spec-gate) for where each draft belongs in the kit. My expectation,
   which you may change if the kit's conventions say otherwise:
   - a convention playbook, e.g. plugin/conventions/parallel-mode.md, from CLAUDE-parallel-mode.md;
   - a short pointer in plugin/rules.md that makes parallel mode the default for builds with two or
     more independent parts, with the "methodology coach" behaviour;
   - templates under plugin/templates/coordination/ (LANES, DB_LOCK, STATUS, DECISIONS) that a
     project repo copies into docs/coordination/;
   - subagent role files (lane-worker, test-worker, design-worker);
   - a documented settings snippet (env var, deny rules, TaskCompleted hook) in docs/setup.md;
   - an ADR recording the decision and how it relates to /ship, /ship-many and parallel-tasks
     (which existing rules it changes, e.g. the one-feature-one-worktree pre-flight).
B. Resolve the conflicts with the current rules explicitly in the spec. The current rules assume
   one session, one feature worktree, and /ship auto-merging. Say what stays (solo mode for small
   changes) and what changes.
C. Before relying on them, verify the open points marked "verify" in settings-and-roles.md, in a
   throwaway repo, not this one:
   - teammates kept to an absolute worktree path;
   - the TaskCompleted payload fields and the folder the hook runs in;
   - which shell runs hooks on Windows;
   - the accepted teammateMode values.
   Write the results into the spec. If teammates can't be kept to a worktree, use the fallback (one
   checkout, strict file ownership, only the coordinator commits).
D. Plan (plan-gate), then build on a feature branch per the kit's own flow (pre-flight, worktree,
   tests, ruff, build-lite, /ship). Ask me before you change my user-level settings
   (~/.claude/settings.json).

Rules:
- This repo is public. No private repo names, no people's names from the reference project, no
  machine usernames. Use <repo-root> and %USERPROFILE%.
- Keep every source link from the learnings doc next to the rule it supports.
- Keep the templates short: the reference project's lanes file grew to 1,673 lines, and that is
  the failure to avoid.
- Engineering choices are yours. Bring me only real business or scope decisions, one at a time,
  with options and a recommendation.

Done when:
- A project repo using the kit can say "parallel mode for <goal>". The coordinator then writes the
  spec, plan and LANES.md, creates the worktrees, spawns 2–3 teammates with the role files, merges
  verified commits into an integration branch, keeps DECISIONS.md, and gives me one "Waiting on
  you" block.
- The kit's rules nudge me back when I start dictating steps or code.
- Tests and lint pass, lite/ is rebuilt, and the ADR is written.
- docs/next-steps/README.md is updated with what shipped and what is left.
```
