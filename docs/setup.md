# Setting up the kit

How to install agent-kit on Windows, macOS or Linux, for Claude Code, Codex,
Cursor, Pi or Mistral Vibe.

## Prerequisites

- **git** and **gh**, the GitHub CLI, signed in (`gh auth login`): `ship`
  and the worktree flow need both.
- **Python 3.11 or later, reachable as `python`.** The hooks and the
  skills' scripts run `python`:
  - Windows: install Python from python.org with "Add python.exe to PATH"
    ticked.
  - macOS: install Homebrew `python@3` and put
    `$(brew --prefix)/opt/python@3/libexec/bin` on `PATH` in `~/.zprofile`
    (a shell alias does not work for hooks).
  - Linux: install `python-is-python3`, or link `python` to `python3`.

## Install

```
git clone https://github.com/alymo8/claude-kit.git agent-kit
cd agent-kit
python plugin/install.py --agent claude     # or codex, cursor, pi, vibe
```

The installer checks `python` first and stops with the fix for your OS if it
is missing or too old, changing nothing. It is safe to run again, and you
should rerun it after `git pull`. For other agents it copies the rules text
into their `AGENTS.md`.

| Agent | Skills | Rules | Hooks |
|---|---|---|---|
| Claude Code | `~/.claude/skills/agent-kit`, a link to `plugin/` (none when the marketplace copy is installed) | `@<checkout>/plugin/rules.md` in `~/.claude/CLAUDE.md` | from the plugin's `hooks.json` |
| Codex | each skill linked into `~/.agents/skills` | `~/.codex/AGENTS.md` | `~/.codex/hooks.json` (run `/hooks` in Codex and trust them) |
| Cursor | `~/.agents/skills` | printed: paste them into Cursor's user rules | `~/.cursor/hooks.json` |
| Pi | `~/.pi/agent/skills` | `~/.pi/agent/AGENTS.md` | none |
| Vibe | `~/.agents/skills` | `~/.vibe/AGENTS.md` | `~/.vibe/hooks.toml` |

The rules and hook blocks sit between `agent-kit` markers, so your own text
in those files is never touched. For Vibe, the installer also removes the
plugin copies an older kit built under `~/.vibe/plugins/`.

Add an extra with `--extra <name>`, and list them with `--extra list`. On
Windows, `plugin\install.ps1 -Agent codex -Extra audit` wraps the same
installer. If PowerShell refuses to run it, use
`powershell -ExecutionPolicy Bypass -File plugin\install.ps1`.

### Claude Code marketplace

```
/plugin marketplace add alymo8/claude-kit
/plugin install agent-kit@agent-kit
```

The plugin brings the skills and hooks. Run `python plugin/install.py` once
from a checkout to import the rules; with the marketplace copy installed it
imports that copy's `rules.md` and links nothing. A managed laptop may need
an admin to allow the marketplace (`strictKnownMarketplaces`, see
<https://code.claude.com/docs/en/plugins/org.md>).

## Using it

- `spec`: describe a change and get a short brief under
  `docs/superpowers/specs/`.
- `ship <brief.md>` or `ship "fix the login redirect"`: worktree, test-first
  build, one review, PR, green CI, squash-merge and clean-up, with no
  questions. Add `--pr-only` to stop at a green PR.
- `parallel <brief.md> <brief.md> ...` or `parallel "<goal>"`: one child
  `ship` per brief, in waves of briefs that touch disjoint files. Children
  run headless through `run-child.py --agent <agent>`; in the Claude app
  they can be sessions instead. `.agent-kit/parallel.json`
  (`{"timeout_minutes": 240}`) sets a repo's time limit per attempt.
- `handoff`: before clearing a session mid-task.

In Claude Code the skills are `/agent-kit:<name>`. Children merge through
`gh pr merge` and never push to `main`, so you can deny pushes to `main` in
your agent's permission settings.

## Docker Desktop on Windows

Docker Desktop's disk (`%LOCALAPPDATA%\Docker\wsl\disk\docker_data.vhdx`)
grows and does not shrink unless the distro is sparse. The one-time fix is
to quit Docker Desktop and run
`wsl --manage docker-desktop --set-sparse true`. The `docker-compact` extra
reclaims space that has already built up.

## Contributing to the kit

- Dev dependencies, once: `pip install "markdown~=3.10" "pytest>=8" "pytest-xdist>=3.6" "ruff~=0.16"`.
- Before pushing: `pytest` (`pytest -n auto` in a worktree),
  `ruff check plugin tests`,
  `ruff format --check plugin tests`.
- Changes go through a feature branch and a pull request
  ([ADR 0006](../knowledge/decisions/0006-kit-main-gate.md)).
- This repo is public: never write the names of private repos or a
  machine's username into tracked files.
