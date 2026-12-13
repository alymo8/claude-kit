---
title: Review standards
status: stable
last_updated: 2026-12-13
sources: []
---

Read by the standards reviewer of `claude-kit:review`, not by implementers.

## Rules

- A rerun or resume check keyed on a branch name must also match the work
  (the PR title, the spec), since slugs repeat across specs; and a
  precondition for fresh work (a green baseline) must say whether it holds
  on a resumed branch.
- When code picks "the last mentioned" item, check the dedupe keeps last
  positions: `dict.fromkeys(names)` keeps first ones, so reversing it
  tries items in first-mention order. Ask for a test that names A, B, A.
- When a change starts running an existing parser on every file in a batch
  path, check that its `except` covers every error the parser raises on
  damaged input (for `zipfile`: `zlib.error`, `NotImplementedError`,
  `RuntimeError`, `EOFError`); one bad file must not stop the batch.
- A scanner of untrusted text must decode what the model's reader decodes
  (UTF-16 and UTF-32 byte-order marks), or report the file as unscanned.
- Code that masks secrets in commands or URLs must cover more than
  `NAME=value`: `Authorization:`-style header values, PowerShell
  `$env:NAME = value` (with spaces), URL userinfo and query values. Any form
  it leaves clear (a bare `--token x`, a webhook URL path) is named as a
  limit in the spec or ADR.
- A POSIX process-tree kill must not treat the group leader's exit as the
  group's: after `SIGTERM` to the group, poll `os.killpg(pgid, 0)` (reaping
  the leader) until the grace ends, then `SIGKILL` the group. A child that
  starts its own session also needs `SIGTERM`/`SIGHUP` handlers in the
  parent, or it outlives a killed parent.
- A hook that joins several pieces of context guards each piece on its own
  (try/except per piece, an `[agent-kit]` note on stderr): one unreadable
  file must not silence every other piece through the outer catch-all.
- Code that rewrites a managed block inside a user's file refuses (exit 1,
  nothing written) when the begin/end markers are unpaired or repeated;
  cutting between mismatched markers deletes the user's own text.
- An early-exit check (an error path that returns before later steps) must
  not come before a step the spec says runs "in every case"; move the
  check after that step or into the step that needs it.
- A new skill step that reads or edits the root `CLAUDE.md` also handles a
  `CLAUDE.md` that is only `@AGENTS.md` (read and edit the `AGENTS.md`
  beside it); a fallback listed under another step does not cover it.
- A value written into a user's TOML file goes in as a basic string
  (`json.dumps(value)`), never a `'...'` literal: a path with `'` in it
  breaks the file.
- An installer error path that adds "nothing changed" must be checked
  against every step that ran before it (a restored backup, a written
  file, a removed link); and a `finally` that deletes a staging or backup
  folder must not run on an interrupt that left a plugin folder missing.
- A skill step that later reads a hashed file back (`git cat-file -p
  <hash>`) must hash it with `git hash-object -w`: plain `hash-object`
  stores nothing, so the diff or restore of an uncommitted file fails.
- A prose step with a skip or else branch must say which closing actions
  run on both branches ("Either way: commit, ..."). A closing sentence
  placed after the else clause reads as part of it, so the skip path never
  pushes.
- When a spec, ADR or instruction file names another step, skill or
  reviewer as the backstop for a check ("the plan gate's reviewer still
  reads every step"), that component's own instructions must ask it to do
  the check; otherwise the backstop does not exist.
- A rule that must hold before every push (or every run of any step that
  recurs across `/ship --full`) goes in the section each such step already pulls
  in (`ship-full.md`'s Frozen check, which `ship-finish.md` applies), not in one
  step's text; check the pushes in `ship-finish.md` too.
- A fix loop that commits and then pushes reruns the pre-push checks (the
  frozen check) after its own commit.
- Wording trimmed to fit a size budget must stay true and keep its
  consequence clause (what happens after the last retry, who uses a path).
- A script or hook that prints repository text (titles, criteria) or
  event input (a file path) calls
  `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` first, as
  `hooks/run.py` does, and the same on `sys.stderr` when it prints there:
  on Windows a piped cp1252 stream otherwise raises on `≥` or `→` and,
  inside a catch-all, drops every line (or turns a hook's exit 2 into 0).
- When a command step reuses another step ("finish step 3", "as step 8
  does"), check that guards the reused step gained (a live-run stop, a name
  suffix, a log row) do not fire on the run being resumed; name the part to
  skip.
- A script that discards work in a worktree (`git reset --hard`,
  `checkout --`, `clean`) first refuses when that worktree holds
  uncommitted changes it did not make.
