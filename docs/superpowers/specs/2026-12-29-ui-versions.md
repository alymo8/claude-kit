# Pick from working versions of a UI change

**Goal:** the user decides a UI change by looking at two or three working
versions next to today's screen, not by answering design questions up front.
Only the version they pick ships. Backlog entry 3.

**In:**
- `plugin/skills/ship/versions.md` (new): the procedure, read only by a run
  that builds versions.
- `plugin/skills/ship/SKILL.md`: when to read it, and the pick as a yes to
  the merge.
- `plugin/skills/spec/SKILL.md`: the one place where versions are offered.
- `plugin/skills/ship/scripts/evidence.py`: a `versions` form of the evidence
  page.
- `tests/test_versions.py` (new), `tests/test_kit.py`, `plugin/README.md`,
  `README.md`, `plugin/.claude-plugin/plugin.json`, an ADR and the ADR index,
  `docs/next-steps/backlog.md`.

**Out:** the before/after page itself, `parallel`, `coordinate`, hooks, and
versions of anything other than a UI change.

**Done when:**
- `pytest`, `ruff check plugin tests` and `ruff format --check plugin tests`
  pass, with tests for the page (columns, sizes, trade-offs, recommendation,
  versions that look the same) and for each rule in the procedure.
- `python bench/harness/check.py quick` prints PASS.
- One sample UI change was taken through it and the user got the page.

**Decisions** (engineering choices, all reversible):
- Extend `ship` with a file it reads on demand; no new skill.
- Offered only by `spec`, only for an open UI choice that has to be seen.
- Two versions by default, three only for a third real direction.
- Unpicked versions go after the merge, and the report keeps their commits.
