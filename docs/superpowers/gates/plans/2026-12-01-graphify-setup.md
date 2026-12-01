# Plan gate: graphify-setup skill Implementation Plan

- **Plan:** docs/superpowers/plans/2026-12-01-graphify-setup.md
- **Plan SHA-256:** b605e77c8eee97afb2fa4007b1eab5a6ba259b67a3a787a7a08fa56b0d5d10d5
- **Spec:** docs/superpowers/specs/2026-11-30-graphify-setup-design.md
- **Spec SHA-256:** 9d81ddfbdd20a70ef093749eddec779058df9554a2786caf4d72f738268d659d
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-12-01
- **Approved by:** /ship (auto)
- **Date:** 2026-12-01
- **Rounds:** 3 discovery + 1 verification

## Plan-introduced decisions

- The build gets an extra stop rule: it stops if `graphify install --project` writes an agent setup file under the temporary home (`.claude/`, `.agents/`, `.codex/`, `.cursor/`, `.vibe/`), because `--project` would then not be project-scoped; other home files (a cache or query log) are only recorded (Task 1 Step 4)
- Unattended scenario runs answer prompts from a fixed sheet: install yes; a new path or agent file "keep it locally"; a changed file "undo it" (no manual undo for dirty-before paths); every Ask first offer "no"; anything else the builder answers via SendMessage. A run passes only if it reaches its report; a run ending at a stop rule fails (Task 4 Step 2, reused in Task 5)
- The GREEN run starts on a dirty tree (an uncommitted edit, an untracked file, `info/exclude` deleted) while RED starts clean, and GREEN is rerun once in the same repo (Task 4 Steps 3-4)
- `graphifyy` is uninstalled from the builder machine after the runs only if it was not installed before; the PR notes say which (Task 1 Step 1, Task 5 Step 6)
- With no `GRAPH_REPORT.md`, the report prints `Hubs: none listed (this build wrote no GRAPH_REPORT.md).` and lists no hubs (Task 2 section 9)
- A hook or agent setup file written by plain `graphify install --project` (anything but `.claude/skills/graphify/`) goes through design 7's question, not a design 8 offer (Task 2 sections 6-7)
- The skill's exclude list also gains each Graphify-owned non-agent path that Task 1 finds outside `graphify-out/` (Task 2 section 4)
- `graphify-mcp` is named but not checked against its `--help`, since the `mcp` extra is not installed (Task 1 Step 2)
- The live run uses `https://github.com/pallets/click` and adds a second run in a linked worktree of the clone (Task 5 Steps 1, 3)
- The plan changes `tests/test_vibe_plugin.py` (Vibe kit skill count 21 to 22), a file outside the spec's Scope In list; the PR notes say so (Task 2)

## Findings fixed

- round 1 [blocking] The full suite never runs against the final tree: Task 5 Step 7 runs pytest, ruff and `build-lite.py --check` on the whole branch
- round 1 [blocking] False claim about the ADR index header: the fact now says `| # | Title | Status | Date |`
- round 1 [minor] Breach check per run: the hash and record comparisons run after each subagent run
- round 1 [minor] `watch` and `graphify-mcp` not checked: Task 1 saves `watch --help` and records the `mcp` extra
- round 1 [minor] PR notes never reach the PR: the executor context says the PR description includes `graphify-pr-notes.md`
- round 2 [blocking] No rule for `install --project` writing outside the repo: Task 1 Step 4 stops the build on a home agent setup write
- round 2 [minor] Answer sheet vs dirty-before paths, rerun mtime baseline, `uv tool list` in the breach records, exclude "missing entry" wording, absolute help file paths, Task 1 scratch repo clean-up: fixed
- round 3 [blocking] The new skill breaks `tests/test_vibe_plugin.py`: Task 2 updates the count to 22, runs and commits it
- round 3 [blocking] The skill could run `graphify watch` on a yes: it is now only named as the user's next step and never run
- round 3 [blocking] Transcript location unstated: the transcript requirement is dropped; the report plus record comparisons are the check
- round 3 [minor] Task 5 sandbox location and exclude-path wording: fixed

## Open

- none
