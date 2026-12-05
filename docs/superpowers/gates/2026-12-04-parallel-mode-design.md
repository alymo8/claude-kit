# Gate: Parallel mode: `/parallel` runs one goal as a coordinator plus 2-3 lanes on Agent Teams

- **Spec:** docs/superpowers/specs/2026-12-04-parallel-mode-design.md
- **Spec SHA-256:** 48da97f0a2ac015791d655ea91a101d31b3749435eb1674b1fc8f7fa4740be1e
- **Verdict:** pass
- **Date:** 2026-12-05
- **Rounds:** 1 discovery + 0 verification (re-gate during /ship after rewording one Scope sentence; earlier gates 3 + 1 each)

## Key decisions

- `/parallel` is the first slice of backlog entry 4 (goal layer), piloted by hand first; full plugin only, Claude Code only (no agent-skills wrapper), experimental; lite gets only the Coordinating sessions rule.
- The coordinator runs in the main checkout, never implements, cuts `goal/<name>` from `origin/main` without checking local `main` (ADR 0013); one live run per repo (`.worktrees/goal`).
- Release to `main` the `/ship` way: `/ship` steps 5 to 11 with the goal worktree as the feature worktree (frozen check, eval rows, review, PR with Auto-fix, one stop for the user's checks, squash-merge, clean-up).
- Engineering is decided by workers or the coordinator (prevention fixes included); business, architecture-shaping, irreversible and hard-stop questions go to the user in one "Waiting on you" block.
- The spec, plan and both gate records are written and committed in the goal worktree (given untracked copies handed over as `/ship` step 2 does); in the release the coordinator makes `/ship`'s CI, review and late-check fixes itself.
- `/parallel continue [checks: ...]` resumes a paused run or a run stopped in its release.
- Spec approval always goes to the user; plan-gate decisions are approved by the coordinator like `/ship` (ADR 0036), irreversible ones excepted; supersedes the pilot's KICKOFF rule.
- Lanes split by files touched, 2 by default, at most 3; a plan without two file-disjoint groups goes to `/ship`; shared files are one lane's last item; one owner per pool row; each lane owns its STATUS file.
- The merge-time check (merging the verified sha with a `<lane>: merge <item> <sha>` subject) is the gate; the plugin-wide `TaskCompleted` hook is an early warning, inert outside a live run; it narrows ADR 0007 (exit 2 only for this gate).
- `DECISIONS.md` is before-merge only; after-merge checks go to the follow-up ledger (merged, #91), written once by `/ship` step 7 in the release.
- The run's coordination files plus `merges.txt` are archived on `main` under `docs/coordination/archive/<date>-<goal>/`.
- The coach proposes `/parallel` in Claude Code sessions only; it is not the default.
- Kit-wide Coordinating sessions rule (lite included, ADR 0066): the session that starts others is their coordinator and the only one talking to the user; children report results, questions and blockers to it; sessions started as separate sessions get Remote Control off where the agent has it (not Agent Teams teammates or headless children). The user's choice, 2026-12-04.
- The Agent Teams switches go in the launch shell or a repo's `settings.local.json`, never user-level settings.
- `token-report.py --parallel` measures owner messages, capped active minutes, unblocked asks and teammate cost; row 7 needs 2+ merges per owner active hour on the first real run.
- Evals cover question routing and the coach, not team spawning.
- The untracked next-steps drafts are committed unchanged under `docs/next-steps/archive/`, not deleted.
- ADR 0065 (parallel mode, amends ADR 0007 as "amended by 0065") and ADR 0066 (coordinating sessions), version 2.2.0.

## Findings fixed

- re-gate (lint) [blocking] L8-path on the moved drafts: the Scope sentence names the drafts by file name inside `docs/next-steps/` instead of by full path, since this change moves them into the archive.
- round 1 [blocking] Gate and agent type looked in the wrong checkout: coordinator runs in the main checkout; hook reads `.worktrees/goal/docs/coordination/LANES.md`; role copied untracked to `<repo-root>/.claude/agents/`, restart if not listed.
- round 1 [blocking] Coordination files at release unsettled: archived under `docs/coordination/archive/<date>-<goal>/` before the PR.
- round 1 [blocking] Owner messages counted non-typed records: owner message defined with exclusions.
- round 1 [blocking] Row 7 conditions unreadable: RUN-LOG gets In block and Owned cells.
- round 1 [minor] STATUS template copy, role model override, coach fixture without a running goal.
- round 2 [blocking] Release skipped `/ship` step 5: release runs steps 5 to 11.
- round 2 [blocking] Pre-flight contradicted ADR 0013: local `main` never checked.
- round 2 [blocking] No behaviour without a split: stop and recommend `/ship`.
- round 2 [blocking] STATUS edits made Owned `no`: each lane owns its STATUS file.
- round 2 [blocking] Row 7 self-reported: `merges.txt` and unblocked asks added.
- round 2 [noted] Deleting untracked drafts was irreversible: they are archived and committed instead.
- round 3 [blocking] Hook exit 2 vs ADR 0007: ADR 0007 narrowed by ADR 0065; exceptions exit 0.
- round 3 [blocking] Architecture-shaping routing contradiction: routed to the user.
- round 3 [blocking] Row 7 throughput from RUN-LOG: counted from `merges.txt`.
- round 3 [blocking] Merge not tied to a lane: merge subject `<lane>: merge <item> <sha>`.
- round 3 [blocking] Session detection by text prefix: `<command-name>` tag via `COMMAND_RE`.
- round 3 [minor] `continue` reads the handoff of `goal/<name>`.
- re-gate round 1 [blocking] No agent-skills decision: `parallel` joins `SKIP` in `agent-skills.py`; coach limited to Claude Code.
- re-gate round 1 [blocking] Ledger entries written twice: only the release's `/ship` step 7 writes them.
- re-gate round 1 [blocking] No ADR summaries, no ADR for the kit-wide rule: Design, ADRs section; ADR 0066 added.
- re-gate round 1 [minor] Stale ledger reference, ADR 0007 status wording, row 7 session window.
- re-gate round 2 [blocking] Row 7 window left out the coordinator session: start/end columns, overlap rule.
- re-gate round 2 [blocking] No resume after a release stop: `/parallel continue [checks: ...]` and release detection.
- re-gate round 2 [blocking] User-level env changes every session: setup recommends launch shell or repo settings only.
- re-gate round 2 [minor] Any tagged `parallel` record counts; "amended by" decision; coach dictation unchecked.
- re-gate round 3 [blocking] Spec, gate record and plan location: committed in the goal worktree.
- re-gate round 3 [blocking] Release fixes vs no product files: coordinator fixes in the release.
- re-gate round 3 [blocking] Row 6 did not check ADR index rows: grep added.
- re-gate round 3 [minor] ADR 0065 summary names the coach; launch line uses the invoked command.

## Plan questions

- How is `<name>` derived, and does release detection match only this run's `archive/<date>-<name>/` folder? (Design, steps 3, 10, 11; answered by the plan's D6 and D8)
- Does step 4 reuse a valid gate record for an unchanged spec, as `/ship` step 0 does? (Design, step 4)
- Grader types and fixture formats for both eval cases; exact case names vs the `--case` glob; how the coach case loads the workspace rules and the routing case reaches the reference (Eval cases)
- How `/ship` steps 5 to 11 are reused: run ledger location, first push of `goal/<name>`, Stop rules and handoff, and where the archive commit lands relative to steps 5 to 7 (step 11)
- How `goal/<name>` and the archive folder name are derived, before a spec exists for goal text (step 3)
- How `continue` tells this run's archive from earlier ones, and a crash before step 3's commit (step 10)
- Contents of the template's `## Checks` block before step 6 (Coordination files)
- Whether goal-branch git commands use `git -C <repo-root>/.worktrees/goal`, and step 9's rebase vs merge on a merge-heavy goal branch (steps 8, 11)
- Where the reassignment note lives (LANES.md or RUN-LOG) for row 7 (step 8)
- How the coach eval sandbox loads the full-only rules section (Eval cases)
- When the coordinator commits its coordination-file edits so lanes see them (steps 6, 8, 9)
- Cost unit in `--parallel` (weighted tokens or dollars, `--dollars`), labelling teammate cost when `subagents/` also holds gate and review subagents, and summing a run's sessions for row 7 (Measuring)
- Whether `continue` reruns step 7 when a lane's worktree or STATUS file is missing (steps 7, 10)
- shlex mode on Windows and creating the gate-log folder (The done gate)

## Open

- none
