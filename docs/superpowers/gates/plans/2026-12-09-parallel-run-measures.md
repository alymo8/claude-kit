# Plan gate: Parallel run measures Implementation Plan

- **Plan:** docs/superpowers/plans/2026-12-09-parallel-run-measures.md
- **Plan SHA-256:** a200b464e4de0a7a996dc9283bbd8c822ad4850b0703d9811adbac7a55da5af6
- **Spec:** docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md
- **Spec SHA-256:** e8907656d7e820062c7dea305476c162037795003a8ebaf385a5b3fca0edfe8a
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-12-09
- **Approved by:** /ship (auto)
- **Round caps:** 2 discovery, 1 verification (caller)
- **Date:** 2026-12-09
- **Rounds:** 1 discovery + 0 verification

## Plan-introduced decisions

- The detailed checks-first and machine-guard rules go in `plugin/references/parallel-runs.md`, with one-line pointers in `parallel.md` steps 3, 6, 7, 8, 10, 11 and 12, because `parallel.md` is near its 20,000-byte limit (D1, Task 4).
- The window filters records before the existing logic runs, so an in-window owner message whose previous assistant record is before `--from` counts 0 minutes and is never an unblocked ask; `is_parallel_session` still reads the whole transcript (Task 2).
- A session gets no row when its main transcript has no record in the window, even if a subagent transcript does (Task 2).
- `--from`/`--to` without `--parallel` is an argparse error (exit 2); a lone flag leaves the other end open; a time with no offset is UTC; an unreadable time is refused (Task 2).
- `"checks_first"` and `"expected_red"` are logged on the check path whether the checks pass or fail, and never on the missing-worktree or unclaimed-teammate paths (D5, Task 3).
- Expected-red entries are only lines starting `- ` at column 0 under `## Expected red`; blank lines, comments and indented lines are not entries (D6, Task 3).
- Item format `<item>: <title> (checks first) - done when <check>.`, with the task subject being the item line up to ` - done when` (D7, Tasks 4, 5).
- Keep-awake uses `request_keep_awake` with `until: "session_idle"`, is never released by the coordinator, and is requested again at each step 8 merge and each `/parallel continue`; Docker starts with `Start-Process "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"` (Windows), `open -a Docker` (macOS), `systemctl --user start docker-desktop` (Linux) (D8, Task 4).
- Start-time fallbacks: `git fetch origin pull/<n>/head` when the start commit is missing from the PR's commit list; with no merged release PR, take the start from `git log origin/main..goal/<name>`; with no start found, leave out `--from` and say so (D9, Task 4).
- Plugin version bumped to 2.6.0, with `tests/test_plugin_manifest.py`'s `test_version_is_2_5_0` renamed to `test_version_is_2_6_0` (D10, Task 6).

## Findings fixed

- round 1 [minor] The keep-awake hold can lapse while the coordinator waits on lanes: D8 and the "Machine guards" Keep awake bullet now say the hold lapses after about 5 idle minutes or 12 hours and is requested again at each step 8 merge.
- round 1 [minor] The step 10 pointer names only keep-awake: the step 10 line now says checks run on a pause follow "Machine guards" as step 8 does.

## Open

- none
