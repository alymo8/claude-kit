# Workspace conventions

These rules apply to every repo that uses the kit. The playbooks in
[`conventions/`](conventions/) (paths in the kit map) hold the detail: read
one only when a task needs it, and scale it to the project.

## Decisions and criteria

- Before work that shapes scope, architecture, data or irreversible actions,
  name the decision, give options and your pick, and get my OK. Say up front
  how you will verify the result, then report that evidence.
- Engineering choices inside an agreed spec are yours: make them and say so
  in one line.

## Specs and plans

- Specs and plans are Markdown under `docs/superpowers/specs/` and
  `docs/superpowers/plans/`. After writing one, give me the `.md` path; do
  not open or render it unless I ask (`/spec-html` renders on demand).
- Run `agent-kit:spec-gate` on a spec before asking me to review it; my
  review is its verdict and key decisions.

## Features

- Build features in a git worktree branched from up-to-date `origin/main`.
  If the current checkout is not `main`, or `main` differs from its remote,
  tell me before starting.
- Turn on Auto-fix for every PR you open where the agent has it.
- A feature is finished when its worktree, local branch and remote branch
  are gone. Never delete anything with unmerged commits or uncommitted
  changes without asking. Never delete a repository.
- Before a task first uses Docker, follow "Docker hygiene" in the
  engineering-practices playbook.
- `/ship <spec.md>` is my approval to run to a squash-merge on `main` with no
  further check-ins, stopping only on the command's stop rules.

## Sessions

- Keep context lean: read what the task needs, prefer targeted searches.
- One coordinator per batch of sessions talks to me; the others report to
  it (`references/coordinating.md`).
- For a build with two or more independent parts spanning sessions, suggest
  `/parallel` with a one-line split.
