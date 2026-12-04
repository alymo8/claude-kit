---
description: Review the follow-up ledger entries that are due - gather each one's evidence, record a met or missed verdict, and ask keep, fix forward or simplify
argument-hint: "[entry]"
disable-model-invocation: true
---

Review the follow-up ledger: the entries under `docs/superpowers/followups/`,
one per `after merge` success criterion of a shipped spec, in the format of
`${CLAUDE_PLUGIN_ROOT}/references/followups.md` (read it first).
Where `${CLAUDE_PLUGIN_ROOT}` is not expanded, use the plugin root stated in the kit map, else `~/.claude/skills/agent-kit`, in its place.

Run from the repository root. The ref is `origin/main`, else `origin/master`,
else `main`: the first that `git rev-parse --verify --quiet` accepts. A merged
feature is never undone: the only answers are keep, fix forward and simplify;
never write the words "revert" or "roll back", not even to say they are not
offered.

1. **Pick the entries.** With `$ARGUMENTS` (an entry path or file name): a
   decided entry gets `<entry file name>: already decided` and stops; an open
   entry is reviewed even when it is not due (D7). Without it, run
   `python "${CLAUDE_PLUGIN_ROOT}/scripts/followups.py" --due` and handle each
   line it prints, in order. An unreadable line is reported as
   `<entry file name>: unreadable` and not decided. When nothing is due, print
   `No follow-ups due.` and stop. Name only the entries handled; never list
   entries that are not due.
2. **Evidence.** Commands always run on the ref's code, never on the current
   checkout: `git worktree add --detach <tmp> <ref>`, with `<tmp>` a new
   folder in the session's scratchpad (else the system temp folder), removed
   with `git worktree remove --force <tmp>` whatever happened, whatever branch
   the session is on and whether or not its tree is dirty. Ledger edits go in
   the current working tree. By the entry's Check:
   - `test`, `measure`, `ui`, `judge`: run the Command from `<tmp>`.
   - `eval`: run the Command with the flags of
     `${CLAUDE_PLUGIN_ROOT}/references/eval-rows.md` (its command section),
     output outside the repository.
   - `manual`: gather and read what the Command cell names (files, reports,
     PRs merged since the start commit, `token-report.py --ship` output).

   A qualified `after N /ship runs` trigger is judged here: count the runs
   since the start commit (or the `Re-armed at:` SHA) that meet the
   qualifier. A `<repo-root>` in a Command is the absolute path of the main
   working tree (the first `worktree` line of `git worktree list --porcelain`).
   Always gather fresh evidence; earlier Evidence lines stay (D7).
3. **Verdict.** Compare the evidence with Pass and append the Evidence line
   under `## Evidence`, in the format of `references/followups.md`:
   `met`, `missed` or `not enough evidence`.
4. **Re-arm** on `not enough evidence`, without a question: for an `after`
   entry run `python "${CLAUDE_PLUGIN_ROOT}/scripts/followups.py" --rearm <entry> <k>`
   (`k` the qualifying runs still missing); for an `on` entry run it with
   `<entry> <date 14 days after today>` (`YYYY-MM-DD`). Say
   `<entry file name>: re-armed (<k> more)` or
   `<entry file name>: re-armed (until <date>)` and move on to the next entry.
5. **One question.** Otherwise ask exactly one question with three answers,
   keep, fix forward and simplify, your recommendation first (keep when
   `met`); ask even when the criterion was met. Use the question tool when
   the agent has one, else end the message with the question and wait for the
   reply. The message holds, in this order, these two lines:

   `<entry file name>: <met | missed>: <result in one line>`

   `<entry file name>: keep, fix forward or simplify? I recommend <answer>: <why, one line>.`

   Ask the question once; do not repeat it elsewhere in the message.
6. **Record.** With the answer, append under `## Decision` the line
   `<YYYY-MM-DD>: <keep | fix forward | simplify>: <the reason given, one line>`
   (no bullet) and set `- **Status:** decided`. A decided entry is never due
   again.
7. **Next.** On fix forward or simplify, offer to start
   `superpowers:brainstorming` on the follow-up spec now; its own
   `after merge` rows enter the ledger when it ships. Then go to the next
   entry.

Edit only the ledger files, in the current working tree; commit or push
nothing unless asked. End with one line per entry handled:
`<entry file name>: <keep | fix forward | simplify>`, `re-armed (<k> more)`,
`re-armed (until <date>)`, `already decided` or `unreadable`.
