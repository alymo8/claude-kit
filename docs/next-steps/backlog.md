# Backlog

Ordered next steps for the kit. Each entry links the note it came from.
Pick the top open entry as the next spec. Status: idea, not started,
in progress, done (with PR or ADR).

v4 ([ADR 0074](../../knowledge/decisions/0074-portable-thin-kit.md)) removed
the gates, the follow-up ledger and the playbooks several entries below build
on; read those entries as history, and restore a piece from `v3.1.1` only
when a measured need appears.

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

- **Status:** done for UI changes (ADR 0082,
  [spec](../superpowers/specs/2026-12-29-ui-versions.md)): `ship` builds two
  or three versions and the user picks from one evidence page. Versions of
  anything other than a UI change are not started
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
- Brainstorming offers an "explore" mode: build 2–3 versions of one feature
  (especially UI) behind the same checks, compare on evidence, keep one.
  The user picks after seeing them, not up front.

## 4. Goal layer for 10x work

- **Status:** first slice shipped: parallel mode (#93, ADR 0065, v2.2.0;
  [spec](../superpowers/specs/2026-12-04-parallel-mode-design.md),
  [pilot note](learning/2026-12-04-parallel-mode-pilot.md)); the rest not
  started. Decided 2026-12-05: pilot first. The pilot ran 2026-12-06: the
  first real `/parallel` run in a private project repo (2 lanes, 6 merges,
  5.9 merges per owner hour, lanes kept to their files) missed row 7 on
  asks and red checks, fixed forward in #101
  (follow-up, ledger removed in v4).
  The harness bench (`bench/harness/RESULTS.md`, 2026-12-10) measured
  single-spec `/ship` only: Agent Teams never start in headless runs, so
  it says nothing about `/parallel`. Goal layer design is next (decided
  2026-12-10). `/parallel` now runs child `/ship` sessions on lean
  `/ship`, each merging its own spec, and splits goal text into specs with
  one approval (v3.1.0, ADR 0073; Agent Teams lanes retired)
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

- **Status:** build shipped in its own private repo; the manual two-week
  run starts 2026-12-21 (its prerequisites shipped in the product repo).
  No longer a `/parallel` pilot candidate: what is left is manual
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
- Repo + landing page + brief → ICP, positioning, channel plan with metrics
  and decision dates, first assets; a manual run for one product app, then
  automation through connectors for what worked.

## 8. Parallel mode (`/parallel`)

- **Status:** done (#93, ADR 0065, v2.2.0); coordinator rule ADR 0066;
  row 7 checked after the first `/parallel` run
  (follow-up, ledger removed in v4).
  Reworked in v3.1.0 (ADR 0073): `/parallel` now runs child `/ship`
  sessions on lean `/ship`, each to its own squash-merge on `main`, in
  waves of file-disjoint specs; the lanes below are retired
- **From:** [Ambition is the bottleneck](learning/2026-12-03-ambition-is-the-bottleneck.md)
  (entry 4) and a hand-run pilot on a private project repo (2026-12-03 to
  2026-12-04)
- First slice of the goal layer (entry 4): one coordinator session plus 2–3
  Agent Teams lanes, one worktree per lane, split by files touched; the
  coordinator merges into a goal branch and releases it to `main` the
  `/ship` way, and brings the user only business questions, irreversible
  choices and hard stops.

## 9. Bring lean `/ship` under its cost targets

- **Status:** done (ADR 0067, v2.3.0); rows 9 and 10 checked after merge
- **From:** lean `/ship` follow-up, ledger removed in v4
  (ADR 0037)
- The lean orchestrator missed its criterion: median `/ship` total 5.6M
  cost-weighted tokens against a target of at most 70% of the 4.5M
  baseline, and two runs peaked above 250k main context. Keep the lean
  design and bring both under target in a follow-up spec.

## 10. Context nudge: a separate sentence for Claude (harness audit F5)

- **Status:** done (#95)
- **From:** harness audit of 2026-12-04 against Opus 5.5 (the report,
  `docs/audit/harness-audit.md`, is kept out of git); its F2 shipped in #88
- `context_nudge.py` sent the user's sentence (token count, "every turn
  now re-sends all of it", run `/handoff` and `/clear`) to Claude as well.
  Claude cannot run `/clear`, and the count may make it cut a step short.
  Claude now gets its own sentence: the user has been told; finish the
  current step normally. The threshold and the user's text stay as they
  are (measured win in `plugin/conventions/session-hygiene.md`).

## 11. Tell `/ship-many` children their time limit (harness audit F1)

- **Status:** done (v3.1.0, ADR 0073): `ship-child.py` states the limit
  with `--append-system-prompt`, and a timed-out attempt is not resumed
- **From:** harness audit of 2026-12-04, F1
- `ship-child.py` kills a child after 2 hours without telling it, so it
  never writes a handoff and a timed-out run is not resumed. State the
  limit with `--append-system-prompt`; keep the 2-hour value. Measure
  attempt durations and the timeout share first, from the status file.
- The text must stay true on a resume: `--resume` replays the first
  system prompt as recorded (see `knowledge/kit-dev-gotchas.md`).

## 12. Resume a child's own session (harness audit F4)

- **Status:** not started. Since v3.1.0 the resume decision reads lean
  `/ship`'s stop marker (`.claude/ship-stop/<slug>.md`) in place of the
  handoff check, and the cold rerun continues the child's branch
- **From:** harness audit of 2026-12-04, F4
- The one resume starts a cold `/ship` run. Try `claude -p --resume
  <session_id>` (the ID is in the status file's `result` since #88), with
  the cold run as the fallback. A resumed run's cost already includes the
  first attempt, so the status must not add the two.

## 13. Effort sweep for `/ship-many` children (harness audit F3)

- **Status:** not started; waits until entry 9 merges, so each saving can
  be attributed
- **From:** harness audit of 2026-12-04, F3
- Children inherit the interactive session's model and effort, and Opus
  5.5's effort levels do not map onto Opus 5's. Run the same specs at
  `low`, `medium`, `high` and the inherited level; compare cost per
  merged PR (status `result`, `token-report.py --ship`), attempts,
  timeouts and review findings, then pin a level with `--effort` if one
  wins. Every run is a billed `/ship`.
