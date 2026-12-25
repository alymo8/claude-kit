# ADR 0077: Remove the spec-html and archive-session extras

- **Status:** accepted
- **Date:** 2026-12-26
- **Supersedes:** [ADR 0010](0010-spec-html-on-demand-only.md),
  [ADR 0056](0056-archive-session.md)

## Context

[ADR 0074](0074-portable-thin-kit.md) kept both skills as optional extras:
`spec-html` rendered a brief, spec or plan to HTML, and `archive-session`
archived a Vibe conversation from within it. The user chose to delete them.

## Decision

- Remove both skills with their scripts and tests.
- Drop the `markdown` dependency, which only the renderer used.
- Specs and plans stay Markdown. HTML views of them are still never
  committed, so the `.gitignore` lines stay.

## Consequences

- The kit has no renderer: read a spec in an editor or on GitHub.
- Nothing in the kit archives a Vibe session; use Vibe's own sessions list.
- A link made earlier with `install.py --extra` for either skill now dangles
  and has to be removed by hand.
- To get either back: `git checkout v3.1.1 -- <path>`, or restore the
  extras version from the commit before this change.
