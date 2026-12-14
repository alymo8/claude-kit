# ADR 0074: Specs are linted every time; the AI spec gate is opt-in

- **Status:** accepted
- **Date:** 2026-12-15

## Context

ADR 0071 made lean `/ship` the default and moved the spec and plan gates
into `/ship --full`, but kept "spec and plan gates outside `/ship`" in the
workspace rules. So a spec written by hand in a session still went through
up to three discovery rounds and two verification rounds of fresh-context
review before the user saw it, and the README's description of the thin
harness no longer matched what a session did. One such run cost about
450k subagent tokens for one spec. The bench behind ADR 0071 found the lean
flow equal in quality at about an eighth of the cost. Common practice in
spec-driven tools is a human approving the spec, automated checks, and
extra review tiered by risk.

## Decision

- **The linter runs on every spec** before the user gets its path; it is
  fast and needs no model.
- **The user reviews the spec** from its key decisions.
- **The AI spec gate is opt-in:** it runs when the user asks, when a spec
  changes shared code (hooks, shared scripts, a library others use), data, a
  security boundary or anything hard to reverse, and in `/ship --full`. A
  gated run found real defects in a spec that changed the shared hook runner,
  which is the case this keeps.
- **The plan gate runs only in `/ship --full`** or on request: lean `/ship`
  treats the spec as the plan.
- Rejected: dropping the gate entirely (loses the check where a spec is
  wrong about existing code, which the build and review then follow);
  keeping it for every spec (cost without measured quality gain).

## Consequences

- Hand-written specs reach the user in minutes, not after several review
  rounds.
- A spec without a gate record is normal; lean `/ship` never needed one.
- The skill descriptions no longer trigger the gates after every spec or
  plan.
