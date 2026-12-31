# ADR 0084: Close a task with a verdict, an issue and a link

- **Status:** accepted
- **Date:** 2026-12-31

## Context

The first run of `learn-corrections`
([ADR 0082](0082-learn-from-corrections.md)) read one week of the user's own
messages. Three things came back across many sessions:

- the user asked whether a session was finished or could be archived, because
  only `ship` and a coordinator's report say so;
- the user had to ask for parked research to be saved, because the rules cover
  decisions but not findings that nobody acts on yet;
- the user had to ask for the link to something they were told to open, sign in
  to or answer.

The user approved a rule for each on 2026-12-31.

## Decision

`plugin/rules.md` says, for every session and not only one that ships:

- End a task with `Ready to archive.` or what is left and who does it.
- Save parked work or research in an issue before you end. In a public
  repository, ask first: the text may hold private details.
- Link directly to whatever the user must open, sign in to or answer.

The first two extend existing rules; only the third is a new line.

## Consequences

- No limit was raised: the rules stay within 20 lines, and the plugin within
  its word budget.
- `Ready to archive.` is a statement, not permission. Archiving still needs the
  user's word (`coordinate`).
- Agents that hold a copy of the rules need `install.py` run again.
- The next weekly reports say whether the three questions became rarer. A rule
  that did not help is changed or removed.
