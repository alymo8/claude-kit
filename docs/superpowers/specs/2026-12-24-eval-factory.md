# Eval factory: a skill that builds the eval for one AI feature

**Goal:** given an AI feature in any repo, produce its eval: the rules it must
never break, test cases, a tested scorer, a run command, a CI check and a
findings entry. A project repo built ten of these by hand with the same shape;
they found real bugs, but seven of its AI features still have none.

**In:**
- `plugin/extras/eval-factory/SKILL.md`: `eval-factory <feature>`, for any
  language or test runner. Its steps:
  1. Read the feature's prompt, output schema, validators and callers, and any
     eval the repo already has. Reuse its helpers and layout.
  2. Propose the "must never happen" rules and pass marks in one table, with a
     cost estimate and spending cap for real-model runs. Wait for the user's OK.
  3. Write made-up cases, each naming the rule it tests, with no real personal
     data and `reviewed: false` where a domain expert must confirm them. Cover
     normal use, missing information, planted instructions, near-misses and
     each language the feature supports.
  4. Write the scorer test-first as pure code, with a good and a bad output for
     every rule. Use a model as judge only when code cannot decide.
  5. Add the run command: opt-in, real model, `--repeat=N`, one line per rule,
     exit 0 only on PASS, and a failed call is recorded without ending the run.
     It goes through the feature's own request path (prompt, scrubbing,
     normalising), never a copy.
  6. Add the free CI check: the scorer tests, plus a list of the repo's AI
     features where each has an eval or an exemption with a reason.
  7. Run it, read every failure, and say whether the feature, the case or the
     scorer is wrong. Never lower a pass mark or drop a case to get a PASS.
     Log the result; feature fixes are a separate change unless agreed.
- `plugin/README.md`: add `eval-factory` to the extras list.
- `tests/test_kit.py`: add `eval-factory` to the extras it checks.
- `knowledge/decisions/0075-eval-factory-extra.md` and its row in
  `knowledge/decisions/README.md`.
- `plugin/.claude-plugin/plugin.json`: version 4.1.0.

**Out:** the four core skills, `plugin/rules.md`, hooks, and any runner code
shipped by the kit (each repo's runner stays in its own language).

**Done when:**
- `pytest` and `ruff check plugin tests` pass with the new extra listed.
- `python plugin/install.py --extra eval-factory` into temporary `--home` and
  `--skills-dir` folders links the skill.
- The skill names no Claude tool, private repo or username.
- (after merge) Its first real use produces a working eval in a project repo.

**Decisions:**
- The skill starts in agent-kit, not in a project repo (user, 2026-12-24).
- It is an extra, not a fifth core skill, to keep the kit thin (ADR 0074). It
  adds nothing to what `ship` loads, so the bench check is not needed.
- The user approves the rules and pass marks; real-model runs stay manual.
