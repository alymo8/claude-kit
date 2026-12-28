# agent-kit

A thin, portable workflow kit for coding agents: short workspace rules and
five skills, written in the two formats most agents read natively,
`AGENTS.md` rules and Agent Skills (`<name>/SKILL.md` folders).

| Skill | What it does |
|---|---|
| `spec` | Asks only the decisions a change needs, then writes a 10–30 line brief. |
| `ship` | Lands a task (plain words or a brief) on `main`: worktree, test-first build, one fresh review, PR, green CI, squash-merge, verify, clean up. `--pr-only` stops at a green PR. |
| `parallel` | Ships several briefs at once, one child `ship` each, in waves of briefs that touch disjoint files. |
| `coordinate` | Links sessions in one chain: working sessions, one coordinator per repo, one manager that talks to you. |
| `handoff` | Writes the per-branch handoff file the next session continues from. |

The rules ([rules.md](rules.md)) are about 20 lines: worktrees from
`origin/main`, ask before scope or irreversible choices, a code change in your
own repos is approved up to its merge, one reporting chain, test first and never
weaken a test, never delete unmerged work or a repository, ADRs for lasting
decisions, Docker clean-up only by label.

## Install

From a clone of this repository:

```
python plugin/install.py --agent claude   # or codex, cursor, pi, vibe
```

| Agent | Skills go to | Rules go to | Hooks |
|---|---|---|---|
| Claude Code | the plugin (`~/.claude/skills/agent-kit` link, or the marketplace copy) | an `@` import in `~/.claude/CLAUDE.md` | worktree audit, handoff load and refresh |
| Codex | `~/.agents/skills` | `~/.codex/AGENTS.md` | the same, through `hooks/run.py` |
| Cursor | `~/.agents/skills` | printed, to paste into user rules | the same, through `hooks/run.py` |
| Pi | `~/.pi/agent/skills` | `~/.pi/agent/AGENTS.md` | none |
| Vibe | `~/.agents/skills` | `~/.vibe/AGENTS.md` | the same, through `hooks/run.py` |

Rerun the installer after pulling: for agents other than Claude it copies the
rules text. In Claude Code the marketplace works too
(`/plugin marketplace add alymo8/claude-kit`, then
`/plugin install agent-kit@agent-kit`); run the installer once afterwards so
the rules are imported.

## Extras

Optional skills in [extras/](extras/), not installed by default:
`python plugin/install.py --agent <agent> --extra <name>` links one
(`--extra list` names them all).

- `audit`, `audit-deep`: a read-only, cited audit of a repository or a
  Claude Code setup.
- `new-project`: a new project, or the conventions added to an existing one
  (`--adopt`): AGENTS.md, knowledge and decisions folders, CI per stack,
  secret scan, PR template, pre-push hook.
- `pr-review-respond`: works through the review comments on your PR.
- `eval-factory`: builds the eval for one AI feature.
- `present`: an animated, timed HTML deck from a repo, brief or plan, with a
  presenter window.
- `learn-corrections` (Claude): proposes rule changes from what you repeat.
- `graphify-setup`, `supabase-cli`, `docker-compact`,
  `statusline` (Claude), `token-report` (Claude).

## Going back

v3 is tagged `v3.1.1`: `git checkout v3.1.1 && python plugin/install.py`, or
`git checkout v3.1.1 -- <path>` for one piece.
