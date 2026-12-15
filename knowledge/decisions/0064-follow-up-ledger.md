# ADR 0064: after merge checks get a committed follow-up ledger and one keep, fix forward or simplify decision

- **Status:** superseded by 0074 (was: accepted)
- **Date:** 2026-12-04

## Context

ADR 0062 made every success criterion a row with a When cell, and an `after merge` row names its trigger. Nothing acted on those rows: `/ship` listed them in the PR body, and the follow-through lived in private auto-memory notes ("post-merge evaluation pending"), scattered across files and read again only by chance. The lean `/ship` orchestrator (ADR 0037) is the example: its criterion was measured, missed, and no decision followed. The design is in [the follow-up ledger spec](../../docs/superpowers/specs/2026-12-04-followup-ledger-design.md).

## Decision

- **One file per row, in the repository.** Entries survive machines and sessions, show up in review, and never conflict between parallel `/ship-many` children. Rejected: one ledger table (every child edits it) and auto-memory (private to one machine).
- **Two seeds only.** The lean `/ship` and executable-checks entries are seeded. Rejected: migrating every pending memory note, which would make about ten decisions due at once.
- **Qualified triggers are counted by the script and judged by the agent.** The script counts all `/ship` runs; `/follow-ups` judges the qualifier and re-arms an entry short of evidence. Rejected: only the two exact forms, which would invalidate an approved spec's row.
- **Follow-up decisions only.** Rejected: a generic inbox with no second kind of decision yet.
- **Lite writes entries; the command and hook are full-plugin only.** Lite is Markdown only (ADR 0058). Rejected: duplicating the trigger logic in prose.
- **Fix forward or simplify closes the entry and offers brainstorming.** Rejected: keeping it open until a later spec cites it, which needs a link rule and a lint.
- **Always ask, even when met.** A met threshold can hide something only the user would notice. Rejected: auto-keep on met.
- **Never revert.** The answers are keep, fix forward and simplify.
- **A `/ship` run is a plan file added on the default branch, with no network.** The hook and script read the local remote-tracking ref. Rejected: counting merges or fetching.
- **The text goes in references, not `ship.md`.** `ship.md` is near its size limit.
- **The hook runs on startup and clear only.** Resume and compact sessions already saw the list.
- **`/follow-ups` commits nothing by default.** The user may want to batch the edits; a commit is one sentence away.

## Consequences

- Amends ADR 0062's last consequence ("`after merge` rows wait for the follow-up ledger"): they now get entries. The plan-gate exemption stays, since plans still do not check them.
- Eval cases that edit files need `--allow-tools Edit`, which `/ship` adds from the cases' `allowed_tools`; no case may need a shell, which `claude plugin eval` refuses on Windows.
- A stale clone delays a due entry until the next fetch.
