# agent-kit v4: a portable, thin kit

- **Status:** draft
- **Date:** 2026-12-15

## Purpose

The kit slows feature work down. It carries about 52k words of instructions:
gates, playbooks, orchestration rules and 12 hooks. The kit's own benchmark
found that this guidance no longer buys quality. In the hard round (#102), a
plain prompt scored 0.980 and lean `/ship` 0.982, while the gated pipeline
scored 0.939 at 5–8× the cost. On SWE-bench (#103), lean `/ship` scored
0.925, the old `/ship` 0.910 and no kit 0.904, with confidence intervals
spanning 0. Current models need far less steering.

The kit is also written for Claude Code: `${CLAUDE_PLUGIN_ROOT}`, Claude tool
names, Claude-only hooks, and a tool-mapping file other agents must read
first.

v4 keeps the user's daily flow (spec → ship → merged and cleaned up, one or
several at once) and drops nearly everything else. It writes that flow only
in formats every major coding agent reads natively: `AGENTS.md` rules and
Agent Skills (`<name>/SKILL.md` folders).

## Scope

### Goals

1. **Portable core** in `plugin/`. The path stays, because marketplace
   installs depend on it.
   - `plugin/rules.md`: at most about 20 lines:
     - Work in a worktree from `origin/main`.
     - Ask before scope, architecture, data or irreversible choices; make
       the engineering choices yourself.
     - Check the result before saying it is done.
     - Write the tests that define done first, and never weaken them to
       make them pass.
     - Never delete unmerged or uncommitted work.
     - Clean-up never deletes a repository.
     - A feature is done when it is merged and its worktree and branches are
       gone.
     - Record lasting decisions as ADRs in `knowledge/decisions/`.
     - Docker: label what a task creates, never run a `docker … prune`
       without that task's label filter, and never remove what existed
       before the task.
     - Keep private names out of public repos.
   - `plugin/skills/` holds exactly these core skills, each a plain
     `SKILL.md`. None names a Claude tool, `${CLAUDE_PLUGIN_ROOT}` or another
     skill by a vendor prefix. Scripts are found relative to the skill's own
     folder.
     - `ship`: takes either plain text (`ship "fix the login redirect"`)
       or a brief file. It runs today's lean flow (worktree, test-first build, one
       fresh-context review, PR, green CI, squash-merge, verify on `main`,
       clean up, report), in at most about 60 lines. `--pr-only` stops at a
       green PR for the user to merge, which replaces `/ship-fast`'s finish.
       The report ends with any non-obvious gotcha, added to the repo's
       `AGENTS.md` or `knowledge/` in the same PR. This replaces
       `capture-learnings`. Each check the brief marks as after-merge
       becomes a GitHub issue opened by `ship`, which replaces the
       follow-up ledger. Stop rules and the resume marker stay. A plain-text
       run has no file to resume from: it resumes from its branch and PR.
     - `spec`: a short interview (only the decisions the change needs),
       then a brief of about 10–30 lines under `docs/superpowers/specs/`:
       goal, in and out of scope, the files it touches, how we know it is
       done (after-merge checks marked as such). No required format, no
       lint and no gate. A brief is optional for a small change and needed
       for `parallel`. This skill replaces `/ship-fast`'s spec half and the
       Superpowers brainstorming dependency.
     - `parallel`: one goal or several specs. It plans waves of specs that
       touch disjoint files (`parallel-plan.py`, kept), starts one child
       `ship` per spec, hears them and reports a status table. Coordinator
       rules (one coordinator talks to the user; children never ask the
       user) move from `rules.md` into this skill. Children start through
       `run-child.py --agent claude|codex|pi|vibe` (today's
       `ship-child.py`, generalised: time limit, keep-awake, one resume,
       stop marker). Where the agent can start sessions itself (the Claude
       app), the skill may use that instead. `/ship-many` becomes
       `parallel --headless`.
     - `handoff`: writes the per-branch handoff file.
2. **Extras** (`plugin/extras/`): `audit` (with `audit-deep`), `present`,
   `pr-review-respond`, `graphify-setup`, `supabase-cli`, `docker-compact`,
   and these:
   - `new-project`: merges `/new-project` and `/adopt-conventions`, with
     `templates/` and `scaffold.py`. It covers the skeleton, CI per stack,
     the secret scan, the PR template, pre-push hooks and the
     ADR/knowledge folders.
   - `spec-html`: `render-spec.py` and `open-spec.py`.
   - `archive-session` (Vibe).
   - `statusline` (Claude).
   - `token-report`.

   They are portable skills where their subject allows, not installed by
   default. `install.py --extra
   <name>` installs one.
3. **Hooks, Claude only**: keep `worktree_audit` (leftover worktrees at
   session start) and handoff inject/snapshot. `run.py` keeps running them
   for Codex and Vibe. All other hooks go.
4. **One installer**: `install.py --agent claude|codex|cursor|pi|vibe`
   links the core skills into that agent's skills folder and writes the
   rules into its global rules file (Claude: the plugin and its `rules.md`
   import; others: their global `AGENTS.md` or equivalent). No tool-mapping
   file. One installer serves every agent, so the separate Vibe plugin build
   (`vibe_plugin.py`, `install-vibe.py`) goes.
5. **Removed**: spec-gate, plan-gate, `ship --full` and its references, the
   `review` skill, `capture-learnings`, `lean-context`, `parallel-tasks`,
   `/ship-fast` (folded into `spec` plus `ship --pr-only`), `/ship-many`
   (now `parallel --headless`), `conventions/`, follow-ups (command, script,
   hook, `docs/superpowers/followups/`), spec-lint, frozen-check,
   `references/agent-tools.md`, `evals/`, the kit-map,
   rules, lean-context, context-nudge, precompact and spec-edit hooks,
   `lite/` and `scripts/build-lite.py` (the main plugin is now the lite
   one), and the vendored Superpowers (`vendor/`, `vendor-superpowers.py`).
   Their tests go with them.
6. **Docs**: one ADR, `knowledge/decisions/0074-portable-thin-kit.md`, that
   supersedes the gate, playbook and agent-mapping ADRs it lists (their
   Status lines gain "superseded by 0074"). Also a README rewrite (what the
   kit is, install per agent, the four skills, extras), this repo's
   `AGENTS.md` dev notes updated, and the version bumped to 4.0.0.
7. **Open follow-ups**: each of the 10 entries in
   `docs/superpowers/followups/` is closed with a one-line reason in the
   PR body, or moved to a GitHub issue when its check still matters.
8. **Rollback point**: before the merge, `main` as it stands is tagged
   `v3.1.1` and the tag is pushed. The README says how to install from it
   and how to restore one piece (`git checkout v3.1.1 -- <path>`).

### Non-goals

- Rewriting history: old ADRs, specs and gate records stay.
- Moving `plugin/` or renaming the repo.
- Changing `bench/`, apart from pointing its variants at the new `ship`.

### Anti-goals

- A "portable" skill that still only works after reading a Claude-to-X
  mapping file.
- Moving deleted guidance into the remaining skills under new names.

### Constraints

- `/ship` keeps its approval semantics: invoking it is approval to merge.
  `parallel` likewise covers every child's merge.
- The repo is public: no private repo names or usernames in tracked files.

## Decisions taken (user, 2026-12-15)

- Niche skills move to `extras/`, not deleted.
- `parallel` is kept and made portable.
- `worktree_audit` and handoff hooks are kept.
- `check.py full` runs before merge.
- Specs become optional short briefs; `ship` also takes plain text.
- `/new-project` and `/adopt-conventions` become one extra; `spec-html`,
  `archive-session`, `statusline` and `token-report` become extras.
- After-merge checks become GitHub issues, replacing the ledger.
- The Docker, repository, test-first and ADR rules stay as one line each.
- `v3.1.1` is tagged before merge.

## Engineering choices (mine)

- The spec folder stays `docs/superpowers/specs/` to avoid churn, even
  without Superpowers.
- `/ship-fast` is not kept as a separate flow.
- `/ship-many` survives only as a flag.

## Superseded work

- `feat/pi-kit` (draft spec for a separate Pi package): Pi uses the portable
  core instead. Drop the branch after this merges.
- Open follow-ups that track removed parts are closed as "removed": parallel
  row 7, executable-checks row 9, the lean-ship per-task check and the
  coordinator batch check.
- The directory listing (#79) is resubmitted from `plugin/` after merge, by
  the user.

## Success criteria

1. `pytest` and `ruff` are green. Tests cover: the four core skills exist
   and name no Claude tool or `CLAUDE_PLUGIN_ROOT`; `rules.md` is at most 20
   lines and holds the Docker, repository and test-first rules; `ship`
   accepts plain text; installer per agent (temporary skills dir); `run-child.py`
   per-agent command lines; the kept hooks.
2. The core (`rules.md` plus the four core skills) holds at most about 5k
   words, and `plugin/` as a whole at most about 15k with extras, down
   from 52k.
3. `python bench/harness/check.py full` on this branch against `main`
   passes: quality within 2 points, cost and time no worse than +20%. Its
   verdict line goes in the PR body.
4. The `v3.1.1` tag exists on `origin` before the merge.
5. A live `ship` of a toy brief runs to merge in Claude Code and to a green
   PR (`--pr-only`) in one other installed agent (Codex, Pi or Vibe).
