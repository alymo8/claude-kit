# Gotchas when developing the kit

Things that cost time in past runs and are not obvious from the code.

## Tests and lint

- The serial full `pytest` run takes 15 to 18 minutes on Windows, past the
  Bash tool's 600-second limit: run it with `run_in_background: true` and
  wait for the completion notice. In a `/ship` worktree with
  `pytest-xdist` installed, `pytest -n auto -o addopts="" -q` takes about
  5 minutes and fits in the foreground; never use `-n auto` in the main
  checkout (see Main checkout). Tell subagents the same. A subagent that
  starts the serial suite in the background hands back before it ends,
  its work uncommitted: give implementers `-n auto` or targeted tests, and
  let the main session run the full suite after each task commit.
- The root `.gitignore` ignores every top-level path (`/*`) and lists the
  kept ones (`!/CLAUDE.md`, ...). A new top-level file or folder (such as
  `.gitattributes` or `bench/`) stays untracked, and `git add` refuses it,
  until you add a `!/<file>` or `!/<folder>/` line.
- Git Bash's `sed -i` rewrites a CRLF working-copy file with LF endings.
  Patch CRLF files with the Edit tool or a Python script that reads and
  writes bytes. To restore CRLF after committing, delete the file and run
  `git checkout -- <file>`.
- The secret-scan workflow downloads gitleaks from GitHub releases, and a
  `curl: (22) ... 403` there is a download failure, not a finding: rerun
  it with `gh run rerun <id> --failed`.
- `pyproject.toml` already sets `addopts = "-q"`, so `pytest -q` runs at
  `-qq` and prints no summary line. Run plain `pytest` (or
  `pytest -o addopts=""`) when you need the pass count.
- Test code written in a plan is copied verbatim into `tests/`, so it must
  fit ruff's 88-character line limit; a longer line fails
  `ruff format --check plugin tests`. `ruff format` never splits a long
  string literal (E501 stays), so split it by hand in the plan, but it
  joins a split string or wrapped signature back onto one line when that
  fits in 88 characters, so split only what would not fit.
- `test_relative_markdown_links_resolve` checks every tracked `.md`, specs
  included. It skips fences and inline code spans (a span may wrap lines but
  not cross a blank line), so a link-shaped example in prose outside code
  still fails it: put it in backticks or describe the shape.
- Writing test code through a bash heredoc into a Python script turns
  `\n` escapes inside string literals into real line breaks, so the
  test file no longer parses. Edit test files with the Edit tool. The
  same goes for `\x00` in a patch run through `python -c` or a heredoc:
  it lands as a real NUL byte and Python fails with `source code string
  cannot contain null bytes`. Put patch scripts in a file first. A regex
  `\b` patched in the same way (or through a `sed` replacement) lands as a
  backspace byte (0x08) or a bare `b`, the tests still parse, and the
  pattern silently stops matching; check with `grep -c $'\x08' <file>`.
- A Claude Code session (and so the shell that runs `pytest` in it) sets
  `CLAUDE_PROJECT_DIR`, and `clean_env()` keeps it: a test of a script's
  current-folder default must drop it (`env.pop("CLAUDE_PROJECT_DIR", None)`).
- Measure a tracked file's size with `git show HEAD:<path> | wc -c`, not
  `wc -c <path>`: the working copy is checked out with CRLF and reads a
  few hundred bytes larger than the stored LF file.
- A Python script that rewrites a Markdown file must open it with
  `encoding="utf-8"` (and `newline=""` to keep CRLF): the Windows default
  is cp1252, which fails mid-write on the rubrics' non-ASCII characters
  and leaves the file truncated.
- Appending to a CRLF file with a bash heredoc mixes line endings, and
  `ruff format --check` then flags the file. Run `ruff format <file>`.
- Git before 2.32 ignores `GIT_CONFIG_GLOBAL`, so a test that hides the
  user's git identity with it still sees the real one on such a machine.
  Also point `HOME`, `USERPROFILE` and `XDG_CONFIG_HOME` at `tmp_path`.
- CI runners have no git identity; this machine has one. Code that adds
  `-c user.name=...` when none is set takes a different path on CI, so a
  fake `git` that matches `args[0] == "commit"` passes here and fails there.
  Match `"commit" in args`, and run identity-sensitive tests once with
  `GIT_CONFIG_GLOBAL`, `HOME` and `USERPROFILE` pointed at an empty folder.
- A hook must exit 0, but argparse errors raise `SystemExit`, which
  `except Exception` does not catch: a hook with argparse catches
  `(Exception, SystemExit)` around `parse_args`.
- `ruff format --check plugin tests` (ruff 0.16) includes `.md` files and
  formats the Python fences inside them, so a code block in a skill must be
  ruff-clean and its reformatting can push a line-capped skill over its cap.
- The kit version lives in `plugin/.claude-plugin/plugin.json` and is
  pinned in `tests/test_kit.py::test_manifest_is_v4`; bump both in the same
  commit. Parallel PRs often take the same version and ADR number: after
  merging `main`, bump again and renumber the ADR (file, title, index row
  and any links).
## Worktree-isolated sessions (`ship`)

- Under `/ship`, a background full-suite run in the feature worktree while
  the next task's implementer edits it reports that implementer's
  half-done files as failures or format diffs. To check a finished task's
  commit alone, run the suite in a detached copy:
  `git worktree add --detach <scratchpad>/tN <sha>`, then remove it.
  `test_size_cap` fails there when the rules inject is near its cap: the
  inject holds the checkout's absolute plugin path twice, and the
  scratchpad path is longer; recheck that test in the feature worktree.

- The isolation guard refuses Bash commands it cannot prove stay inside the
  session's worktree: shell variables in paths (`rm "$M/$f"`), heredocs
  feeding `python` that mention git, `$(...)` around a script, and chained
  git commands aimed at another worktree. Use literal absolute paths, one
  plain command per call, the Edit tool for file edits, and
  `git -C <worktree>` from subagents working in task worktrees.
- A heredoc fed to `python` inside a longer command line is refused even
  when it does not mention git. Write the script to the scratchpad with
  the Write tool and run `python <scratchpad>/script.py <args>`.
- In Git Bash, take `<tmp>` from `cygpath -m "$TEMP"`. An empty `<tmp>`
  (a failed `python -c` quoting the backslash in `tempfile`) makes
  `git worktree add /claude-tasks/...` resolve under the Git install
  (`Permission denied`) yet still create the `-task-N` branches: delete
  them before retrying.
- A final-review fix that adds behaviour the spec does not name (say, a new
  CLI refusal) is flagged as scope creep by step 6's `agent-kit:review` and
  removed again. Take only final-review fixes that the spec or plan backs;
  park the rest in the ledger.
- A feature worktree made with `git worktree add -b feat/<slug> <path>
  origin/main` tracks `origin/main`, so `handoff.py state` reports
  "upstream: origin/main". The first push must be
  `git push -u origin feat/<slug>`.
- Resuming `/ship` on a feature branch that `main` has moved past: rebase
  it onto `origin/main` first. The gate records still verify (they hash
  only the spec and plan), so settle the plan's stale values (version, ADR
  number, moved paths) with `Ruling:` lines in the SDD ledger, and point
  each task subagent's prompt at those lines.
- Scenario runs through a sandbox wrapper (with and without a new skill):
  the "without" subagent can find the new skill in the worktree and follow
  it, so its prompt must forbid reading the skill's files. Say that every
  Bash call starts with the wrapper (`bash <sandbox.sh> bash -c '...'`), or
  subagents run `cd`, `printf` or `tee` outside it and void the run. Keep
  the builder's records in a folder the run never writes to: a skill's own
  temp file of the same name overwrote one.

## Why `ship` says what it says

The skills keep the rules and leave out the reasons; the reasons are here.

- **PR title through the Bash tool, in single quotes:** PowerShell's
  native-argument quoting drops `"` and mangles non-ASCII; single quotes
  keep backticks and `$` literal; a literal command passes the worktree
  isolation guard, which refuses command substitution.
- **Merge from the main checkout:** `gh pr merge` can fail inside a worktree,
  and Windows cannot remove the worktree you stand in.
- **Print-mode wait ceiling:** `claude -p` ends a `run_in_background`
  command after 10 minutes (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`), so
  `run-child.py` sets it to `0` for headless `parallel` children.
- **Background Bash timeout is not enforced:** a `run_in_background`
  command ignores its timeout (one child ran about 7 hours), so the 2-hour
  limit lives in `run-child.py`, which kills the whole process tree.
- **Why a resume skips a child that wrote a stop marker:** lean `/ship`
  writes `.agent-kit/ship-stop/<slug>.md` in the main checkout only when a
  stop rule fires; `run-child.py` counts it only when modified after the
  attempt started, so a marker left by an earlier run does not block, and
  only when the attempt ended on its own: a live child once wrote the marker
  as a progress note just before its time limit, which blocked the resume.
- **Why the runner compares `mergedAt`:** on a rerun the PR was opened by
  an earlier attempt, so `createdAt` predates this attempt even when this
  attempt merged it.
- **Before resuming a child with `claude -p --resume <session_id>`:** the
  resumed run's `total_cost_usd` and `modelUsage` already include the
  earlier runs' spend (Claude Code 2.1.277+), so `run-child.py`'s sum of
  attempt costs would count it twice. The rendered system prompt,
  `--append-system-prompt` included, is recorded on the first request and
  replayed as-is on every resume until compaction, whatever text the new
  launch passes. A killed attempt writes no JSON result and no session
  totals.
- **`docker-compact`'s diskpart call:** its script sits in a short, fixed
  folder because the session scratchpad failed on a long-path error
  (2026-10-21) and diskpart's `/s` has quoting problems; `-ArgumentList` is one
  quoted string because Windows PowerShell 5.1 does not quote list elements, so
  a `%TEMP%` path with a space would split.
- **Git lock retry:** every worktree shares one `.git` directory, so
  concurrent worktrees (`parallel` children) collide on its lock files.

## Scripts on Windows

- Headless Edge (`--headless=new --window-size=W,H --screenshot`) never lays a
  page out narrower than about 540 pixels: a smaller W cuts the right side off
  the image. Capture at 640 or more, or with a browser tool that emulates a
  phone.
- Parallel sessions share `%TEMP%`: a helper script saved there under a short
  name can be replaced by another session's before you run it. Keep helper
  scripts in the session's own scratch folder.
- Python's stdout is cp1252 when piped on Windows, so printing a path
  with characters outside cp1252 raises `UnicodeEncodeError`. A script
  that prints filesystem paths calls `sys.stdout.reconfigure(encoding="utf-8")`
  first, as `docker-disk.py` does. Do not use `errors="replace"`: it turns
  non-ASCII into `?`, which hides it from callers that check for it.
- Docker Desktop's resource saver stops the `docker-desktop` distro when
  idle, so `docker-disk.py` prints `used ?` (it never starts the distro).
  To compare its numbers by hand, run `docker info` first to wake it.
- Git paths with `"`, `\`, a tab or a newline: git C-quotes them in
  newline-separated output even with `core.quotepath=off`, so parse
  `ls-tree`/`log --name-only` with `-z`. Windows cannot create such files,
  so their tests are `skipif win32` and run only in CI. To check one
  locally, build the commit with plumbing in a scratch repo:
  `git config core.protectNTFS false`, then
  `git update-index --add --cacheinfo 100644,<blob>,'t/q"x.py'` and commit.
- Claude Code transcripts write one `assistant` record per content block,
  each repeating the same `message.id` and `usage`. `token-report.py`'s
  turn count, token totals and token restart simulation count every record
  (about twice the real calls); `--dollars` and `--ship` count each
  `message.id` once. Compare like with like.

## Hooks

- Claude Code injects at most 10,000 characters of a hook's
  `additionalContext`. Above that, only a preview reaches the session.
  Keep a size test with a margin (`workspace_rules_inject.py` is capped at
  9,500 and injects about 9,440 since v2.5.0 from
  `<repo-root>/.worktrees/<name>`; the count includes the checkout's
  absolute plugin path twice, so a longer path measures more; measure with
  `echo '{}' | CLAUDE_PROJECT_DIR=/tmp python plugin/hooks/workspace_rules_inject.py`
  and keep about 50 characters spare). A new `plugin/rules.md`
  section must trim older wording to fit: plan it, don't discover it at
  `test_size_cap`.
- To run a hook by hand on Windows, pipe its stdin from Bash
  (`echo '{}' | python plugin/hooks/<hook>.py`). PowerShell 5.1's
  `'{}' | python ...` sends a UTF-8 BOM, and hooks that parse stdin as JSON
  (`handoff_inject.py`) print `Unexpected UTF-8 BOM`; Claude Code itself
  sends none.
- Check a marketplace install without touching your own config: set
  `CLAUDE_CONFIG_DIR` to a scratch folder, then
  `claude plugin marketplace add <worktree>` and
  `claude plugin install agent-kit@agent-kit`. The install path is under
  `agent-kit@agent-kit` in `<config>/plugins/installed_plugins.json`; run
  the SessionStart commands from `<installPath>/hooks/hooks.json` with
  `CLAUDE_PLUGIN_ROOT=<installPath>`. Delete the folder afterwards.
  `plugin install` works there without a sign-in, but `claude -p` prints
  `Not logged in`: ask the user to run `claude` once with that
  `CLAUDE_CONFIG_DIR` and log in, then give each headless run
  `--allowedTools` (a skill that writes a record needs `Write` and `Bash`).
- A tool call's output is not in `chunks/` while the turn runs: the live
  turn appends to `journal/<n>.jsonl` inside the session's
  `~/.vibe/logs/session/unified/<id>/` folder, and `chunks/*.json` is
  written only at turn boundaries. A script looking for fresh output
  must read `journal/` too, newest first.
- The shell tool's environment names no session (`VIBE_SESSION=1` is only a
  flag), and the server rewrites `meta.json` with every turn while
  preserving unknown-or-known fields. The one way for a command to find
  its own session is a token round trip: print a unique token in one call,
  then search the session logs for it in the next (ADR 0056).

## Main checkout

- In the main checkout, `REPO` (`tests/helpers.py`) is the workspace root,
  which also holds the sibling repos the kit ignores, `node_modules` and
  all. A test must never walk `REPO` with `rglob` or `os.walk`: it is quick
  in a `/ship` worktree and hangs in the main checkout, worst under
  `pytest -n auto`. List the kit's files with `git ls-files -z`, as
  `tracked_files()` in `tests/test_install_vibe.py` does.
- Several sessions running the full suite at once share the machine's
  cores: the serial suite takes about 5 minutes alone and over 11 with two
  other runs going. With three going at once, one run can die silently
  partway (exit 127, no failure printed): rerun it alone before trusting it.

- The installed plugin is a junction to the main checkout's `plugin/`, so
  skills and commands load from local `main`. If local `main` is behind
  (`git log --oneline main..origin/main -- plugin/`), a `/ship` run follows
  the older text; read the newer command or skill from the feature
  worktree and follow that.

- Grep a spec for private repo names before gating it, not only before
  pushing. Scope Out lines about personal memory or other projects are
  where names slip in. Rewording a spec afterwards changes its hash and
  forces a re-gate, and then a plan re-gate.
- Take a new ADR's number from `origin/main`
  (`git ls-tree --name-only origin/main knowledge/decisions/`), not local
  `main`. Renumbering after the spec gate changes the spec hash and forces
  a full re-gate.
## Harness bench (`bench/harness/`)

How to run it and what it measured: [`bench/harness/RESULTS.md`](../bench/harness/RESULTS.md).

- A resumed headless session (`claude -p --resume <id>`) reports its
  cumulative `total_cost_usd`, not the attempt's own: a run's cost is its
  last attempt's cost, never the sum.
- A subscription usage limit does not fail a headless run: the result is
  `subtype: success` with a message like "You've hit your 5-hour limit".
  `run_bench.py` treats that message as an infrastructure failure, writes
  the run to `invalid-usage-limit.jsonl` and stops the batch. Move that
  run's sandbox aside before rerunning it (`setup_sandbox` refuses an
  existing one).
- Agent Teams did not start a team in `claude -p`, even with
  `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`; the teams variant fell back to
  background subagents.
- `--plugin-dir <dir>` holding a plugin named `agent-kit` overrides the
  installed one for that run: its `rules.md` and kit map are the ones
  injected.
- Pilot a branch's `/ship` or `/parallel --headless` without GitHub: a
  local bare `origin`, `bench/harness/shim` first on `PATH`, and
  `run-child.py --exe <wrapper>` where `<wrapper>.cmd` runs
  `claude --plugin-dir <worktree>/plugin %*`. `GHSHIM_REFUSE_MERGE=1`
  makes `gh pr merge` refuse, to force a stop. In Git Bash put `/c/...`
  paths on `PATH`: a `C:/...` entry splits at its colon.
- Variants build from the plugin at commit `d96f0c8`
  (`HARNESS_BENCH_PLUGIN_REF`), so `base` stays the pre-thinning harness;
  the `shipped` variant builds from `HARNESS_BENCH_SHIPPED_REF` (default
  `HEAD`).
- In Git Bash, `ps` does not list Windows-native `python` processes, so a
  `ps | grep` wait loop ends at once. Wait on bench processes from
  PowerShell: `Get-CimInstance Win32_Process` filtered on `CommandLine`.
- SWE-bench suite (`--suite swe`, `swe.py`): swebench 5.x needs the
  `SWE-bench/SWE-bench_Verified` rows that carry `image` and `eval_script`;
  FAIL_TO_PASS/PASS_TO_PASS are a JSON string in some rows and a list in
  others. swebench reads the eval log in the locale encoding, so run with
  `PYTHONUTF8=1`. Each task image is about 4 GB and the Docker Desktop disk
  image keeps its peak size after `rmi`: run task by task and remove each
  image after its last run.
- Agents run `swe-test` in the background and leave its container running;
  on Windows that holds the sandbox's `repo/` folder open, so deleting it
  fails. `grade()` treats a failed trim as a note. Remove leftover containers
  by label (`claude-kit.task=swe-bench`).
- A Windows Update restart kills a multi-hour batch and leaves git calls
  failing with empty stderr; Docker Desktop does not restart on its own.
  After a stop, rerun with `--skip-done`.
- `judge.py --cap` is checked only before each review starts, so reviews
  already running overshoot it by up to `--workers` reviews (as `run_bench.py --cap` does
  by up to `--workers` runs); set it below the budget.
- Every bench session starts through `claude()` in `run_bench.py`, which
  cuts it off from other sessions, claude.ai connectors and artifacts.
  Before 2026-12-29 it did not: runs of a kit with the `coordinate` skill
  messaged the user's real Manager session. `SendMessage` cannot be limited
  to a run's own subagents, so it is denied. Compare only arms run under the
  same harness: absolute numbers from before that date do not carry over.
  Limit: a run that searches `~/.claude/projects` from a shell can still read
  old transcripts; it cannot contact anyone.
- `claude -p --resume` does not restore the tool and permission flags of the
  first call: pass every flag again.
