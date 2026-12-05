# Next steps

Tracking file for work the kit should take on next. Update the status column as items move.

| # | Item | Status | Files |
|---|---|---|---|
| NS-1 | **Parallel mode:** a coordinator (Agent Teams lead, the only session the owner talks to) plus 2–3 worker lanes. Workers ask only business questions, through the coordinator. Markdown STATUS files hold the state. The rules push the new way of building. | Researched and drafted 2026-12-03 · not built | [learnings](parallel-agents-learnings.md) · [drafts](parallel-mode-setup/) · [hand-off prompt](PROMPT-claude-kit.md) |

## NS-1 checklist

- [x] Study a reference project's multi-agent harness (private repo, described generically)
- [x] Find the public sources of the patterns, plus ready-made items (Agent Teams, hooks, subagent roles, kit skills, community skills)
- [x] Draft: CLAUDE.md parallel-mode section, LANES, DB_LOCK, STATUS, DECISIONS, settings and roles
- [x] Write the hand-off prompt
- [x] Verify the open points in a throwaway repo (2026-12-04)
- [x] Decision 2026-12-03: pilot by hand first (backlog item 4 slice); pilot repo = a private project repo, analytics goal split into 2 lanes; pilot pack written there
- [ ] Run the pilot, fill its PILOT-LOG results
- [ ] Then: spec → plan → build → ADR in claude-kit, from the pilot's findings
- [ ] Record what broke as rules (lessons, hooks, tests); revisit the optional desk session if the coordinator's window gets noisy

## Open points: verified 2026-12-04 (throwaway repo, Claude Code 2.1.336, Windows)

- **Teammates keep to an absolute worktree path:** yes, in both probe runs. No edits outside the
  worktree, main checkout untouched. The fallback (one checkout, coordinator commits) is not needed.
- **Task-list tools are off by default on current models** (Claude Code >= 2.1.268 ships them only
  for Opus 4.7, Sonnet 4.6, Haiku 4.5 and earlier). Without them `TaskCompleted` never fires. Set
  `CLAUDE_CODE_ENABLE_TODO_TOOLS=1` (settings `env` and the launch shell); teammates get the tools
  when the lead has them.
- **`TaskCompleted` payload:** `agent_id`, `agent_type`, `cwd`, `hook_event_name`, `prompt_id`,
  `scratchpad_dir`, `session_id`, `task_description`, `task_id`, `task_subject`, `team_name`
  (deprecated), `teammate_name`, `transcript_path`.
- **Folder:** the hook runs in the lead's main checkout (`cwd`, `os.getcwd()` and
  `CLAUDE_PROJECT_DIR` all point there), never the teammate's worktree. Find the worktree from
  `teammate_name` (name teammates after their lanes).
- **Shell on Windows:** Git Bash (`/usr/bin/bash`, MINGW64) when installed; PowerShell otherwise, or
  with `"shell": "powershell"` on the hook.
- **Gate behaviour:** exit 2 kept the task open and the stderr reached the teammate as the result of
  its own "mark completed" call; the re-completion after the fix ran the hook again and passed.
- **`teammateMode`:** documented values are `auto`, `tmux`, `iterm2`; in-process is the default when
  the key is unset, so leave it out on Windows (`"in-process"` is not a listed value).
- **Role files:** a definition's `skills` are not applied to teammates; name skills in the spawn
  prompt or role body.
- Still open: whether Every's `orchestrating-swarms` skill adds anything over the official docs.
