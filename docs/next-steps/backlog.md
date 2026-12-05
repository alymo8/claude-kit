# Backlog

Ordered next steps for the kit. Each entry links the note it came from.
Pick the top open entry as the next spec. Status: idea, not started,
in progress, done (with PR or ADR).

## 1. Executable checks and behaviour evals (spec #2)

- **Status:** done (#86, ADR 0062, v1.6.0); criterion 9 checked after merge
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
- Success criteria become a six-column table with check type, command,
  pass threshold and before/after merge; the plan writes checks first and
  shows them failing; evals are frozen; specs that change a skill, command
  or hook need a `claude plugin eval` of the core behaviour, run by `/ship`
  before every push, with no skip path.
- **After it ships:** check criterion 9 over the next 3 specs with an eval.

## 2. Follow-up ledger and decision inbox (spec #1)

- **Status:** done (#91, ADR 0064, v2.1.0); row 6 checked after merge
  (2026-12-05, kept)
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
- Every `after merge` row lands in a ledger with its trigger. When it fires,
  the kit collects the evidence and asks one decision: keep / fix forward /
  simplify (never revert). The session-start hook surfaces what is due.
- Replaces "first live run pending" notes in auto-memory. First entry: the
  lean `/ship` orchestrator, whose eval missed its criterion.

## 3. Variants from brainstorming (spec #4)

- **Status:** not started
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
- Brainstorming offers an "explore" mode: build 2–3 versions of one feature
  (especially UI) behind the same checks, compare on evidence, keep one.
  The user picks after seeing them, not up front.

## 4. Goal layer for 10x work

- **Status:** first slice built: parallel mode
  ([spec](../superpowers/specs/2026-12-04-parallel-mode-design.md),
  [pilot note](learning/2026-12-04-parallel-mode-pilot.md)); the rest not
  started
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
- Goals above specs (`docs/goals/<goal>.md`), a product-level check suite,
  an orchestrator that turns a goal into a graph of specs and ships them,
  gates scaled to risk, and a decision inbox for the user.
- Candidate pilot: the marketing machine (entry 7).
- First slice: parallel mode (entry 8).

## 5. Divide by 30 in brainstorming

- **Status:** idea
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
- Ask what the work would look like at a 30th of the estimate, then sort
  the obstacles into real constraint / assumed constraint / missing
  verification.

## 6. IMPOSSIBLE.md

- **Status:** idea
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
- A per-project list of things that look out of reach, revisited when tools
  or models change.

## 7. Marketing machine pilot

- **Status:** spec approved in its own private repo; `/ship` next there
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
- Repo + landing page + brief → ICP, positioning, channel plan with metrics
  and decision dates, first assets; a manual run for one product app, then
  automation through connectors for what worked.

## 8. Parallel mode (`/parallel`)

- **Status:** in progress: spec approved and gated 2026-12-04
  (`docs/superpowers/specs/2026-12-04-parallel-mode-design.md`, on branch
  `feat/parallel-mode`); `/ship` next
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
  (entry 4) and a hand-run pilot on a private project repo (2026-12-03 to
  2026-12-04)
- First slice of the goal layer (entry 4): one coordinator session plus 2–3
  Agent Teams lanes, one worktree per lane, split by files touched; the
  coordinator merges into a goal branch and releases it to `main` the
  `/ship` way, and brings the user only business questions, irreversible
  choices and hard stops.

## 9. Bring lean `/ship` under its cost targets

- **Status:** in progress: spec approved and gated 2026-12-05
  (`docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md`); `/ship` running
- **From:** [lean `/ship` follow-up](../superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md)
  (ADR 0037)
- The lean orchestrator missed its criterion: median `/ship` total 5.6M
  cost-weighted tokens against a target of at most 70% of the 4.5M
  baseline, and two runs peaked above 250k main context. Keep the lean
  design and bring both under target in a follow-up spec.
