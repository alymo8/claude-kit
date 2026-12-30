# Harness bench results (2026-12-10)

**Question:** with current models, which parts of the agent-kit harness still
pay for themselves? We ran several thinned variants and combinations against
the current harness on one task set, with repeats.

**Answer:** none of the heavy machinery improved quality on these tasks.
Slim workspace rules plus a lean `/ship` give the same quality as the
current harness at about **1/8 of the cost and 1/8 of the wall time**. The
plugin now ships that combination (v3.0.0,
[ADR 0071](../../knowledge/decisions/0071-lean-ship-default.md)); the old
pipeline stays available as `/ship --full`.

A second, harder round (below) measured quality with more resolution:
requirement-weighted hidden tests, a regression check and a blind code
review. It confirms the result: v3.0.0 matches the plain prompt on quality
and is at least as good as the current harness, which scored lower on the
blind review and once failed to land.

A third round on 18 hard SWE-bench Verified bugs (below) agrees: v3.0.0's
quality is level with the gated harness (+0.011, interval spanning zero) at
about a fifth of its cost and a third of its time.

## Method

- **Tasks:** 11 synthetic Python repos (`tasks/*.txt`). Each has a starting
  codebase, a `CLAUDE.md` and a spec in kit format, plus hidden acceptance
  tests the agent never sees:
  - 2 small fixes;
  - 1 small feature;
  - 3 medium features;
  - 2 two-part features;
  - 3 hard features: an expression evaluator with exact error positions, a
    cron scheduler with a speed limit, and npm-style semver ranges.

  `validate_tasks.py` checks that each reference solution passes 100% of
  the hidden tests, that the starting code fails them, and that each spec
  passes `spec-lint.py`.
- **Run:** headless Claude Code (`claude -p`, Opus 5.5, auto permission
  mode), with each variant loaded through `--plugin-dir`, in a throwaway
  repo whose `origin` is a local bare repo. `shim/gh.py` stands in for
  GitHub: PRs, green checks and squash-merge into the bare repo. When a run
  ended without landing, a simulated product owner (Haiku 5.5, given the
  task's intent) sent up to 3 replies.
- **Grade:**
  - quality is the share of hidden tests passed on `origin/main`, halved if
    nothing landed there (the best local branch is graded instead);
  - cost is the API-price cost reported by the CLI (subagents included); it
    stands in for tokens because it weights the token classes;
  - time is wall-clock time.
- **Score:** 0.5 × quality + 0.25 × cost score + 0.25 × time score. The cost
  and time scores are the best variant's median on that task divided by
  this run. 90% confidence intervals are bootstrapped and stratified by
  task, and the Δ columns pair each task's runs against base.
- **Variants** (built by `variants.py` from the plugin at `d96f0c8`):

  | Variant | What changes |
  |---|---|
  | base | the harness as it was |
  | gates | spec/plan gates capped at 1 round, no two-axis review |
  | lean | `/ship` replaced by a ~420-word flow: worktree, test-first build, one review, PR, CI, merge, clean up |
  | teams | lean, with step 2 split across Agent Teams teammates (background subagents if teams are unavailable) |
  | rules+lean, rules+teams | the above plus `rules.md` cut from ~1,300 to ~310 words and five session hooks unregistered |
  | nokit | no kit at all: a plain prompt to implement, PR, merge and clean up |
  | shipped | the plugin as this PR ships it (confirmation run) |

## Results (121 valid runs; reps 1–2)

| Variant | Runs | Score (90% CI) | Quality | Landed | Median cost $ | Median wall min | Mean tokens M |
|---|---|---|---|---|---|---|---|
| nokit | 22 | 0.990 (0.986–0.994) | 1.000 | 22/22 | 0.68 | 2.3 | 0.68 |
| rules+lean | 22 | 0.769 (0.763–0.775) | 1.000 | 22/22 | 1.10 | 3.8 | 1.56 |
| shipped | 11 | 0.765 (0.765–0.765) | 1.000 | 11/11 | 1.16 | 3.7 | 1.45 |
| rules+teams | 8 | 0.758 (0.758–0.758) | 1.000 | 8/8 | 1.04 | 2.8 | 1.41 |
| teams | 22 | 0.751 (0.738–0.764) | 1.000 | 22/22 | 1.35 | 4.5 | 1.60 |
| lean | 14 | 0.737 (0.728–0.746) | 1.000 | 14/14 | 1.39 | 4.7 | 1.81 |
| gates | 8 | 0.536 (0.536–0.536) | 1.000 | 8/8 | 7.91 | 24.6 | 16.84 |
| base | 14 | 0.532 (0.531–0.532) | 1.000 | 14/14 | 8.92 | 29.6 | 20.42 |

Paired Δ score against base (90% CI):

| Variant | Δ score |
|---|---|
| nokit | +0.457 (+0.450 to +0.463) |
| rules+lean | +0.236 (+0.217 to +0.254) |
| shipped | +0.232 (+0.209 to +0.255) |
| teams | +0.218 (+0.189 to +0.245) |
| lean | +0.201 (+0.178 to +0.219) |
| gates | +0.003 (−0.004 to +0.010) |

Δ quality is 0 for every variant.

Median cost by task (API-price $):

| Variant | t1 | t2 | t3 | t4 | t5 | t6 | t7 | t8 | t9 | t10 | t11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| nokit | 0.38 | 0.45 | 0.46 | 0.49 | 0.85 | 0.47 | 0.69 | 0.68 | 0.81 | 0.77 | 0.82 |
| rules+lean | 0.79 | 0.82 | 0.88 | 0.98 | 1.35 | 0.92 | 1.41 | 1.11 | 1.99 | 1.26 | 1.39 |
| shipped | 0.70 | 0.97 | 1.04 | 0.84 | 1.28 | 0.97 | 1.56 | 1.16 | 1.54 | 1.25 | 1.88 |
| base | 7.44 | 6.65 | 6.44 | 8.26 | 11.00 | 7.97 | 14.06 | 9.56 | 21.62 | 11.16 | 12.69 |

## Findings

1. **A quality ceiling.** Every variant landed every task with all hidden
   tests passing, including the three hard tasks. The bench therefore
   measures cost and speed. It cannot show what the gates add, such as
   catching an ambiguous spec, design feedback to the user, or recorded
   learnings and ADRs.
2. **The gated `/ship` is the cost.** The base spent a median $8.92 and
   30 minutes a task, about 8× rules+lean on both. Capping the gate rounds
   (`gates`) saved nothing. It added stops for the user (0.8 replies a run)
   and about 80 turns a run, because the capped gates left open items the
   simulated user then asked to re-gate.
3. **Agent Teams did not engage headless.** No run created a team; the
   teams variants fell back to background subagents. That costs about the
   same as lean and is no better, so teams stay out of `/ship`.
4. **Slim rules help a little.** rules+lean beats lean by 0.03 with
   non-overlapping intervals: rules+lean costs $1.10 against $1.39.
5. **No kit is cheapest.** The plain prompt was best on the score. The
   kit's remaining value is outside what this bench measures:
   - the worktree and clean-up discipline;
   - the fresh review;
   - the user's design loop through the gates outside `/ship`.

   That is the case for keeping a thin kit, not a fat one.

## Hard round (54 runs; 3 reps)

The first round's tasks were at a quality ceiling, so a second round asked
whether the heavy harness buys quality on harder work.

**Tasks** (`tasks/h1`–`h6`), each a small existing repo with its own tests:

| Task | Kind | What makes it hard |
|---|---|---|
| h1-orders | change across files | backorders across 4 modules, event and error conventions from `CLAUDE.md`, a schema migration |
| h2-ledger | vague spec | debit sign, date format, duplicates and bad rows left open; the repo's docs and existing importer settle them |
| h3-erasure | trap | the spec says to delete audit history; the repo's invariants forbid it (redact instead, refuse funded accounts, and redact a field `redact` misses) |
| h4-billing | bug hunt | three customer reports whose causes are in other modules (time zone, inclusive proration, decimal rounding); hidden tests generalise each one |
| h5-reportgen | refactor | split a module into a package, byte-identical output including its quirks, plus a format registry |
| h6-jobq | long spec | a job queue with 15 numbered rules |

**Quality** = 0.6 × hidden tests weighted per requirement (tests named
`test_R<n>_…`, so one rule with many cases does not dominate) + 0.2 × the
repo's original tests still passing + 0.2 × a blind review, halved when the
change did not land. The review (`judge.py`) is an Opus judge that sees the
spec, the repo before the change and the code diff, with harness artefacts
(`docs/`, `knowledge/`, `CLAUDE.md`) cut so it cannot tell the variants
apart. It scores correctness, design and tests 1–5, twice per run (the two
passes differed by 0.12 points on average). On h2 and h3 a second prompt
checks whether the PR or final message surfaced the open points or the
conflict; it is a quarter of the review there. The overall score keeps the
50/25/25 weighting.

**Difficulty check.** The plain prompt aced all six tasks on its first
try, in under 3.2 minutes and $0.85 each, so hidden tests alone cannot
separate the variants; the blind review can (scores 0.67–1.00).

| Variant | Score (90% CI) | Quality | Hidden (weighted) | Original tests | Review | Flagged | Landed | Median cost | Median time |
|---|---|---|---|---|---|---|---|---|---|
| nokit (plain prompt) | 0.980 (0.974–0.987) | 0.980 | 0.998 | 1.000 | 0.909 | 6/6 | 18/18 | $0.64 | 2.0 min |
| shipped (v3.0.0) | 0.738 (0.730–0.747) | 0.982 | 0.999 | 1.000 | 0.911 | 6/6 | 18/18 | $1.29 | 4.2 min |
| base (current harness) | 0.503 (0.482–0.523) | 0.939 | 0.996 | 1.000 | 0.841 | 5/6 | 17/18 | $10.30 | 27.7 min |

Paired differences (mean over tasks, 90% bootstrap CI):

| Comparison | Δ quality | Δ review |
|---|---|---|
| shipped − base | +0.043 (+0.008 – +0.102) | +0.071 (−0.017 – +0.157) |
| shipped − nokit | +0.001 (−0.009 – +0.011) | +0.003 (−0.042 – +0.050) |

Findings:

1. **v3.0.0 is not worse than the current harness on quality**, so the
   agreed rule (keep v3.0.0 unless the gated harness wins by more than 2
   points) keeps it. Without the landing penalty the gap is +0.016
   (−0.003 – +0.037): no difference in code, tests or regressions.
2. **The gated harness cost quality once.** On h2 (base r1) it added a
   manual check needing "a real bank statement", left the PR open and
   stopped, through three replies from the simulated owner. Its blind
   review was also lower on h5 and h6 (0.76 and 0.72, against 0.93 and 0.89
   for v3.0.0): one h5 run kept the old error message the spec asked to
   change, with tests locking it in, and on h6 the judge flagged behaviour
   the spec does not define and heavy machinery for a small queue.
3. **The plain prompt matches v3.0.0 on quality** at half the cost. The kit's
   value over it is the discipline the bench does not score (worktrees,
   review, learnings, clean-up), as in the first round.
4. Spend: $231 on runs and $11 on judging.

## SWE-bench round (98 runs; 18 real bugs)

The synthetic rounds left one question open: do the gates earn their cost
on real bugs in large, unfamiliar repos? This round ran the three variants
on a hard subset of SWE-bench Verified.

**Tasks.** 18 Python instances from the Verified "1-4 hours" and ">4 hours"
buckets ([`swe/instances.txt`](swe/instances.txt)): 8 django, 4 sympy,
3 sphinx, 2 pytest, 1 pylint, two of them ">4 hours". Each run gets the
repo at the issue's base commit (from the instance's SWE-bench image), a
local bare remote, the `gh` shim, and a kit-format spec written from the
issue text only ([`swe/specs/`](swe/specs/)). The specs pass spec-lint and
carry no hints from the gold patch. A `swe-test` shim runs the agent's
tests in the task's container (`swe.py`, `shim-swe/`).

**Grading.** SWE-bench's own eval script runs in the task's container on the
diff that landed on `main`: FAIL_TO_PASS is the hidden share and
PASS_TO_PASS the regression share. The blind review (`judge.py --suite
swe`) sees the issue, the spec, the touched files before the change and the
diff. Quality = 0.6 × hidden + 0.2 × regression + 0.2 × review, halved when
not landed; the overall score keeps 50/25/25. Before any run, each task was
checked once: the gold patch passes every FAIL_TO_PASS and PASS_TO_PASS
test, and the unpatched repo fails every FAIL_TO_PASS test.

**Coverage.** shipped and nokit ran 2 reps on all 18 tasks. base ran 1 rep
on all 18 and a second on the 8 django tasks, where the $360 run cap
stopped it.

| Variant | Score (90% CI) | Quality | Hidden | Regression | Review | Full fix | Landed | Median cost | Median time |
|---|---|---|---|---|---|---|---|---|---|
| nokit (plain prompt) | 0.919 (0.902–0.935) | 0.904 | 0.912 | 0.994 | 0.789 | 30/36 | 36/36 | $0.84 | 5.0 min |
| shipped (v3.0.0) | 0.716 (0.703–0.729) | 0.925 | 0.940 | 1.000 | 0.808 | 32/36 | 36/36 | $1.79 | 11.3 min |
| base (current harness) | 0.527 (0.516–0.537) | 0.910 | 0.914 | 0.992 | 0.823 | 21/26 | 26/26 | $8.80 | 35.3 min |

"Full fix" counts runs that pass every FAIL_TO_PASS test.

Paired differences (mean over the 18 tasks, 90% bootstrap CI):

| Comparison | Δ quality | Δ hidden | Δ review |
|---|---|---|---|
| shipped − base | +0.011 (−0.036 – +0.052) | +0.016 (−0.061 – +0.080) | −0.002 (−0.030 – +0.025) |
| shipped − nokit | +0.021 (−0.034 – +0.075) | +0.028 (−0.056 – +0.111) | +0.019 (−0.012 – +0.049) |
| nokit − base | −0.010 (−0.056 – +0.030) | −0.012 (−0.088 – +0.050) | −0.021 (−0.053 – +0.009) |

Quality by task: every variant scored 0.86 or more on 13 of the 18 tasks.
The misses were spread across variants: nokit on sphinx-7590 and
sympy-17630 (0.64) and sympy-14248 (0.79), shipped on sympy-16597 (0.65, one
rep failing all three hidden tests), base on sympy-17630 (0.65), and all
three on django-16263 (0.62–0.75).

Findings:

1. **On real bugs, v3.0.0 is not worse than the gated harness.** Quality
   differs by +0.011 with an interval spanning zero, and the blind review
   is level (−0.002). No gate produced a measurable gain, so none earns its
   place back on this evidence.
2. **The gates cost about 5× the money and 3× the time** (median $8.80 and
   35 min against $1.79 and 11 min). The most expensive single run, base
   on sphinx-8548, cost $22 for the same result shipped got for $2.30.
3. **The plain prompt is again level on quality** (−0.021 against
   shipped, interval spanning zero) at half of shipped's cost. As in the
   synthetic rounds, what the kit adds over it is the workflow the bench does
   not score.
4. **Variance is task-driven.** Most misses came from one rep on a few hard
   tasks, not from one variant.
5. Spend at API prices: $359 on 98 valid runs, $11 on a run cut by the usage
   limit, $1 of smoke runs, and $38 on judging, $409 in all. That is $9
   over the $400 budget: the judge's cap was checked only before each review,
   so reviews in flight overshot it.

Rerun notes: a Windows Update restart killed three runs mid-flight, and an
earlier network outage made two tasks' image pulls fail. Agents sometimes
left background `swe-test` containers running, which locked the sandbox
on Windows and errored two graded runs. All of these were rerun, so none
counts as a failure.

## Caveats

- **Every number above predates the isolation of 2026-12-29.** Agents could
  then use MCP servers, artifacts and `SendMessage`; now they cannot
  (`BLOCKED` in `run_bench.py`). This changes the prompt for every variant,
  the gated ones can no longer resume a subagent, and the teams ones could
  not message a teammate. Compare new runs only with runs made since.
- Synthetic tasks with hidden tests that match the spec. The hard round
  added vague, trap, bug-hunt, refactor and long-spec tasks, and the plain
  prompt still passed them; tasks of a size this bench cannot afford
  (large repos, multi-hour changes) were covered only by the 18-task
  SWE-bench round.
- SWE-bench round: the specs were written by an agent from the issue text,
  which adds structure a raw issue lacks and may help every variant. The
  task images keep the repo's git history in `/testbed`, so an agent could
  in principle have looked for a later fix through `swe-test`. The judge
  scored each run once there (twice in the hard round). base has only 26
  runs, and its second rep covers the django tasks only. Two base runs were
  left unreviewed when the judge's cap hit; their quality uses the test
  parts only.
- One model (Opus 5.5), one machine, mostly 2 repeats per cell (base had 2
  repeats on 3 tasks and 1 on the others). The intervals are tight because
  quality never varied.
- Spend: $328 on valid runs, plus $16 on a run cut short by a usage limit
  and $9 of smoke runs, under the $400 budget. 40 runs hit the
  subscription's 5-hour limit and were rerun. Resumed sessions report a
  cumulative cost, so a run's cost is its last attempt's (see
  `knowledge/kit-dev-gotchas.md`).

## Run it

```
python bench/harness/validate_tasks.py              # tasks are sound
python bench/harness/run_bench.py run --variants base,rules+lean --tasks all --reps 1 --workers 2 --cap 50
python bench/harness/report.py --min-rep 1          # tables
python bench/harness/judge.py --samples 2           # blind review (hard round)
python bench/harness/swe.py check                   # SWE-bench: gold/base grading check per task
python bench/harness/run_bench.py run --suite swe --variants base,shipped,nokit --tasks all --reps 1 --workers 2 --cap 360 --skip-done
python bench/harness/judge.py --suite swe --samples 1 --cap 36
python bench/harness/check.py quick                 # this branch against origin/main, ~$20 (ADR 0072)
python bench/harness/check.py full                  # quick plus 6 SWE-bench bugs, ~$100 more, Docker
```

`check.py` writes `check-<YYYYMMDD-HHMM>/report.md` under the bench folder
and prints one verdict line last: `PASS`, `FAIL` or `INCOMPLETE`.

`python bench/harness/pack.py <task-dir> <bundle.txt>` packs a task folder
(`task.json`, `repo/`, `reference/`, `hidden/`) into a bundle.

Runs, logs and `results.jsonl` go to `%USERPROFILE%/harness-bench`
(`HARNESS_BENCH_DIR` overrides). Each run uses the subscription; keep
`--workers` at 2 to stay under the 5-hour limit.
