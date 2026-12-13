# A two-level harness check: quick and full, a branch against `main`, one verdict line

- **Status:** approved
- **Date:** 2026-12-13
- **Frozen:** `tests/test_bench_check.py`

## Purpose

The harness bench (`bench/harness/`, ADR 0071) answered one question: is the
thin harness (v3.0.0) as good as the gated one? It did that by comparing
fixed variants, each built as an edit of the plugin at commit `d96f0c8`.
That code cannot check the next change: no variant means "this branch" or
"current `main`".

The user wants the two harder rounds, the hard synthetic round and the
SWE-bench round, kept as a standing check: before a change to the harness
merges, run it against today's harness and get a pass or fail. Repeating
both rounds in full cost about $640 and more than a day, so the check comes
in two levels (agreed 2026-12-13):

- **Quick:** the 6 hard synthetic tasks, candidate against baseline, 1 rep
  each. About $15–25 at API prices, about 30 minutes, no Docker.
- **Full:** quick plus 6 SWE-bench bugs, 2 reps each. About $80–100 more,
  a few hours, needs Docker.

Either level ends in one verdict line. It passes when the candidate's
quality is within 2 points of the baseline's and its cost and time are no
more than 20% above it. The check is run by hand; `/ship` does not run it.

## Scope

**In:**

- `bench/harness/check.py` (new): the `quick` and `full` levels, the
  verdict and the report (Design, The command; The verdict).
- `bench/harness/variants.py`: a variant built from any git ref, unedited
  (Design, Ref variants).
- `bench/harness/run_bench.py`: `run_one` looks up a variant's prompt and
  environment through `variants.spec_of` (Design, Ref variants).
- `bench/harness/judge.py` (`diff_of`) and `bench/harness/swe.py`
  (`quarantine`): build a run's folder with `variants.dirname` (Design, Ref
  variants).
- `bench/harness/RESULTS.md`: the "Run it" section gains the two check
  commands.
- `AGENTS.md`, "Developing the kit": when to run each level (Design, When
  to run it).
- `knowledge/decisions/0072-bench-check-levels.md` (new) and its index row.
- `tests/test_bench_check.py` (new).

**Out:**

- Running the check from `/ship`, a hook or CI. It spends real usage, so a
  person starts it.
- New tasks. The check reuses the 6 hard tasks and 6 of the 18 SWE-bench
  instances as they are.
- `/parallel` and Agent Teams: headless runs never start them (RESULTS.md,
  Findings 3).
- `plugin/` and `lite/`: nothing in the plugin changes.

## Design

### Ref variants

A ref variant's name has the form `<label>@<git-ref>`, for example
`cand@1a2b3c4` or `base@5d6e7f8`; the label keeps two arms on the same
commit apart. A new `variants.spec_of(name)` returns `(edits, env,
prompt)` for every name: the `VARIANTS` entry for a fixed name, and
`([], {}, SHIP_PROMPT)` for a ref name. `variants.build` and
`run_bench.run_one` use it in place of `VARIANTS[name]`. `build` extracts
`plugin/` at a ref variant's ref with `git archive` and applies no edit. The
directory name (`dirname`, also used for `runs/<dir>`) replaces every
character outside `[A-Za-z0-9._-]` with `_`, so `cand@1a2b3c4` becomes
`cand_1a2b3c4`. Every place that builds a run's folder from a variant name
(`run_bench.run_one`, `judge.diff_of`, `swe.quarantine`) uses `dirname`,
so the judge finds the runs a ref variant wrote. An unknown ref exits with the git error. The fixed variants
and `PLUGIN_REF` keep working as they are, so the published rounds stay
reproducible.

### The command

```
python bench/harness/check.py quick [--candidate HEAD] [--baseline origin/main] [--reps 1] [--cap 40]
python bench/harness/check.py full  [--candidate HEAD] [--baseline origin/main] [--reps 2] [--cap 140]
```

- **Arms.** `candidate` (default `HEAD`) and `baseline` (default
  `origin/main`, after a `git fetch origin`). Both are resolved to commit
  hashes before any run, and the report names both. The arms run as
  `cand@<hash>` and `base@<hash>`. Both arms on the same commit is allowed
  (a self-check) and runs 2 × tasks × reps distinct runs. When the working
  tree has uncommitted changes under `plugin/`, the command stops and says
  to commit them: a ref variant sees only commits.
- **Tasks and reps.** Quick: `h1-orders` … `h6-jobq`, `--reps` times each
  (default 1). Full: the same synthetic part, always 1 rep, then the
  SWE-bench instances `django__django-14011`, `django__django-16263`,
  `sympy__sympy-14248`, `sympy__sympy-16597`, `sympy__sympy-17630` and
  `sphinx-doc__sphinx-7590`, `--reps` times each (default 2). In `full`,
  `--reps` sets the SWE-bench part only. Five of these instances are the
  tasks where some variant missed in the SWE-bench round;
  `django__django-14011` is a control every variant solved.
- **Work dir.** Each check gets its own folder,
  `<bench dir>/check-<YYYYMMDD-HHMM>/`, with one subfolder per suite
  (`synthetic/`, and `swe/` for full). Each subfolder is the
  `HARNESS_BENCH_DIR` of that suite's `run_bench.py` and `judge.py` calls,
  so the two suites never share a `results.jsonl`. The SWE-bench dataset
  file is copied into `swe/` from `<bench dir>/swe-cache/` when present, and
  saved there after its first download. Full checks that Docker answers and
  `swebench` imports before any run, and follows the Docker hygiene
  playbook.
- **Runs, in order.** Synthetic runs, synthetic judge, then for full the
  SWE-bench runs and the SWE-bench judge (`--suite swe`). Each
  `run_bench.py run` gets `--variants cand@<hash>,base@<hash>`,
  `--workers 2`, and as its cap the remaining budget minus a $10 reserve for
  runs in flight. Each `judge.py --samples 1` gets the remaining budget
  minus $3. The remaining budget is `--cap` minus everything spent so far in
  this check, runs and judging. The reserves keep the total near `--cap`,
  but runs already in flight can still overshoot it by a few dollars; the
  report states the final spend.
- **Output.** `report.md` in the work dir: both arms' commits, the
  per-task table (quality, cost, time, landed) for each arm, the three
  rule results and the verdict. The last line printed to the terminal is
  the verdict line.

### The verdict

Computed per suite (synthetic; for full also SWE-bench), from tasks where
both arms have a valid run (a task's value is the mean over its reps):

1. **Quality:** mean over tasks of (candidate quality − baseline quality)
   ≥ −0.02. Quality is the hard-round formula, landing penalty included.
2. **Cost:** median over tasks of (candidate cost ÷ baseline cost) ≤ 1.20.
3. **Time:** median over tasks of (candidate time ÷ baseline time) ≤ 1.20.

Paired per-task ratios are used because task costs differ tenfold; a pooled
median would mostly measure which tasks ran. The verdict is `PASS` when all
three rules hold in every suite, else `FAIL`, naming each rule that failed
and its value:

```
check quick: PASS  quality +0.004  cost ×0.97  time ×1.08  (candidate 1a2b3c4 vs baseline 5d6e7f8, 12 runs, $19.40)
check quick: FAIL  time ×1.31 > 1.20  (quality +0.001, cost ×1.12; candidate ... )
check full: PASS  synthetic: quality +0.004 cost ×0.97 time ×1.08 | swe: quality -0.010 cost ×1.05 time ×0.92  (candidate ... )
```

For `full`, the line gives each suite's three values; the report has the
same per suite. A valid run is a row in the suite's `results.jsonl`,
reviewed or not. A task without a valid run on both arms is listed in the
report and left out of the rules; a suite with more than a third of its
tasks left out is incomplete. The overall verdict is `FAIL` if any suite
fails a rule, else `INCOMPLETE` if any suite is incomplete, else `PASS`:

```
check full: INCOMPLETE  swe: 3 of 6 tasks without runs on both arms  (synthetic: quality +0.004 cost ×0.97 time ×1.08; candidate ... )
```

A narrow `FAIL` can be rerun with more reps; the report says so when a
failed rule misses by a small margin: quality by less than 0.01
(Δ ≥ −0.03), cost or time by less than 0.05 (ratio ≤ 1.25). The hint names
the command with a cap sized for its reps: `check.py quick --reps 2 --cap 60`
for a synthetic miss, `check.py full --reps 3 --cap 200` for a SWE-bench
miss.

### When to run it

`AGENTS.md`, "Developing the kit", gains this rule, worded as here:

- Run `python bench/harness/check.py quick` before merging a change that
  edits what an agent loads during `/ship`: `plugin/rules.md` or any file
  under `plugin/commands/`, `plugin/skills/`, `plugin/references/`,
  `plugin/conventions/` or `plugin/hooks/`. Put its verdict line in the
  PR body.
- Run `python bench/harness/check.py full` before a major version bump of
  the plugin. When a check misses narrowly, run the command its report
  names.
- Other changes (tests, docs outside `plugin/`, `lite/` builds, scripts)
  need neither.

### ADR

ADR 0072 records the two levels, the pass rule, the paired-ratio choice and
that the check stays manual (not in `/ship`, a hook or CI) because each run
spends real usage.

## Decisions

- **Two levels, quick and full, with the budgets and pass rule above.**
  Agreed by the user on 2026-12-13.
- **Manual, not inside `/ship`.** The user's choice of the two levels came
  with the recommendation to keep the check out of `/ship`, since it would
  add $20 or more to every change.
- **Paired per-task ratios for cost and time** (my call): the pooled
  medians in RESULTS.md mix tasks whose costs differ tenfold, which makes a
  1-rep comparison noisy.
- **The SWE-bench part uses 6 of the 18 instances** (my call): the five
  that separated variants plus one control keep the cost near the agreed
  budget.
- **Ref variants are unedited plugins** (my call): a check compares two
  versions of the kit as they are; the edit-based variants stay for
  reproducing the published rounds.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | A `<label>@<ref>` variant builds `plugin/` at that ref unedited, `spec_of` gives it the `/agent-kit:ship` prompt and no env, `dirname` sanitises it, two labels on one commit build two directories, and an unknown ref fails; the verdict function applies the three rules per suite on paired per-task values, returns `INCOMPLETE` past one third missing tasks and combines suites as FAIL over INCOMPLETE over PASS, adds the rerun hint on a narrow miss, and formats the quick and full verdict lines; `judge.diff_of` gives a `cand@<ref>` record the folder `run_one` writes; `check.py` stops on uncommitted changes under `plugin/`; the run cap passed is the remaining budget − 10 and the judge cap the remaining budget − 3 | test | `pytest tests/test_bench_check.py` | exit 0 | before merge |
| 2 | ADR 0072 and its index row exist; `AGENTS.md` and the RESULTS.md "Run it" section name `check.py quick` and `check.py full`, and `AGENTS.md` states the major-version-bump rule; this spec lints clean | test | `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-13-bench-check-levels-design.md`, `ls knowledge/decisions/0072-bench-check-levels.md`, `grep -c 0072 knowledge/decisions/README.md`, `grep -c "check.py quick" AGENTS.md bench/harness/RESULTS.md`, `grep -c "check.py full" AGENTS.md bench/harness/RESULTS.md`, `grep -c "major version bump" AGENTS.md` | lint exits 0; ls exits 0; the index grep prints 1 or more; each file has 1 or more of each of `check.py quick` and `check.py full`; the version-bump grep prints 1 or more | before merge |
| 3 | Full suite and lint pass | test | `pytest` and `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` | all exit 0 | before merge |
| 4 | A quick check of `main` against itself runs end to end and passes | manual | `python bench/harness/check.py quick --candidate origin/main --baseline origin/main` | last line starts `check quick: PASS`; 12 runs; spend under $50. A `FAIL` with no defect found means the thresholds are too tight for 1 rep: fix forward (raise the default reps or the margin) | after merge: on 2026-12-14 |
