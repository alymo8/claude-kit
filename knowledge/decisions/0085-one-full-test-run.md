# ADR 0085: One full test run per change

- **Status:** accepted
- **Date:** 2027-01-02

## Context

`ship` asked for the whole test suite up to five times per change: before the
work, after each piece, after the review fixes, after merging `main`, and again
on `main` after the merge. In a small repo that is free. In a project repo with
a large suite, one run took over an hour and a half on a busy laptop, and the
flow multiplied it. The user asked for related tests while building, the full
set once before merging, and no repeat afterwards when that exact version
already passed.

## Decision

- **While building, and after review fixes: the related tests.** When the agent
  cannot tell which tests are related, it runs the full suite.
- **A new branch starts from green** when CI passed on the commit it starts
  from. Otherwise the tests around the change run first.
- **One full run, on the version that merges.** `ship` merges `origin/main`
  into the branch before it pushes, so the run covers the combined code. Green
  CI is that run when CI runs the tests; else the suite runs locally and the
  PR names the commit, so a resumed run knows. Nothing else merges. When
  `main` moves again, that is a new version and it gets its own full run.
- **After the merge, compare before running.** When `origin/main` holds exactly
  the files of the merged PR's head, and that head passed, nothing runs again.
  On any difference or doubt, CI on `main` must be green if it runs the tests
  there; else the suite runs as before.
- `parallel` checks the end of a batch the same way. Versions of a UI change
  run their related tests; the full suite waits for the one the user picks.

Rejected: skipping the check after a merge altogether. Two changes that each
pass can still break each other, and the comparison costs nothing.

## Consequences

- A test that breaks far from the change is found at the full run, later than
  before, but still before the merge.
- "Related" is the agent's judgement or the repo's own tool for it. The full
  run is what makes a wrong guess harmless.
- The plugin's instruction text does not grow: the new wording was paid for
  with cuts in those files and in the plugin's README.
