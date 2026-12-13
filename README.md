# Claude Kit

An attempt to open source my agentic coding set up, skills, and shared tooling for building software
with [Claude Code](https://claude.com/claude-code). This repo is the workspace-level
setup that sits above my individual project repos — it defines *how* I work, not
*what* any one project does.

## Install

Anyone can install the kit from this repo's plugin marketplace, without a
checkout. In Claude Code:

```
/plugin install superpowers@claude-plugins-official
/plugin marketplace add alymo8/claude-kit
/plugin install agent-kit@agent-kit
```

This adds every `/agent-kit:*` command and skill, the session hooks, the
conventions and the workspace rules. New versions arrive through `/plugin`.
Run `/agent-kit:statusline` to add the kit's status line.

### Two plugins

- **`agent-kit`**, the full kit from this marketplace: hooks, scripts and
  every command.
- **`agent-kit-lite`**, Markdown only, generated into `lite/` from `plugin/`
  for Anthropic's plugin directory once it is listed. Until then,
  `/plugin install agent-kit-lite@agent-kit` installs it from this
  marketplace.

See [ADR 0058](knowledge/decisions/0058-directory-lite-plugin.md).

You need:

- **The superpowers plugin**, the first line above: the kit's flow uses its
  skills.
- **Python 3.11 or later, reachable as `python`.** Every hook runs `python`,
  so `python3` alone is not enough.
- **git and gh**, signed in (`gh auth login`), for `/ship` and worktrees.

In Mistral Vibe, without a checkout of this repo (Python 3.11+):

```
python -c "import urllib.request; exec(urllib.request.urlopen('https://raw.githubusercontent.com/alymo8/claude-kit/main/plugin/install-vibe.py').read())"
```

It installs — re-run to upgrade — ADR 0054's two native plugins under
`~/.vibe/plugins`; the source is cached there. The
[setup guide](docs/setup.md) covers Codex, Cursor and contributors, who
install from a checkout. In Vibe the superpowers plugin ships inside the
build, and `--ref`, `--repo`, `--home` and `--python` are documented in the
script.

On a company-managed install an admin may need to allow the marketplace
first: see [For your company admin](docs/setup.md#for-your-company-admin).
The [setup guide](docs/setup.md) covers each OS, installing from a checkout
(contributors, Vibe, Codex and Cursor) and upgrading from the old name.

## How I build and ship

Every change goes from idea to `main` in three phases. Thinking is written
down before any code. Independent checks review each document and change, and a
human makes the key calls.

```mermaid
%%{init: {"flowchart": {"nodeSpacing": 8}}}%%
flowchart LR
  classDef you fill:#fde68a,stroke:#b45309,stroke-width:2px,color:#1c1917
  classDef gate fill:#bfdbfe,stroke:#1d4ed8,stroke-width:2px,color:#1c1917
  classDef rec fill:#e5e7eb,stroke:#6b7280,stroke-dasharray:4 3,color:#1c1917

  idea([Idea])

  subgraph decide["1 · Decide"]
    direction TB
    brain["Brainstorm<br/>options + trade-offs"]
    dec{{"Human confirms<br/>key decisions + criteria"}}:::you
    spec["Write the spec<br/>what, why, scope"]
    sgate["Spec gate<br/>independent review<br/>+ ADR triggers"]:::gate
    sok{{"Human signs off<br/>the spec"}}:::you
    brain --> dec --> spec --> sgate --> sok
  end

  subgraph ship["3 · Ship"]
    direction TB
    ci["CI<br/>lint · tests · secret scan"]:::gate
    rev["AI code review<br/>fix verified findings"]:::gate
    hum{{"Human approves<br/>the PR"}}:::you
    clean(["Merge, verify main<br/>clean up"])
    ci --> rev --> hum --> clean
  end

  %% col2 and twin are invisible: they keep box 2 centred with the docs below it
  subgraph col2[" "]
    direction TB
    twin[("Persisted in the repo<br/>specs · plans · ADRs")]
    subgraph build["2 · Build"]
      direction TB
      plan["Write the plan<br/>ordered, testable tasks"]
      pgate["Plan gate<br/>independent review"]:::gate
      tdd["Build test-first<br/>in an isolated worktree"]
      plan --> pgate --> tdd
    end
    docs[("Persisted in the repo<br/>specs · plans · ADRs")]:::rec
    twin ~~~ build -.-> docs
  end
  style col2 fill:none,stroke:none
  style twin fill:none,stroke:none,color:transparent
  idea --> decide --> col2 --> ship
```

Amber: a human decision. Blue: an independent check. The playbooks behind
each step are in [`plugin/conventions/`](plugin/conventions/); the tooling that automates them
is in [`plugin/`](plugin/).

## What's here

- **[`AGENTS.md`](AGENTS.md)** — the workspace instructions every agent reads (Claude
  Code through the [`CLAUDE.md`](CLAUDE.md) stub that imports it). The workspace rules (how we
  work, decision verification, on-demand spec HTML views, environment, and
  file-opening conventions) live in [`plugin/rules.md`](plugin/rules.md), which
  `AGENTS.md` imports, so they ship with the plugin.
- **[`plugin/conventions/`](plugin/conventions/)** — six self-contained playbooks that generalize
  my way of working to any new project:
  - [Knowledge layer](plugin/conventions/knowledge-layer.md) — a version-controlled,
    domain-organized knowledge base as the foundation.
  - [Decision log (ADRs)](plugin/conventions/decision-log.md) — locked-in decisions as
    numbered, durable records.
  - [Spec-driven development](plugin/conventions/spec-driven-development.md) — brainstorm →
    spec → plan → build.
  - [Engineering practices](plugin/conventions/engineering-practices.md) — test-first,
    coding standards, and a CI + AI + human review gate.
  - [Project memory file](plugin/conventions/project-memory.md) — a checked-in `CLAUDE.md`
    per repo: build/test commands, architecture, conventions, gotchas.
  - [Session hygiene](plugin/conventions/session-hygiene.md) — short sessions, a
    per-branch handoff file, a context meter, lean exploration.
- **[`plugin/`](plugin/)** — a Claude Code plugin: the `supabase-cli`,
  `lean-context`, `audit`,
  `audit-deep`, `pr-review-respond`, `capture-learnings`, `review` and `graphify-setup` skills (`review` is a standards reviewer and a
  spec reviewer side by side, run by `/ship --full`'s review step; `graphify-setup`
  builds a private, code-only Graphify graph of the current repository,
  installing `graphifyy` only on your yes; the audits share
  a citation checker, `check-findings.py`, and a duplicate-intent pass that
  lists functions with `function-catalog.py` and compares them by domain;
  `audit --user` audits the user-scope setup outside any repo (settings, MCP
  servers, plugins and their hooks, skills, scheduled tasks) from
  `user-config-inventory.py` and writes its report to
  `~/.claude/claude-kit/audit/`; `capture-learnings` also prunes the
  `CLAUDE.md`, `knowledge/` and project-memory entries a feature made stale),
  the on-demand spec → HTML renderer, the `token-report.py`
  measurement script, a status line, and ten hooks (regenerate the spec/plan
  index after edits and at every stop; report leftover worktrees, inject the
  branch handoff, inject the lean-context rule unless `CLAUDE_KIT_LEAN_CONTEXT=0`, inject the kit map unless `CLAUDE_KIT_KIT_MAP=0`, inject the workspace rules in repos outside the kit folder unless `CLAUDE_KIT_WORKSPACE_RULES=0`,
  and nudge past a context threshold at the right moments;
  snapshot git state at session end). Install once per machine from the
  marketplace, in Claude Code:
  `/plugin install superpowers@claude-plugins-official`,
  `/plugin marketplace add alymo8/claude-kit`, then
  `/plugin install agent-kit@agent-kit`; optionally run
  `/agent-kit:statusline` to add the kit's status line. On a managed
  laptop, see "For your company admin" in the
  [setup guide](docs/setup.md#for-your-company-admin). Contributors, and
  Vibe, Codex and Cursor users, install from a checkout with
  `python plugin/install.py` instead (see the
  [setup guide](docs/setup.md)); for Vibe, `--agent vibe` installs two
  native plugins under `~/.vibe/plugins/` instead of skill links. It checks the prerequisites, links
  `~/.claude/skills/agent-kit` to this folder (a junction on Windows, a
  symlink elsewhere) so edits are live, and adds the kit's status line to
  `~/.claude/settings.json` when none is configured. Coming from the old
  name? See [upgrading](docs/setup.md#upgrading-from-the-old-name). The kit also
  provides two commands: `/new-project <name> <node|python>` scaffolds a new
  repo with every convention in place, and `/adopt-conventions <node|python>`
  adds the missing pieces to an existing one. Scaffolded CI pins every
  action to a commit SHA, Dependabot bumps the pins monthly, and
  `.github/workflows/README.md` names the checks to require. Scaffolded
  repos ship a pre-push lint hook (`.githooks/pre-push`). `/handoff` writes
  the per-branch handoff file before you `/clear`. `/ship <spec.md>` takes
  an approved spec all the way to a squash-merged, cleaned-up change on
  `main` without further check-ins: it builds test-first in one session, runs
  one fresh review, then PR, green CI, merge and clean-up, and stops only on
  red tests after three fixes, a review finding that needs a decision, or a
  refused merge. `/ship --full <spec.md>` runs the older gated pipeline
  (spec and plan gates, subagent tasks, two-axis review, capture-learnings);
  the harness bench in [`bench/harness/`](bench/harness/RESULTS.md) found
  the lean flow equal in quality at about an eighth of the cost and time
  ([ADR 0071](knowledge/decisions/0071-lean-ship-default.md)). A spec or plan can freeze
  its acceptance tests with a `- **Frozen:**` bullet; `frozen-check.py`
  checks them before every push and a changed frozen file stops the run.
  `/parallel <goal | spec.md ...>` ships several specs at once: this
  session coordinates, and each spec runs as its own child `/ship` to its
  own squash-merge on `main`, in waves of specs whose Scope In lists share
  no file (at most 3 at once by default; `--dry-run` shows the waves
  first). Goal text is first split into specs, with one approval of the
  split. Children are desktop-app sessions, or headless runs with
  `--headless`; `/ship-many <spec.md> ...` is `/parallel --headless`. A
  headless child gets 2 hours per attempt (`--minutes N`, or a repo's
  `timeout_minutes` in `.claude/ship-child.json`) and one automatic resume
  when it ends without a merge or a stop, and the run keeps the machine
  awake (a closed laptop lid still sleeps it). Rerunning the same
  `/parallel` continues a batch.
  `/ship-fast [spec.md | idea]` is the light
  path for an hour-sized POC: given an idea it first interviews you for the
  spec (at most 7 questions) and opens it for you to approve, then runs
  with no gates, a short task
  list run in parallel where it can be, one quick review and a smoke run,
  ending at a pull request with green CI that you merge (stages:
  [`docs/ship-fast.md`](docs/ship-fast.md)). `/spec-html [path]`
  renders a spec or plan (the latest one when no path is given) and opens
  its HTML view. `/docker-compact` reclaims unused space in
  Docker Desktop's virtual disk on Windows, after asking (see
  [`docs/setup.md`](docs/setup.md#docker-desktop-on-windows)). `/present [repo | spec.md [plan.md]]` (the
  `present` skill) builds a timed, self-contained HTML deck from a repo, spec or
  plan, with every slide rendered and checked by `check-deck.py`. Every deck
  closes with what was built, what was out of scope, a path-to-production
  readiness table and the ask. `/archive-session` archives the conversation
  from within it — it leaves the Vibe sessions list without being deleted —
  and restores an archived one.
  The `pr-review-respond` skill works through the review comments on
  your open PR: it triages each, shows you the actions and drafted replies
  for one approval, then fixes, pushes and replies in each thread, and
  never resolves one.

  The kit also runs in Mistral Vibe, Codex and Cursor (see the
  [setup guide](docs/setup.md#using-the-kit-with-vibe-codex-or-cursor)):
  `python plugin/install.py --agent vibe` builds the `agent-kit` and
  `superpowers` plugins under `~/.vibe/plugins/`; `--agent codex` or
  `--agent cursor` links its skills, a wrapper skill per command and a
  bundled superpowers copy into `~/.agents/skills/` and adds its
  session-start hooks to the agent.
  `/parallel`, `/ship-many`, the status line and a few hooks stay
  Claude-only.
- **[`knowledge/decisions/`](knowledge/decisions/)** — this repo's own ADRs.
- **[`docs/superpowers/`](docs/superpowers/)** — specs and plans for changes to
  the kit itself.

## Scope

By design this repo tracks **only** the files above. The project folders that also
live under `Github/` are ignored via a whitelist [`.gitignore`](.gitignore), so
nothing project-specific (or any secrets) is ever committed here.

## Developing the kit

```
pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"   # once
pytest                                                   # full suite
pytest tests/test_render_spec.py::test_title_from_h1     # one test
ruff check plugin tests                                  # lint
ruff format --check plugin tests                         # format check
```

CI runs the lint, format check and full suite on Ubuntu and Windows for every
push and PR.
Feature-sized changes go through a branch and PR; one-line doc fixes may land on
`main` directly (ADR 0006).

## License

[MIT](LICENSE).
