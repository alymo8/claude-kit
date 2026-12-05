# Setting up the kit

How to install agent-kit on a new machine, on Windows, macOS or Linux, and
work the same way as everyone else on the team.

## Prerequisites

- **Claude Code** (CLI, desktop app or IDE extension).
- **The superpowers plugin.** The kit's flow uses its skills (brainstorming,
  writing plans, worktrees, test-driven development, verification). In
  Claude Code run `/plugin install superpowers@claude-plugins-official`.
- **Matt Pocock's skills (optional).** `/ship-fast` interviews you for its
  spec with their `grilling` skill, and `/grill-me` and `/teach` come from
  the same plugin ([mattpocock/skills](https://github.com/mattpocock/skills)).
  In Claude Code run
  `claude plugin install mattpocock-skills@claude-plugins-official`.
- **git** and **gh**, the GitHub CLI, signed in (`gh auth login`). `/ship`
  and the worktree flow need both.
- **Python 3.11 or later, reachable as `python`.** Every hook runs
  `python`, so `python3` alone is not enough:
  - Windows: install Python from python.org with "Add python.exe to PATH"
    ticked.
  - macOS: install Homebrew `python@3` and put its `libexec/bin` folder
    (`$(brew --prefix)/opt/python@3/libexec/bin`) on `PATH` in
    `~/.zprofile`, then restart the Claude app. A shell alias does not work:
    hooks run in a non-interactive shell, which ignores aliases.
  - Linux: install the `python-is-python3` package, or link `python` to
    `python3` on your `PATH`.

## Install

In Claude Code, run:

```
/plugin install superpowers@claude-plugins-official
/plugin marketplace add alymo8/claude-kit
/plugin install agent-kit@agent-kit
```

Optionally run `/agent-kit:statusline` to add the kit's status line.

To update, marketplace users get a new version through `/plugin` when the
version changes.

### For your company admin

Managed work laptops often allowlist the sources plugins may come from, so
the marketplace commands above fail until an admin allows them. Add this to
the managed settings to allow the kit and superpowers, and to install both
for every user:

```json
{
  "strictKnownMarketplaces": [
    {"source": "github", "repo": "anthropics/claude-plugins-official"},
    {"source": "github", "repo": "alymo8/claude-kit"},
    {"source": "skills-dir"}
  ],
  "extraKnownMarketplaces": {
    "agent-kit": {"source": {"source": "github", "repo": "alymo8/claude-kit"}}
  },
  "enabledPlugins": {
    "agent-kit@agent-kit": true,
    "superpowers@claude-plugins-official": true
  }
}
```

`{"source": "skills-dir"}` keeps the contributor install (a link under
`~/.claude/skills/`) working. See
<https://code.claude.com/docs/en/plugins/org.md> for where managed settings
live and what each key does.

### From a checkout (contributors)

```
git clone https://github.com/alymo8/claude-kit.git agent-kit
cd agent-kit
python plugin/install.py
```

The installer detects the OS (Windows, macOS or Linux) and prints it; it
never asks. It checks `python` first and stops with the fix for that OS if it
is missing or older than 3.11, changing nothing. On macOS the fix names the
exact Homebrew folder to add when one is installed. It then links
`~/.claude/skills/agent-kit` to the checkout's `plugin/` folder (a junction
on Windows, a symlink elsewhere), so the kit loads in place and edits are
live. It adds the kit's status line to `~/.claude/settings.json` when none is
set, and warns if `git`, `gh` or superpowers is missing. Running it again is
safe. Start a new Claude Code session (or run `/reload-plugins`) afterwards.
The installer removes the old link from before the rename to `agent-kit` and
migrates its status line,
and does not link when the marketplace copy of `agent-kit` is installed.

On Windows you can also run `plugin\install.ps1`, which wraps the same
installer. If PowerShell refuses to run it (execution policy), use
`powershell -ExecutionPolicy Bypass -File plugin\install.ps1`.

To update a checkout, `git pull` in it. Skill and command edits are live;
hook edits need a new session or `/reload-plugins`.

### Upgrading from the old name

The kit was renamed to `agent-kit`. After pulling, run
`python plugin/install.py` once: it removes the old link from before the
rename and migrates the status line and the agent-file blocks. Commands from
before the rename now start with `/agent-kit:` instead. A contributor who also
installs the plugin from the marketplace should rerun the installer
afterwards: it then removes its own `agent-kit` link, so only one copy of the
kit loads.

## Using the kit with Vibe, Codex or Cursor

The kit also runs in Mistral Vibe, Codex and Cursor (ADR 0050). In Vibe you
need no checkout of the repo (ADR 0057); one line installs the kit and, run
again, upgrades it:

```
python -c "import urllib.request; exec(urllib.request.urlopen('https://raw.githubusercontent.com/alymo8/claude-kit/main/plugin/install-vibe.py').read())"
```

It downloads the repo tarball into `~/.vibe/.agent-kit-src/` and runs
`python plugin/install.py --agent vibe` from it, so it needs Python 3.11+
and no git. A folder under `.agent-kit-src` that the one-liner did not write
is refused, never replaced. `--ref`, `--repo`, `--home` and `--python` are
documented in the script (`plugin/install-vibe.py`); `--tarball` installs a
local copy of the tarball instead.

Contributors, and Codex and Cursor users, install from a checkout, running
the installer once per agent:

```
python plugin/install.py --agent vibe
python plugin/install.py --agent codex
python plugin/install.py --agent cursor
```

On Windows, `plugin\install.ps1 -Agent vibe` (or `codex`, `cursor`) does the
same. For Codex and Cursor the installer:

- links the kit skills, one wrapper skill per kit command and the bundled
  superpowers skills (`vendor/superpowers/`) into `~/.agents/skills/`;
- adds the kit's hook runner (`plugin/hooks/run.py`) to the agent's user hook
  file (`~/.codex/hooks.json` or `~/.cursor/hooks.json`), which injects the
  workspace rules, kit map and handoff at session start;
- for Codex, adds a fallback line to `~/.codex/AGENTS.md` that tells the
  agent to run the runner itself when the kit map is missing from its
  context.

For Vibe the installer:

- builds two native plugins, `agent-kit` and `superpowers`, under
  `~/.vibe/plugins/`, so `/plugins` lists them and the skills are
  `/agent-kit:<name>` and `/superpowers:<name>`;
- removes the kit's block from `~/.vibe/hooks.toml`, deleting the file if
  nothing else is in it;
- removes the old kit skill links from `~/.agents/skills/` unless Codex or
  Cursor still runs the kit's hooks;
- keeps the fallback line in `~/.vibe/AGENTS.md`, pointing at the copy;
- refuses, with nothing changed, when `~/.vibe/plugins/agent-kit` or
  `~/.vibe/plugins/superpowers` exists and was not built by the kit.

The Vibe plugins are a copy, so rerun the installer after updating the
checkout. To turn the kit off in Vibe, add `disabled_plugins = ["agent-kit"]`
to `~/.vibe/config.toml`. A later Codex or Cursor install re-creates the
skill links that Vibe also reads, so Vibe then lists the kit's skills twice.

`--home` changes the base of every default path, and `--skills-dir` and
`--python` work as for Claude Code; for Vibe, `--skills-dir` only names where
old links are removed. Rerunning is safe: for Codex and Cursor it relinks
moved skills and removes links to skills that no longer exist. The installer
does not read `CODEX_HOME` or `VIBE_HOME`: if you moved an agent's home, link
the skills and edit its hook file by hand, or point `--home` at the folder
that holds `.codex` or `.vibe`. For Codex and Cursor, links into a kit
checkout you have since deleted are reported as `Skipped`; remove them by
hand and rerun. For Vibe, a same-named link into another checkout is reported
as `Kept <name>` and left in place.

Vibe, Codex and Cursor users: rerun the installer after updating the
checkout, once per agent: Vibe runs a copy, and Codex and Cursor pick up new
or removed skills only then.

Next steps:

- Codex: run `/hooks` and trust the agent-kit hooks.
- Vibe: start a new session (or run /reload-plugins).
- Cursor: start a new session.
- Cursor runs session-start hooks without waiting for them, so the kit map
  may not reach the model. If it does not, paste the line the installer
  prints into Cursor's user rules.

Claude-only: `/ship-many`, `/parallel`, the status line, `token-report.py`, `audit --user`,
and the transcript, precompact and spec-edit hooks. In other agents `/ship`
and `/ship-fast` run in one session and use subagents where the agent has
them.

For kit developers: after editing a command, run
`python plugin/scripts/agent-skills.py` to regenerate its wrapper skill. To
refresh the bundled superpowers, run
`python plugin/scripts/vendor-superpowers.py --from <dir>`, where `<dir>` is a
superpowers checkout or its Claude Code plugin cache folder, and commit the
result.

## Where project repos live

Either works:

- **Inside the kit checkout** (a folder beside `plugin/`). Claude Code loads
  the workspace [`CLAUDE.md`](../CLAUDE.md) as a parent-folder file. The
  checkout's `.gitignore` keeps those folders out of the kit repo.
- **Anywhere else.** A session-start hook injects the same workspace rules,
  without the kit-development section, and the kit map gives the playbooks'
  absolute paths.

## Switches

Set these under `env` in `~/.claude/settings.json`.
`CLAUDE_KIT_AGENT` is not a switch to set by hand; `plugin/hooks/run.py` sets
it to `vibe`, `codex` or `cursor` for the hooks it runs.

| Variable | Default | Effect |
|---|---|---|
| `CLAUDE_KIT_LEAN_CONTEXT` | on | `0` stops injecting the lean-context rule (also deny `Skill(agent-kit:lean-context)`) |
| `CLAUDE_KIT_PRECOMPACT` | on | `0` stops steering the compaction summary toward dead ends and open problems |
| `CLAUDE_KIT_KIT_MAP` | on | `0` stops injecting the kit map |
| `CLAUDE_KIT_WORKSPACE_RULES` | on | `0` stops injecting the workspace rules in repos outside the kit folder |
| `CLAUDE_KIT_EVAL_MAX_USD` | unset | a number of US dollars: `/ship` passes it to `claude plugin eval` as `--max-cost-usd`, a hard cost ceiling for each eval row it runs |
| `CLAUDE_KIT_NUDGE_AT` | 300000 | context tokens at which the first `/handoff` nudge fires |
| `CLAUDE_KIT_NUDGE_STEP` | 100000 | tokens between later nudges |

### Parallel mode

`/parallel` (experimental, Claude Code only) needs two environment variables
set to `1` in the session that runs it: `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS`
(Agent Teams) and `CLAUDE_CODE_ENABLE_TODO_TOOLS` (the task tools; without
them teammates never mark tasks complete and the done gate never runs). Set
them in the shell that launches Claude Code, as the line `/parallel` prints
does:

```
PowerShell:  $env:CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS='1'; $env:CLAUDE_CODE_ENABLE_TODO_TOOLS='1'; claude "/parallel <spec or goal>"
POSIX shell: CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 CLAUDE_CODE_ENABLE_TODO_TOOLS=1 claude "/parallel <spec or goal>"
```

or under `env` in a repo's `.claude/settings.local.json`. Do not set them in
the user-level `~/.claude/settings.json`: there the Agent Teams switch turns
named subagents into teammates in every session and repo, which would change
`/ship`, `parallel-tasks` and the gates.

Teammates run in-process by default, so leave `teammateMode` unset on
Windows (its documented values are `auto`, `tmux` and `iterm2`).

Deny pushes to `main` in the repo's `.claude/settings.local.json`
(`permissions.deny`): `Bash(git push origin main*)`, `Bash(git push -f*)`
and `Bash(git push --force*)`.

## Docker Desktop on Windows

Docker Desktop keeps its data in `%LOCALAPPDATA%\Docker\wsl\disk\docker_data.vhdx`.
The file grows as Docker writes and does not shrink when data is deleted,
unless the distro is sparse. The one-time fix is to quit Docker Desktop, then
run `wsl --manage docker-desktop --set-sparse true`. Optionally cap the build
cache in Docker Desktop, Settings, Docker Engine:
`"builder": {"gc": {"enabled": true, "defaultKeepStorage": "5GB"}}`. The kit
never changes these settings itself.

`python plugin/scripts/docker-disk.py` shows the state, and `/ship`'s clean-up
prints it when a task used Docker. `/docker-compact` reclaims space that has
already built up: it asks first, stops Docker and needs one UAC prompt.

## Personal vault

The personal-vault tooling moved out of the kit into the second-brain-kit
plugin; install that plugin to use a vault (ADR 0051).

## How changes ship

The flow is in the [README](../README.md): brainstorm, spec, spec gate,
plan, plan gate, build test-first in a worktree, CI, review, merge.
`/ship <spec.md>` runs it from an approved spec to a merged change, and
`/ship-fast` is the light path for a POC ([overview](ship-fast.md)).
`/ship` squash-merges its own pull request once CI is green and its review
findings are fixed; it does not wait for a human approval.

## Contributing to the kit

- Install the dev dependencies once:
  `pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"`.
- Before pushing: `pytest`, `ruff check plugin tests scripts`,
  `ruff format --check plugin tests scripts`. CI runs them on Ubuntu and Windows.
- Changes go through a feature branch and a pull request
  ([ADR 0006](../knowledge/decisions/0006-kit-main-gate.md)).
- This repo is public: never write the names of private repos or a
  machine's username into tracked files. Use `%USERPROFILE%` or
  `<repo-root>` in paths, and grep your diff before committing.
