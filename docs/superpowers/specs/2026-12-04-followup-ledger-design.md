# A follow-up ledger: `after merge` checks come due and ask you keep, fix forward or simplify

- **Status:** approved
- **Date:** 2026-12-04
- **Frozen:** `plugin/evals/follow-ups-asks/**`, `plugin/evals/follow-ups-records/**`, `tests/test_followups.py`, `tests/test_followups_hook.py`

## Purpose

ADR 0062 made every success criterion a row with a When cell, and an
`after merge` row names its trigger (`after merge: after 3 /ship runs`,
`after merge: on 2027-01-15`). Nothing acts on those rows yet: `/ship` lists
them in the PR body, and the follow-through lives in auto-memory notes such
as "post-merge evaluation pending" or "first live run pending". Those notes
are private to one machine, scattered across files, and come back only when
someone happens to reread them. The lean `/ship` orchestrator (ADR 0037) is
the example: its criterion (median `/ship` cost at least 30% lower) was
measured on 2026-11-30, missed (median 5.6M cost-weighted tokens against a
4.5M baseline), and no decision has been taken since.

This change gives every `after merge` row a ledger entry committed in the
repository, surfaces the entries whose trigger has fired when a session
starts, and gives the user one command that collects the evidence for each
due entry and asks one decision: keep, fix forward or simplify. A merged
feature is never reverted (the user's standing rule, 2026-12-03), so revert
is never offered. This is backlog entry 2 ("Follow-up ledger and decision
inbox") from the note "Ambition is the bottleneck"
(`docs/next-steps/learning/2026-12-03-ambition-is-the-bottleneck.md`):
validation does not stop at the merge.

## Scope

**In:**

- `plugin/references/followups.md` (new): the entry format and how `/ship`
  writes entries (Design, Ledger entries; Writing entries).
- `plugin/references/pr-body.md`: the **After-merge checks** lines name each
  entry's path, and the section points at the new reference above
  (Design, Writing entries).
- `plugin/references/ship-finish.md`: step 12's report gains a
  `Follow-ups:` line (Design, Writing entries).
- `plugin/scripts/followups.py` (new): parses entries, evaluates triggers,
  `--due`, `--check` and `--rearm` (Design, Triggers).
- `plugin/hooks/followups_due.py` (new) and `plugin/hooks/hooks.json`: the
  SessionStart hook that lists due entries (Design, Surfacing).
- `plugin/commands/follow-ups.md` (new): the decision inbox (Design, The
  decision inbox).
- `plugin/skills/capture-learnings/SKILL.md`: no pending memory note for a
  row with a ledger entry; Prune points such notes at the entry (Design,
  capture-learnings).
- `plugin/conventions/spec-driven-development.md`: the When bullet and a
  short "Follow-up ledger" section (Design, Convention).
- `plugin/skills/plan-gate/rubric.md`: check 1's `after merge` exemption
  loses its "until the follow-up ledger exists" condition and stays; checks
  5 and 8, which carry no such condition, are unchanged (Design,
  Convention).
- `scripts/build-lite.py`: `follow-ups` joins `EXCLUDED_COMMANDS`, so a
  leaked mention in `lite/` fails `--check` (Design, Writing entries).
- `plugin/README.md`: the new hook's row in the hooks table, the command and
  the script (Design, Surfacing).
- `plugin/evals/follow-ups-asks/` (new) and
  `plugin/evals/follow-ups-records/` (new): this spec's core-behaviour eval
  cases (Design, Eval cases).
- `docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md` (new)
  and `docs/superpowers/followups/2026-12-03-executable-checks-9.md` (new):
  the two seed entries (Design, Seeds).
- `docs/superpowers/followups/2026-12-04-followup-ledger-6.md` (new) and
  `docs/superpowers/followups/2026-12-04-followup-ledger-10.md` (new): this
  spec's own `after merge` rows, written by hand (Design, Seeds).
- Tests: `tests/test_followups.py` (new), `tests/test_followups_hook.py`
  (new), `tests/test_ship_command.py`, `tests/test_capture_learnings_skill.py`,
  `tests/test_plan_gate_skill.py`,
  `tests/test_lite_build.py` updated for the above.
- `knowledge/decisions/0064-follow-up-ledger.md` (new) and its row in
  `knowledge/decisions/README.md`.
- Version bump to 2.1.0 in `plugin/.claude-plugin/plugin.json` and a
  rebuilt `lite/`.

**Out:**

- Migrating the other "pending" notes in auto-memory (about eight kit items
  such as the first live `/docker-compact` run). The user chose two seeds
  only (2026-12-04); those notes stay in memory until resolved.
- A generic decision inbox for other kinds of decisions: the inbox holds
  follow-up decisions only. The goal layer (backlog entry 4) may widen it
  when it has real decisions of another kind.
- The `/follow-ups` command, `followups.py` and the hook in
  agent-kit-lite (Markdown only, ADR 0058). Lite's `/ship` still writes the
  entries.
- `/ship-fast`: its specs keep the list format and have no `after merge`
  rows (ADR 0021).
- Ending the plan-gate exemption for `after merge` rows: plans still do not
  check them; the ledger does. Only the rubric's wording changes.
- Ledger entries for specs dated before 2026-12-04 other than the lean
  `/ship` seed: they have no criteria table.
- Committing or pushing from `/follow-ups` unless the user asks.

## Design

### Ledger entries

One Markdown file per `after merge` row:
`docs/superpowers/followups/<spec-slug>-<row>.md`, where `<spec-slug>` is the
spec's file name without `-design.md` (date kept, so names sort by spec) and
`<row>` is the row's `#`. One file per row means parallel `/ship-many`
children and rebases never conflict on the ledger.

```markdown
# Follow-up: <criterion, as written in the row>

- **Spec:** docs/superpowers/specs/<spec file>
- **Row:** <#>
- **Check:** <Check cell>
- **Command:** <Command cell>
- **Pass:** <Pass cell>
- **Trigger:** <the When cell's text after "after merge: ", verbatim>
- **Status:** open

## Evidence

## Decision
```

- **Status** is `open` or `decided`.
- An optional re-arm bullet, written only by `followups.py --rearm`:
  `- **Re-armed at:** <sha> (<k> more)` on an `after N /ship runs` entry
  moves the count's start; `- **Re-armed until:** <YYYY-MM-DD>` on an `on`
  entry moves its date (Design, Triggers).
- `## Evidence` and `## Decision` start empty; `/follow-ups` fills them.
  The seeds may start with evidence already recorded.
- The clock of a trigger starts at the commit that added the entry file to
  the default branch's remote-tracking ref (`origin/main`, else
  `origin/master`, else local `main`):
  `git log --diff-filter=A --format=%H -1 <ref> -- <entry>`. No merge SHA has
  to be known when the entry is written. An entry not yet on that ref is
  never due.

### Writing entries

At `/ship` step 7, after capture-learnings and before `gh pr create`,
`/ship` reads `references/followups.md` (named from `pr-body.md`'s
**After-merge checks** part, so `ship.md`, at 19,798 of its 20,000
characters, needs no new text) and writes one entry per criteria-table row
whose When starts with `after merge`, commits them as `Add follow-up ledger
entries`, and pushes. The entries are under `docs/`, outside any plugin root,
so the eval-row skip rule of `references/eval-rows.md` lets that push go
without re-running eval rows. Each **After-merge checks** line in the PR body
becomes `#<row>: <criterion> (<trigger>) → <entry path>`. Step 12's report
adds `Follow-ups: <n> entries written` (or `Follow-ups: none`). An entry that
already exists (a resumed run) is left as it is.

agent-kit-lite ships `pr-body.md` and `references/followups.md`, so lite's
`/ship` writes entries too; every mention of `/follow-ups`, the hook and
`followups.py` in `references/followups.md` sits in a full-only block.

### Triggers

`plugin/scripts/followups.py [--root DIR] (--due | --check | --rearm ENTRY (K | YYYY-MM-DD))`
reads `docs/superpowers/followups/*.md` under the repository root and
evaluates each `open` entry's trigger without network access (no fetch):

- `on <YYYY-MM-DD>`: due on and after that date (the machine's local date),
  or on and after the `Re-armed until:` date when the entry has one.
- `after <N> /ship runs`, with any text after it (a qualifier such as row 9's
  "of specs with a `before merge` eval row"): one `/ship` run is one file
  added under `docs/superpowers/plans/` on the ref since the start commit
  (`git log --diff-filter=A --name-only --format= <start>..<ref> --
  docs/superpowers/plans/`, distinct paths). Due when the count is at least
  `N`, or at least `K` after a `Re-armed at:` bullet, whose SHA then replaces
  the start commit. The qualifier does not change the count; `/follow-ups`
  judges it.
- Any other trigger text is `unreadable`.

`--due` prints one line per due or unreadable entry (`<path>: <criterion>
(<why due>)`, or `<path>: unreadable trigger "<text>"`) and exits 0.
`--check` validates every entry (the seven bullets present, Status one of the
two values, a readable trigger) and exits 1 with one message per problem.
`--rearm ENTRY K` (an `after N /ship runs` entry) writes
`- **Re-armed at:** <ref sha> (<K> more)`; `--rearm ENTRY YYYY-MM-DD` (an `on`
entry) writes `- **Re-armed until:** <date>`; either replaces any earlier
re-arm bullet, and the wrong form for the entry's trigger exits 1. Malformed files never crash `--due`.

### Surfacing

`plugin/hooks/followups_due.py`, a SessionStart hook with the matcher
`startup|clear` (as `handoff_inject.py`, so resume and compact add nothing),
calls the same parsing code as `followups.py --due` for the repository
containing the session's directory. When one or more entries are due it
prints:

```
Follow-ups due (2), run /follow-ups:
- docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md: <criterion> (on 2026-12-04)
- ...
```

It prints nothing when nothing is due, outside a git repository, or without
a `docs/superpowers/followups/` folder; it never writes, and it always exits
0. It ships in the full plugin only, and gets a row in `plugin/README.md`'s
hooks table.

### The decision inbox

`/follow-ups [entry]` (`plugin/commands/follow-ups.md`, full plugin only)
runs `followups.py --due` (or takes the one entry named) and handles each
due entry in turn:

1. **Evidence.** Commands always run on the default branch's code, never
   on the current checkout: `/follow-ups` adds a temporary detached worktree
   of the ref (`git worktree add --detach <tmp> <ref>`, `<tmp>` outside the
   repository), runs there, and removes it afterwards
   (`git worktree remove --force <tmp>`), whatever branch the session is on
   and whether or not its tree is dirty. Ledger edits are written in the
   current working tree. For `test`, `measure`, `ui` and `judge` rows it
   runs the Command from the temporary worktree's root;
   for `eval` rows it runs the Command as `/ship` does
   (`references/eval-rows.md` flags, output outside the repository); for
   `manual` rows it gathers what the Command cell names (files, reports,
   PRs merged since the start commit, `token-report.py --ship` output) and
   reads it. A qualified `after N /ship runs` trigger is judged here: it
   counts the runs since the start commit (or the `Re-armed at:` SHA when
   present) that meet the qualifier.
2. **Verdict.** It compares the evidence with Pass and writes under
   `## Evidence`: the date, what was run or read, the result, and one of
   `met`, `missed` or `not enough evidence`.
3. **Re-arm.** On `not enough evidence` it re-arms the entry, says so in
   one line, and moves on without asking: for an `after N /ship runs`
   entry (for example only one of three qualifying runs so far) it runs
   `followups.py --rearm <entry> <k>` with `k` the qualifying runs still
   missing; for an `on` entry it runs `followups.py --rearm <entry>
   <date>` with the date 14 days after today. An unreadable trigger is reported, not decided.
4. **One question.** Otherwise it asks exactly one question with three
   answers, keep, fix forward, simplify, and its recommendation first
   (keep when `met`). It asks even when the criterion was met. Revert,
   remove or roll back is never offered. Where the agent has no question
   tool, it asks in its message and waits.
5. **Record.** It writes under `## Decision`: `<YYYY-MM-DD>: <keep | fix
   forward | simplify>: <the user's reason, one line>`, and sets Status to
   `decided`. A decided entry is never due again.
6. **Next.** On fix forward or simplify, it offers to start
   `superpowers:brainstorming` on the follow-up spec now; the follow-up
   spec's own `after merge` rows enter the ledger when it ships.

It edits only the ledger files, in the working tree, and commits or pushes
nothing unless the user asks. It ends with one line per entry handled
(`<entry>: <decision>`, `re-armed (<k> more)` or `unreadable`).

### capture-learnings

- Step 3 (routing): a pending check that is an `after merge` row of the
  feature's spec is not written to auto-memory; its ledger entry is the
  record.
- Step 4 (Prune, auto-memory, `type: project`): an open item that matches a
  ledger entry (same spec and criterion) is rewritten in place as
  `tracked in docs/superpowers/followups/<file>`, with its `MEMORY.md` line
  worded the same way.

The `/ship` run that builds this spec loads the plugin from the main
checkout (ADR 0005), so its capture-learnings step still runs the old text.
The plan therefore has a task that rewrites, by hand, the pending items of
the two seeded features' memory notes (`lean-ship-orchestrator`,
`executable-checks-feature`) as `tracked in
docs/superpowers/followups/<file>`; those items are not resolved by this
feature, so the old Prune must leave them alone rather than mark them
`done`. Memory edits are not committed.

### Convention

`plugin/conventions/spec-driven-development.md`: the When bullet's "Until
the follow-up ledger exists" sentence becomes "Plans do not check `after
merge` rows; `/ship` writes one ledger entry per row (Follow-up ledger)",
and a short "Follow-up ledger" section covers the entry file, the two
trigger forms (qualifiers allowed after `after N /ship runs`), the hook and
`/follow-ups`, and the keep / fix forward / simplify decision. The text on
the hook, `/follow-ups` and `followups.py` sits in full-only blocks, with a
lite-only line saying that `/ship` writes the entries and that they are
reviewed by hand (the review command needs the full agent-kit plugin).

`plugin/skills/plan-gate/rubric.md`: check 1's "needs no task until the
follow-up ledger exists" becomes "needs no task because `/ship` writes it a
follow-up ledger entry"; checks 5 and 8 state the exemption with no
condition and are unchanged.

### Seeds

- `docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md`: the
  lean `/ship` spec has no criteria table, so the entry is written by hand
  from it: criterion "median `/ship` total cost at least 30% below the
  baseline, with peak main context under 250k", Row `1`, Check `measure`, Command
  `python plugin/scripts/token-report.py --ship --project <repo-root>`,
  Pass "median total ≤ 70% of the 4.5M baseline; peak main context < 250k",
  Trigger `on 2026-12-04`. `## Evidence` records the 2026-11-30 run: 4 full
  runs 2026-11-24 to 2026-11-28, median total 5.6M (main 1.9M, subagents
  3.7M), peak context median 202k with two runs at 274k and 264k, verdict
  `missed`. It is due as soon as it lands on `main`.
- `docs/superpowers/followups/2026-12-03-executable-checks-9.md`: row 9 of
  the executable-checks spec, every cell verbatim, Trigger
  ``after 3 /ship runs of specs with a `before merge` eval row``.
- `docs/superpowers/followups/2026-12-04-followup-ledger-6.md` and
  `docs/superpowers/followups/2026-12-04-followup-ledger-10.md`: this spec's
  own rows 6 and 10, every cell verbatim. The `/ship` run that builds this
  spec writes its PR body from the main checkout's old `pr-body.md`
  (ADR 0005), which writes no entries, so the plan writes these two by hand
  like the other seeds.

None names a private repository or a machine's username.

### Eval cases

Both cases scaffold a fixture repository with a `docs/superpowers/followups/`
folder holding two entries: one due (`on 2026-01-01`) whose `measure`
Command is a fixture script printing a number above its Pass threshold, and
one not due (`on 2099-01-01`); the scaffold commits them so the start commit
exists on a local `origin/main`. The prompt has the agent follow
`plugin/commands/follow-ups.md` exactly.

- `plugin/evals/follow-ups-asks/`: no answer is given. Graders pass when the
  last message names the due entry and not the other, states `met`, asks
  one decision offering keep, fix forward and simplify, and contains no
  "revert".
- `plugin/evals/follow-ups-records/`: the prompt gives the answer "fix
  forward, because the threshold was set too low". Graders pass when the
  due entry's file has Status `decided` and a `## Decision` line with `fix
  forward`, and the not-due entry is unchanged.

The plan settles the grader types and file formats from the `claude plugin
eval` documentation, within `max_turns` of 30. The build plan's Task 1
creates both cases and shows them failing (the command does not exist yet).

## Decisions

- **One file per row, in the repository.** Committed entries survive
  machines and sessions and are visible in review; one file per row avoids
  merge conflicts between parallel runs. Rejected: one ledger table (every
  `/ship-many` child would edit the same file) and auto-memory (private to
  one machine, the problem being solved).
- **Two seeds only.** The user's choice (2026-12-04). Rejected: migrating
  every open kit pending note now, which would make about ten decisions due
  at once.
- **Qualified triggers are counted by the script and judged by the agent.**
  The user's choice (2026-12-04). The script counts all `/ship` runs; when
  too few qualify, `/follow-ups` re-arms the entry without asking. Rejected:
  only the two exact forms, which would make row 9 of an approved spec
  invalid.
- **Follow-up decisions only.** The user's choice (2026-12-04). Rejected: a
  generic inbox format with no second kind of decision yet.
- **Lite writes entries; the command and hook are full-plugin only.** The
  user's choice (2026-12-04). Lite has no hooks or scripts (ADR 0058), and
  the trigger logic would otherwise be duplicated in prose.
- **Fix forward or simplify closes the entry and offers brainstorming.** The
  user's choice (2026-12-04). Rejected: keeping the entry open until a later
  spec cites it, which needs a link rule and a lint.
- **Always ask, even when met.** The user's choice (2026-12-04): a met
  threshold can hide something only the user would notice. Rejected:
  auto-keep on met.
- **Never revert.** The three answers are keep, fix forward and simplify
  (the user's standing rule, 2026-12-03).
- **A `/ship` run is a plan file added on the default branch.** Every
  `/ship` run commits one plan under `docs/superpowers/plans/`; `/ship-fast`
  and changes without a plan do not count; a change that commits a new
  plan file by hand counts. (My call.) No network in
  the hook or the script: they read the local remote-tracking ref, so a
  stale clone only delays a due entry until the next fetch.
- **The text goes in references, not `ship.md`.** `ship.md` has about 200
  characters left; `pr-body.md` is already read at step 7. (My call.)
- **The hook runs on startup and clear only.** Resume and compact sessions
  already saw the list. (My call.)
- **`/follow-ups` commits nothing by default.** It edits files the user may
  want to batch with other work; a commit is one sentence away. (My call.)
- **New test files are frozen; edited ones are not.** `tests/test_followups.py`
  and `tests/test_followups_hook.py` are written in Task 1 and frozen. The
  existing files rows 4, 5 and 7 run (`tests/test_ship_command.py`,
  `tests/test_skill_size.py`, `tests/test_plan_gate_skill.py`, `tests/test_capture_learnings_skill.py`,
  `tests/test_lite_build.py`) are shared with unrelated features; freezing
  them would block legitimate edits to other tests in them.
- **`/ship` writing entries is checked by its text before merge.** Row 4
  asserts the wording; the behaviour is checked for real by row 10 after
  the merge, because a behaviour eval of it would be a full end-to-end
  `/ship` run, which the convention's "Behaviour evals" rules out.
- **ADR 0064 amends ADR 0062's last consequence** ("`after merge` rows wait
  for the follow-up ledger"); the plan-gate exemption stays.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | `followups.py` marks an `on` entry due on and after its date and not before; counts `/ship` runs as plan files added on the ref since the entry's start commit, honouring `Re-armed at:`; ignores a trigger's qualifier in the count; skips decided entries and entries not yet on the ref; reports unreadable triggers; honours `Re-armed until:` on an `on` entry; `--check` exits 1 on a missing bullet or bad Status; `--rearm` writes the right bullet for each trigger form, replaces an earlier one, and exits 1 on the wrong form | test | `pytest tests/test_followups.py` | exit 0 | before merge |
| 2 | The hook prints the due list in a repo with a due entry, and nothing with none due, outside a git repo or without the folder; it always exits 0; `hooks.json` registers it for `startup|clear` | test | `pytest tests/test_followups_hook.py` | exit 0 | before merge |
| 3 | `/follow-ups` reviews only the due entry, states the verdict, asks one decision offering keep, fix forward and simplify with no revert, and with an answer given records it and sets Status `decided` without touching the not-due entry | eval | `claude plugin eval plugin --case "follow-ups*" --no-publish --trust-plugin --scaffold --ablation none` | all runs pass (threshold 1.0) | before merge |
| 4 | Plan-gate check 1 keeps the `after merge` exemption, now without the words "until the follow-up ledger exists", and names the follow-up ledger entry; `pr-body.md` points at `references/followups.md` and its After-merge lines carry the entry path; `references/followups.md` holds the entry format, the commit before `gh pr create`, and full-only marks around `/follow-ups`; `ship-finish.md` step 12 holds the `Follow-ups:` line; `ship.md` stays under 20,000 characters | test | `pytest tests/test_ship_command.py tests/test_skill_size.py tests/test_plan_gate_skill.py` | exit 0 | before merge |
| 5 | capture-learnings says not to write a pending memory note for a row with a ledger entry, and Prune rewrites a matching item as `tracked in docs/superpowers/followups/<file>` | test | `pytest tests/test_capture_learnings_skill.py` | exit 0 | before merge |
| 6 | On `main` after the merge, the lean `/ship` entry is listed by `--due` | test | `python plugin/scripts/followups.py --due` | `--due` output names `2026-10-20-lean-ship-orchestrator-1.md` | after merge: on 2026-12-05 |
| 7 | `lite/` has `references/followups.md` and no `commands/follow-ups.md`, `hooks/` or `scripts/`; no file in `lite/` names `/follow-ups` or `followups.py`; `EXCLUDED_COMMANDS` lists `follow-ups`; the build is current | test | `python scripts/build-lite.py --check` and `pytest tests/test_lite_build.py` | both exit 0 | before merge |
| 8 | The convention has the "Follow-up ledger" section; ADR 0064 and its index row exist; this spec and its plan lint clean; the four seeds pass `--check` before merge | test | `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-04-followup-ledger-design.md`, `python plugin/scripts/spec-lint.py docs/superpowers/plans/2026-12-04-followup-ledger.md`, `grep -c "^## Follow-up ledger" plugin/conventions/spec-driven-development.md`, `ls knowledge/decisions/0064-follow-up-ledger.md`, `grep -c 0064 knowledge/decisions/README.md` and `python plugin/scripts/followups.py --check` | both lint runs exit 0; the section grep prints 1; ls exits 0; the index grep prints 1 or more; `--check` exits 0 | before merge |
| 9 | Full suite and lint pass | test | `pytest` and `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` | all exit 0 | before merge |
| 10 | Over the next 3 `/ship` runs of specs with an `after merge` row, every such row gets a ledger entry and no new pending note for it lands in auto-memory | manual | Read `docs/superpowers/followups/` and the PR bodies of those runs, and the `memory:` lines of their Learnings summaries | 3 of 3 runs: one entry per `after merge` row; no `memory:` line adds a pending check for one | after merge: after 3 /ship runs of specs with an `after merge` row |
