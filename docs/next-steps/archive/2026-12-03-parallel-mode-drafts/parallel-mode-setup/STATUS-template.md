# STATUS: lane <name>

> Template. One file per lane: `docs/coordination/STATUS-<lane>.md`, committed with the lane's work.
> Only that lane edits it. "Current" must always be true: in-process teammates do not survive
> `/resume`, so a fresh teammate continues from this section alone.

## Current

<!-- If a step that must not be left half-done is under way, this paragraph comes first:
**IN FLIGHT:** <what> · command: `<exact command>` · finished when: <how to see it> ·
to finish or back out: <steps>. Remove it once verified and the lock is released. -->

- Lane: <name> · worktree `<repo-root>/.claude/worktrees/<name>` · branch `lane/<name>` · model <model>
- Doing: <item> · next: <item>
- Last verified commit: `<sha>` (mergeable: yes/no)
- Holding: lock no · heavy-job slot no

## Waiting on the coordinator

| # | Kind (engineering / business / hard stop) | Question | Options + my recommendation | Since |
|---|---|---|---|---|

## Done (newest first)

### <item> · `<sha>`
- Files: …
- Evidence: `<command>` → <result> (tests, lint, types, build; scan or lock row if relevant)
- Proposed doc text (for the coordinator): …
- Follow-ups / found in passing: …

## Test data I created (to clean up)

- <tag or prefix>, <where>
