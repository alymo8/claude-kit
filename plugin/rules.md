# Workspace rules (agent-kit)

- Build features in a git worktree branched from an up-to-date `origin/main`.
- Before choices that shape scope, architecture, data or anything
  irreversible, give the options with your pick and get the user's OK. Make
  engineering choices inside an agreed task yourself and say so in one line.
- Check the result before calling it done; report the evidence.
- Link directly to whatever the user must open, sign in to or answer.
- Write the tests that define done first; never weaken or delete one to make it pass.
- Never delete work with unmerged commits or uncommitted changes without
  asking. Clean-up never deletes a repository.
- A feature is done when it is merged and its worktree and branches are gone. End a task with `Ready to archive.` or what is left and who does it.
- Record lasting decisions as ADRs in `knowledge/decisions/`. Save parked work or research in an issue before ending (public repo: ask first, else report it).
- Docker: label what a task creates, never run a `docker … prune` without
  that task's label filter, and never remove what existed before the task.
- Keep private repo names, usernames and secrets out of public repos.
- Asking for a code change in the user's own repos approves the whole `ship` flow,
  merge included (`spec` plans one, `parallel` lands several).
  `ship` shows evidence before each merge and says which merges wait.
- Report and ask up the chain: the `Coordinator:` in your prompt, else the session that
  started you, else an open `Coordinator: <repo>`, then the manager, then the user (`coordinate`). Pass the user's decisions up before acting on them.
