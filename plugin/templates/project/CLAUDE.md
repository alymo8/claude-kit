# {{project_name}}

Project memory file: how to build, test, and navigate this repo. Keep it to about a
screen; update it in the same PR that makes it stale. Workspace-wide rules come
from the agent-kit plugin (injected at session start); record here only what is
specific to this repo.

**Before CI is green:** create the stack manifest with the framework's own init
(see below); the scaffolder deliberately does not.

## Setup / prerequisites

- Once per clone: `git config core.hooksPath .githooks`. The pre-push hook
  runs the same lint as CI; `git push --no-verify` skips it once.

<!-- runtimes and versions; required env var NAMES (never values); services that must be running -->

## Build, run, test

{{stack_commands}}

## Architecture in brief

<!-- where things live, the module/service boundaries, the one or two flows that explain the shape -->

## Conventions

<!-- naming, layering, error handling, migration/codegen steps, commit/branch rules that differ from the workspace defaults -->

## Gotchas

<!-- things that look wrong but are intentional; steps that must run in order; flaky areas; platform quirks -->

## Pointers

- Knowledge base: [`knowledge/`](knowledge/README.md)
- Decisions: [`knowledge/decisions/`](knowledge/decisions/README.md)
- Specs and plans: [`docs/superpowers/`](docs/superpowers/README.md)
- Session hygiene: use `agent-kit:lean-context` when exploring; `/handoff` before `/clear`.
