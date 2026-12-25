# ADR 0077: `present` decks animate with a motion engine inside the template

- **Status:** accepted
- **Date:** 2026-12-26

## Context
Decks from `present` ([ADR 0025](0025-present-skill-bundled-template.md)) were
sound but static: slides swapped instantly, nothing built step by step, and
every deck looked the same. The user wants decks that impress a live audience.

## Decision
- **The engine lives in `template.html`,** in plain CSS and JavaScript: View
  Transitions between slides, click-by-click builds, self-wiring diagrams with
  a camera, counting numbers, stepped code, and a presenter window.
- **The resting state is the truth.** Animations only lead to it, so
  screenshots, print, reduced motion and early clicks always show a complete
  slide.
- **Four themes** with contrast tests, and custom tokens for a brand.
- **The deck audits its own layout** at every build when opened with `?audit`;
  `check-deck.py` reads the result.
- **`check-deck.py` drives one browser over its DevTools socket,** standard
  library only. Starting a browser per screenshot took 17 to 34 seconds each
  on a busy machine, and builds multiply the screenshots.

Rejected: building decks on HyperFrames. It has fuller timelines and a visual
catalog, but presenting needs Node and its CLI, so a deck would no longer be a
file that opens anywhere.

## Consequences
We maintain the engine. Browsers without View Transitions cut between slides;
everything else still animates. Start times moved from the slide footer to the
presenter window. Decks built from the older template keep working, and the
checker says that they have no layout audit.
