---
name: handoff
description: "Use when the user asks for a handoff, or before clearing or ending a session mid-task. Writes the per-branch handoff file (task, git state, done, next, files, commands, open questions) so the next session can continue from it."
argument-hint: "[what the next session will focus on]"
---

# handoff

Write the handoff for the current branch. If the user named a focus for the
next session, shape Task, Next and Open questions around it.

1. **Durable first.** A finding that outlives this session belongs in
   `knowledge/`, a locked decision in an ADR under `knowledge/decisions/`,
   a change of plan in the brief. Write those now; the handoff links to them.
2. Get the path and the generated State section with this skill's script:
   `python scripts/handoff.py path` and `python scripts/handoff.py state`.
3. Write the file at that path with these sections, in order:

   ```markdown
   # Handoff: <branch>

   - **Written:** <YYYY-MM-DDTHH:MM> by handoff
   - **Brief:** <path or "none">
   - **Next focus:** <the focus, or "continue the task">

   ## Task
   One paragraph: what is being built and why. No references to this chat.

   <the State section, verbatim>

   ## Done this session
   Commit SHAs with their subjects, plus anything not yet committed.
   ## Next
   Ordered, concrete steps: exact paths and commands.
   ## Files that matter
   `path`: why.
   ## Commands that work
   Exact commands verified this session, in a fenced block.
   ## Open questions
   ## Moved to durable homes
   Links from step 1, or "nothing".
   ```

The file lives under `.agent-kit/handoffs/`, which the script keeps
gitignored. In Claude Code the kit's hooks refresh its State section at
session end and load it at the next session start; elsewhere, read it when
the user asks to continue.
