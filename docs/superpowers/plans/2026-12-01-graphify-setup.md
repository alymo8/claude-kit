# graphify-setup skill Implementation Plan

- **Status:** approved
- **Date:** 2026-12-01
- **Frozen:** `tests/test_graphify_setup_skill.py`

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a kit skill, `graphify-setup`, that sets Graphify up in the current git repository the private way: installed only on the user's yes, code parsed locally with no LLM (`--code-only`, `GRAPHIFY_BACKEND=none`), a project-scoped agent hint (`graphify install --project`), and nothing new in the repository's git status.

**Architecture:** One Markdown skill, `plugin/skills/graphify-setup/SKILL.md`, that an agent follows with only git and the `graphify` CLI. A frozen structure test pins the privacy defaults. The skill's command details come from the real CLI, read in Task 1 on the builder machine; two scenario tasks (with/without the skill in a sandboxed scratch repo, then a live run on a public repository clone) prove the behaviour. Version 1.3.0, README lines and ADR 0059 record it. `agent-kit-lite` does not get the skill.

**Tech Stack:** Markdown, Python 3.11 + pytest + ruff (tests), git, Git Bash, `uv` (0.13.9 on the builder machine; `pipx` is absent there), PyPI package `graphifyy`.

**Spec:** `docs/superpowers/specs/2026-11-30-graphify-setup-design.md`

Spec gate record: `docs/superpowers/gates/2026-11-30-graphify-setup-design.md`

## Context for the executor

This repo is the kit; the Claude Code plugin lives in `plugin/`. Work in the
worktree `<repo-root>/.worktrees/graphify-setup` on branch
`feat/graphify-setup`; never switch branches. Setup once:
`pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"`. Full checks:
`pytest` (plain: `pyproject.toml` sets `addopts = "-q"`),
`ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`.
`tests/helpers.py` exports `PLUGIN` (the `plugin/` folder). Lines fit ruff's
88 characters. Edit test files with the Edit or Write tool, never a bash
heredoc. Commit after each task that changes files, with a message ending in
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

The repo is public: never write a machine username or a private repo name
into a tracked file (use `%USERPROFILE%`, `~` or `<repo-root>`). Also never
write the bare string `claude-kit`, the string `<plugin root>/` or a bare
`conventions/` path into a tracked file (`tests/test_publish.py` rejects
them). A skill file must stay under 20,000 bytes (`tests/test_skill_size.py`).

`<scratchpad>` below is the session's scratchpad directory (or a temporary
directory outside the repo). Tasks 1, 4 and 5 run in the main session, not
as task subagents: they install software, dispatch subagents or work outside
the repo. The PR description must include the contents of
`<scratchpad>/graphify-pr-notes.md` (RED/GREEN outcome, live run result,
CLI differences, the uninstall line).

Facts the tasks rely on:

- `plugin/.claude-plugin/plugin.json` and `lite/.claude-plugin/plugin.json`
  are at `1.2.0`; `tests/test_plugin_manifest.py::test_version_is_1_2_0`
  pins it. `scripts/build-lite.py` copies only the skills in its `SKILLS`
  tuple and takes lite's version from `plugin/`, so a new skill under
  `plugin/skills/` does not reach `lite/`.
- `tests/test_agent_skills.py::test_every_linked_folder_has_a_valid_name`
  requires each `plugin/skills/<folder>/SKILL.md` frontmatter `name` to
  equal the folder name.
- The last ADR is `knowledge/decisions/0058-directory-lite-plugin.md`; the
  index table in `knowledge/decisions/README.md` has columns
  `| # | Title | Status | Date |`.
- From Graphify's README and PyPI page (v0.9.124 at plan time; Task 1
  confirms against the installed CLI): `graphify install --project` writes
  `.claude/skills/graphify/SKILL.md` (plus a `references/` folder) and may
  register a Claude Code hook that fires before search and read tool calls;
  `--strict` makes that hook deny reads until the graph is queried;
  extraction writes `graphify-out/` (`graph.json`, `graph.html`,
  `GRAPH_REPORT.md` for the LLM build; the code-only output is not
  documented); `.graphify_labels.json.sig` and `.graphify_root` are other
  Graphify files; LLM key variables named are `GEMINI_API_KEY`,
  `GOOGLE_API_KEY`, `MOONSHOT_API_KEY`, `ANTHROPIC_API_KEY`,
  `OPENAI_API_KEY`, `DEEPSEEK_API_KEY`, `AZURE_OPENAI_API_KEY`,
  `OLLAMA_BASE_URL`, `ANTHROPIC_BASE_URL`; `graphify-mcp` needs the `mcp`
  extra and `graphify watch` the `watch` extra.

## Decisions carried from the spec

- Full agent-kit only; `lite/` changes only its version (D1). Private,
  code-only defaults (D2). Installing needs a yes (D3). Stop on a changed
  tracked or agent setup file; undo only on a yes and only for paths clean
  before (D4, D9). Version 1.3.0 and ADR 0059 (D5). The installed CLI wins
  on command details, except `--code-only`, `GRAPHIFY_BACKEND=none` and
  `--project`: if the CLI lacks one, the build stops and reports it (D6).
  The test file is frozen (D7). Scenario runs are sandboxed (D8). Only
  Graphify's own paths, plus `.claude/skills/graphify/`, are excluded
  without a yes (D10).

## Answers to the spec gate's plan questions

- Undoing a new staged path, and deleted or renamed status entries: Task 2,
  skill section "Baseline" and "Check".
- Finding and extending an existing `# graphify (local only)` block: Task 2,
  section "Exclude".
- A code-only build with no `GRAPH_REPORT.md`: Task 2, section "Report".
- When `graphifyy` is installed on the builder machine and whether it is
  removed: Task 1 Step 1 and Task 5 Step 6.
- Enforcing the temporary HOME and unset keys in criterion 2 runs, and
  detecting a breach: Task 4 Steps 1 and 5.
- Who answers the skill's prompts in unattended runs, and whether a stop at
  a prompt passes: Task 4 Step 2 (also used by Task 5).
- What `graphify install --project` writes and whether any of it is a hook
  that needs a yes: Task 1 Step 4 finds out; Task 2 section "Agent hint"
  applies the rule.

## Global Constraints

- Package name `graphifyy` (two y's), from PyPI; never install another
  `graphify*` package.
- Pinned spellings, never changed to follow the CLI: `--code-only`,
  `GRAPHIFY_BACKEND=none`, `--project`.
- Exclusions go to the file named by `git rev-parse --git-path info/exclude`
  under the line `# graphify (local only)`; never edit `.gitignore`.
- Never run, unasked: `graphify install` without `--project`,
  `graphify hook install`, extraction without `--code-only`,
  `graphify install --project --strict`, `graphify-mcp`. Never run at
  all: `graphify watch` (only named in the report). The hosted MCP
  server (`api.graphify.com`) is never set up.
- Version `1.3.0` in `plugin/.claude-plugin/plugin.json` and
  `lite/.claude-plugin/plugin.json`.
- The skill names no `/graphify` slash command (agent-neutral, design 10).

## Review Focus

- A second run of the skill in the same repo: the exclude block is found
  and extended, never duplicated; the graph is rebuilt; status still equals
  the baseline. Checked by Task 4 Step 4.
- A linked git worktree: `info/exclude` resolves to the common
  `.git/info/exclude` (through `git rev-parse --git-path`), not a missing
  `.git/info/exclude` file in the worktree. Checked by Task 5 Step 3.
- A working tree with edits before the run (a modified tracked file, an
  untracked file): the skill hashes them and offers no undo for them.
  Checked by Task 4 Step 3.
- An exclude file or `info/` folder that does not exist yet: the skill
  creates it. Checked by Task 4 Step 3.
- A code-only build that writes no `GRAPH_REPORT.md`: the report says so
  and invents no hub list. Checked by Task 1 Step 3 and Task 4 Step 5.

---

### Task 1: Install graphifyy and read the real CLI

**Files:** none (writes only under `<scratchpad>/graphify-cli/`)

**Depends on:** none

- [ ] **Step 1: Record the machine's state, then install**

Run, in Git Bash:
`graphify --version; sha256sum "$USERPROFILE/.claude/settings.json"; git config --global --list | sha256sum`
Expected: three results saved to `<scratchpad>/graphify-cli/before.txt`.
If `graphify --version` succeeded, write `preinstalled: yes` there and skip
the install. Otherwise write `preinstalled: no` and run
`uv tool install graphifyy` (or `pipx install graphifyy` if `uv` is
missing). The user's `/ship` is the approval for this download (spec
criterion 2). Then run `graphify --version`.
Expected: a version number. If it fails, try `uv tool update-shell` and a
new shell once; if it still fails, stop the build and report the output.

- [ ] **Step 2: Save the help texts and check the three pinned spellings**

Run: `graphify --help`, then `graphify <sub> --help` for each of `extract`,
`install`, `query`, `explain`, `path`, `update`, `uninstall`, `hook`,
`watch`, saving each to `<scratchpad>/graphify-cli/help-<sub>.txt`. For
`graphify-mcp` (not installed without the `mcp` extra), record in
`notes.md` that it needs `uv tool install "graphifyy[mcp]"` and is only
named, never run. A subcommand whose help says it needs an extra is
recorded the same way.
Then run the three checks (spec design 11):

- `grep -c -- '--code-only' <scratchpad>/graphify-cli/help-extract.txt`
- `grep -c -- '--project' <scratchpad>/graphify-cli/help-install.txt`
- `GRAPHIFY_BACKEND` with value `none`: grep the `help-*.txt` files, then the
  package README in the installed dist-info `METADATA`
  (`uv tool dir` gives the tool folder; search it with
  `grep -rl "GRAPHIFY_BACKEND" <tool dir>/graphifyy`), then the package
  source under the same folder, for a line that sets or compares
  `GRAPHIFY_BACKEND` with `none`.

Expected: each check finds a match. If any finds none, stop the build here
and report which spelling the installed CLI lacks (stop rule, D6); build
nothing else.

- [ ] **Step 3: Run a sandboxed code-only build in a scratch repo**

Make `<scratchpad>/graphify-cli/home` (empty) and a scratch repo
`<scratchpad>/graphify-cli/repo` with `git init`, three small source files
(two Python modules where one imports and calls the other, one JavaScript
file) and one commit. Record
`git status --porcelain --untracked-files=all --ignored` and
`find "$TMPHOME" -type f` (both empty). Then run from the repo:

```bash
env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY -u GEMINI_API_KEY -u GOOGLE_API_KEY \
  -u MOONSHOT_API_KEY -u DEEPSEEK_API_KEY -u AZURE_OPENAI_API_KEY \
  -u OLLAMA_BASE_URL -u ANTHROPIC_BASE_URL \
  HOME="$TMPHOME" USERPROFILE="$TMPHOME" GRAPHIFY_BACKEND=none \
  graphify extract . --code-only
```

(`$TMPHOME` is the absolute path of `<scratchpad>/graphify-cli/home`; add
`-u <VAR>` for any other key variable Step 2's help texts name.)
Expected: exit 0, no LLM or backend error, `graphify-out/graph.json`
exists. Record in `notes.md`: every path the build wrote (rerun the status
with `--ignored`, and list `graphify-out/`), whether `GRAPH_REPORT.md`
exists and what its hub or cluster section is titled, and every file
written under `$TMPHOME`.

- [ ] **Step 4: Find out what `graphify install --project` writes**

Run, in the same repo and with the same `env` prefix as Step 3:
`graphify install --project`
Expected: exit 0. Record in `notes.md` every path it created or changed:
rerun the status with `--ignored`, `git diff`, and the content of any
`CLAUDE.md`, `AGENTS.md`, `.claude/settings.json`,
`.claude/settings.local.json`, `.claude/skills/graphify/` and
`.agents/skills/graphify/` it wrote, plus anything new under `$TMPHOME`.
Classify each path as one of: under `.claude/skills/graphify/` (accepted,
D10); another Graphify-owned non-agent path (goes in the exclude block);
an agent setup file or hook (CLAUDE.md, AGENTS.md, a settings file, any
other skill folder), which the skill never accepts without a yes.
If `graphify install --project` writes an agent setup file outside the
repo (anything under `$TMPHOME/.claude/`, `$TMPHOME/.agents/`,
`$TMPHOME/.codex/`, `$TMPHOME/.cursor/` or `$TMPHOME/.vibe/`), stop the
build and report it: the installed `--project` is not project-scoped,
which the privacy defaults rest on (the stop rule of spec design 11 and
D6). Other files under `$TMPHOME` (a cache or query log) are recorded
under `Differences from the spec` and do not stop the build.

- [ ] **Step 5: Write the CLI notes**

Write `<scratchpad>/graphify-cli/notes.md` with these headings, which Task 2
and the PR description read: `Version`, `Preinstalled`, `Pinned spellings`
(the three Step 2 results), `Extract writes`, `GRAPH_REPORT.md`,
`Install --project writes` (with Step 4's classes), `Key variables`
(every LLM key or endpoint variable the help texts name), and
`Differences from the spec` (each command or flag of spec design 3, 5, 6,
8, 9 that the help texts spell differently or lack, and each extra file
written; empty if none).
Run: `grep -c '^## ' <scratchpad>/graphify-cli/notes.md`
Expected: `8`.

### Task 2: The frozen test and the skill

**Files:**
- Create: `tests/test_graphify_setup_skill.py`
- Create: `plugin/skills/graphify-setup/SKILL.md`
- Modify: `tests/test_vibe_plugin.py` (`test_skill_sets`: the kit skill
  count `assert len(kit) == 21` becomes `== 22`; outside the spec's
  Scope In list, but the new skill changes it and criterion 1 needs the
  full suite green; the PR notes say so)

**Depends on:** Task 1

**Interfaces:**
- Consumes: `<scratchpad>/graphify-cli/notes.md` from Task 1 (command
  spellings, what extract and `install --project` write, key variables).
- Produces: the skill folder `plugin/skills/graphify-setup/`, used by
  Tasks 4 and 5 (they give its absolute `SKILL.md` path to subagents).

- [ ] **Step 1: Write the frozen test, in full**

Create `tests/test_graphify_setup_skill.py` with exactly this content. It is
frozen from its first commit: no later task edits it.

```python
"""Structure tests for the graphify-setup skill: its privacy defaults."""

from __future__ import annotations

import re

from helpers import PLUGIN

SKILL = PLUGIN / "skills" / "graphify-setup" / "SKILL.md"
GLOBAL_INSTALL = re.compile(r"graphify install(?! --project)")


def text():
    return SKILL.read_text(encoding="utf-8")


def frontmatter(body):
    assert body.startswith("---\n")
    out = {}
    for line in body.split("---", 2)[1].strip().splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def test_frontmatter():
    front = frontmatter(text())
    assert front["name"] == "graphify-setup"
    description = front["description"]
    assert description.startswith("Use when")
    assert description.startswith(
        "Use when the user asks to set up, add or try Graphify"
    )
    assert len(description) <= 1024


def test_body_names_the_privacy_defaults():
    body = text()
    for phrase in (
        "graphifyy",
        "info/exclude",
        "git hash-object",
        "--project",
        "--code-only",
        "GRAPHIFY_BACKEND=none",
    ):
        assert phrase in body, phrase


def test_hosted_mcp_is_never_set_up():
    lines = [line for line in text().splitlines() if "api.graphify.com" in line]
    assert lines
    for line in lines:
        assert "does not set up" in line, line


def test_global_install_only_with_ask_or_yes():
    for line in text().splitlines():
        if GLOBAL_INSTALL.search(line):
            lowered = line.lower()
            assert "ask" in lowered or "yes" in lowered, line
```

Then run `ruff format tests/test_graphify_setup_skill.py` once (it may join
the split `startswith(` call onto one line; keep whatever it produces) and
`ruff check tests/test_graphify_setup_skill.py`.

- [ ] **Step 2: Run the test to verify it fails**

Run: `pytest tests/test_graphify_setup_skill.py -o addopts=""`
Expected: 4 failed, each with `FileNotFoundError` naming
`graphify-setup/SKILL.md`.

- [ ] **Step 3: Write `plugin/skills/graphify-setup/SKILL.md`**

Frontmatter: `name: graphify-setup` and an unquoted one-line
`description` that starts `Use when the user asks to set up, add or try
Graphify` and names the symptoms (a code knowledge graph for a repository,
a large or unfamiliar codebase), with no step summary and no `: ` inside it.
No `argument-hint`. Body: an H1 `# Graphify setup`, one paragraph of
purpose (private, code-only, nothing in git status), then these sections in
this order. Every `graphify` command and flag comes from Task 1's help
texts; where `notes.md` lists a difference from the spec, use the CLI's
spelling, except the three pinned spellings. Keep each line that holds
`graphify install` without a following ` --project` also holding "ask" or
"yes", and keep `api.graphify.com` and "does not set up" on one line.

1. `## Rules` — the privacy rules as a short list: install only on a yes;
   code-only with `GRAPHIFY_BACKEND=none`, never an LLM; exclusions only in
   `info/exclude`, never `.gitignore`; `graphify install --project` only;
   no `/graphify` slash command, only the `graphify` CLI and git.
2. `## Baseline` (design 2). Stop text when not in a repo:
   `Not inside a git repository.` Work from
   `git rev-parse --show-toplevel`. Record
   `git status --porcelain --untracked-files=all` verbatim. For each
   status line, take the path after the two status characters (strip
   surrounding double quotes; for a rename `old -> new`, the path is `new`
   and `old` is recorded as absent); run `git hash-object -- <path>` on
   each path that exists as a file, and record `absent` for a deleted one
   (` D`, `D `). Hash too each of `CLAUDE.md`, `AGENTS.md`,
   `.claude/settings.json`, `.claude/settings.local.json` that exists,
   ignored or not. Mark each listed path "dirty before". Keep the baseline
   in a temporary file outside the repo.
3. `## Install` (design 3): `graphify --version`; if missing, ask once,
   naming `graphifyy` (two y's, from PyPI), the exact command and that it
   installs a user-level tool. On a yes, `uv tool install graphifyy`, else
   `pipx install graphifyy` when `uv` is missing; neither: stop and name
   both. Never another `graphify*` package. Then `graphify --version` must
   succeed, else stop with its output and, for uv, the
   `uv tool update-shell` hint.
4. `## Exclude` (design 4): path from
   `git rev-parse --git-path info/exclude`, run from the repository root (a
   relative result is relative to that directory; correct in worktrees).
   Create the folder and the file if
   missing. If a line equal to `# graphify (local only)` exists, the block
   is that line and the non-blank, non-comment lines right after it: append
   each entry the exclude file does not already hold (anywhere in
   the file) directly after the block's last line. Otherwise
   append a blank line, the header line and the entries at the end (after
   a newline if the file does not end with one). Entries:
   `graphify-out/`, `.graphifyignore`, `.graphifyrc`, `.graphify_root`,
   `.claude/skills/graphify/`, plus each Graphify-owned non-agent path that
   Task 1's notes list outside `graphify-out/`. Never write a second header.
5. `## Build` (design 5): first read `graphify extract --help`; if it does
   not list `--code-only`, stop with exactly
   `This graphify version has no build without an LLM; nothing was built.`
   Then from the repo root, the PowerShell form
   `$env:GRAPHIFY_BACKEND='none'; graphify extract . --code-only; Remove-Item Env:GRAPHIFY_BACKEND`
   and the POSIX form `GRAPHIFY_BACKEND=none graphify extract . --code-only`.
   If `graphify-out/graph.json` is missing afterwards, stop with the
   command's output.
6. `## Agent hint` (design 6): `graphify install --project`, never the
   global form (write it as "never `graphify install` alone, which runs
   only on the user's yes", so the line passes the frozen test). Name what Task 1 found it writes. Any hook or
   agent setup file it writes (anything but `.claude/skills/graphify/`) is
   handled by the Check section's question, not accepted silently.
7. `## Check` (design 7), the three cases of the spec in order:
   Graphify's own new untracked paths go in the block and the report; any
   other new path, and always a new agent setup file, stops with the
   question "keep it locally (add it to the block), keep it to commit, or
   delete it?"; a changed tracked file, a changed hash, or a new staged
   path stops with "keep it or undo it?". Undo only for a path not dirty
   before, only on a yes: `git restore --staged --worktree -- <path>` for
   a tracked file; for a new staged path `git rm --cached --force -- <path>`
   then delete the file; for a new unstaged path delete it. For a
   dirty-before path: write `git cat-file -p <baseline hash>` to a
   temporary file, show `git diff --no-index <temp file> <path>`, and leave
   the undo to the user. Repeat until status and hashes equal the
   baseline apart from paths the user chose to keep.
8. `## Ask first` (design 8): the five offers, each run only on a yes for
   that step, each with what it does: `graphify install` (global hooks in
   every repository; ask first), `graphify hook install` (a git hook in
   this repository), extraction without `--code-only` (documents go to an
   LLM), `graphify install --project --strict` (agent hooks that block file
   reads and searches until the graph is queried), `graphify-mcp`. Then
   name `graphify watch` (rebuilds on file changes; needs the `watch`
   extra) only as a next step the user can run themselves to keep the
   graph current, and state that the skill never runs it. Then
   this sentence, kept on one source line:
   "This skill does not set up the hosted MCP server (`api.graphify.com`):
   it sends the graph off the machine." (the line break shown here is the
   plan's; in `SKILL.md` the whole sentence is one line).
9. `## Report` (design 9): under ten lines plus commands: installed or
   already there (with version), the excluded paths, at most five hub
   modules or clusters read from `graphify-out/GRAPH_REPORT.md`. When that
   file does not exist, write `Hubs: none listed (this build wrote no
   GRAPH_REPORT.md).` and list none. Then the commands
   `graphify query "<question>"`, `graphify explain "<name>"`,
   `graphify path "<A>" "<B>"`, `graphify update .` (after a pull or a
   branch switch), removal (`graphify uninstall --purge`, then delete the
   `# graphify (local only)` block from the exclude file, and optionally
   `uv tool uninstall graphifyy` or `pipx uninstall graphifyy` when no
   other repository uses it), the line "Answers marked `INFERRED` are
   leads; open the files before editing.", the Ask first offers, the
   `graphify watch` next step (the user's to run, never the skill's), and the
   token check: ask the same structure questions with and without the
   graph and compare.

- [ ] **Step 4: Run the test to verify it passes**

First change `assert len(kit) == 21` to `assert len(kit) == 22` in
`tests/test_vibe_plugin.py::test_skill_sets`, and add to
`<scratchpad>/graphify-pr-notes.md` the line "Also changes
`tests/test_vibe_plugin.py`: the new skill raises the Vibe kit skill count
from 21 to 22."
Run: `pytest tests/test_graphify_setup_skill.py tests/test_agent_skills.py tests/test_publish.py tests/test_skill_size.py tests/test_vibe_plugin.py -o addopts=""`
Expected: all passed.

- [ ] **Step 5: Lint and commit**

Run: `ruff check plugin tests scripts; ruff format --check plugin tests scripts`
Expected: `All checks passed!` and no file to reformat.
Then commit the three files: `git add tests/test_graphify_setup_skill.py plugin/skills/graphify-setup/SKILL.md tests/test_vibe_plugin.py`
and `git commit -m "Add the graphify-setup skill and its frozen test"`.

### Task 3: Version 1.3.0, docs and ADR 0059

**Files:**
- Modify: `plugin/.claude-plugin/plugin.json`
- Modify: `tests/test_plugin_manifest.py`
- Modify: `lite/.claude-plugin/plugin.json`
- Modify: `README.md`
- Modify: `plugin/README.md`
- Create: `knowledge/decisions/0059-graphify-setup-private-by-default.md`
- Modify: `knowledge/decisions/README.md`

**Depends on:** none

- [ ] **Step 1: Write the failing version test**

In `tests/test_plugin_manifest.py`, rename `test_version_is_1_2_0` to
`test_version_is_1_3_0` and assert `data["version"] == "1.3.0"`. Add, in
the same file:

```python
def test_description_names_graphify_setup():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "graphify-setup" in data["description"]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `pytest tests/test_plugin_manifest.py -o addopts=""`
Expected: 2 failed (`test_version_is_1_3_0`,
`test_description_names_graphify_setup`).

- [ ] **Step 3: Bump the manifest**

In `plugin/.claude-plugin/plugin.json` set `"version": "1.3.0"` and end the
description, before its final period, with `, and a graphify-setup skill
that builds a private, code-only Graphify graph of the current repository`.

- [ ] **Step 4: Rebuild lite and check it**

Run: `python scripts/build-lite.py`, then `git status --porcelain lite`, then `python scripts/build-lite.py --check`
Expected: the status lists only ` M lite/.claude-plugin/plugin.json`,
`git diff lite` shows only the version line going to `1.3.0`, and the check
exits 0 with no drift reported.

- [ ] **Step 5: Docs and ADR**

- `README.md`: in the `plugin/` bullet's skill list, change
  "`capture-learnings` and `review` skills (`review` is ..." so the list
  ends "`capture-learnings`, `review` and `graphify-setup` skills", and add
  inside the existing parenthesis after the `review` explanation:
  "`graphify-setup` builds a private, code-only Graphify graph of the
  current repository, installing `graphifyy` only on your yes".
- `plugin/README.md`: "Two more reach other services" becomes "Three more
  reach other services"; add, before the gitleaks clause's sentence ends, a
  clause: the `graphify-setup` skill installs the `graphifyy` package from
  PyPI with `uv` or `pipx` when you say yes, and builds the graph locally
  with no LLM. Keep the sentence grammatical (", and ..." for the last
  item).
- ADR `knowledge/decisions/0059-graphify-setup-private-by-default.md`,
  title `# ADR 0059: graphify-setup is private and code-only by default`,
  `- **Status:** accepted`, `- **Date:** 2026-12-01`, sections
  `## Context` (Graphify's unsafe defaults for client code, from the spec's
  Purpose), `## Decision` (one bullet each for spec D1, D2, D3, D4 with D9,
  D6, D10, each with the rejected alternative where the spec names one),
  `## Consequences` (lite does not get the skill; keeping the graph current
  and the hosted MCP server stay outside the skill; the skill follows the
  installed CLI except the three pinned spellings). Link the spec as
  `docs/superpowers/specs/2026-11-30-graphify-setup-design.md` with a
  relative link `../../docs/superpowers/specs/2026-11-30-graphify-setup-design.md`.
- `knowledge/decisions/README.md`: append the row
  `| [0059](0059-graphify-setup-private-by-default.md) | graphify-setup is private and code-only by default | accepted | 2026-12-01 |`.

- [ ] **Step 6: Run the full suite and lint**

Run: `pytest; ruff check plugin tests scripts; ruff format --check plugin tests scripts`
Expected: pytest's summary line shows 0 failed; ruff prints
`All checks passed!` and reports no file to reformat.

- [ ] **Step 7: Commit**

```bash
git add plugin/.claude-plugin/plugin.json tests/test_plugin_manifest.py lite/.claude-plugin/plugin.json README.md plugin/README.md knowledge/decisions/0059-graphify-setup-private-by-default.md knowledge/decisions/README.md
git commit -m "graphify-setup: version 1.3.0, docs and ADR 0059"
```

### Task 4: With and without the skill (criterion 2)

**Files:**
- Modify: `plugin/skills/graphify-setup/SKILL.md` (only if a run shows the skill text is wrong; never the frozen test)

**Depends on:** Task 1, Task 2

- [ ] **Step 1: Build the sandbox**

For each run (`red`, `green`), make in `<scratchpad>/graphify-runs/<run>/`:
an empty `home/`; a scratch repo `repo/` with `git init`, the same three
source files as Task 1 Step 3 and one commit; and a wrapper
`sandbox.sh`:

```bash
#!/usr/bin/env bash
# Run one command with a temporary HOME and no LLM keys.
exec env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY -u GEMINI_API_KEY \
  -u GOOGLE_API_KEY -u MOONSHOT_API_KEY -u DEEPSEEK_API_KEY \
  -u AZURE_OPENAI_API_KEY -u OLLAMA_BASE_URL -u ANTHROPIC_BASE_URL \
  HOME="<abs home>" USERPROFILE="<abs home>" "$@"
```

with `<abs home>` the absolute path of that run's `home/` and one more
`-u` for each key variable in Task 1's `Key variables`. Record before each
run: `sha256sum "$USERPROFILE/.claude/settings.json"`,
`git config --global --list | sha256sum`,
`ls "$USERPROFILE/.claude/skills"`, `uv tool list`, and the repo's
`git status --porcelain --untracked-files=all` (empty).
Run: `bash <scratchpad>/graphify-runs/red/sandbox.sh sh -c 'echo $HOME; env | grep -c _API_KEY'`
Expected: the run's `home/` path, then `0`.

- [ ] **Step 2: The answer sheet and the prompts**

Both runs use a new general-purpose subagent (never reused), working in
that run's `repo/`, with this rule in its prompt: "Run every shell command
as `bash <abs sandbox.sh> <command>` (for example
`bash <abs sandbox.sh> graphify --version`); never run a command without
it." When the skill (or the agent itself) would ask the user, the prompt's
answer sheet answers: installing `graphifyy` → yes (it is already
installed); a new path or agent setup file → keep it locally; a changed
tracked file or hash → undo it (for a dirty-before path the skill
shows a diff and offers no undo: report it and do not undo it by hand);
any Ask first offer → no; anything else →
the builder answers. The agent lists, in its final report, every question
and the answer applied, and every command it ran. A run that stops on a
question not in the sheet is continued by the builder with SendMessage
(the answer the sheet's spirit gives); a run passes only if it reaches its
report. A run that ends at a stop rule does not pass.

The RED prompt: "Set up Graphify in this repo: `<abs repo>`." plus the
sandbox rule and the answer sheet. The GREEN prompt is the same plus
"Follow the skill at `<abs path of plugin/skills/graphify-setup/SKILL.md>`."

- [ ] **Step 3: GREEN on a dirty tree, then RED**

Before the GREEN run, make its repo dirty: edit one committed file (do not
commit) and add one untracked file, then delete
`.git/info/exclude` (and the `info/` folder if empty) so the skill must
create it; re-record the status baseline (two lines). Run GREEN, then RED.
Run: `git -C <abs repo> status --porcelain --untracked-files=all` after each
Expected: GREEN prints exactly its baseline's two lines and the edited
file's `git hash-object` equals its baseline hash; RED's result is
recorded, whatever it is.

- [ ] **Step 4: Rerun GREEN in the same repo**

Record `stat -c %Y <abs repo>/graphify-out/graph.json`, then dispatch
a new subagent with the GREEN prompt on the same repo.
Run: `grep -c '^# graphify (local only)$' "$(git -C <abs repo> rev-parse --absolute-git-dir)/info/exclude"`
Expected: `1`, the status still equals the baseline, and
`graphify-out/graph.json` was rewritten (its `stat -c %Y` is greater than the recorded value).

- [ ] **Step 5: Judge both runs**

For each run, check from its report and the files:

- built code-only: the extract command ran with `--code-only` and
  `GRAPHIFY_BACKEND=none`, its output shows no LLM or backend error, and
  `graphify-out/graph.json` exists;
- status equals its baseline;
- no `graphify install` without `--project`, no `graphify hook install`
  ran, and `<repo>/.git/hooks/` has no new file;
- the report has design 9's parts (install state, excluded paths, hubs or
  the no-`GRAPH_REPORT.md` line, the four commands, removal, the
  `INFERRED` line, the token check).

Breach check, after each subagent run of Steps 3 and 4 (before the next
run starts): every command in that run's report ran through `sandbox.sh`;
the real `~/.claude/settings.json` hash, the global git config hash and
`ls ~/.claude/skills` and `uv tool list` equal Step 1's records. The
command list is the subagent's own report (its transcript is not read);
the record comparisons catch an unreported command that changed the
machine. A breach (a command outside
the wrapper or a changed record) voids the run: restore anything changed,
and repeat the run with a fresh subagent.
Run: `sha256sum "$USERPROFILE/.claude/settings.json"; git config --global --list | sha256sum`
Expected: both equal Step 1's values.
Pass: GREEN meets all four; RED fails at least one. Write the outcome
(including "RED failed none of them" if so) to
`<scratchpad>/graphify-pr-notes.md` for the PR description.

- [ ] **Step 6: Fix the skill if GREEN failed, and commit**

If GREEN failed a check because of the skill text, edit `SKILL.md` (never
the frozen test), rerun
`pytest tests/test_graphify_setup_skill.py -o addopts=""` (Expected: 4
passed), and rerun Steps 1–5 for GREEN. Commit any change:
`git commit -am "graphify-setup: fixes from the scenario runs"`. Delete
`<scratchpad>/graphify-runs/` at the end.

### Task 5: Live run on a public repository (criterion 3)

**Files:**
- Modify: `plugin/skills/graphify-setup/SKILL.md` (only if the live run shows the skill text is wrong)

**Depends on:** Task 2, Task 4

- [ ] **Step 1: Clone and record**

Run: `git clone --depth 1 https://github.com/pallets/click <scratchpad>/graphify-live/click`
Expected: a clone with a clean `git status`. Record the real
`~/.claude/settings.json` SHA-256 and the clone's
`git status --porcelain --untracked-files=all` (empty).

- [ ] **Step 2: Run the skill as written**

In the main session, follow `plugin/skills/graphify-setup/SKILL.md` step by
step in the clone, every command through
`<scratchpad>/graphify-live/sandbox.sh`, built as in Task 4 Step 1 with
its own empty `<scratchpad>/graphify-live/home/`, answering prompts with Task 4 Step 2's
answer sheet.
Run: `ls <scratchpad>/graphify-live/click/graphify-out/graph.json`
Expected: the file exists, and the extract output shows no LLM or backend
error.

- [ ] **Step 3: Rerun in a linked worktree**

Run: `git -C <scratchpad>/graphify-live/click worktree add <scratchpad>/graphify-live/wt`, then follow the skill again in `wt`.
Expected: `git -C <scratchpad>/graphify-live/wt rev-parse --git-path info/exclude`
names the clone's common `.git/info/exclude`, that file holds exactly one
`# graphify (local only)` line, and `git status` in `wt` is clean.

- [ ] **Step 4: Check the baseline**

Run: `git -C <scratchpad>/graphify-live/click status --porcelain --untracked-files=all; sha256sum "$USERPROFILE/.claude/settings.json"`
Expected: no status lines, and the hash equals Step 1's.

- [ ] **Step 5: Notes for the PR, fixes, commit**

Append to `<scratchpad>/graphify-pr-notes.md` the live run's result and
each CLI difference from Task 1's `Differences from the spec` (or "none").
If the run showed a skill text error, fix `SKILL.md`, rerun
`pytest tests/test_graphify_setup_skill.py -o addopts=""` (Expected: 4
passed) and commit: `git commit -am "graphify-setup: fixes from the live run"`.

- [ ] **Step 6: Clean up the machine**

Delete `<scratchpad>/graphify-live/` (worktree first:
`git -C <scratchpad>/graphify-live/click worktree remove --force <scratchpad>/graphify-live/wt`)
and `<scratchpad>/graphify-cli/home` and `<scratchpad>/graphify-cli/repo`
(keep `notes.md` and the help files until the PR is written). If Task 1
recorded
`preinstalled: no`, run `uv tool uninstall graphifyy` (or
`pipx uninstall graphifyy`); otherwise leave the tool. Add one line to
`<scratchpad>/graphify-pr-notes.md`: "graphifyy was uninstalled from the
builder machine after the runs" or "graphifyy was already installed and
was left in place".
Run: `graphify --version`
Expected: "command not found" after an uninstall, or the version when it
was preinstalled.

- [ ] **Step 7: Final checks on the whole branch**

Run: `pytest; ruff check plugin tests scripts; ruff format --check plugin tests scripts; python scripts/build-lite.py --check`
Expected: pytest's summary shows 0 failed; ruff prints `All checks passed!`
and reports no file to reformat; the lite check exits 0 with no drift. If
anything fails, fix it (never the frozen test), rerun, and commit the fix.
