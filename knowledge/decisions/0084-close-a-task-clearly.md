# ADR 0084: Close a task with a verdict, an issue and a link

- **Status:** accepted
- **Date:** 2026-12-31

## Context

The first run of `learn-corrections`
([ADR 0082](0082-learn-from-corrections.md)) read one week of the user's own
messages. Three things came back across many sessions:

- the user asked whether a session was finished or could be archived, because
  only `ship`, `parallel` and the coordinator's and manager's reports say so;
- the user had to ask for parked research to be saved, because the rules cover
  decisions but not findings that nobody acts on yet;
- the user had to ask for the link to something they were told to open, sign in
  to or answer.

The user approved a rule for each on 2026-12-31.

## Decision

`plugin/rules.md` says, for every session and not only one that ships:

- End a task with `Ready to archive.` or what is left and who does it. This is
  for the session the user would archive, not a subagent. A coordinator or
  manager names the session it means, as `coordinate` says.
- Save parked work or research in an issue before ending. In a public
  repository, ask first: the text may hold private details. A run that cannot
  ask puts it in its report instead. An issue is for what nobody acts on yet: a
  task to be continued gets a `handoff`, and a lasting fact goes in `knowledge/`.
- Link directly to whatever the user must open, sign in to or answer.

The first two extend existing rules; only the third is a new line.

## Consequences

- No limit was raised. The rules stay at 20 lines only because some bullets
  are now long lines, and the plugin is at exactly 19,150 words, its ceiling:
  the next text added to it has to cut words first.
- `Ready to archive.` is a statement, not permission. Archiving still needs the
  user's word (`coordinate`).
- Agents that hold a copy of the rules need `install.py` run again.
- The next weekly reports say whether the three questions became rarer. A rule
  that did not help is changed or removed.
