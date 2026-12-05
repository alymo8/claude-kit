# Parallel agents: learnings and ready-made items

Status: research notes, drafted 2026-12-03. Nothing here is built yet. The drafts that turn these
learnings into a setup are in [parallel-mode-setup/](parallel-mode-setup/), and the hand-off prompt
for building it is [PROMPT-claude-kit.md](PROMPT-claude-kit.md).

## 1. Where this comes from

A collaborator's private project repo (a procurement platform; "the reference project" below)
produced about 4,900 commits in ten weeks (Sep–Dec 2026). Nearly all of them were written by Claude
sessions running in parallel: Opus, Fable and Sonnet. About 1,400 of those commits are merges, and
many others are status notes, so the commit count overstates the output. The real output was
roughly 330k lines of code, 270 new migrations, 300 unit test files and 90 end-to-end specs, plus
about 90k lines of coordination docs.

Its harness was not taken from a framework. It grew inside the repo, one owner request or one
incident at a time, on top of stock Claude Code features. Every piece has public precedents, listed
in section 3.

## 2. How the reference project works

| Piece | What it does | Reference-project file |
|---|---|---|
| Coordinator session | Plans lanes, reviews every finished commit, runs the checks, merges into the integration branch, keeps the shared docs, decides engineering questions, and sends only business questions upward. Writes no features. | `docs/coordination/PROMPTS.md` §1 |
| Worker sessions (4–9) | One lane each: its own git worktree, branch, files and dev-server port. Works its items in order and never stops between items. When blocked, it writes the blocker to its STATUS file, messages the coordinator and takes the next item. **Never asks the owner.** | `PROMPTS.md` §2, `LANES.md` |
| Owner desk | A cheap Sonnet session with Remote Control on, the only window the owner reads. Shows him only what needs him (inbox file) and saves his answers (answers file) so nothing is asked twice. | `OWNER_DESK.md`, `owner-desk/INBOX.md`, `ANSWERS.md` |
| Lanes file | Each lane's items in order, the files it owns, the files it must not touch, and its done criteria. Also the common rules and the definition of done. | `LANES.md` |
| STATUS files | One per worker. A "Current" section that is always true, evidence for each item, blockers, proposed doc text. Workers never edit shared docs. | `STATUS-<lane>.md` |
| Pool | Spare backlog that an idle worker claims, so no worker sits idle. | `POOL.md` |
| DB lock | One writer at a time to the single production database: claim, apply, verify, record, release. **Claiming and writing are two separate tool calls.** | `DB_LOCK.md` |
| IN FLIGHT rule | Before a step that must not be left half-done (a migration, a deploy, a purge), the worker writes what it is, the command, and how to finish or back out. Then it commits. | `RESUME.md` §3 |
| Resume with one word | All state lives in files, so any session can close at any time and "continue" brings everything back. | `RESUME.md` |
| Branches | `lane/<name>` → integration branch (`dev-iteration`) → PR to `main`, merged by the owner after a full pre-release check. Plus `incident/*` and `hotfix/*` for production fixes, and `archive/lane-*` tags for unfinished work. | git history |
| Launcher, watchdog | A macOS script opens one terminal per lane from a registry. A shell loop restarts the coordinator on a cheaper model when its usage limit runs out. | `scripts/coordination/` |
| Models per role | Fable or Opus for database, security and design work. Sonnet for tests and the desk. | `lanes.conf` |
| Lessons | Each incident becomes a rule. | `docs/LESSONS.md` |

### What went wrong there (learn from it)

- A release was merged to `main` and then reverted. A production incident later needed five hotfix
  PRs.
- **An approval relayed from another session does not authorise a write.** Claude Code refuses it,
  and Agent Teams also treats relayed approval claims as untrusted.
- **Tests must create their own data.** Tests that borrowed demo data broke when the data was reset.
- **A workflow is verified only by walking through the UI**, not by tests that seed state through
  the API.
- Several slips in one day led to the hard rule: claiming the lock and writing are two separate
  tool calls.
- One heavy job at a time (full end-to-end runs, load-heavy dry runs). A small database fell over
  under parallel test load.
- Push discipline: every push triggered a preview deploy, and the hosting plan caps deploys per day.
- The coordination docs grew huge (the lanes file alone is 1,673 lines). Each track needed a short
  `HANDOFF.md` so new sessions could find the current state.

## 3. Where the patterns come from (public)

| Pattern | Public source |
|---|---|
| Several Claude sessions, one git worktree each | Boris Cherny, creator of Claude Code, runs 5 numbered terminal tabs in parallel: [InfoQ](https://www.infoq.com/news/2026/01/claude-code-creator-workflow), [VentureBeat](https://venturebeat.com/infrastructure/the-creator-of-claude-code-just-revealed-his-workflow-and-developers-are). Official: [Claude Code worktrees](https://code.claude.com/docs/en/worktrees.md) |
| Lead and workers (orchestrator-worker) | [Anthropic: How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system). Official: [Agent Teams](https://code.claude.com/docs/en/agent-teams) |
| Named roles, a supervisor, state kept in git so it survives restarts | [Gas Town](https://pkg.go.dev/github.com/steveyegge/gastown) by Steve Yegge ([Maggie Appleton's write-up](https://maggieappleton.com/gastown), [Every](https://every.to/napkin-math/inside-the-100-agent-software-factory)) |
| Markdown status files, handoff notes, claims and locks, "lanes" | [agent-lanes](https://pypi.org/project/agent-lanes/), [dibs](https://github.com/polymatx/dibs), [agent-work-mem](https://github.com/daystar7777/agent-work-mem), [DEV: agents managing themselves with a markdown file](https://dev.to/battyterm/i-let-ai-agents-manage-themselves-with-a-markdown-file-5547), [DEV: coordinating Claude Code sessions on a shared repo](https://dev.to/sahil_kat/coordinate-multiple-claude-code-sessions-on-a-shared-repo-1dh4) |
| Session launchers | [Claude Squad](https://dev.to/stevengonsalvez/claude-squad-run-multiple-ai-agents-in-parallel-without-the-mess-1hfl), [MindStudio: operator pattern](https://www.mindstudio.ai/blog/claude-code-operator-pattern-parallel-terminals) |

## 4. Ready-made items: use these instead of building

### 4.1 Built into Claude Code

**Agent Teams** ([docs](https://code.claude.com/docs/en/agent-teams)) is the core of the setup:

- **Turning it on:** it is experimental. Set `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` in the
  environment, or in settings.json under `{"env": {...}}`. Spawning needs an interactive session;
  with `-p` or the Agent SDK, named subagents run as ordinary subagents.
- **Lead and spawning:** one session is the team lead, and it is fixed for the session. The lead
  spawns teammates in natural language and can name them. A teammate gets `CLAUDE.md`, MCP servers,
  skills and its spawn prompt, but **not the lead's conversation**. A teammate can be spawned from a
  subagent definition ("Spawn a teammate using the security-reviewer agent type").
- **Tasks and messages:**
  - A shared task list with pending, in-progress and completed states, plus dependencies.
    Teammates can claim tasks themselves (claiming uses file locks), and Ctrl+T shows the list.
  - Per-agent mailboxes; a message goes to one named teammate.
  - When a teammate goes idle, the lead is notified.
- **Permissions:** teammates' permission prompts appear **in the lead**. This is what makes
  "control everything from one session" work.
- **Models:** name the model in the spawn prompt ("Use Sonnet for the test teammate").
  `teammateDefaultModel` was removed.
- **Display modes:**
  - In-process works in any terminal, so it is the mode to use on Windows. Navigate teammates with
    the arrow keys.
  - Split panes need tmux or iTerm2. The docs don't mention Windows.
- **Limitations:**
  - One team per session, and no nested teams.
  - `/resume` and `/rewind` do not restore in-process teammates. **This is why the STATUS files
    matter: they are the state.**
  - Task status can lag, so a teammate may not mark its task complete.
  - Shutdown is slow, and teams use significantly more tokens.
  - **Teammates do not get their own worktrees automatically.** Two teammates editing the same file
    overwrite each other.
- **Recommended:** 3–5 teammates, with 3 as the starting point. Aim for 5–6 self-contained tasks per
  teammate (a function, a test file, a review). Give each teammate its own set of files. Start with
  research and review before writing code. Pre-approve common permissions before spawning. If the
  lead starts implementing, tell it: "Wait for your teammates to complete their tasks before
  proceeding."

**Hooks for teams** ([hooks docs](https://code.claude.com/docs/en/hooks)):

- `TaskCompleted`: exit 2 keeps the task open and sends stderr back as feedback. This is the
  ready-made "definition of done" gate: run the checks, block on failure.
- `TeammateIdle`: exit 2 keeps the teammate working. Mind loop safety
  ([pilot-shell note](https://pilot-shell.com/blog/hook-loops-teammate-idle)).
- `TaskCreated`: exit 2 rejects the task.
- None of the three supports matchers.
- Example gate patterns:
  [quality-gated topology](https://eirwin.github.io/agent-team-topologies/topologies/quality-gated),
  [DEV: quality gates in a multi-agent workflow](https://dev.to/ek33450505/how-i-built-production-quality-gates-into-a-multi-agent-claude-code-workflow-4i55).
- The exact stdin field names were read from a summary of the docs page. Verify them before relying
  on them.

**Also built in:**

| Feature | Use it for |
|---|---|
| Worktrees (`claude --worktree`, or automatic per session in the desktop app) | A separate folder and branch per lane |
| Desktop side sessions | Parallel sessions without a team |
| Subagents (Agent tool, `fork`) | Short parallel jobs inside one task |
| Subagent definitions in `.claude/agents/*.md` | Teammate roles, each with its own model |
| Remote Control | Talking to the lead or a desk session from a phone |
| PR auto-fix | Watching CI and review comments on an open PR |
| `/code-review` (`ultra` for a multi-agent cloud review), `/security-review` | Review before merging |
| `/loop`, `/schedule` | Recurring or timed work |
| `permissions.deny` | Hard "never" rules, for example pushing to `main` |
| Memory and `CLAUDE.md` | Lessons that persist |

### 4.2 Already in claude-kit and superpowers

| Item | Fits as |
|---|---|
| `agent-kit:parallel-tasks` | Runs plan waves as subagents, one worktree per task, merged in order with tests after each wave. This is the coordinator's merge loop for subagent-sized work. |
| `/ship-many` | Headless parallel children |
| `agent-kit:spec-gate`, `agent-kit:plan-gate`, `superpowers:writing-plans` | Spec and plan before any lane starts (the reference project's "design note first") |
| `agent-kit:handoff` | Per-branch handoff (STATUS "Current") |
| `agent-kit:capture-learnings` | The lessons file |
| `agent-kit:review`, `superpowers:verification-before-completion`, `/ship`, `/steward` | Review, verification and PR follow-through |
| `superpowers:dispatching-parallel-agents`, `superpowers:subagent-driven-development` | Parallel task execution |

### 4.3 Community items (read before installing)

- **Every's compound-engineering `orchestrating-swarms` skill**
  ([skills.sh](https://skills.sh/everyinc/compound-engineering-plugin/orchestrating-swarms),
  [gist](https://gist.github.com/kieranklaassen/4f2aba89594a4aea4ad64d753984b2ea)): a guide to
  coordinating agents with the Agent Teams primitives (teams, tasks, inboxes). Several forks exist;
  install only from the `everyinc` source, and read it first.
- [Agent team topologies](https://eirwin.github.io/agent-team-topologies/topologies/quality-gated):
  named team shapes, including quality-gated.
- [Gas Town](https://pkg.go.dev/github.com/steveyegge/gastown): reference only. It is built for 20+
  agents, which is too heavy for now.

### 4.4 Skip for now

- The reference project's launcher and watchdog scripts. They are macOS-only, and Agent Teams plus
  side sessions cover them.
- Custom orchestration code of any kind.

## 5. Mindset for the new way of building

1. **You are the reviewer and the person who decides, not the typist.** Spend your time on specs,
   briefs, reviews and business calls.
2. **Spec first.** Unclear work multiplies across agents. Write "done looks like…" before any lane
   starts.
3. **Split by files touched, not by feature.** Give each lane exclusive files.
4. **Add checks before agents.** The checks (tests, types, lint, security scan) are what let you
   trust code you didn't read line by line.
5. **Keep state in files, not in chats.** Assume any session can die. STATUS files and commits are
   the truth.
6. **Turn every mistake into a rule:** a line in `CLAUDE.md`, a hook or a test.
7. **Batch your attention.** Workers never interrupt you. The lead brings one "Waiting on you"
   block.
8. **Ramp up slowly.** Start with 2 lanes, then 3. The reference project went from 4 to 9 lanes in
   two months, with an incident and a revert along the way.
9. **Commit count is not output.** Measure working features and incidents avoided.
10. **Don't parallelize small things.** One quick change stays in one session.
