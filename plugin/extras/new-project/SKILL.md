---
name: new-project
description: Use when the user asks to start a new project, or to add the kit's conventions to an existing repo. Scaffolds the knowledge layer, decision log, briefs folder, CI per stack, secret scan, PR template and pre-push hook; a new project is git-initialised with one commit.
argument-hint: "[--adopt] [name] [node|python]"
disable-model-invocation: true
---

With `--adopt`, follow `adopt.md` in this folder instead: it adds the
missing convention files to the current repo.

Scaffold a new project from the agent-kit templates. Arguments: the user's
`<name> <node|python>`. `<skill>` is the folder that holds this file.

1. If the name or the stack is missing or the stack is not `node` or `python`,
   ask for it before doing anything.
2. Run, from any directory:

   python "<skill>/scripts/scaffold.py" --name <name> --stack <stack>

   The project is created in the kit's main checkout when the current folder is
   inside a kit checkout or one of its worktrees, else in the kit checkout the
   plugin runs from (a contributor link), else, inside another git repo, in the
   folder that holds that repo (never inside it), else in the current folder;
   never in the plugin cache or a worktree. It is on `main`, with one commit. Pass
   `--parent <dir>` only if the user asks for a different location.
3. Show the script's output verbatim. If it exits non-zero, show the error and stop.
4. Close with the next steps the script printed: the stack's own init command
   (required before CI is green), filling in `AGENTS.md`, and creating the
   remote (`gh repo create --private`) as the user's own step. Never create the
   remote or push unless the user explicitly asks.
