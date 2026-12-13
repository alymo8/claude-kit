# ADR 0072: A two-level harness check, quick and full, run by hand

- **Status:** accepted
- **Date:** 2026-12-13

## Context

The harness bench (`bench/harness/`, [ADR 0071](0071-lean-ship-default.md))
compared fixed variants, each an edit of the plugin at one commit, so it
could not check the next change against today's kit. Repeating its two
harder rounds (the hard synthetic round and the SWE-bench round) in full
cost about $640 and more than a day.

## Decision

- **Two levels.** `python bench/harness/check.py quick` runs the 6 hard
  synthetic tasks, candidate against baseline, 1 rep each (about $15–25,
  30 minutes, no Docker). `check.py full` adds 6 of the 18 SWE-bench
  instances, 2 reps each (about $80–100 more, a few hours, Docker): the
  five that separated variants plus one control.
- **Arms are ref variants.** A `<label>@<git-ref>` variant is `plugin/` at
  that ref, unedited, run with `/agent-kit:ship`. The candidate defaults to
  `HEAD`, the baseline to `origin/main`.
- **The pass rule, per suite:** mean paired quality difference ≥ −0.02, and
  the median of per-task cost and time ratios (candidate ÷ baseline) at
  most 1.20. A suite with more than a third of its tasks lacking a run on
  both arms is incomplete. The verdict is FAIL over INCOMPLETE over PASS.
- **Paired per-task ratios, not pooled medians:** task costs differ
  tenfold, so a pooled median mostly measures which tasks ran.
- **Manual.** Neither `/ship`, a hook nor CI runs the check: every run
  spends real usage. `AGENTS.md` says when to run each level.

## Consequences

- A change to what an agent loads during `/ship` carries a quick verdict
  line in its PR body; a major version bump carries a full one.
- The fixed variants and `PLUGIN_REF` are unchanged, so the published
  rounds stay reproducible.
- A narrow miss names a rerun with more reps; a self-check of `main` that
  fails with no defect means the thresholds need widening (fix forward).
