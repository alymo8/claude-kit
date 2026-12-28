---
name: graphify-setup
description: Use when the user asks to set up, add or try Graphify, or wants a code knowledge graph for a repository so an agent can query modules, calls and clusters instead of searching file by file, such as a large or unfamiliar codebase or a client repository.
---

# Graphify setup

Sets up Graphify (CLI `graphify`) in the current git repository, locally and
privately. Run every command from the repository root.

## Rules

- Never send repository content to an LLM.
- Exclude Graphify's files only in `info/exclude`; never edit `.gitignore`.
- Plain `graphify install` (global) runs only on the user's yes.
- Use only the `graphify` CLI and git; no `/graphify` slash command.
- Never change a tracked file or an agent setup file without a yes, and
  undo only paths that were clean before the run.

## Baseline

1. Run `git rev-parse --show-toplevel`. If it fails, stop with
   `Not inside a git repository.` Otherwise work from that folder.
2. Record
   `git -c core.quotePath=false status --porcelain --untracked-files=all`
   verbatim.
3. For each status line, take the path after the two status characters and
   the space; strip surrounding double quotes. For a rename `old -> new`
   the path is `new`, and record `old` as `absent`. Run
   `git hash-object -w -- <path>` on each path that exists as a file
   (`-w` stores the content, so Check can diff or restore it); record
   `absent` for the others. Mark every listed path "dirty before".
4. Also hash (`git hash-object -w -- <path>`) each of `CLAUDE.md`,
   `AGENTS.md`, `.claude/CLAUDE.md`, `.claude/settings.json` and
   `.claude/settings.local.json` that exists, ignored or not, and record
   the others as `absent`. These are the agent setup files.
5. Keep the baseline (status plus hashes) in a temporary file outside the
   repository.

## Install

1. Run `graphify --version`. If it prints a version, go to Exclude.
2. If it is missing, ask the user once: the package is `graphifyy` (two
   y's, from PyPI), the command is `uv tool install graphifyy` (or
   `pipx install graphifyy` when `uv` is missing), and it installs a
   user-level tool. Install nothing without a yes. If neither `uv` nor
   `pipx` exists, stop and name both. Never install any other `graphify*`
   package.
3. On a yes, run that command.
4. Run `graphify --version` again. If it fails, stop with its output; after
   a uv install, add the hint: run `uv tool update-shell`, then open a new
   shell.

## Exclude

1. Run `git rev-parse --git-path info/exclude`
   (in a linked worktree it names the common repository's file, which is
   correct).
2. Create the folder and the file if they are missing.
3. The entries are `graphify-out/`, `.graphifyignore`, `.graphifyrc`,
   `.graphify_root` and `.claude/skills/graphify/`.
4. If a line equal to `# graphify (local only)` exists, the block is that
   line plus the non-blank, non-comment lines right after it. Append each
   entry the exclude file does not already hold (anywhere in the file)
   directly after the block's last line. Never write a second header.
5. Otherwise append, at the end of the file (after a newline if the file
   does not end with one), a blank line, the line
   `# graphify (local only)` and the entries, one per line.

## Build

1. Read `graphify extract --help` and the `extract` section of
   `graphify --help`. If neither lists `--code-only`, stop with exactly
   `This graphify version has no build without an LLM; nothing was built.`
2. Build from the repository root, with `GRAPHIFY_BACKEND=none` set for
   this one command only:
   - PowerShell:
     `$old=$env:GRAPHIFY_BACKEND; $env:GRAPHIFY_BACKEND='none'; graphify extract . --code-only; $env:GRAPHIFY_BACKEND=$old`
   - POSIX shell: `GRAPHIFY_BACKEND=none graphify extract . --code-only`
3. If `graphify-out/graph.json` is missing afterwards, stop with the
   command's output. A code-only build writes no `GRAPH_REPORT.md`; do not
   run `graphify cluster-only` to get one: it names communities with an LLM.

## Agent hint

1. Run `graphify install --project`.
2. In graphify 0.9.x it writes:
   - `.claude/skills/graphify/`: Graphify's project skill, accepted and
     excluded by the block;
   - a `## graphify` section in `CLAUDE.md`, created when missing;
   - `.claude/CLAUDE.md`, pointing at the project skill;
   - `.claude/settings.json` with `PreToolUse` hooks that run
     `graphify hook-guard`, and a `SessionStart` hook;
   - a lock file under `~/.cache/graphify/` (outside the repository).
3. Everything but `.claude/skills/graphify/` is an agent setup file or a
   hook: the Check section asks about each one; never accept it silently.
4. Ignore the Graphify Cloud signup link and the
   "Add to version control" advice it prints.
5. The new hooks may take effect at once. Run Check with git only; if a
   `graphify hook-guard` hook blocks a command, stop and report it.

## Check

Rerun `git -c core.quotePath=false status --porcelain --untracked-files=all`
and every hash of the baseline, then handle the differences in this order:

1. A new untracked path that is Graphify's own (under `graphify-out/`, on
   the Exclude list, or another Graphify-owned path that is not an agent
   file): add it to the `# graphify (local only)` block as in Exclude, and
   name it in the report.
2. Any other new path, and always a new agent setup file (including one
   recorded `absent` that now exists, even if ignored): stop, show the file,
   and ask "keep it locally (add it to the block), keep it to commit, or
   delete it?". Act only on the answer.
3. A tracked file that changed, a hashed path whose hash changed, or a new
   path that is already staged: stop, show the change, and ask
   "keep it or undo it?".
   - Undo only for a path that was not dirty before, and only on a yes:
     `git restore --staged --worktree -- <path>` for a tracked file; for a
     new staged path, `git rm --cached --force -- <path>`, then delete the
     file; for a new unstaged path, delete it; for an untracked or ignored
     file that existed before, write `git cat-file -p <baseline hash>` back
     to `<path>`.
   - For a dirty-before path, offer no undo: write
     `git cat-file -p <baseline hash>` to a temporary file outside the
     repository, show `git diff --no-index <temp file> <path>`, and leave
     the undo to the user.

Repeat until the status and the hashes equal the baseline, apart from the
paths the user chose to keep. Delete the temporary files.

## Ask first

These are offers in the report, never defaults. Run one only on the user's
yes for that step, after saying what it does:

- `graphify install`: adds global agent hooks to every repository; ask first.
- `graphify hook install`: adds a git hook in this repository that rebuilds
  the graph.
- Extraction without `--code-only`: documents, PDFs and images go to an
  LLM.
- `graphify install --project --strict`: agent hooks that block file reads
  and searches until the graph is queried.
- `graphify-mcp`: a local MCP server over the graph (it may need
  `uv tool install "graphifyy[mcp]"`).

`graphify watch` rebuilds the graph on file changes (it needs the `watch`
extra). Never run it; name it as a next step for the user.

This skill does not set up the hosted MCP server (`api.graphify.com`): it sends the graph off the machine.

## Report

Under ten lines, then the commands:

- Graphify: installed now, or already there, with its version.
- Excluded: the paths in the `# graphify (local only)` block.
- Kept by the user: any path from Check the user chose to keep.
- Hubs: at most five hub modules or clusters read from
  `graphify-out/GRAPH_REPORT.md`. When that file does not exist, write
  `Hubs: none listed (this build wrote no GRAPH_REPORT.md).` and list none.

Commands:

- `graphify query "<question>"`
- `graphify explain "<name>"`
- `graphify path "<A>" "<B>"`
- `graphify update .` after a pull or a branch switch.
- Removal: `graphify uninstall --purge` (it also deletes `graphify-out/`),
  then delete the `# graphify (local only)` block and check `git status`
  (uninstall may also edit `CLAUDE.md` or `.claude/settings.json`);
  optionally `uv tool uninstall graphifyy` (or `pipx uninstall graphifyy`)
  when no other repository uses it.

Answers marked `INFERRED` are leads; open the files before editing.

Then list the Ask first offers and `graphify watch`. End with the token
check: ask the same structure questions with and without the graph and compare.
