# ADR 0074: agent-kit v4, a portable, thin kit

- **Status:** accepted; amended by [ADR 0076](0076-session-chain.md) (coordinator rules, `ship` approval),
  [ADR 0077](0077-remove-spec-html-and-archive-session.md) (two extras removed)
  and [ADR 0080](0080-due-checks.md) (after-merge issues get a label and a date)
- **Date:** 2026-12-15

## Context

By v3.1.1 the kit carried about 52k words of instructions: spec and plan
gates, six playbooks, orchestration rules, a follow-up ledger, 12 hooks and
a vendored Superpowers. The kit's own benchmark found that this guidance no
longer bought quality:

- **Hard round (#102):** a plain prompt scored 0.980 and lean `/ship`
  0.982, while the gated pipeline scored 0.939 at 5–8× the cost.
- **SWE-bench (#103):** lean `/ship` scored 0.925, the gated pipeline 0.910
  and no kit 0.904, with confidence intervals spanning 0.

The kit was also written for Claude Code. Other agents had to read a
tool-mapping file first, and Vibe needed a separately built plugin copy.
The design is in
[the portable thin kit spec](../../docs/superpowers/specs/2026-12-15-portable-thin-kit-design.md).

## Decision

- **Four core skills** (`spec`, `ship`, `parallel`, `handoff`) and about 15
  lines of rules are the kit. They use only formats every major agent reads
  natively: Agent Skills folders and `AGENTS.md`.
- **Scripts live in the skill that runs them**, so a skill works wherever
  its folder is linked.
- **Specs become optional briefs** of about 10–30 lines, with no format, lint
  or gate. `ship` also takes a task in plain words. `parallel` needs briefs
  because it reads their file lists.
- **No gates.** Spec and plan gates, `ship --full`, the review skill,
  capture-learnings, frozen-file checks, spec-lint, executable-check tables
  and behaviour evals are removed. Four safety rules stay as one line each:
  - write the tests that define done first, and never weaken them;
  - clean-up never deletes a repository;
  - record lasting decisions as ADRs;
  - Docker clean-up only by the task's label.
- **After-merge checks become GitHub issues** that `ship` opens, replacing
  the committed follow-up ledger.
- **`parallel` is kept and made portable.** `run-child.py --agent
  claude|codex|pi|vibe` starts headless children. Sessions in the Claude app
  remain an option. The coordinator rules live in the skill, not in the
  workspace rules. `/ship-fast` becomes `spec` plus `ship --pr-only`, and
  `/ship-many` becomes `parallel --headless`.
- **Hooks:** only the leftover-worktree audit and the handoff load and
  refresh remain. `run.py` runs them for Codex, Cursor and Vibe, with their
  Stop event mapped to Claude's SessionEnd.
- **Runtime state** (handoffs, stop markers, `parallel.json`) moves from
  `.claude/` to `.agent-kit/`.
- **Extras:** the optional skills (audit, present, pr-review-respond,
  new-project, graphify-setup, supabase-cli, docker-compact, spec-html,
  statusline, token-report, archive-session) move to `plugin/extras/`. They
  are not installed by default; `install.py --extra <name>` links one.
- **One installer for every agent:**
  - Claude imports `rules.md` from `~/.claude/CLAUDE.md`.
  - Codex, Pi and Vibe get the rules text in their global `AGENTS.md`.
  - Cursor prints them, to paste into its user rules.
  
  `lite/`, the Vibe plugin build and `vendor/` are removed.
- **Rollback point:** v3.1.1 is tagged before the merge.

## Consequences

- Running `/ship` loads about 750 words instead of several thousand, and no
  gate rounds run.
- What the gates caught now rests on the model, one fresh review and CI. If
  quality drops, the harness check (`bench/harness/check.py`) shows it, and
  any removed piece can be restored from `v3.1.1`.
- The directory listing points at `plugin/`; a new submission is the user's
  step.
- Pi has no hooks, so in Pi a handoff loads only when asked.
- Old handoff files under `.claude/handoffs/` are not migrated.
