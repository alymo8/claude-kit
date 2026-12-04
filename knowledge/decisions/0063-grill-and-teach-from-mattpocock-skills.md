# ADR 0063: Grilling and teaching come from mattpocock/skills, not the kit

- **Status:** accepted
- **Date:** 2026-12-04

## Context

The kit carried two skills taken from Matt Pocock's
[mattpocock/skills](https://github.com/mattpocock/skills): `teach`, copied as
is, and `grill`, adapted from his `grilling` skill and wired into an opt-in
spec step (`CLAUDE_KIT_GRILL=1`, a SessionStart hook, a coverage checklist and
spec-lint rule `L9-coverage`, ADR 0019). His plugin now installs from the
official marketplace (`mattpocock-skills@claude-plugins-official`) and keeps
both skills up to date, so the kit's copies only drift from the original.

## Decision

- Remove the `grill` and `teach` skills, the `grill_inject.py` hook, the
  `CLAUDE_KIT_GRILL` switch, the coverage checklist and `L9-coverage`. Users
  who want them install Pocock's plugin (`/grill-me`, `/teach`).
- `/ship-fast` step 0 interviews with `mattpocock-skills:grilling`, the
  model-invoked skill behind `/grill-me` (`grill-me` itself sets
  `disable-model-invocation`). Without that plugin, `/ship-fast` stops on an
  idea and names the install command; a written spec still works.
  Rejected: inlining the interview rules in `ship-fast-spec.md`, which keeps
  no outside dependency but is the same reinvention this ADR removes.
- Version 2.0.0: public skills are gone.

Supersedes ADR 0019. Specs written with a `## Coverage` section keep it as
history; nothing checks it any more.
