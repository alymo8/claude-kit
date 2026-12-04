# Gate: A follow-up ledger: `after merge` checks come due and ask you keep, fix forward or simplify

- **Spec:** docs/superpowers/specs/2026-12-04-followup-ledger-design.md
- **Spec SHA-256:** 4341a730f7b7377a95a08fada5b728fb0e6da9c1c92563b108d30a809123e875
- **Verdict:** pass
- **Date:** 2026-12-04
- **Rounds:** 3 discovery + 1 verification

## Key decisions

- One committed Markdown file per `after merge` row under `docs/superpowers/followups/<spec-slug>-<row>.md`; a single ledger table and auto-memory rejected.
- A trigger's clock starts at the commit that added the entry to `origin/main` (else `origin/master`, else `main`); no network access in the script or hook; an entry not yet on that ref is never due.
- One `/ship` run is one plan file added under `docs/superpowers/plans/` on the ref; `/ship-fast` and changes without a plan do not count.
- Trigger forms: `on <date>` and `after N /ship runs [qualifier]`; anything else is unreadable. The script counts; `/follow-ups` judges a qualifier and re-arms without asking when evidence is short (missing run count, or today + 14 days for `on` entries).
- The three answers are keep, fix forward and simplify, never revert; the question is asked even when the criterion was met.
- Fix forward or simplify closes the entry and offers to start brainstorming the follow-up spec.
- `/follow-ups` always runs evidence Commands in a temporary detached worktree of the default branch's ref, removed afterwards; ledger edits go to the current working tree; it commits nothing unless asked.
- The SessionStart hook runs on startup and clear only, never writes, always exits 0.
- Lite's `/ship` writes entries; the command, hook and script are full-plugin only; `follow-ups` joins `EXCLUDED_COMMANDS`; convention text about them sits in full-only blocks.
- Entry-writing text goes in `references/followups.md` through `pr-body.md`, not `ship.md`.
- Seeds: lean `/ship` (due on merge, evidence `missed` recorded), executable-checks row 9, and this spec's own rows 6 and 10, all written by hand; other pending memory notes stay in memory.
- capture-learnings writes no pending memory note for a ledger row, and Prune rewrites matching items as `tracked in …`; the two seeded features' memory notes are rewritten by hand.
- The plan-gate exemption for `after merge` rows stays; only check 1 loses its "until the follow-up ledger exists" condition.
- Follow-up decisions only in the inbox; no generic inbox.
- New test files and eval cases are frozen; edited shared test files are not.
- ADR 0064 amends ADR 0062's last consequence; version 2.1.0.

## Findings fixed

- round 1 [blocking] This spec's own `after merge` rows have no ledger entry: added hand-written seeds for rows 6 and 10 to Scope In and Seeds.
- round 1 [blocking] "This spec's own `/ship` run exercises both" is false (plugin loads from the main checkout): replaced with a plan task that rewrites the two memory notes by hand.
- round 1 [blocking] `not enough evidence` on an `on` trigger undefined: `--rearm ENTRY YYYY-MM-DD` writes `Re-armed until:`, honoured by `--due`; `/follow-ups` uses today + 14 days; row 1 covers it.
- round 1 [minor] Test files not frozen: new test files frozen; Decisions explains why shared ones are not.
- round 1 [minor] "hand-made changes do not" count: reworded to plan-file based.
- round 1 [minor] Nested backticks in row 9 trigger: double backticks.
- round 1 [minor] Entry writing has text checks only: Decisions states row 10 is the behaviour check.
- round 2 [blocking] Plan-gate rubric's "until the follow-up ledger exists" goes stale: rubric added to Scope In, reworded, asserted in row 4.
- round 2 [blocking] Convention tells lite users about a hook and command lite does not ship: full-only blocks plus lite-only line; `scripts/build-lite.py` `EXCLUDED_COMMANDS` in Scope; row 7 extended.
- round 2 [minor] Trigger bullet wording: "the When cell's text after \"after merge: \"".
- round 2 [minor] Lean seed's Row value: Row `1`.
- round 2 [minor] `followups.py` mentions in lite: full-only blocks.
- round 3 [blocking] Plan-gate checks 5 and 8 have no "until" clause: only check 1 changes; row 4 reworded.
- round 3 [blocking] Where `/follow-ups` runs evidence commands ambiguous: always a temporary detached worktree of the ref.
- round 3 [minor] Qualified count honours a re-arm: stated.
- round 3 [minor] Row 6 repeats row 8's `--check`: row 6 checks only `--due` on `main`.

## Plan questions

- Eval case folder layout and case `name`s (existing cases are nested, `--case` matches names); what the scaffold copies into the fixture so it reaches `plugin/commands/follow-ups.md` and `followups.py`; whether the Frozen globs still cover every case file (Eval cases).
- How the `follow-ups-records` prompt supplies the answer, which tools are allowed, and the grader types for "file has Status decided" (Eval cases).
- How the scaffold creates the local `origin/main` ref; the fixture's Pass cell direction; wording the "no revert" grader so "revert is not offered" does not fail it (Eval cases).
- Whether the hook lists unreadable entries, and the why-due wording for `after N` entries (Surfacing; Triggers).
- Whether `followups_due.py` runs for Vibe, Codex and Cursor through `run.py` or joins `CLAUDE_ONLY` (Surfacing).
- How the hook imports the parsing code from `scripts/followups.py` (Surfacing).
- What `/follow-ups <entry>` does with an entry that is not due or already decided (The decision inbox).
- Whether `/follow-ups` re-runs the Command for an entry that already has recorded evidence (the lean seed) or reuses it (The decision inbox; Seeds).
- How `<repo-root>` in the lean seed's Command is filled in (Seeds).
- Whether `--rearm` exits 1 on a decided or unreadable entry; whether a `Re-armed until:` date earlier than the original is allowed (Triggers).
- Whether the `Add follow-up ledger entries` commit runs the suite, lint and frozen check before its push, and whether it is pushed with the capture-learnings commit (Writing entries).
- When in the run the two memory notes are rewritten, and how the old Prune is kept from marking them `done` (capture-learnings).
- Whether row 9's qualifier counts from the seed's start commit or from #86's merge (Seeds).

## Open

- none
