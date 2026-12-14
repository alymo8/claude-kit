# Spec-driven development

Work flows from an idea to shipped code through explicit, reviewable stages:
**brainstorm → spec → plan → build.** Thinking is done — and written down — *before*
code, so the hard choices are made deliberately rather than improvised at the
keyboard. The [knowledge layer](knowledge-layer.md) feeds this flow, and the
[decision log](decision-log.md) captures the choices it locks in.

## The stages

1. **Brainstorm.** Explore intent, requirements, and design options before
   committing to an approach. Surface the real problem and the alternatives; land on
   a direction. (Use the `superpowers:brainstorming` skill for creative/feature
   work.)

2. **Spec.** Write a design document that captures *what* is being built and *why*:
   purpose, scope (explicitly including **out of scope**), structure, the decisions
   made during brainstorming, and success criteria. The spec is the contract the
   build is reviewed against.
3. **Plan.** Break the spec into an ordered, checkable implementation plan — the
   concrete steps, in sequence, with review checkpoints. (Use
   `superpowers:writing-plans`.) The plan file must be **self-contained** — see
   [Self-contained plans](#self-contained-plans) below.
4. **Build.** Execute the plan test-first (see [engineering
   practices](engineering-practices.md)), checking off steps and updating the spec
   or adding an ADR if reality diverges from the plan.

For small work these stages compress — a couple of paragraphs of brainstorm notes
and a short spec may be enough — but the *order* holds: decide before you build.

## Where documents live

```
<repo>/
  docs/
    superpowers/
      specs/   # design specs (the "what & why")
      plans/   # implementation plans (the "how & in what order")
      gates/   # spec gate records (verdict + spec hash)
```

The `docs/superpowers/` prefix is where the `superpowers:brainstorming` and
`superpowers:writing-plans` skills write by default<!-- full-only -->, and where the shared spec renderer looks<!-- /full-only -->; keeping the convention identical to the tooling means nothing has
to be moved or configured.

- **Specs and plans are dated:** `YYYY-MM-DD-<slug>.md`.
- A spec (and a plan) carries a **Status** and a **Date**, and a spec names its
  scope and success criteria explicitly. Status is one of:
  `draft` → `approved` → `implemented`, or `superseded`. When the work a plan
  describes merges, set the spec and plan to `implemented` in the same PR. When a
  later spec replaces one, mark the old spec `superseded` and link its successor.
<!-- full-only -->
- `docs/superpowers/README.md` is a **generated index** of specs and plans (date,
  title, status). The kit's spec-index hook regenerates it after every spec/plan
  edit and at every stop; do not edit it by hand.
<!-- /full-only -->
- Significant decisions that emerge during spec or plan work are promoted to
  **ADRs** — the spec explains and the ADR locks in.

## Spec anatomy

A good spec answers, in roughly this order:

- **Purpose** — why this work exists.
- **Scope** — what is in, and (just as important) what is deliberately **out**.
- **Structure / design** — the shape of the solution.
- **Decisions** — the choices made and the alternatives rejected, with reasons.
- **Success criteria** — how we will know it is done and correct. From
  2026-12-04, one table with the header
  `| # | Criterion | Check | Command | Pass | When |`; see
  [Executable checks](#executable-checks).
- **Frozen** (optional) — see [Frozen files](#frozen-files).

## Spec gate

Every spec is linted before review. The full spec gate (`agent-kit:spec-gate`)
runs when the user asks for it, when a spec changes shared code, hooks, data,
a security boundary or anything hard to reverse, and in `/ship --full`
([ADR 0074](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0074-opt-in-spec-review.md)).
The gate lints the spec <!-- full-only -->with `plugin/scripts/spec-lint.py`<!-- /full-only --><!-- lite-only (agent-kit-lite only; agent-kit ignores this block) against its lint checklist -->, then runs up to
three discovery rounds of a fresh-context reviewer that tries to plan the
work from the spec alone. A finding is `[blocking]` only in one of six
classes (wrong-build, contradiction, false-claim, uncheckable, open-what,
too-large); a "how" question the plan can settle is a `[plan]` finding, which
is not fixed in the spec but listed under `## Plan questions` in the gate
record for the plan to answer. When the last discovery round's blocking
findings were fixed, up to two verification rounds check only those fixes
and the diff they made. The user then confirms a short verdict and the key
decisions rather than reading the whole spec
([ADR 0015](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0015-spec-gate-replaces-full-read.md),
[ADR 0020](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0020-gates-end-with-verification.md)).

The linter requires, outside code blocks:

- `- **Status:**` and `- **Date:** YYYY-MM-DD` bullets.
- `## Purpose`, `## Scope`, `## Design` (or `## Structure`), `## Decisions`
  and `## Success criteria` sections.
- An `**Out:**` list (or `**Out (later specs):**`) inside Scope, or an
  `## Out of scope` section.
- No TBD, TODO or FIXME (upper case) or "as discussed" placeholders, and no
  empty sections.
- A way to verify each success criterion (a command, test, output or manual
  check).
- Every backticked repo path in Scope's In list (the files the spec changes)
  exists, or is marked `(new)` where introduced.

The gate writes `docs/superpowers/gates/<spec file name>` with the verdict and
the spec's hash (Status line excluded). When the record is missing, failed or
stale, `/ship` runs the gate itself, and stops if the gate fails.

## Plan gate

The plan gate (`agent-kit:plan-gate`) runs in `/ship --full` and when the
user asks for it; lean `/ship` treats the spec as the plan.
The gate lints the plan <!-- full-only -->with `plugin/scripts/spec-lint.py` (plan rules apply to files in a `plans` folder)<!-- /full-only --><!-- lite-only (agent-kit-lite only; agent-kit ignores this block) against its lint checklist (plan rules apply to files in a `plans` folder) -->,
then runs up to three discovery
rounds of a fresh-context reviewer that maps every spec item to a task, tries
to execute each task cold, checks task order and code claims, and checks
that the plan answers the spec gate record's Plan questions
([ADR 0016](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0016-plan-gate-signs-off-on-new-decisions-only.md)).
When the last discovery round's blocking findings were fixed, up to two
verification rounds check only those fixes
([ADR 0020](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0020-gates-end-with-verification.md)).

The linter requires, outside code blocks:

- `- **Status:**` and `- **Date:** YYYY-MM-DD` bullets.
- `**Goal:**` and `**Spec:**` lines before the first task; `**Spec:**` holds
  one backticked path to a spec with a passing spec gate record.
- `### Task N:` headings numbered 1, 2, 3 in order.
- In each task: a `**Files:**` line; a step that runs a command (`Run:` with
  a backticked command, or a command fence) and states its output (a later
  `Expected:`, or `→ result` on the `Run:` line); and a commit (a step whose
  bullet line says "commit", or a `git commit` command). A task whose Files
  line says `none` needs no commit.
- No TBD, TODO or FIXME (upper case) or "as discussed" placeholders, and no
  empty sections.
- Every `- Modify:` path exists, or a `- Create:` or `- Test:` bullet of the
  same or an earlier task names it. Paths inside parentheses are notes and
  are not checked.

There are three verdicts. `pass`: the plan goes straight to execution and
the user sees one line. `pass-with-decisions`: the plan makes choices the
spec did not settle, and the user approves that list in one line. `fail`:
the open items go to the user as questions. The gate writes
`docs/superpowers/gates/plans/<plan file name>` with both the plan's hash
(Status line and checkbox ticks excluded) and its spec's hash, so editing
either makes the record stale. Under `/ship`, `/ship` approves a
`pass-with-decisions` itself unless a decision is irreversible, and a `fail`
stops the run.

## Executable checks

For specs dated 2026-12-04 or later, `## Success criteria` is one table
(prose may come before or after it), and the linter's `L7-table` rule checks
it ([ADR 0062](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0062-executable-criteria-and-behaviour-evals.md)):

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|

- **#**: 1, 2, 3 in order; plans and reviews cite criteria by it.
- **Check**: `test` (a unit or integration test), `eval` (a
  `claude plugin eval` case: the behaviour of a skill, command or hook),
  `measure` (a number from a command against a threshold), `ui` (a browser
  test, screenshot comparison, accessibility or performance budget),
  `judge` (an LLM grading against a rubric file named in Command) or
  `manual` (only a person can do it; with When `before merge` it becomes a
  bullet under the plan's `## Your checks`).
- **Command**: a backticked command, except for `manual`, which says what
  to open or do.
- **Pass**: an exit code, an expected output, or a number with a
  comparison; for `eval` always `all runs pass (threshold 1.0)`.
- **When**: `before merge`, or `after merge:` and its trigger
  (`after merge: after 3 /ship runs`, `after merge: on 2027-01-15`). Plans
  do not check `after merge` rows; `/ship` writes one ledger entry per row
  (Follow-up ledger).

**Checks first.** The plan's Task 1 creates every check the `before merge`
rows name that does not exist yet, runs them and states that they fail;
later tasks make them pass. The plan gate blocks a plan without this.

**Frozen by default.** The eval cases and test files a `before merge` row
runs go in the `- **Frozen:**` bullet, or `## Decisions` says why not. The
spec gate blocks an unfrozen eval case.

**When to use `eval`.** A spec that changes a skill, command or hook of a
plugin (`skills/**/SKILL.md`, `skills/**/*.md`, `commands/*.md` or
`hooks/**` under a folder holding `.claude-plugin/plugin.json`) has at least
one `before merge` `eval` row of the feature's core behaviour, or a
`## Decisions` entry starting `No eval:` with the reason (lint rule
`L10-eval-row`). Other criteria use the cheaper types.

## Behaviour evals

- Cases live in `<plugin root>/evals/<case>/`: `prompt.md` or `case.yaml`,
  plus `graders/` (or graders inside `case.yaml`). Run them with
  `claude plugin eval <plugin root>`.
- Each case runs 3 times and every run must pass (the tool's defaults). An
  eval that passes only sometimes is a failure to fix in the prompt or the
  eval.
- Anything touching GitHub runs against a local bare repository, with `gh`
  replaced by a stub on `PATH`.
- Always pass `--no-publish`: the report would otherwise be published to
  claude.ai, and transcripts can hold repository content.
- Evals cover a command's steps in parts, never a full end-to-end `/ship`.
- `/ship` runs every `before merge` `eval` row before each push it makes
  and stops when it cannot run one (`references/eval-rows.md` under the
  plugin root).

## Follow-up ledger

Every `after merge` row gets an entry: one file per row at
`docs/superpowers/followups/<spec-slug>-<row>.md`, written and committed by
`/ship` before it opens the pull request (format: `references/followups.md`
under the plugin root). A trigger is `on <YYYY-MM-DD>`, or `after <N> /ship
runs` optionally followed by a qualifier (`after 3 /ship runs of specs with a
before merge eval row`). Its clock starts at the commit that added the entry
on the default branch, and one `/ship` run is one plan file added under
`docs/superpowers/plans/` since then. A due entry gets one decision: keep, fix
forward or simplify. A merged feature is never reverted. Fix forward and
simplify close the entry and lead to a follow-up spec whose own `after merge`
rows enter the ledger when it ships.

<!-- full-only -->
A SessionStart hook lists the entries whose trigger has fired, and
`/follow-ups` gathers each one's evidence on the default branch's code in a
temporary worktree, records a `met`, `missed` or `not enough evidence`
verdict, re-arms an entry short of evidence, and asks the decision
(`plugin/scripts/followups.py`: `--due`, `--check`, `--rearm`; ADR 0064).
<!-- /full-only -->
<!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
In agent-kit-lite, `/ship` writes the entries and you review them by hand when
their trigger fires; the review command needs the full agent-kit plugin.
-->

## Frozen files

A spec or plan may carry, among its header bullets, a `- **Frozen:**` bullet
listing backticked repo-relative paths or globs: the acceptance tests, eval
harness or fixtures whose results decide "done". Once the spec or plan is
approved, implementers never edit those files to make them pass. A frozen
file that does not exist yet is created once, exactly as the plan gives it,
and never changed after. A needed change goes back to the user as a spec
decision. A value starting with `none` (any case) freezes nothing, whatever
follows it: ``- **Frozen:** none (`tests/x.py` is written by Task 1)`` freezes
no file.

<!-- full-only -->`plugin/scripts/frozen-check.py` enforces this before each push in `/ship` and `/ship-fast`.<!-- /full-only --><!-- lite-only (agent-kit-lite only; agent-kit ignores this block) `/ship` and `/ship-fast` check this before each push. -->
Only the main session writes a
`Frozen-change-approved: <path>` trailer, and only after the user approves
the change; implementers and subagents never write it (ADR 0042).

<!-- full-only -->
## Parallel plan tasks

A task may carry one `**Depends on:**` line under its `**Files:**` block:
`none`, or the earlier tasks whose results it uses (`Task 1, Task 3`). A task
without the line runs after every earlier task, so plans without these lines
run exactly as before. `plugin/scripts/parallel-plan.py waves` groups tasks
into waves: tasks in a wave share no file (from their Create, Modify and Test
bullets) and depend on no task in the same wave. Under `/ship`, a wave with
more than one task runs through `agent-kit:parallel-tasks`: one subagent and
git worktree per task, merged back in task order
([ADR 0017](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0017-parallel-plan-tasks.md)); every
other task under `/ship` runs through
`superpowers:subagent-driven-development`
([ADR 0037](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0037-lean-ship-orchestrator.md)). Under
`/ship`, a fresh subagent writes the plan and runs the plan gate on it, and
`/ship` acts on the verdict. The plan gate checks the line with rule
`P10-depends`.
<!-- /full-only -->
<!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
## Plan task order

A task may carry one `**Depends on:**` line under its `**Files:**` block: `none`, or the earlier tasks whose results it uses (`Task 1, Task 3`). The plan gate checks the line with rule `P10-depends`. In agent-kit-lite, `/ship` and `/ship-fast` run tasks one at a time, in plan order.
-->

## Fast path for POCs

`/ship-fast <spec.md>` is the ungated path for a proof of concept of about
an hour: it skips the spec and plan gates, writes a short task list instead
of a full plan, and ends at an open pull request with green CI for the user
to review and merge
([ADR 0021](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0021-ship-fast-skips-gates.md)). Given an
idea instead of a spec, `/ship-fast` first runs a short interview in which
the user decides the product
([ADR 0022](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0022-ship-fast-user-driven-spec.md)); the
user then reads the written spec and approves it, which is the spec's only
review ([ADR 0024](https://github.com/alymo8/claude-kit/blob/main/knowledge/decisions/0024-ship-fast-user-approves-spec.md)).

## Self-contained plans

A plan is a **handoff document**: execution may happen in a fresh session, in a
subagent, or on another machine, with none of the conversation that produced it. The
plan file is the only context the executor gets, so it carries everything needed:

- Goal and rationale, plus what "done and correct" means.
- The decisions already made (and alternatives rejected), so they aren't relitigated.
- Concrete paths, file names, commands, and expected output — never "as discussed"
  or other references to a conversation the executor cannot see.
- Prerequisites and setup (installs, env vars, services), since a fresh session
  starts cold.
- The verification criteria to check the work against.
- Ordered, independently checkable steps with review checkpoints.
- No step waits for the user. A check only the user can do (a sign-in,
  looking at the result in a browser, approving a generated asset) goes in
  the plan's `## Your checks` section, after the last task: one bullet per
  check, giving what to run or open, the expected result, and the success
  criterion it covers. `/ship` asks for all of them at once, before the
  merge.

Links to the spec, ADRs, and knowledge docs give depth, but the plan must be
executable without them. Test: *could a competent stranger execute this with only
the repo and this file?*

## Rendered views

<!-- full-only -->
The `.md` is the only source of truth and the only thing produced by default. A
co-located, self-contained HTML rendering (same basename) is available **on demand
only** — `/spec-html [path]` renders and opens it — never generated automatically
when a spec is written. The HTML is a local reading view, not a deliverable: it is
gitignored (`docs/superpowers/**/*.html`) and only the `.md` is tracked. (See the
workspace `CLAUDE.md` for the shared renderer.)
<!-- /full-only -->
<!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
The `.md` is the only source of truth and the only thing produced; nothing renders it automatically.
-->

## Definition of done

- The work traces back to a spec; the spec states its scope and success criteria.
- A plan existed, was self-contained enough to execute cold, and its steps were
  followed (or the divergence is recorded).
- Emergent decisions landed as ADRs, not just as code.
