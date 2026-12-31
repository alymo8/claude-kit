---
name: spec
description: "Use when the user wants to plan a change before shipping it, or asks for a spec or brief. Asks only the decisions the change needs, then writes a short brief that ship and parallel can take."
argument-hint: "<what to build>"
---

# spec

Turn the user's request into a brief: a short Markdown file that records the
user's intent before an agent ships it without them.

1. Read what the request touches: the relevant code, the repo's `AGENTS.md`
   or `CLAUDE.md`, and any ADR in `knowledge/decisions/` it bears on. If an
   earlier decision conflicts with the request, name it.
2. Ask the user only the decisions the change needs (scope, behaviour, data,
   anything irreversible), in one message, each with your recommended
   answer. Make the engineering choices yourself. Skip this step when
   nothing is open. For a large UI choice the user has to see to decide, one
   answer may be "build two or three versions to pick from" (`ship` does it);
   say what the extra builds cost.
3. Write `docs/superpowers/specs/<YYYY-MM-DD>-<slug>.md`, about 10–30 lines:

   ```markdown
   # <Title>

   - **Depends on:** <brief file names in the same batch, or none>

   **Goal:** why the change exists and what it does, in two or three lines.

   **In:** what changes, naming the files it creates or edits in backticks.
   **Out:** what it deliberately leaves alone.

   **Done when:**
   - <a check anyone can run: a test, a command and its expected output>
   - (after merge) <a check that can only happen later, and when>

   **Decisions:** the user's answers from step 2, one line each.
   ```

   The `Depends on` line matters only for `parallel`; drop it otherwise.
   Name every file the change touches under **In**: `parallel` reads them to
   keep briefs that share files out of the same wave. Add a section only
   when the change needs it (a data migration, a rollout).
4. Give the user the path, one line on each decision taken, and ask whether
   to `ship` it.
