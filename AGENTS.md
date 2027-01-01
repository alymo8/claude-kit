# Workspace conventions (Desktop/Github)

This file plays two roles: the workspace rules for every repo,
kept in `plugin/rules.md` so they ship with the plugin and imported below, and
project memory for the kit itself (last section).

@plugin/rules.md

## Developing the kit (this repo)

```
pip install "pytest>=8" "pytest-xdist>=3.6" "ruff~=0.16" # once per machine
pytest                                                   # full suite
pytest -n auto                                           # same, faster: use it in a worktree
pytest tests/test_kit.py::test_manifest_is_v4            # one test
ruff check plugin tests; ruff format --check plugin tests
```

Hook edits (`plugin/hooks/`) need a new session or `/reload-plugins`;
`SKILL.md` edits are live (the plugin and the skills are linked in place, ADR
0005). Never run `plugin/install.py` (or its wrapper `plugin/install.ps1`)
from a test without a temporary `--home` and `--skills-dir`. Other agents
get a copy of `rules.md` in their `AGENTS.md`: rerun
`python plugin/install.py --agent <agent>` after editing it (ADR 0074).

- Core skills stay portable: no Claude tool names, no
  `${CLAUDE_PLUGIN_ROOT}`; a skill's scripts live in its own `scripts/`.
- This repo is public. Never write the names of private repos or a machine's
  username into tracked files; refer to them generically ("a project repo") and
  use `%USERPROFILE%` or `<repo-root>` in paths. Grep the diff for them before
  committing.
- Run `python bench/harness/check.py quick` before merging a change that
  edits what an agent loads during `ship`: `plugin/rules.md` or any file
  under `plugin/skills/` or `plugin/hooks/`. Put its verdict line in the PR
  body.
- Run `python bench/harness/check.py full` before a major version bump of
  the plugin. When a check misses narrowly, run the command its report
  names.
- Other changes (tests, docs outside `plugin/`, `plugin/extras/`) need
  neither.
- When a new behaviour should recur (say, at the end of each session), first
  fold it into an existing flow step, such as `ship`'s clean-up; propose
  session-end automation only as an alternative.

Known gotchas (pytest output, worktree guard, line endings, gates):
[knowledge/kit-dev-gotchas.md](knowledge/kit-dev-gotchas.md).
