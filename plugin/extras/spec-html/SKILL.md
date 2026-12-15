---
name: spec-html
description: Use when the user asks to view a brief, spec or plan as a page. Renders it to HTML and opens it in the browser (the latest one when no path is given).
disable-model-invocation: true
---

Render the spec/plan to HTML and open it. Run exactly one command and reply with
one line naming the opened file:

    python "<skill>/scripts/open-spec.py" "<path, or nothing>"

`<skill>` is the folder that holds this file.

- With a path argument (`.md` or `.html`), that file is rendered and opened.
- With no argument, the most recently modified file under
  `docs/superpowers/specs/` or `docs/superpowers/plans/` of the current repo is used.
- If it exits non-zero, report its stderr and stop; do not open anything by hand.
