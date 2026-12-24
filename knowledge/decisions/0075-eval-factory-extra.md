# ADR 0075: `eval-factory` is an extra that builds the eval for one AI feature

- **Status:** accepted
- **Date:** 2026-12-24

## Context

A project repo had ten evals for its AI features, each written by hand with
the same parts: cases, a scorer, a run command and pass marks. They found real
bugs. Seven of its features still had no eval, and nothing noticed when a new
one arrived without one.

## Decision

- `plugin/extras/eval-factory/` holds one skill that builds the eval for one
  feature, in the repository's own language. It ships no runner code.
- It is an extra, not a core skill, so `ship` loads nothing more (ADR 0074).
- The user approves the rules, pass marks and spending cap before any case is
  written, in the skill's table or in a brief that already holds all three.
- Real-model runs are manual. CI runs only what is free: the scorer tests, the
  case checks and the coverage list.
- The cap on all the kit's Markdown goes from 16,000 to 17,500 words
  (`test_word_budget`), because v4 left one word free. The 5,000-word cap on
  the rules and core skills does not change.

## Consequences

- An AI feature with neither an eval nor a stated exemption fails CI in a repo
  that used the skill.
- A prompt change that makes a feature worse is still caught only when someone
  runs the eval.
- Repositories in different languages do not share a runner. If several grow
  the same one, a shared script can be added to the skill.
