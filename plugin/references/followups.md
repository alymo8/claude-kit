# Follow-up ledger entries

Read from `references/pr-body.md` (**After-merge checks**) at `/ship --full` step 7; ADR 0064.

## Writing entries

After the capture-learnings push and before `gh pr create`, write one entry
per row of the spec's criteria table whose When starts with `after merge`, at
`docs/superpowers/followups/<spec-slug>-<row>.md` (`<spec-slug>`: the spec's
file name without `-design.md`; `<row>`: the row's `#`). An entry that already
exists (a resumed run) is left as it is.

<!-- full-only -->
Before the commit, run
`python "${CLAUDE_PLUGIN_ROOT}/scripts/followups.py" --check` and fix what it
reports.
<!-- /full-only -->

Commit the new entries as `Add follow-up ledger entries`, run the frozen
check, and push. The full test suite is not re-run for this docs-only commit,
and the entries sit under `docs/`, outside every plugin root, so the push
re-runs no eval row (`references/eval-rows.md`). Then each **After-merge
checks** line is `#<row>: <criterion> (<trigger>) → <entry path>`, and step
12's report carries `Follow-ups: <n> entries written` (`Follow-ups: none` when
no row is `after merge`).

## Entry format

~~~markdown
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
~~~

- Cells are copied verbatim, backticks included.
- Status is `open` or `decided`.
- A trigger is `on <YYYY-MM-DD>`, or `after <N> /ship runs` optionally
  followed by a qualifier; anything else is unreadable.
- The clock starts at the commit that added the entry on `origin/main` (else
  `origin/master`, else `main`); one `/ship` run is one plan file added under
  `docs/superpowers/plans/` since then.
- An Evidence line is
  `- <YYYY-MM-DD>: <what was run or read>: <result>. Verdict: <met | missed | not enough evidence>.`
- The Decision line is `<YYYY-MM-DD>: <keep | fix forward | simplify>: <reason>`
  with no bullet; after it, Status is `decided`.
- A re-arm bullet after Status is `- **Re-armed at:** <sha> (<k> more)` or
  `- **Re-armed until:** <YYYY-MM-DD>`.

<!-- full-only -->
## Reviewing entries

The SessionStart hook `hooks/followups_due.py` lists the entries whose trigger
has fired; `/follow-ups` gathers each one's evidence and asks keep, fix forward
or simplify; `scripts/followups.py` (`--due`, `--check`, `--rearm`) evaluates
triggers and writes the re-arm bullets.
<!-- /full-only -->

<!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
In agent-kit-lite, review a due entry by hand when its trigger fires,
following the format above; the review command needs the full agent-kit
plugin.
-->
