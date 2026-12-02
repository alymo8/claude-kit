# /ship-fast: steps 7 to 9

Part of `commands/ship-fast.md`, which reads this file when it reaches it. That command's Stop rules and Git lock retry apply here.

7. **PR.** First run the `agent-kit:capture-learnings` skill with the
   argument `--auto`, then run the frozen check and
   `git push -u origin poc/<slug>` (it carries any learnings commit, which
   changes no app code and needs no restart). (Each CI fix commit restarts
   the app, as in step 5.) The PR title is the spec's title: the first
   line outside code fences that starts with `# `, with the
   `# ` prefix and trailing whitespace removed. Run, with the Bash tool (not
   PowerShell), `gh pr create --title '<title>' --body-file <file>`, with
   the title written out literally inside single quotes and each `'` in it
   written as `'\''`. Write the body by
   `${CLAUDE_PLUGIN_ROOT}/references/pr-body.md`
   <!-- full-only -->(fallback if the variable is not expanded: `<plugin root>/references/pr-body.md`)<!-- /full-only --><!-- lite-only (agent-kit-lite only; agent-kit ignores this block) (fallback if the variable is not expanded: the `pr-body.md` next to this file) -->:
   its shared parts and its `/ship-fast` list. Then
   compare `gh pr view --json title` with the title; on a mismatch run
   `gh pr edit --title '<title>'` once. Whether the repository has CI is
   decided only by whether `.github/workflows/*.yml` exists on the branch.
   If it does, run `gh pr checks` every 15 seconds until checks appear
   (they start a few seconds after the PR is created), then
   `gh pr checks --watch --fail-fast`. On red: `gh run view <id> --log-failed`,
   fix with `superpowers:systematic-debugging`, commit, run the frozen check,
   push, count one attempt. If there is no workflow file, skip the watch and
   say so in the report.<!-- full-only --> `<plugin root>` is the plugin root stated in the kit map, else `~/.claude/skills/agent-kit`.<!-- /full-only -->
   <!-- full-only -->
   **Frozen check:** before each push in this step, run
   `python "${CLAUDE_PLUGIN_ROOT}/scripts/frozen-check.py" <spec>` (fallback
   `<plugin root>/scripts/frozen-check.py`; the task list
   carries no Frozen bullet). Exit 0: push. Exit 1: a stop rule. Exit 2:
   debug it with `superpowers:systematic-debugging` and rerun before
   pushing.
   <!-- /full-only -->
   <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
   **Frozen check:** before each push in this step, run the Frozen check in
   `spec-lint-checks.md` (in this file's folder) on `<spec>`; the task list
   carries no Frozen bullet. `frozen: ok` or `frozen: none declared`: push. A
   `frozen: changed` line: a stop rule. A git command that fails: debug it
   with `superpowers:systematic-debugging` and rerun before pushing.
   -->
8. **Hand over.** No cleanup runs here: the user tests and presents the
   POC from this workspace first. Keep the feature worktree, the local
   branch `poc/<slug>` and any Docker objects. The app launched in step 5
   is already running: confirm it serves the branch's final commit
   (restart it if not, or relaunch it with the `run` skill if it has
   stopped) and leave it running; note its URL or entry command, the
   command to stop it, and the command to start it again (a background
   process ends with the session; containers keep running). Stop any other
   process the smoke run left behind.
9. **Report.** One message, starting with the status line
   `Ready: PR #<PR> is yours to merge.` and nothing before it: the PR link; each acceptance criterion with its
   evidence; Decisions (answered, then assumed) and Assumptions; the review
   fixes; the Learnings summary from step 7; the CI result (and, for a new
   repository, that its first `main` run was red because it had no tests
   yet); the wall-clock minutes of steps 2 to 7 (each, and in total);
   **Your checks**: the bullets of the task list's `## Your checks`
   section, since the user merges this PR (none when it has no such
   section); and
   **Try it**: the running app's URL or entry command, how to stop and
   restart it, and the worktree path.
   Do not suggest cleaning up in the report. Once the user says they have
   tested the app or finished presenting it, suggest the Cleanup below in
   one line, and run it when they agree.
