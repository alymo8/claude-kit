# Eval rows for /ship

Part of `references/ship-full.md` (`/ship --full`), read from its step 5. Before every push `/ship`
makes in steps 5 to 9 (step 5's first push, each CI-fix push, the pushes
after the review and late-fix commits of steps 6 and 8, step 7's
capture-learnings push, and step 9's `--force-with-lease` push after the
rebase), run, from the feature worktree and after the frozen check, each row
of the spec's `## Success criteria` table whose Check is `eval` and whose
When starts with `before merge`. A stop below goes through the Stop rules
(handoff first).

## Which rows run

- A row's plugin root is the directory its Command targets: the path after
  `claude plugin eval`. It must hold `.claude-plugin/plugin.json`; other
  plugin roots in the repository do not count. If it does not, stop with
  `Stopped: eval rows could not run (no plugin root)`.
- Skip a row for this push only when the ledger has an
  `Eval-passed: <row #> <sha>` line and either `<sha>` is the current
  `HEAD`, or `git diff --name-only <sha> HEAD` lists no path under the row's
  plugin root. A resumed run applies the same rule, so a line for an older
  SHA counts only when nothing under that plugin root changed since.
- A Command that sets `--threshold` below 1.0 or `--runs` below 3: stop with
  `Stopped: eval rows could not run (threshold below 1.0 or fewer than 3 runs)`.

## The command

- First run `claude plugin eval --help` through the shell, whatever agent
  runs `/ship`. If it fails (no `claude` CLI on `PATH`, or a CLI without
  `plugin eval`), stop with
  `Stopped: eval rows could not run (claude plugin eval missing)`.
- Start from the row's Command. Add each of `--no-publish`,
  `--trust-plugin` and `--scaffold` that it lacks (the cases are the
  repository's own, gated and frozen). Set `--ablation none`,
  `--output-dir <dir>` and `--report <dir>/report.html`, replacing any value
  the Command gives for those flags, so no flag appears twice. `<dir>` is a
  new directory outside the repository: the session's scratchpad, else the
  system temp directory, so results and transcripts never land in the
  worktree.
- Add `--allow-tools` followed by each of `Edit` and `Write` that the
  `allowed_tools` of the cases the row's `--case` glob matches name, unless
  the Command already grants it, and never `Bash` or `PowerShell`:
  `claude plugin eval` refuses a shell grant where it cannot sandbox one
  (Windows). Without the grant it withholds those tools, and a case that
  edits files fails.
- Only when the environment variable `CLAUDE_KIT_EVAL_MAX_USD` is set, also
  set `--max-cost-usd` to its value. There is no default ceiling.

## Results

- Exit 0: write `Eval-passed: <row #> <HEAD_SHA>` to the ledger, then push.
- Exit 1 (a case below threshold): use `superpowers:systematic-debugging`,
  fix the prompt or code (never a frozen file), commit, run the frozen
  check (ship.md's Frozen check section), write
  `Eval-fix: <row #> <attempt> <HEAD_SHA>` to the ledger, and run the row
  again. Eval fix attempts have their own counter, separate from the CI
  counter; a resumed run counts the `Eval-fix:` lines. After 3 attempts on
  this branch with the row still below threshold, stop with
  `Stopped: eval rows below threshold after 3 fix attempts`.
- Exit 2 (the cost ceiling was hit), or any other non-zero exit (a malformed
  case, a failed scaffold, a `--case` glob that matches nothing): stop with
  `Stopped: eval rows could not run (<reason>)`.

`/ship` never merges with an `eval` row unrun or failing at the current
plugin code: when it cannot run one, it stops.
