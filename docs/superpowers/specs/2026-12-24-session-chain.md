# One chain of sessions: manager, coordinators, sessions that ship on their own

**Goal:** the user talks to one manager session. It reaches one coordinator
per repo, which reaches the sessions doing the work. Coding sessions finish
on their own, merge included, and report back up the chain.

**In:**
- `plugin/rules.md`: standing approval for the `ship` flow, and the chain.
- `plugin/skills/coordinate/SKILL.md` (new): the coordinator and manager roles.
- `plugin/skills/ship/SKILL.md`: a session may start it itself; every
  confirmed finding is fixed; a repo without CI merges on its local suite.
- `plugin/skills/parallel/SKILL.md`: reports up the chain; finished sessions
  are reported as ready to archive, not archived.
- `tests/test_kit.py`, `README.md`, `plugin/README.md`,
  `plugin/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`,
  ADR 0075 and the ADR index.

**Out:** hooks, scripts, permission settings, app settings, `spec`, `handoff`.

**Approaches:**
- A (chosen): the session the user is talking to starts the coding session
  and names the repo's coordinator in its prompt. Sessions stay visible; the
  app links them to the manager.
- B: the coordinator runs headless `ship` children. A clean chain, but there
  is no session to open or archive.
- C: the coordinator proposes a card. The user must click for every task.
- The Claude app does not let a session woken by another session's message
  start sessions, so "manager asks coordinator to start one" is not possible.

**Done when:**
- `pytest` passes, with tests for the five skills, the rules lines, the chain,
  the findings rule and the archive rule.
- `python bench/harness/check.py quick` prints PASS.
- (after merge) In the Claude app, one task given to the manager comes back
  as merged and ready to archive with no other question, by 2027-01-07.

**Decisions:**
- The rules, automatic merging included, ship in the public kit.
- Scope, business and irreversible decisions still reach the user.
