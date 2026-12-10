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

## Caveats

- Synthetic, well-specified tasks with hidden tests that match the spec
  exactly. Real specs are vaguer, and that is where gates may pay off. A
  harder or vaguer task set is the follow-up that could change this result.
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
```

Runs, logs and `results.jsonl` go to `%USERPROFILE%/harness-bench`
(`HARNESS_BENCH_DIR` overrides). Each run uses the subscription; keep
`--workers` at 2 to stay under the 5-hour limit.
