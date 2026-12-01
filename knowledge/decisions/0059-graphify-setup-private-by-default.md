# ADR 0059: graphify-setup is private and code-only by default

- **Status:** accepted
- **Date:** 2026-12-01

## Context
Graphify (PyPI package `graphifyy`, CLI `graphify`) parses a repository into
a knowledge graph that a coding agent can query instead of searching file by
file. It pays off on a large repository the user is getting to know, such as
a client codebase. Its defaults are not safe for client code:
`graphify install` adds Claude Code hooks to every repository, full
extraction sends documents to an LLM, a hosted MCP server exists, and its
output folder lands untracked in the repository.

Spec:
[docs/superpowers/specs/2026-11-30-graphify-setup-design.md](../../docs/superpowers/specs/2026-11-30-graphify-setup-design.md).

## Decision
- **Full agent-kit only (D1).** The `graphify-setup` skill lives in
  `plugin/skills/`; `agent-kit-lite` does not get it. Rejected: a personal
  skill outside the kit.
- **Private, code-only defaults (D2).** The graph is built with
  `--code-only` and `GRAPHIFY_BACKEND=none`, Graphify's files are excluded
  through `.git/info/exclude` (never `.gitignore`), and the agent hint is
  installed with `graphify install --project` only. No global hooks, git
  hook or hosted MCP server; anything more is asked first.
- **Installing needs a yes (D3).** `graphifyy` is downloaded and installed
  only after the user says yes, as the kit's rules require for a download.
- **Stop on a changed tracked or agent setup file; undo only on a yes
  (D4, D9).** The skill records the working tree's state first, hashing
  files that were already dirty instead of refusing to run. If a tracked
  or agent setup file changed, it stops and offers to undo only paths that
  were clean before, and only on a yes. Rejected: restoring automatically,
  which could discard the user's own edits.
- **The installed CLI wins on command details (D6).** The skill follows
  the installed `graphify` CLI over the spec, except the three pinned
  spellings `--code-only`, `GRAPHIFY_BACKEND=none` and `--project`: when
  the CLI lacks one, the build stops instead.
- **Only Graphify's own paths are excluded without a yes (D10).** An
  excluded agent file would be active without a yes and would hide a real
  file at that path from git. The project-scoped Graphify skill folder
  (`.claude/skills/graphify/`) is the one agent file accepted without a
  yes.

## Consequences
- `agent-kit-lite` does not get the skill; only its version moves to 1.3.0.
- Keeping the graph current (`graphify watch`, a git hook) and the hosted
  MCP server stay outside the skill; the report only names them.
- The skill follows whatever the installed CLI accepts, except the three
  pinned spellings, so a Graphify release that renames one of them stops
  the setup until the skill is updated.
