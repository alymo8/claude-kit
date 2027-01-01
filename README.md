# Agent Kit

My agentic coding setup, open-sourced: a thin, portable workflow kit for
coding agents. It works in Claude Code, Codex, Cursor, Pi and Mistral Vibe,
because it uses only what they all read natively: `AGENTS.md` rules and
Agent Skills folders.

It used to be much bigger, with spec and plan gates, playbooks and
orchestration. The kit's own benchmark showed current models did as well
without them, at a fraction of the cost, so v4 keeps only the flow
([ADR 0074](knowledge/decisions/0074-portable-thin-kit.md)).

## How I build and ship

A change worth writing down starts as a short brief I approve. Small
changes skip that. From there the agent ships it on its own, asking only
when it gets stuck or before a merge that matters. A bigger goal is split into several briefs that ship in
parallel, one session each.

```mermaid
flowchart LR
  classDef you fill:#fde68a,stroke:#b45309,stroke-width:2px,color:#1c1917
  classDef child fill:#dcfce7,stroke:#15803d,stroke-width:2px,color:#1c1917

  goal([A goal]) --> briefs{{"Split into briefs<br/>you approve them"}}:::you
  subgraph par["In parallel"]
    direction TB
    s1["Brief 1"]:::child
    s2["Brief 2"]:::child
    s3["Brief 3"]:::child
  end
  briefs --> par --> main(["Merged on main"])
```

Each brief, or a plain task, ships the same way:

```mermaid
flowchart LR
  classDef gate fill:#bfdbfe,stroke:#1d4ed8,stroke-width:2px,color:#1c1917

  spec([Brief or task]) --> build["Build test-first<br/>on its own branch"]
  build --> review["Independent<br/>review"]:::gate
  review --> ci["Pull request<br/>+ CI"]:::gate
  ci --> evidence["Before/after<br/>evidence"]
  evidence --> merge(["Merge and<br/>clean up"])
```

Amber: a human decision. Blue: an independent check. Green: one agent
session.

## What's in it

- **Rules** ([plugin/rules.md](plugin/rules.md)), about 20 lines:
  - worktrees from `origin/main`;
  - ask before scope or irreversible choices;
  - asking for a code change in your own repos approves its merge, once review
    and CI pass; you see before/after evidence first, and a change that users
    see, or that touches data, permissions or money, waits for your yes (in a
    repo that says its releases need your yes, a visible-only change waits for
    the release instead);
  - sessions report and ask through one chain, and only its top session
    writes to you: a decision, a failure, a finished release or a daily summary;
  - tests first and never weakened;
  - never delete unmerged work or a repository;
  - ADRs for lasting decisions;
  - Docker clean-up only by label.
- **Five skills** ([plugin/skills/](plugin/skills/)):
  - `spec` writes a brief;
  - `ship` lands one change and shows you before/after evidence first
    (`--pr-only` stops at a green PR); ask for versions of a UI change and it
    builds two or three, shows them on one page and ships the one you pick;
  - `parallel` lands several at once;
  - `coordinate` links sessions through one coordinator per repo and one
    manager, the only one you talk to;
  - `handoff` carries a branch to the next session.
- **Two hooks:** a leftover-worktree warning and the handoff load and
  refresh.
- **Extras** ([plugin/extras/](plugin/extras/)), installed on request:
  - repository audits;
  - project scaffolding with CI, secret scan and PR template;
  - PR review replies;
  - animated HTML decks;
  - a daily run of the after-merge checks that are due;
  - a weekly look at what you keep repeating, with proposed rule changes;
  - Graphify, Supabase CLI, Docker disk compaction, a status line
    and token reports.

See [plugin/README.md](plugin/README.md) for each in one line.

## Install

From a clone:

```
python plugin/install.py --agent claude    # or codex, cursor, pi, vibe
python plugin/install.py --agent claude --extra audit   # add an extra
```

For Claude Code it links the plugin and imports the rules into
`~/.claude/CLAUDE.md`. For Codex, Pi and Vibe it links the skills and writes
the rules into the agent's global `AGENTS.md`; Cursor gets the skills and
prints the rules for its user-rules box. Codex, Cursor and Vibe also get the
hooks. Rerun it after pulling. Details: [docs/setup.md](docs/setup.md).

Claude Code can also install from this repo's marketplace:
`/plugin marketplace add alymo8/claude-kit`, then
`/plugin install agent-kit@agent-kit`. Run the installer once afterwards for
the rules.

## Going back to v3

The gated v3 kit is tagged `v3.1.1`. To use it again, run
`git checkout v3.1.1` and then `python plugin/install.py`. To bring one piece
back into v4, run `git checkout v3.1.1 -- <path>`: for example
`plugin/skills/spec-gate` or `plugin/conventions/`. The ADRs under
[knowledge/decisions/](knowledge/decisions/) keep the reasoning behind every
removed part.

## Scope

This repo tracks only the kit. The project folders that also live under
`Github/` are ignored by a whitelist [`.gitignore`](.gitignore), so nothing
project-specific, and no secret, is ever committed here.

## Developing the kit

```
pip install "pytest>=8" "pytest-xdist>=3.6" "ruff~=0.16" # once
pytest                                                   # full suite
pytest -n auto                                           # same, faster: use it in a worktree
ruff check plugin tests; ruff format --check plugin tests
```

CI runs the lint, format check and full suite on Ubuntu, Windows and macOS for
every PR and every push to `main`. `bench/harness/` is the benchmark that compares a branch's
`ship` with `main`'s (ADR 0072).

## License

[MIT](LICENSE).
