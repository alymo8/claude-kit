# Your Ambition is your Agent's Bottleneck

- **Source:** Addy Osmani, "Your Ambition is your Agent's Bottleneck" (2026),
  <https://x.com/addyosmani/article/2128026328871952420>
- **Read:** 2026-12-03
- **Status:** partly acted on (spec #2 approved, building)

## What it argues

In our words:

- Once agents make building cheap, output is no longer the limit. The limit
  is **validation**: checking the work is right, deciding whether it ships,
  and dropping what does not pay off. A team scales only as fast as its
  checks.
- Aim at **10x validated production**, not 10x code. Unverified output is
  inventory, not progress.
- **Divide your estimates by 30**, then sort what stands in the way into
  real constraints, assumed constraints, and missing verification. Most
  obstacles turn out to be the last two.
- Run work as an **experiment funnel**: many cheap tries, each with a
  keep-metric and a decision date set in advance; most get dropped.
- Track the decision loop, not activity: how long from evidence to decision,
  and how often things are dropped (the article also counts reverts).
- Keep a list of what looks impossible (an "IMPOSSIBLE.md") and revisit it
  as the tools improve.
- Analogy: factories gained little from swapping the steam engine for an
  electric motor until they redesigned the floor around it. Agents need the
  workflow rebuilt around them, not bolted on.

## Where the kit stands

Strong on verification before merge, weak on deciding after merge:

- Specs and plans are gated by fresh-context reviewers, but **success
  criteria were loose**: a criterion passed lint if it held any backticked
  span or a word like "verify".
- Tests for skills, commands and hooks check the **prompt text**, not what
  the agent does. Nothing ran the agent before merge.
- Many features end with "first live run pending". Those checks live only
  in auto-memory, so the **post-merge decision rarely happens**.
- Every session is one modest feature. Nothing above the spec (a goal, a
  product-level check suite, a graph of specs) exists, so scale is capped by
  how many sessions the user can drive.

## What we decided (and what we rejected)

- **Never revert, always fix forward.** The user never reverts a merged
  feature. Post-merge outcomes are *keep / fix forward / simplify*. Revert
  rate and "kill the feature" do not apply here.
- **Variants start in brainstorming.** Today brainstorming makes the user
  choose up front. Instead it should offer to build several versions of one
  feature (especially UI) and choose from evidence.
- **Order of work:** spec #2 (executable checks) → spec #1 (follow-up ledger
  and decision inbox) → spec #4 (variants). The 10x goal layer is designed
  from a pilot run by hand, not up front.
- **Spec #2 choices** (approved 2026-12-03):
  - behaviour evals for a feature's **core behaviour only** (rejected: an
    eval per criterion; nightly runs that do not block the merge);
  - built on Claude Code's **`claude plugin eval`** (rejected: a kit-built
    runner around `claude -p`, which would rebuild the sandbox and graders);
  - **all 3 runs must pass** (rejected: 2 of 3, since flaky means unclear);
  - **no skip path**: `/ship` never merges with an eval unrun or failing;
    when it cannot run one it stops. We own `/ship`, so we fix the setup
    rather than skip (rejected: listing "Evals not run" and merging).
- **Marketing machine** (repo + landing page + brief → plan and execution
  through connectors): worth doing, starting with a manual "divide by 30"
  run for one product app, then automating what worked. It lives in its own
  repo and session, and is a candidate pilot for the 10x goal layer.

## Learnings from the sessions

- **The spec gate earns its cost.** On spec #2 it found 18 blocking issues
  over two gate runs, several of them false claims a human skim would miss
  (a wrong count of specs using Frozen, a file said to contain a string it
  did not, a lint command given two files when it takes one).
- **An eval must fail without the change.** The first eval case would have
  passed under the old rubric. Any new check needs a fixture that only the
  new rule can catch, run against the unchanged code first.
- **Name the target precisely.** "The plugin root" was ambiguous in a repo
  with two plugins; "every push" was read as an incomplete list. Specs
  should name the thing a rule acts on and enumerate cases.
- **One rule, one place.** A decision ("all runs pass") and a column
  ("any threshold") drifted apart in the same spec. When a decision fixes a
  value, the format and the enforcement must say the same.
- **Rereading external text:** the X article could not be fetched (HTTP
  402); reading it in the browser in chunks worked.

## Actions

| # | Action | Status | Where |
|---|---|---|---|
| 1 | Success criteria as a table of executable checks, written first and frozen; behaviour evals for prompt changes, run by `/ship` | approved, building | spec `docs/superpowers/specs/2026-12-03-executable-checks-design.md`, ADR 0062 (planned), v1.6.0 |
| 2 | Follow-up ledger and decision inbox: after-merge checks fire on their trigger, collect evidence, and ask keep / fix forward / simplify | not started | [backlog](../backlog.md) |
| 3 | Variants from brainstorming: an "explore" mode that builds 2–3 versions and picks from evidence | not started | [backlog](../backlog.md) |
| 4 | Goal layer for 10x work: goals above specs, a product-level check suite, an orchestrator over a graph of specs, gates scaled to risk | not started; pilot by hand first | [backlog](../backlog.md) |
| 5 | Divide-by-30 prompt and obstacle sorting in brainstorming | idea | [backlog](../backlog.md) |
| 6 | An IMPOSSIBLE.md per project, revisited as tools improve | idea | [backlog](../backlog.md) |
| 7 | Marketing machine pilot (manual run first) | spec approved in its own repo | [backlog](../backlog.md) |
