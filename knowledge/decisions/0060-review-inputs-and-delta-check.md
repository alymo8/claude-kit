# ADR 0060: /ship review gets full repo rules, no generated files, approved plan decisions, and a delta bug check

- **Status:** superseded by 0074 (was: accepted)
- **Date:** 2026-11-30

## Context
[ADR 0041](0041-two-axis-review-in-ship.md) added the two-axis review to
`/ship` step 6. A read of that stage and of the Review sections of PRs #66
to #78 (2026-11-30) found four gaps:

- The standards reviewer got the root `CLAUDE.md` without following its
  imports. Here `CLAUDE.md` is the single line `@AGENTS.md`, and `AGENTS.md`
  imports `plugin/rules.md`, so it could see one line instead of the rules.
  `CLAUDE.md` files in folders the diff touches were not passed either.
- Fixes made after the final bug review (its own fix pass, CI fixes, the
  two-axis fixes) were never bug-checked: the other reviewers look for rule
  breaches and spec drift, not bugs.
- Generated files flooded the reviewers. In #78, 46 of 95 changed files were
  the generated `lite/` copy (about half of 8,021 added lines), read under a
  400-word answer limit.
- The spec reviewer was not told that decisions approved in the plan gate
  record are in scope, so #72's PR body had to argue one by hand.

## Decision
- **Standards files follow imports and nested files.** The root `CLAUDE.md`
  and `AGENTS.md`, every `@<path>` import (up to 5 hops), and the
  `CLAUDE.md` and `AGENTS.md` of folders the diff touches. Rejected: every
  nested file in the repo (too much input).
- **Generated paths come from `.gitattributes` `linguist-generated`**, read
  with `git check-attr`. Both reviewers get a diff command that excludes
  them and a `Left out (generated)` line; the frozen check still covers every
  path. Rejected: a list in `knowledge/review-standards.md` (kit-only); both
  sources (more to document and test).
- **A delta bug check, one round**, on everything after the last bug review:
  final-review fixes, CI fixes and two-axis fixes. It reuses
  `superpowers:requesting-code-review`. Rejected: up to 2 rounds like the
  gates (more tokens for small fix diffs); only after CI fixes (misses the
  other fixes); a new reviewer prompt.
- **The 400-word limit stays, with ranking** of findings. Rejected: doubling
  it on large diffs (excluding generated files removes most of the size).
- **The spec reviewer gets `<plan record>`**, and behaviour that an approved
  plan decision adds is not scope creep.
- **Plan answers.** `@~/`, absolute and out-of-repo imports are skipped, not
  read and not listed: they are personal or machine-specific, and the one
  outside file needed, the engineering-practices playbook, is listed by path.
  `/ship` step 6 pushes once, at its end, after the delta check's fixes. "Left"
  in the `Delta review` line means every finding not fixed: Minor findings
  and Critical or Important ones that could not be verified, listed in the PR
  body, the unverified ones marked `unverified`. `<plan record>` is `none`
  when no plan is given; a record whose `Plan SHA-256` is stale is still
  passed, because `/ship` step 4 already required a matching record.

## Consequences
- One more reviewer dispatch per `/ship` run, unless the delta check is
  skipped because no code changed after the final review.
- Reviewers see fewer files and a ranked, shorter list of findings.
- `/ship-fast` is unchanged: its step 6 uses the `code-review` skill.
- `.gitattributes` is new and `.gitignore` gained a `!/.gitattributes` line,
  because the root `.gitignore` whitelists top-level files.
- Amends ADR 0041, which stays accepted. The plugin version is 1.4.0 and
  `lite/` is rebuilt.
