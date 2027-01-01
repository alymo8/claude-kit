# Decisions

Architecture Decision Records for this repo (the kit itself), following
the decision-log convention. New decisions take
the next number; superseded ones are never deleted.

| # | Title | Status | Date |
|---|-------|--------|------|
| [0001](0001-whitelist-gitignore-workspace-repo.md) | Workspace prefs repo tracks only whitelisted files | accepted | 2026-07-31 |
| [0002](0002-spec-html-is-local-view.md) | Spec/plan HTML is a local view, never committed | superseded by 0010 | 2026-09-14 |
| [0003](0003-specs-under-docs-superpowers.md) | Specs and plans live under `docs/superpowers/` | accepted; amended by 0074 | 2026-09-14 |
| [0004](0004-adrs-under-knowledge-decisions.md) | ADRs live under `knowledge/decisions/` | accepted | 2026-09-14 |
| [0005](0005-kit-is-a-skills-dir-plugin.md) | Kit is a skills-dir Claude Code plugin in `plugin/`, installed by junction | accepted; amended by 0033, 0052, 0074 | 2026-09-14 |
| [0006](0006-kit-main-gate.md) | Kit `main` gate: CI on every push; PRs for feature work | accepted | 2026-09-14 |
| [0007](0007-hooks-are-python-exit-zero.md) | Hook handlers are Python scripts that always exit 0 | accepted; amended by 0065, 0070 | 2026-09-14 |
| [0008](0008-handoff-is-gitignored-per-branch.md) | Session handoff files are gitignored, per branch, per work tree | accepted; amended by 0074 | 2026-09-18 |
| [0009](0009-no-service-backed-memory.md) | No service-backed memory in the kit | accepted | 2026-09-18 |
| [0010](0010-spec-html-on-demand-only.md) | Spec/plan HTML is rendered on demand only | superseded by 0077 | 2026-09-19 |
| [0011](0011-lean-context-favours-quality.md) | Lean context favours quality over tokens when reading code | superseded by 0074 | 2026-09-25 |
| [0012](0012-jev-triage-pilot.md) | jev triage pilot is an opt-in third-party judge | moved | 2026-09-28 |
| [0013](0013-ship-never-works-in-local-main.md) | `/ship` never works in or depends on the local `main` checkout | accepted | 2026-09-29 |
| [0014](0014-lean-context-env-switch.md) | Lean context is switched by an env var, on by default | superseded by 0074 | 2026-09-29 |
| [0015](0015-spec-gate-replaces-full-read.md) | A spec gate replaces the user's full read of a spec | superseded by 0074 | 2026-09-30 |
| [0016](0016-plan-gate-signs-off-on-new-decisions-only.md) | A plan gate, with sign-off only on decisions the plan adds | superseded by 0074 | 2026-09-30 |
| [0017](0017-parallel-plan-tasks.md) | Independent plan tasks run as concurrent subagents | superseded by 0074 | 2026-10-01 |
| [0018](0018-ship-many-headless-children.md) | `/ship-many` runs independent specs as headless `/ship` children | accepted; amended by 0071, 0074 | 2026-10-01 |
| [0019](0019-spec-grill-opt-in.md) | An opt-in grill runs between the design and the spec | superseded by 0063 | 2026-10-01 |
| [0020](0020-gates-end-with-verification.md) | Gates end with a verification round; blocking is a fixed set of classes | superseded by 0074 | 2026-10-02 |
| [0021](0021-ship-fast-skips-gates.md) | `/ship-fast` takes a POC spec to a PR with no gates | superseded by 0074 | 2026-10-06 |
| [0022](0022-ship-fast-user-driven-spec.md) | `/ship-fast` interviews the user for the spec and asks product decisions | superseded by 0074 | 2026-10-07 |
| [0023](0023-ship-fast-cleanup-on-request.md) | `/ship-fast` hands over a running POC; cleanup waits for the user | superseded by 0074 | 2026-10-07 |
| [0024](0024-ship-fast-user-approves-spec.md) | `/ship-fast`: the user reads and approves the spec | superseded by 0074 | 2026-10-08 |
| [0025](0025-present-skill-bundled-template.md) | `present` skill builds decks from a bundled template and checks every slide | accepted | 2026-10-08 |
| [0026](0026-ship-fast-app-runs-from-smoke-run.md) | `/ship-fast`: the app runs for the user from the smoke run | superseded by 0074 | 2026-10-08 |
| [0027](0027-adr-triggers.md) | ADR triggers: MUST, SHOULD, NOT REQUIRED, enforced by the spec gate | superseded by 0074 | 2026-10-10 |
| [0028](0028-pinned-actions-and-workflows-readme.md) | Pinned actions, Dependabot, and a workflows README | accepted | 2026-10-10 |
| [0029](0029-pre-push-lint-hook.md) | Pre-push lint hook in scaffolded repos | accepted | 2026-10-10 |
| [0030](0030-pr-review-respond-skill.md) | `pr-review-respond` skill: one approval, in-thread replies, never resolve | accepted | 2026-10-10 |
| [0031](0031-capture-learnings-at-feature-finish.md) | Capture learnings when a feature finishes, in its PR | superseded by 0074 | 2026-10-12 |
| [0032](0032-kit-map-inject.md) | Kit map injected at session start | superseded by 0074 | 2026-10-13 |
| [0033](0033-cross-platform-installer.md) | Cross-platform Python installer | accepted; amended by 0052, 0074 | 2026-10-13 |
| [0034](0034-workspace-rules-inject.md) | Workspace rules injected outside the kit folder | superseded by 0074 | 2026-10-13 |
| [0035](0035-process-rules-in-claude-md.md) | Process rules move from personal memory into `CLAUDE.md` | accepted; amended by 0050, 0074 | 2026-10-13 |
| [0036](0036-ship-auto-approves-plan-decisions.md) | `/ship` approves the plan gate's decisions itself | superseded by 0074 | 2026-10-16 |
| [0037](0037-lean-ship-orchestrator.md) | `/ship`'s main session coordinates; subagents write the plan and the code | superseded by 0074 | 2026-10-20 |
| [0038](0038-docker-disk-upkeep-outside-cleanup.md) | Docker disk upkeep runs outside the per-feature clean-up | accepted | 2026-10-21 |
| [0039](0039-handoff-ages-by-written.md) | A handoff ages by its Written date, not by the session-end refresh | accepted | 2026-10-30 |
| [0040](0040-personal-vault.md) | A personal vault scaffolded and served by the kit | moved | 2026-11-10 |
| [0041](0041-two-axis-review-in-ship.md) | Two-axis review in `/ship` | superseded by 0074 | 2026-11-10 |
| [0042](0042-frozen-evaluator-diff-check.md) | Frozen evaluator as a diff check and a stop rule | superseded by 0074 | 2026-11-10 |
| [0043](0043-harden-in-capture-learnings.md) | Harden step in capture-learnings | superseded by 0074 | 2026-11-10 |
| [0044](0044-surgical-diffs-and-simplicity.md) | Surgical diffs and simplicity | accepted | 2026-11-10 |
| [0045](0045-merge-danger-in-pr-bodies.md) | Merge Danger in PR bodies | accepted | 2026-11-10 |
| [0046](0046-installer-detects-os.md) | The installer detects the OS and never asks | accepted | 2026-11-15 |
| [0047](0047-untrusted-vault-content.md) | Untrusted vault content | moved | 2026-11-16 |
| [0048](0048-user-config-audit.md) | User-config audit is a mode of audit, reports outside repos, never reads secrets | accepted | 2026-11-16 |
| [0049](0049-ship-many-child-runner.md) | `/ship-many` children run through a runner with a time limit, one resume and keep-awake | accepted; amended by 0074 | 2026-11-18 |
| [0050](0050-agent-agnostic-kit.md) | The kit runs in Mistral Vibe, Codex and Cursor from one source | accepted; amended by 0052, 0054, 0074 | 2026-11-22 |
| [0051](0051-vault-tooling-split.md) | The vault tooling lives in second-brain-kit | accepted | 2026-11-23 |
| [0052](0052-published-plugin.md) | The kit is a published Claude Code plugin (agent-kit) | accepted; extended by 0054, 0055; amended by 0074 | 2026-11-23 |
| [0053](0053-prune-learnings-at-ship.md) | Prune learnings at ship | superseded by 0074 | 2026-11-23 |
| [0054](0054-vibe-native-plugin.md) | Mistral Vibe gets the kit as two native plugins built by the installer | superseded by 0074 | 2026-11-23 |
| [0055](0055-directory-listing.md) | The kit targets Anthropic's plugin directory; /new-project defaults to a sibling folder | accepted; amended by 0074 | 2026-11-24 |
| [0056](0056-archive-session.md) | /archive-session archives a session from within it through Vibe's own flag | superseded by 0077 | 2026-11-26 |
| [0057](0057-vibe-remote-install.md) | Vibe users install the kit with a one-line remote bootstrap, no checkout | superseded by 0074 | 2026-11-25 |
| [0058](0058-directory-lite-plugin.md) | A Markdown-only agent-kit-lite plugin, generated from plugin/, is what the directory lists | superseded by 0074 | 2026-11-28 |
| [0059](0059-graphify-setup-private-by-default.md) | graphify-setup is private and code-only by default | accepted | 2026-12-01 |
| [0060](0060-review-inputs-and-delta-check.md) | /ship review reads imported and nested rules, leaves out generated files, and adds one delta bug check | superseded by 0074 | 2026-11-30 |
| [0061](0061-ship-runs-without-midrun-waits.md) | /ship asks nothing mid-run: one stop for your checks before the merge, recommended answers to open questions, a status line first | superseded by 0074 | 2026-12-01 |
| [0062](0062-executable-criteria-and-behaviour-evals.md) | Success criteria are a table of executable checks, written first, with behaviour evals for prompt changes | superseded by 0074 | 2026-12-03 |
| [0063](0063-grill-and-teach-from-mattpocock-skills.md) | Grilling and teaching come from mattpocock/skills, not the kit | accepted | 2026-12-04 |
| [0064](0064-follow-up-ledger.md) | after merge checks get a committed follow-up ledger and one keep, fix forward or simplify decision | superseded by 0074 | 2026-12-04 |
| [0065](0065-parallel-mode.md) | `/parallel` runs one goal as a coordinator plus 2-3 Agent Teams lanes | superseded by 0073 | 2026-12-04 |
| [0066](0066-coordinating-sessions.md) | In a batch of sessions, the session that started the others coordinates them and alone talks to the user | accepted; amended by 0069, 0074 | 2026-12-04 |
| [0067](0067-lean-ship-per-plan-task.md) | Lean /ship measured per plan task, with split plan gating and a coordinating main session | superseded by 0074 | 2026-12-05 |
| [0068](0068-parallel-many-goals.md) | `/parallel` runs several goals per repository | superseded by 0073 | 2026-12-06 |
| [0069](0069-coordinator-playbook.md) | Coordinators brief on time, archive done children and integrate them into one branch | accepted; amended by 0073, 0074 | 2026-12-06 |
| [0070](0070-parallel-run-measures.md) | Parallel runs measure only the run, merge checks-first items as expected red, and guard the machine | accepted; amended by 0073 | 2026-12-09 |
| [0071](0071-lean-ship-default.md) | `/ship` defaults to a lean flow (`--full` keeps the gated pipeline) and the workspace rules are cut to their essentials | accepted; amended by 0074 | 2026-12-10 |
| [0072](0072-bench-check-levels.md) | A two-level harness check, quick and full, run by hand | accepted | 2026-12-13 |
| [0073](0073-parallel-on-lean-ship.md) | `/parallel` coordinates child `/ship` sessions that each merge their own spec; Agent Teams lanes retired | accepted; amended by 0074 | 2026-12-13 |
| [0074](0074-portable-thin-kit.md) | agent-kit v4: a portable, thin kit (four core skills, extras, no gates) | accepted; amended by 0076, 0077, 0081 | 2026-12-15 |
| [0075](0075-eval-factory-extra.md) | `eval-factory` is an extra that builds the eval for one AI feature; real-model runs stay manual | accepted | 2026-12-24 |
| [0076](0076-session-chain.md) | One session chain (manager, coordinators, workers) and standing approval to merge | accepted; amended by 0079, 0080 | 2026-12-24 |
| [0077](0077-remove-spec-html-and-archive-session.md) | The `spec-html` and `archive-session` extras are removed | accepted | 2026-12-26 |
| [0078](0078-present-motion-engine.md) | `present` decks animate with a motion engine inside the single-file template | accepted | 2026-12-26 |
| [0079](0079-merge-evidence.md) | `ship` shows before/after evidence before each merge; merges that users see or that touch data, permissions or money wait for a yes | accepted; amended by 0080, 0083 | 2026-12-29 |
| [0080](0080-quieter-chain.md) | Only the manager writes to the user, with one daily summary; visible-only changes can wait for one yes at release; answers are shared at once | accepted | 2026-12-29 |
| [0081](0081-due-checks.md) | `due-checks` is an extra that runs the after-merge check issues once they are due | accepted | 2026-12-29 |
| [0082](0082-learn-from-corrections.md) | `learn-corrections` proposes rule changes weekly from what the user repeats; it applies none | accepted | 2026-12-29 |
| [0083](0083-ui-versions.md) | A UI change can be picked from two or three working versions on one evidence page | accepted | 2026-12-29 |
| [0084](0084-close-a-task-clearly.md) | Every session ends a task with a verdict, saves parked work in an issue and links what the user must open | accepted | 2026-12-31 |
| [0085](0085-one-full-test-run.md) | `ship` runs related tests while building and the full suite once, on the version that merges | accepted | 2027-01-02 |
