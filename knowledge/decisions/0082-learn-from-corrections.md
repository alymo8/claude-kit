# ADR 0082: Learn from the user's corrections once a week

- **Status:** accepted
- **Date:** 2026-12-29

## Context

The user repeats instructions, corrects the same things and approves the same
steps in many sessions across several repos. No single session can see that.
The kit had learning steps before: capture-learnings
([ADR 0031](0031-capture-learnings-at-feature-finish.md)), its Harden step
([ADR 0043](0043-harden-in-capture-learnings.md)) and its Prune step
([ADR 0053](0053-prune-learnings-at-ship.md)).
[ADR 0074](0074-portable-thin-kit.md) removed all three.

## Decision

A new extra, `learn-corrections`, runs once a week as a scheduled task and
proposes at most three changes to rules, skills or memory.

It is an extra because it reads Claude Code transcripts only and runs weekly:
a core skill has to work in every agent and is listed in every session.

How it differs from the removed steps:

| | Removed steps | `learn-corrections` |
|---|---|---|
| When | in every `ship` | once a week, outside any task |
| Source | what the agent thought it learned in one session | what the user wrote, across all sessions |
| Bar | anything worth noting | it cost the user time more than once |
| Output | committed notes with no approval | at most three proposals, applied only on a yes |
| Growth | mostly added text | prefers editing or deleting a rule |

- **A script does the filtering.** `corrections.py` keeps only records a person
  sent. It drops tool results, messages from other sessions, automated and
  injected text, pasted text and suggestion buttons, and masks values that
  look like secrets. The agent reads its digest, never the transcripts.
- **Near-equal messages are grouped by shared words.** Paraphrases are left to
  the agent. Rejected: embeddings or a model call per message, which need a
  dependency or money for a few hundred short messages a week.
- **Nothing private leaves the computer.** Reports go to
  `~/.agent-kit/corrections/`, outside every repository. A tracked file gets
  only the general rule. Test transcripts are made up.
- **Approvals that are always yes** may lead to a proposal, but never one that
  loosens a permission, a safety check or a confirmation before something
  irreversible.
- **The word budget stays at 18,500.** Repeated text in `graphify-setup`,
  `docker-compact`, `pr-review-respond`, `supabase-cli` and `audit-deep` was
  cut to make room.

## Consequences

- The script relies on fields Claude Code writes today (`origin`,
  `promptSource`). If they change, the digest goes empty rather than wrong:
  a message with no sign of a human sender is left out.
- A digest that says 0 messages in a week with sessions means the format
  changed.
- Each report says whether earlier accepted proposals worked, so a rule that
  did not help is changed or removed.
- Work in other agents (Codex, Cursor, Pi, Vibe) is not read.
