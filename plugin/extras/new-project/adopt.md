# new-project --adopt

Add the agent-kit convention files that are missing from the current repository.
Argument: the stack, `node` or `python`. `<skill>` is the folder that
holds this file.

1. If the stack is missing or not `node` / `python`, ask for it.
2. Confirm the current directory is the repo root (`git rev-parse --show-toplevel`);
   if not, `cd` there. Then run:

   python "<skill>/scripts/scaffold.py" --adopt --stack <stack>

   The script never overwrites and never commits.
3. Show its `created:` and `skipped (already present):` lists verbatim.
4. If `.gitignore` was skipped, remind the user to make sure it ignores
   `docs/superpowers/**/*.html` and `.env*`. Tell the user to review `git status`
   and commit when satisfied; do not commit for them unless asked.
