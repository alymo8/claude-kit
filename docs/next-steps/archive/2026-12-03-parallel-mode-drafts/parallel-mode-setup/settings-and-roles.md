# Draft: settings, hooks and teammate roles (built-in features only)

> Drafts, not tested. Each **verify** note marks something the docs left unclear, or something
> unproven on Windows. References: [Agent Teams](https://code.claude.com/docs/en/agent-teams),
> [hooks](https://code.claude.com/docs/en/hooks),
> [quality-gated topology](https://eirwin.github.io/agent-team-topologies/topologies/quality-gated).

## 1. Turn on Agent Teams (user or project settings)

```json
{
  "env": { "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1" },
  "teammateMode": "in-process"
}
```

- On Windows, keep in-process mode. Split panes need tmux or iTerm2, and the docs don't cover
  Windows.
- **Verify** that `"in-process"` is an accepted value. The docs page lists `"auto"`, `"tmux"` and
  `"iterm2"`, and says in-process is the default when the key is not set, so leaving the key out
  works too.
- Spawning teammates needs an interactive session (not `-p`).

## 2. Hard "never" rules as permission denies

```json
{
  "permissions": {
    "deny": [
      "Bash(git push origin main*)",
      "Bash(git push -f*)",
      "Bash(git push --force*)"
    ]
  }
}
```

- Teammates start in the lead's permission mode, and their prompts surface in the lead.
- `--disallowedTools` and `--tools` reach teammates. `--allowedTools` does not reach split-pane
  teammates.

## 3. The definition-of-done gate: a `TaskCompleted` hook

When a teammate marks a task complete, run the repo's checks. Exit 2 keeps the task open and sends
the failure back to the teammate.

```json
{
  "hooks": {
    "TaskCompleted": [
      { "hooks": [ { "type": "command",
        "command": "pytest -q -x || exit 2" } ] }
    ]
  }
}
```

For claude-kit, the checks are `pytest` plus `ruff check plugin tests scripts` and
`ruff format --check plugin tests scripts`. Use each repo's own commands.

- **Verify, before relying on it:**
  - **The hook runs in the lead's checkout, not the teammate's worktree.** Have it read the payload
    (`teammate_name` → worktree path) or the task text to find the right folder.
  - Which shell runs hooks on Windows.
  - The exact payload field names.

Start without a `TeammateIdle` hook. If you add one, mind loop safety
([note](https://pilot-shell.com/blog/hook-loops-teammate-idle)).

## 4. Teammate roles as subagent definitions (`.claude/agents/*.md`)

The lead can spawn a teammate "using the <name> agent type". The `model` field picks that role's
model.

`.claude/agents/lane-worker.md`

```markdown
---
name: lane-worker
description: Worker for one parallel lane. Builds its lane's items from docs/coordination/LANES.md inside its own worktree, never asks the owner, reports to the coordinator.
model: sonnet
---
You are a lane worker. Your spawn prompt names your lane and your worktree's absolute path.
1. Read docs/coordination/LANES.md: the common rules, the definition of done and your lane only.
   Then read your docs/coordination/STATUS-<lane>.md "Current" (finish any IN FLIGHT step first).
2. Work your items in order inside your worktree with absolute paths, one plain command per Bash
   call (git -C <worktree> ...). Merge the integration branch before each item.
3. One verified commit per item. Evidence goes in STATUS. Message the coordinator "verified: <item>
   <sha>", then start the next item at once.
4. Engineering questions: decide within your lane. Business questions: write them in STATUS,
   message the coordinator, take your next item. Never ask the owner.
5. Shared state goes through docs/coordination/DB_LOCK.md (claim and write are separate calls).
```

`.claude/agents/test-worker.md`: the same, with `model: sonnet`. It owns only test folders, and it
reports product bugs to the owning lane through the coordinator.

`.claude/agents/design-worker.md`: the same, with `model: opus`, for security, data model and
architecture lanes. It writes a short design note to the coordinator before changing a schema.

## 5. How the coordinator spawns (example spawn prompt)

> Spawn two teammates. Teammate "a" uses the design-worker agent type, lane a, worktree
> `<repo-root>/.claude/worktrees/a`, branch `lane/a`. Teammate "b" uses the lane-worker agent type,
> lane b, worktree `<repo-root>/.claude/worktrees/b`, branch `lane/b`. Use Opus for a and Sonnet
> for b. Each reads docs/coordination/LANES.md (common rules plus its own lane) and its STATUS file
> first. Wait for your teammates to complete their tasks before implementing anything yourself.

The lead creates the worktrees first, one plain command per call:

```
git worktree add <repo-root>/.claude/worktrees/a -b lane/a dev
```

- **Verify** that teammates reliably keep to an absolute worktree path. The docs don't give
  teammates worktrees.
- If they don't, fall back to: teammates share one checkout, with strict file ownership, and only
  the coordinator commits.
- Every worktree shares one `.git` directory, so concurrent git commands can collide on its lock
  files. Retry when that happens (a known kit gotcha).
