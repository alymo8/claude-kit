# Animated decks for the present skill

## Intent
Decks made by `present` should impress a live audience. Today slides swap
instantly, nothing builds step by step, and every deck has the same look.

## Approaches
- **A. Motion engine inside our single-file template (chosen by the user).**
  One HTML file, no server, no network. We maintain the engine.
- **B. Build decks on HyperFrames.** Full timelines and a visual catalog, but
  needs Node and its CLI to present, and our checker would be rewritten.

## Design
- **Transitions:** View Transitions between slides; an element with the same
  `data-morph` on both slides morphs. Browsers without the API cut instantly.
- **Builds:** `data-step` reveals an element on a click. Wires draw and carry
  packets, numbers count, bars grow, code steps by line group, terminals type,
  and a camera zooms into a diagram node.
- **The final state is always the resting state.** Motion only animates
  towards it, so print, screenshots and an impatient click are never broken.
- **Looks:** four themes and custom tokens; three backdrops or none.
- **Presenter window** (`P`): current and next slide, notes, timer and pace.
- **Reduced motion** is respected; `M` overrides it in either direction.
- **Checker:** renders each slide's final state and a sheet of its builds, and
  asks the deck to audit itself for clipped or overlapping text, broken images
  and script errors.
- The content rules (claim list, required slides, Planned and Proposal labels)
  do not change.

## Out of scope
- Video export, branching slides, speaker audio, PowerPoint export.

## Done when
- The suite is green and the template passes its own checker in a browser.
- A real deck about this kit is shown to the user **before** the merge.
