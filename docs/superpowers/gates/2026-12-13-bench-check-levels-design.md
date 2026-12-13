# Gate: A two-level harness check: quick and full, a branch against `main`, one verdict line

- **Spec:** docs/superpowers/specs/2026-12-13-bench-check-levels-design.md
- **Spec SHA-256:** b9af93d0a2d27868e6ba1be85f30a882e3feec3fdc2eca10b35445c06e4aaf98
- **Verdict:** pass
- **Date:** 2026-12-13
- **Rounds:** 3 discovery + 2 verification

## Key decisions

- Two levels: quick (6 hard synthetic tasks, 1 rep, cap $40, no Docker) and full (quick plus 6 SWE-bench instances at 2 reps, cap $140, Docker), each ending in one verdict line.
- Pass rule per suite: mean paired quality Δ ≥ −0.02; median paired cost and time ratios ≤ 1.20; overall FAIL over INCOMPLETE over PASS; a suite is incomplete past one third of its tasks without runs on both arms.
- Paired per-task ratios rather than pooled medians for cost and time.
- Manual only: not run from `/ship`, a hook or CI.
- When to run it (written into AGENTS.md): quick before merging a change to `plugin/rules.md`, `commands/`, `skills/`, `references/`, `conventions/` or `hooks/`, verdict line in the PR body; full before a major version bump; a narrow miss runs the command the report names (`quick --reps 2 --cap 60`, `full --reps 3 --cap 200`).
- SWE part: 5 instances that separated variants plus control `django__django-14011`.
- Ref variants `<label>@<ref>` are unedited plugin snapshots; fixed variants and `PLUGIN_REF` stay for reproducing the published rounds.
- Defaults: candidate `HEAD`, baseline `origin/main` after a fetch; a dirty `plugin/` tree stops the check.
- Budget: run cap = remaining − $10, judge cap = remaining − $3, judge at 1 sample; overshoot reported.
- Per-check work dir with `synthetic/` and `swe/` subfolders and a shared SWE dataset cache.
- ADR 0072 records the levels, pass rule, paired ratios and manual-only stance.

## Findings fixed

- round 1 [blocking] Same-commit arms collide: arms run as `cand@<hash>` and `base@<hash>`; self-checks allowed.
- round 1 [blocking] `run_bench.py` missing from scope: added; `variants.spec_of` interface defined.
- round 1 [blocking] `--reps` in full ambiguous: synthetic always 1 rep, `--reps` sets the SWE part only.
- round 1 [blocking] Criterion 2 did not grep `check.py full`: grep added.
- round 1 [minor] "either arm" wording and caveats citation fixed; run order, suite subfolders, cap reserves, dataset cache and Docker preflight settled in Design.
- round 2 [blocking] judge.py could not find ref-variant runs: `judge.diff_of` and `swe.quarantine` use `dirname`; in scope and criterion 1.
- round 2 [blocking] Full verdict precedence: FAIL over INCOMPLETE over PASS; valid run defined; INCOMPLETE example line.
- round 2 [minor] Criterion 4 spend threshold raised to $50.
- round 3 [blocking] AGENTS.md rule unspecified: new "When to run it" section; criterion 2 greps it.
- round 3 [minor] Rerun hint names commands; criterion 4 says how a self-check FAIL is treated.
- verify 1 [blocking] Narrow-miss rule contradicted the hint: full only before a major version bump; a miss runs the named command.
- verify 1 [blocking] Rerun commands lacked budget: caps $60 and $200 added.

## Plan questions

- Full or short hash in `cand@<hash>` names and run folders? (The command, Arms)
- `<bench dir>` = `HARNESS_BENCH_DIR`, else `~/harness-bench`? (The command, Work dir)
- Which records count toward spend (`cost_total`, `sim_cost`, invalid-*.jsonl, `judge_cost`)? (The command, Runs)
- Does the dirty-tree stop apply only when an arm resolves from `HEAD`; are untracked files counted? (The command, Arms)
- Which Docker-hygiene steps does check.py add beyond `swe.Lifecycle`? (The command, Work dir)
- After a usage-limit or outage stop, does the check still judge and start the next suite; is `swe.quarantine` run? (The command, Runs)
- Reuse `report.load` for quality, keeping its unreviewed fallback? (The verdict)
- How do tests import `bench/harness` modules? (Success criteria, 1)

## Open

- none
