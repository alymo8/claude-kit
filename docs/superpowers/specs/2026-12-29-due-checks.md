# Run after-merge checks when they are due

**Goal:** `ship` opens an issue for each check to do after a merge, but nothing
picks them up. A daily run does the due ones and involves the user only when
one fails, is unclear, or needs them.

**In:**
- `plugin/extras/due-checks/` (new): `SKILL.md` and `scripts/due-checks.py`.
- `plugin/skills/ship/SKILL.md`: after-merge issues get a label and a `Due:` line.
- The `supabase-cli`, `graphify-setup`, `docker-compact` and `audit` extras:
  repeated text removed, to pay for the new words inside the tested budget.
- `tests/`, both READMEs, `plugin.json`, ADR 0080 and the index.

**Out:** fixing what a check finds, merging, session-start hooks, any file that
tracks checks in a repo.

**Done when:**
- The script lists only open, labelled issues that the signed-in account wrote
  and nobody else edited, once their date has come, across the repos in an
  untracked local file. It never prints other people's comments.
- A pass needs evidence and closes the issue. Anything else leaves it open with
  the date of the next look, so the user is not asked every day.
- A comment holding private details is refused on a public repo.
- A repo that cannot be read is an error, never "nothing due".
- `pytest`, `ruff` and `python bench/harness/check.py quick` pass.
- After the merge: a daily scheduled task exists and has run once.

**Decisions:** an extra, not a core skill: only people who schedule it need it.
