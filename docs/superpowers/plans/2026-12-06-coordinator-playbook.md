# Coordinator playbook Implementation Plan

- **Status:** approved
- **Date:** 2026-12-06
- **Frozen:** `plugin/evals/coordinator-brief/**`, `tests/test_integrate.py`, `tests/test_coordinating_playbook.py`, `tests/test_workspace_rules_inject.py`

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give every coordinator session (one that starts other app sessions with `start_session`) one written way to brief the user on time, archive and verify done children, and merge their branches into one integration branch whose PR the user merges: a playbook reference `plugin/references/coordinating.md`, a stdlib script `plugin/scripts/integrate.py`, one rule bullet in `plugin/rules.md`, a `build-lite.py` fix so the playbook ships in `lite/`, ADR 0068 and a minor version bump.

**Architecture:** Markdown carries the procedure (`plugin/references/coordinating.md`, pointed to by a new bullet in `plugin/rules.md`'s "Coordinating sessions" section); Python carries only the git mechanics (`plugin/scripts/integrate.py`: `start`, `merge`, `status`, `verify-clean`). Kit-script and full-only command mentions in the playbook sit in `<!-- full-only -->` blocks, each script call followed by a `lite-only` block with the plain git commands (as the spec's "The integration script" says), so the `lite/` copy names no kit script. `scripts/build-lite.py` scans the transformed rules text for `references/*.md` names before it resolves the reference queue. Task 1 writes every check first, with strict conditional `xfail` marks that switch off by themselves once the file they test exists.

**Tech Stack:** Python 3.11+ (standard library only), pytest, ruff 0.16, git 2.31+, Markdown, YAML and bash (eval case), Claude Code 2.1.337 `claude plugin eval`.

**Spec:** `docs/superpowers/specs/2026-12-05-coordinator-playbook-design.md`

Spec gate record: `docs/superpowers/gates/2026-12-05-coordinator-playbook-design.md`

## Context for the executor

This repo is the kit; the Claude Code plugin lives in `plugin/` (manifest
`plugin/.claude-plugin/plugin.json`), and `lite/` is a generated
Markdown-only copy built by `python scripts/build-lite.py` (`--check`
reports drift and directory-rule violations; `tests/test_lite_build.py`
fails on drift). Work in the feature worktree on branch
`feat/coordinator-playbook`; never switch branches. Setup once:
`pip install "markdown~=3.10" "pytest>=8" "ruff~=0.16"`.

Full checks: `pytest` (`pyproject.toml` sets `addopts = "-q"`; the full run
takes 15 to 18 minutes on Windows, so run it with `run_in_background: true`),
`ruff check plugin tests scripts`, `ruff format --check plugin tests scripts`.
Targeted runs below add `-o addopts="" -rxX` so xfail and xpass results are
listed. `tests/test_integrate.py` builds real git repositories and takes
about 4 minutes on Windows (seconds on Linux).

What a coordinator is: the workspace rules (ADR 0066, `plugin/rules.md`
"Coordinating sessions") make the session that starts others with the
desktop app's `start_session` their coordinator, the only session that
talks to the user. The app wakes an idle coordinator with a side-sessions
event when a child ends a turn; it never tells it about a child stuck on a
permission prompt (sidebar state `needs_input`), and polling is forbidden.
This plan adds the procedure that closes those gaps. Desktop-app tool facts
the playbook relies on, read from the tools' own descriptions on
2026-12-06:

- `get_session {"session_id": "self"}` returns this session's own
  `local_…` id and `permissionMode`.
- `start_session` takes `permission_mode` (`default`, `acceptEdits`,
  `plan`, `auto`, `bypassPermissions`), accepted only when it is the
  starting session's own mode or a lower one; omitted, the child inherits
  it. `set_session_permission_mode` raising another session's mode shows
  the user an approval card.
- `SendMessage` with `to` set to a session's `local_…` id reaches that
  session; the app's older `send_message` (`mcp__ccd_session_mgmt__send_message`)
  takes `session_id`, which within a linked family may be `"parent"`, and
  its description says to prefer `SendMessage`.
- `list_sessions {"linked": true}` lists the session's own family, each row
  with `sessionId`, `title`, `state` (`needs_input`, `failed`, `working`,
  `unread`, `idle`) and `startedBy`; replies link a session as
  `[title](#<sessionId>)`.
- `archive_session` archives a session (reversible with
  `unarchive_session`) and by default cleans up its worktree.

`claude plugin eval` facts (checked with Claude Code 2.1.337; see also
`knowledge/kit-dev-gotchas.md`): cases are found as
`<plugin>/evals/**/case.yaml` and `--case` globs the case `name`; `regex`
graders read the last message by default, `pattern` is a JavaScript regular
expression, `match` is `contains`, `not_contains` or `count:N`, `flags` are
JavaScript flags; a case that names only `Read`, `Glob` and `Grep` needs no
`--allow-tools`. The CLI refuses git older than 2.31 (Git Bash bundles
2.30): if `git --version` prints a lower version, put a newer git first on
`PATH` for the eval command, for example
`PATH="$HOME/scoop/apps/git/current/cmd:$PATH"` when scoop's git is
installed. The eval command is the spec's row 4 command:
`claude plugin eval plugin --case "coordinator-brief" --no-publish --trust-plugin --scaffold --ablation none`
(add `--output-dir <scratch>/eval`, where `<scratch>` is the session's
scratchpad directory, else the system temp directory). Its 3 runs take
about 3 minutes.

Why: two live batches on 2026-12-05 showed a coordinator with seven idle
children, open PRs and none archived, merging by hand, and another whose
archive attempt was refused, with no written procedure. The user asked for:
status from the coordinator session, a clear brief as soon as a child waits
on them, sessions archived and clean-ups verified without asking, and the
children's work merged into one branch whose PR they merge and deploy. The
spec's decisions are settled; do not relitigate them (stop at the PR; no
polling; children open no PR and are never started with `/ship`,
`/ship-fast` or `/ship-many`; a failed merge is reset so every pushed
integration commit is green).

## Global Constraints

- The repo is public: never write a machine username or a private repo name into a tracked file (use `%USERPROFILE%` or `<repo-root>`); never write the bare string `claude-kit` outside the places `tests/test_publish.py` allows.
- Working copies are CRLF: edit existing files with the Edit tool (or a Python script that opens with `encoding="utf-8", newline=""`), never Git Bash `sed -i` or a heredoc into a tracked file. New files may be written with the Write tool.
- `plugin/evals/coordinator-brief/scaffold.sh` must have LF line endings in the working copy (bash fails on `\r`); the case folder's `.gitattributes` keeps it LF on later checkouts. Check with `file plugin/evals/coordinator-brief/scaffold.sh` (no `CRLF`).
- Python fits ruff's 88-character lines; `integrate.py` uses the standard library only.
- Files under `plugin/evals/coordinator-brief/`, `tests/test_integrate.py` and `tests/test_coordinating_playbook.py` are created once, in Task 1, exactly as this plan gives them, and never changed after Task 1's commit. `tests/test_workspace_rules_inject.py` is not edited at all.
- The workspace rules inject stays at most 9,500 characters (`tests/test_workspace_rules_inject.py::test_size_cap`): 9,243 before this change; the bullet in Task 3 measured 9,493 with it on 2026-12-06. The bullet is at most 250 characters (whitespace collapsed). If the inject goes over, shorten the wording of the "Parallel mode" section's "Methodology coach" bullet first; other text in `plugin/rules.md` may be shortened to fit, without changing a rule.
- Text that ships in `lite/` (the playbook and `plugin/rules.md` outside `<!-- full-only -->` blocks) never names a kit script or hook file name (any file name in `plugin/scripts/` or `plugin/hooks/`, such as `integrate.py`), `<plugin root>/scripts/`, `/ship-many`, `/parallel`, `/archive-session`, a `$NAME` or `%NAME%` variable, the words "kit map", or a `~/` path (`scripts/build-lite.py --check`). A marker is alone on its line (indentation allowed) or opens and closes on one line.
- After editing a file `lite/` copies (`plugin/rules.md`, `plugin/references/*.md`, the version in `plugin/.claude-plugin/plugin.json`), run `python scripts/build-lite.py` and commit the changed `lite/` files in the same task. The build rewrites every `lite/` file with LF endings: stage only the files `git diff --ignore-cr-at-eol --name-only -- lite` lists (plus new untracked files under `lite/`), commit, then `git checkout -- lite`; never `git add lite` wholesale.
- ADR number and version: take them from `origin/main` at execution time (`git ls-tree --name-only origin/main knowledge/decisions/` and `git show origin/main:plugin/.claude-plugin/plugin.json`). On 2026-12-06 `origin/main` holds ADR 0067 and version 2.3.0, so this plan uses ADR **0068** and version **2.4.0**; if `origin/main` has moved on, use the next free ADR number and the next minor version, and name the ADR file `<number>-coordinator-playbook.md` (the tests find it by that suffix).
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- A child branch name with a slash (`feat/a`) and one that exists only on the remote (the child's local branch was deleted) both merge (Task 1 tests `test_merge_merges_no_ff_and_pushes`, `test_merge_fetches_a_branch_that_is_only_on_the_remote`).
- Merging a branch that is already in the integration branch makes no empty commit and is not listed twice by `status` (Task 1 test `test_merging_a_branch_twice_changes_nothing`).
- A `--branch` that exists nowhere, or `merge` run before `start`, exits 1 with the integration branch untouched (Task 1 tests `test_merge_of_an_unknown_branch_exits_1`, `test_merge_before_start_exits_1`).
- A worktree folder left on disk after `git worktree remove` failed (no longer listed by git) still fails `verify-clean` (Task 1 test `test_verify_clean_counts_a_folder_left_on_disk`).
- The machine's git config (signing, identity, system `autocrlf`) never leaks into the script's tests: every git call, the script's included, runs with an empty global config, no system config and a fixed identity (Task 1 fixture `env`).

## Plan decisions

These are choices the spec leaves open; each names the task that carries it.

- **D1 (Task 3):** a child reports with `SendMessage`, `to` set to the coordinator's `local_…` id, which the coordinator reads once from `get_session {"session_id": "self"}` and writes into the footer; where `SendMessage` is not available, the child uses the app's `send_message` with `session_id: "parent"`.
- **D2 (Task 3):** a mechanical conflict the coordinator resolves itself follows a documented git sequence, not a script flag: in the integration worktree `git merge --no-ff -m "integrate: <branch>" <branch>`, fix the files, `git add`, `git commit --no-edit`, run the checks, push only if they pass, else `git reset --hard HEAD~1`. The kept `integrate: <branch>` message keeps `status` accurate.
- **D3 (Task 2):** `start` refuses (exit 2) when `integration/<N>` exists locally, on `origin`, or when `.worktrees/integration-<N>` exists; any other failure (git error, fetch or push failure, bad `--name`, unknown branch, missing worktree) exits 1; argparse usage errors keep argparse's exit 2. `--name` must match `[A-Za-z0-9][A-Za-z0-9._-]*`. `start` creates the branch with `--no-track` so `--no-push` leaves it with no upstream (not tracking `origin/main`).
- **D4 (Task 2):** `status` prints only merges whose subject starts with `integrate: ` (the first-parent merges in `origin/main..HEAD` of the integration worktree), oldest first, one branch name per line; the Release merge of `origin/main` is left out.
- **D5 (Task 1):** the eval's fixture reaches the agent as files: the scaffold copies `linked-sessions.json` (stands for `list_sessions {"linked": true}`) and `reports.txt` (each child's latest report) into `eval-inputs/`, and copies the playbook into `plugin/references/coordinating.md` when it exists; the prompt names them, says the run has no session tools, and gives the user turn "Where are we with the sessions?". 3 runs; tools `Read`, `Glob`, `Grep` only; `regex` graders only.
- **D6 (Task 3):** when a batch implemented several specs, Release runs `agent-kit:review` once per spec; with none, the `code-review` skill.
- **D7 (Task 3):** the integration branch is created at the first child's `done` report, so a batch where no child finishes leaves no branch.
- **D8 (Task 3):** in Release step 1 (`git merge origin/main`), a mechanical conflict is resolved as in D2; any other conflict is aborted and becomes a Needs you item; a failing check is fixed on the integration branch by a subagent's commit and pushed only when green, else the branch is reset to the tip noted before the merge and the failure becomes a Needs you item.
- **D9 (Task 3):** children start with `permission_mode: "auto"` when the coordinator's own mode is `auto` or `bypassPermissions`; otherwise `permission_mode` is left out (the child inherits) and the coordinator never raises a child's mode, since that shows the user a card.
- **D10 (Task 3):** the playbook has eight `##` sections: the seven Scope names plus "How you hear from children" first, carrying the spec's "How a coordinator hears about its children" constraint, which makes the eight that row 2 counts.
- **D11 (Task 3):** a permission-prompt item in the Needs you block gets options too: A) approve it in its window B) deny it there, with a recommendation and the "cannot approve prompts" line, so every waiting child has options and a recommendation (row 4).
- **D12 (Task 3):** `tests/test_skill_size.py::test_every_reference_file_is_read_by_a_command` also reads `plugin/rules.md` as a source, since the playbook is named only by the rules (a one-line change to a test outside the spec's Scope list; without it the full suite fails).
- **D13 (Task 5):** ADR 0066 gets an "Amended by" line pointing to the new ADR, as ADR 0007 and 0041 do.
- **D14 (Task 3):** a done child counts as pushed when `git fetch origin <branch>` succeeds and `git rev-list origin/<branch>..<branch>` prints nothing (works with no upstream set); its local branch is deleted with `git branch -D` only after `git merge-base --is-ancestor <branch> integration/<batch>` succeeds; when `archive_session` is refused, the child keeps its row, steps 4 to 6 wait, and the reason goes in Next (or a Needs you item when only the user can clear it).

## Plan questions answered

- Which tool a child uses to message the coordinator: Task 3 (D1).
- How a coordinator-resolved mechanical conflict is checked and pushed: Task 3 (D2), documented sequence, no script flag.
- Whether `start` refuses a branch local, remote or either, and other exit codes: Task 2 (D3; tests in Task 1).
- Whether `status` lists only `integrate: <B>` merges: Task 2 (D4; test in Task 1).
- How the eval's fixture and playbook reach the agent, the user turn and the run count: Task 1 (D5).
- Which spec the release review uses when a batch has several: Task 3 (D6).
- Default moment to create the integration branch: Task 3 (D7).
- Conflict or failing check in Release step 1: Task 3 (D8).
- How `auto` permission mode is set for children and the fallback: Task 3 (D9).

---

### Task 1: Write every check first

**Files:**
- Create: `tests/test_integrate.py`
- Create: `tests/test_coordinating_playbook.py`
- Create: `plugin/evals/coordinator-brief/case.yaml`
- Create: `plugin/evals/coordinator-brief/scaffold.sh`
- Create: `plugin/evals/coordinator-brief/.gitattributes`
- Create: `plugin/evals/coordinator-brief/fixture/linked-sessions.json`
- Create: `plugin/evals/coordinator-brief/fixture/reports.txt`

**Depends on:** none

**Interfaces:**
- Produces: the strict conditional xfail marks later tasks switch off by creating files: `tests/test_integrate.py` (whole module) xfails while `plugin/scripts/integrate.py` is missing (Task 2); in `tests/test_coordinating_playbook.py`, `playbook_first` while `plugin/references/coordinating.md` is missing (Task 3), `rules_first` while `plugin/rules.md` lacks `references/coordinating.md` (Task 3), `lite_first` while `lite/references/coordinating.md` is missing (Task 4), `adr_first` while no `knowledge/decisions/<NNNN>-coordinator-playbook.md` exists (Task 5).
- Produces: the CLI contract Task 2 implements, as the tests use it: `integrate.py <start|merge|status|verify-clean> ... --repo <path>`; stdout `merged <B> <sha>`, `already merged <B>`, branch names one per line from `status`, and `worktree: <path>`, `local branch: <B>`, `remote branch: origin/<B>` from `verify-clean`; exit codes 0, 1, 2, 3, 4.
- Produces: the playbook headings and phrases Task 3 must carry (the tests' `SECTIONS` and part lists).

- [ ] **Step 1: Bring the branch up to date with `origin/main`**

Run: `git fetch origin` then `git merge --no-edit origin/main`
Expected: a merge commit or `Already up to date.`, no conflicts (the branch holds only the spec, its gate record and the specs index). Then run `git ls-tree --name-only origin/main knowledge/decisions/` and `git show origin/main:plugin/.claude-plugin/plugin.json`; expected: the last ADR is `0067-…` and the version `2.3.0` (else apply the ADR and version rule in Global Constraints).

- [ ] **Step 2: Write `tests/test_integrate.py` exactly as below**

```python
"""integrate.py: the coordinator's integration branch (spec row 1)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from helpers import PLUGIN, clean_env, run_script

SCRIPT = PLUGIN / "scripts" / "integrate.py"
IDENTITY = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}
FAILING = "git rev-parse --verify refs/heads/no-such-branch"

pytestmark = pytest.mark.xfail(
    not SCRIPT.exists(),
    reason="checks first: Task 2 writes integrate.py",
    strict=True,
)


@pytest.fixture
def env(tmp_path: Path) -> dict[str, str]:
    home = tmp_path / "home"
    home.mkdir()
    config = home / ".gitconfig"
    config.write_text("", encoding="utf-8")
    environment = clean_env(
        **IDENTITY,
        GIT_CONFIG_GLOBAL=str(config),
        GIT_CONFIG_NOSYSTEM="1",
        HOME=str(home),
        USERPROFILE=str(home),
        XDG_CONFIG_HOME=str(home),
    )
    environment.pop("CLAUDE_PROJECT_DIR", None)
    return environment


def run_git(env: dict[str, str], cwd: Path, *args: str):
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def git(env: dict[str, str], cwd: Path, *args: str) -> str:
    result = run_git(env, cwd, *args)
    assert result.returncode == 0, (args, result.stderr)
    return result.stdout.strip()


@pytest.fixture
def repo(tmp_path: Path, env: dict[str, str]) -> Path:
    remote = tmp_path / "remote.git"
    work = tmp_path / "work"
    git(env, tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    git(env, tmp_path, "init", "-q", "-b", "main", str(work))
    (work / "README.md").write_text("base\n", encoding="utf-8")
    git(env, work, "add", "README.md")
    git(env, work, "commit", "-qm", "base")
    git(env, work, "remote", "add", "origin", str(remote))
    git(env, work, "push", "-q", "-u", "origin", "main")
    return work


def child(env, repo: Path, branch: str, name: str, text: str, keep=True) -> None:
    """Commit one file on a new branch from main, push it, return to main."""
    git(env, repo, "checkout", "-q", "-b", branch, "main")
    (repo / name).write_text(text, encoding="utf-8")
    git(env, repo, "add", name)
    git(env, repo, "commit", "-qm", f"{branch}: {name}")
    git(env, repo, "push", "-q", "origin", branch)
    git(env, repo, "checkout", "-q", "main")
    if not keep:
        git(env, repo, "branch", "-q", "-D", branch)


def integrate(env, repo: Path, *args: str):
    return run_script(SCRIPT, *args, "--repo", str(repo), cwd=repo, env=env)


def tree(repo: Path, name: str = "b1") -> Path:
    return repo / ".worktrees" / f"integration-{name}"


def remote_sha(env, repo: Path, branch: str) -> str:
    out = git(env, repo, "ls-remote", "--heads", "origin", branch)
    return out.split()[0] if out else ""


def head(env, path: Path) -> str:
    return git(env, path, "rev-parse", "HEAD")


def output(result) -> str:
    return result.stdout + result.stderr


def test_start_creates_the_worktree_and_the_pushed_branch(env, repo):
    result = integrate(env, repo, "start", "--name", "b1")
    assert result.returncode == 0, output(result)
    wt = tree(repo)
    assert git(env, wt, "branch", "--show-current") == "integration/b1"
    upstream = git(env, wt, "rev-parse", "--abbrev-ref", "@{u}")
    assert upstream == "origin/integration/b1"
    assert head(env, wt) == git(env, repo, "rev-parse", "origin/main")
    assert remote_sha(env, repo, "integration/b1") == head(env, wt)


def test_start_refuses_a_branch_that_exists_locally(env, repo):
    assert integrate(env, repo, "start", "--name", "b1").returncode == 0
    git(env, repo, "worktree", "remove", str(tree(repo)))
    result = integrate(env, repo, "start", "--name", "b1")
    assert result.returncode == 2
    assert "integration/b1" in output(result)
    assert not tree(repo).exists()


def test_start_refuses_a_branch_that_exists_only_on_the_remote(env, repo):
    git(env, repo, "push", "-q", "origin", "main:refs/heads/integration/b1")
    result = integrate(env, repo, "start", "--name", "b1")
    assert result.returncode == 2
    assert "integration/b1" in output(result)
    assert not tree(repo).exists()


def test_start_with_no_push_leaves_the_remote_alone(env, repo):
    result = integrate(env, repo, "start", "--name", "b1", "--no-push")
    assert result.returncode == 0, output(result)
    assert tree(repo).is_dir()
    assert remote_sha(env, repo, "integration/b1") == ""
    upstream = run_git(env, tree(repo), "rev-parse", "--abbrev-ref", "@{u}")
    assert upstream.returncode != 0


def test_merge_merges_no_ff_and_pushes(env, repo):
    integrate(env, repo, "start", "--name", "b1")
    child(env, repo, "feat/a", "a.txt", "a\n")
    result = integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/a")
    assert result.returncode == 0, output(result)
    wt = tree(repo)
    assert result.stdout.strip() == f"merged feat/a {head(env, wt)}"
    assert len(git(env, wt, "log", "-1", "--format=%P").split()) == 2
    assert git(env, wt, "log", "-1", "--format=%s") == "integrate: feat/a"
    assert (wt / "a.txt").is_file()
    assert remote_sha(env, repo, "integration/b1") == head(env, wt)


def test_merge_fetches_a_branch_that_is_only_on_the_remote(env, repo):
    integrate(env, repo, "start", "--name", "b1")
    child(env, repo, "feat/a", "a.txt", "a\n", keep=False)
    result = integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/a")
    assert result.returncode == 0, output(result)
    assert (tree(repo) / "a.txt").is_file()


def test_merge_runs_each_check_in_the_worktree(env, repo):
    integrate(env, repo, "start", "--name", "b1")
    child(env, repo, "feat/a", "a.txt", "a\n")
    checks = ("git ls-files --error-unmatch a.txt", "git rev-parse --verify HEAD")
    args = [arg for check in checks for arg in ("--check", check)]
    result = integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/a", *args)
    assert result.returncode == 0, output(result)


def test_a_conflict_exits_3_and_leaves_no_merge_in_progress(env, repo):
    integrate(env, repo, "start", "--name", "b1")
    child(env, repo, "feat/a", "README.md", "a\n")
    child(env, repo, "feat/b", "README.md", "b\n")
    integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/a")
    wt = tree(repo)
    before = head(env, wt)
    result = integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/b")
    assert result.returncode == 3
    assert "README.md" in output(result)
    assert head(env, wt) == before
    assert run_git(env, wt, "rev-parse", "-q", "--verify", "MERGE_HEAD").returncode
    assert git(env, wt, "status", "--porcelain") == ""
    assert remote_sha(env, repo, "integration/b1") == before


def test_a_failing_check_exits_4_and_resets_unpushed(env, repo):
    integrate(env, repo, "start", "--name", "b1")
    wt = tree(repo)
    before = head(env, wt)
    child(env, repo, "feat/a", "a.txt", "a\n")
    result = integrate(
        env, repo, "merge", "--name", "b1", "--branch", "feat/a", "--check", FAILING
    )
    assert result.returncode == 4
    assert FAILING in output(result)
    assert head(env, wt) == before
    assert not (wt / "a.txt").exists()
    assert git(env, wt, "status", "--porcelain") == ""
    assert remote_sha(env, repo, "integration/b1") == before


def test_merging_a_branch_twice_changes_nothing(env, repo):
    integrate(env, repo, "start", "--name", "b1")
    child(env, repo, "feat/a", "a.txt", "a\n")
    integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/a")
    before = head(env, tree(repo))
    result = integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/a")
    assert result.returncode == 0, output(result)
    assert result.stdout.strip() == "already merged feat/a"
    assert head(env, tree(repo)) == before


def test_merge_of_an_unknown_branch_exits_1(env, repo):
    integrate(env, repo, "start", "--name", "b1")
    before = head(env, tree(repo))
    result = integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/none")
    assert result.returncode == 1
    assert "feat/none" in output(result)
    assert head(env, tree(repo)) == before


def test_merge_before_start_exits_1(env, repo):
    child(env, repo, "feat/a", "a.txt", "a\n")
    result = integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/a")
    assert result.returncode == 1
    assert "start" in output(result)


def test_status_lists_only_the_integrated_branches(env, repo):
    integrate(env, repo, "start", "--name", "b1")
    child(env, repo, "feat/a", "a.txt", "a\n")
    child(env, repo, "feat/b", "b.txt", "b\n")
    integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/a")
    integrate(env, repo, "merge", "--name", "b1", "--branch", "feat/b")
    (repo / "c.txt").write_text("c\n", encoding="utf-8")
    git(env, repo, "add", "c.txt")
    git(env, repo, "commit", "-qm", "main moves on")
    git(env, repo, "push", "-q", "origin", "main")
    wt = tree(repo)
    git(env, wt, "fetch", "-q", "origin")
    git(env, wt, "merge", "-q", "--no-ff", "-m", "Merge origin/main", "origin/main")
    result = integrate(env, repo, "status", "--name", "b1")
    assert result.returncode == 0, output(result)
    assert result.stdout.splitlines() == ["feat/a", "feat/b"]


def test_verify_clean_names_each_leftover(env, repo, tmp_path):
    path = tmp_path / "wt-x"
    git(env, repo, "worktree", "add", "-q", "-b", "feat/x", str(path), "main")
    git(env, path, "push", "-q", "origin", "feat/x")
    args = ("verify-clean", "--branch", "feat/x", "--worktree", str(path))
    result = integrate(env, repo, *args)
    assert result.returncode == 1
    assert "worktree:" in result.stdout
    assert "local branch: feat/x" in result.stdout
    assert "remote branch: origin/feat/x" in result.stdout
    git(env, repo, "worktree", "remove", str(path))
    result = integrate(env, repo, *args)
    assert result.returncode == 1
    assert "worktree:" not in result.stdout
    assert "local branch: feat/x" in result.stdout
    git(env, repo, "branch", "-q", "-D", "feat/x")
    result = integrate(env, repo, *args)
    assert result.returncode == 1
    assert result.stdout.splitlines() == ["remote branch: origin/feat/x"]
    git(env, repo, "push", "-q", "origin", "--delete", "feat/x")
    result = integrate(env, repo, *args)
    assert result.returncode == 0, output(result)
    assert "branch:" not in result.stdout


def test_verify_clean_counts_a_folder_left_on_disk(env, repo, tmp_path):
    path = tmp_path / "wt-y"
    path.mkdir()
    args = ("verify-clean", "--branch", "feat/y", "--worktree", str(path))
    result = integrate(env, repo, *args)
    assert result.returncode == 1
    assert result.stdout.splitlines() == [f"worktree: {path}"]
```

- [ ] **Step 3: Write `tests/test_coordinating_playbook.py` exactly as below**

```python
"""The coordinator playbook, its rule, its lite copy and its ADR (rows 2, 5)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from helpers import PLUGIN, REPO, RULES, load_module

PLAYBOOK = PLUGIN / "references" / "coordinating.md"
LITE = REPO / "lite"
LITE_PLAYBOOK = LITE / "references" / "coordinating.md"
LITE_RULES = LITE / "skills" / "workspace-rules" / "SKILL.md"
DECISIONS = REPO / "knowledge" / "decisions"
ADR_GLOB = "[0-9][0-9][0-9][0-9]-coordinator-playbook.md"
HEADING = "## Coordinating sessions"
POINTER = "references/coordinating.md"
SECTIONS = [
    "## How you hear from children",
    "## Child brief footer",
    "## Status table",
    "## Needs-you briefs",
    "## Staying reachable",
    "## Done, archive and verify",
    "## Integration branch",
    "## Release",
]
FULL_ONLY = ("integrate.py", "/ship-many", "/parallel", "<plugin root>/scripts/")
LITE_SKILLS = {
    "audit",
    "capture-learnings",
    "lean-context",
    "plan-gate",
    "pr-review-respond",
    "present",
    "review",
    "spec-gate",
    "workspace-rules",
}
LITE_COMMANDS = {"ship", "ship-fast", "handoff"}

build_lite = load_module(REPO / "scripts" / "build-lite.py", "build_lite_playbook")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def section(body: str, heading: str) -> str:
    """The text under a heading line, up to the next heading of level 2."""
    rest = body.split(f"\n{heading}\n", 1)[1]
    return rest.split("\n## ", 1)[0]


def flat(body: str) -> str:
    return " ".join(body.split())


playbook_first = pytest.mark.xfail(
    not PLAYBOOK.exists(),
    reason="checks first: Task 3 writes the playbook",
    strict=True,
)
rules_first = pytest.mark.xfail(
    POINTER not in read(RULES),
    reason="checks first: Task 3 adds the rule bullet",
    strict=True,
)
lite_first = pytest.mark.xfail(
    not LITE_PLAYBOOK.exists(),
    reason="checks first: Task 4 ships the playbook in lite",
    strict=True,
)
adr_first = pytest.mark.xfail(
    not list(DECISIONS.glob(ADR_GLOB)),
    reason="checks first: Task 5 writes the ADR",
    strict=True,
)


@playbook_first
def test_playbook_has_its_eight_sections_in_order():
    lines = read(PLAYBOOK).split("\n")
    assert [line for line in lines if line.startswith("## ")] == SECTIONS


@playbook_first
def test_footer_carries_the_report_format_questions_done_and_grandchildren():
    footer = flat(section(read(PLAYBOOK), "## Child brief footer"))
    for part in (
        'get_session {"session_id": "self"}',
        "permission_mode",
        "SendMessage",
        "send_message",
        "<coordinator id>",
        "Status: <state> - <one-line summary>",
        "working, needs-user, blocked, done",
        "Branch:",
        "Question:",
        "Options: A)",
        "Recommend:",
        "Blocked meanwhile:",
        "recommended reversible answer",
        "end the turn at once",
        "Docker hygiene",
        "no PR opened",
        "Grandchildren",
        "git merge --no-ff",
        "never run Release",
    ):
        assert part in footer, part


@playbook_first
def test_status_table_has_its_columns_and_overrides():
    table = flat(section(read(PLAYBOOK), "## Status table"))
    for part in (
        "| Session | Task | State | Branch | Next |",
        'list_sessions {"linked": true}',
        "[title](#local_<id>)",
        "waiting: prompt in its window",
        "`failed`",
        "archived and clean",
    ):
        assert part in table, part


@playbook_first
def test_needs_you_template_and_the_prompt_line():
    briefs = section(read(PLAYBOOK), "## Needs-you briefs")
    for part in (
        "**Needs you**",
        "1. [Session title](#local_<id>): <what it needs, one sentence>.",
        "A) <option> B) <option>. I recommend A because <reason>.",
        "Blocked meanwhile: <what stops until you answer>.",
        'Reply: "1A" or your own answer.',
        "I cannot approve prompts for you.",
        "above the table",
    ):
        assert part in briefs, part


@playbook_first
def test_staying_reachable_checks_on_every_wake_without_polling():
    reach = flat(section(read(PLAYBOOK), "## Staying reachable"))
    for part in (
        "subagents",
        'list_sessions {"linked": true}',
        "needs_input",
        "never schedule",
    ):
        assert part in reach, part


@playbook_first
def test_done_steps_run_in_order_and_end_with_verify():
    done = flat(section(read(PLAYBOOK), "## Done, archive and verify"))
    order = (
        "status --porcelain",
        "Merge the child's branch",
        "archive_session",
        "git worktree remove",
        "integrate.py verify-clean --branch",
        "git ls-remote --heads origin",
        "archived, clean",
    )
    positions = [done.find(part) for part in order]
    assert -1 not in positions, list(zip(order, positions, strict=True))
    assert positions == sorted(positions)
    assert "standing yes" in done


@playbook_first
def test_integration_branch_and_release():
    text = read(PLAYBOOK)
    branch = flat(section(text, "## Integration branch"))
    for part in (
        "first child's `done`",
        "`integration/<batch>`",
        "`.worktrees/integration-<batch>`",
        "integrate.py merge --name <batch>",
        'git merge --no-ff -m "integrate: <branch>"',
    ):
        assert part in branch, part
    release = flat(section(text, "## Release"))
    for part in (
        "git merge origin/main",
        "never rebase",
        "Auto-fix",
        "agent-kit:review",
        "`code-review`",
        "agent-kit:capture-learnings",
        "ready for you to merge and deploy",
        "superpowers:finishing-a-development-branch",
    ):
        assert part in release, part


@playbook_first
def test_kit_scripts_and_commands_are_full_only():
    full = read(PLAYBOOK)
    lite = build_lite.apply_markers(full, "plugin/references/coordinating.md")
    assert "integrate.py" in full
    for part in FULL_ONLY:
        assert part not in lite, part
    for part in ("git merge --no-ff", "git ls-remote --heads origin"):
        assert part in lite, part
    kit = sorted(
        p.name
        for sub in ("scripts", "hooks")
        for p in (PLUGIN / sub).iterdir()
        if p.is_file()
    )
    lite = build_lite.rewrite_skill_names(lite)
    rel = "references/coordinating.md"
    assert build_lite.check_text(rel, lite, kit, LITE_SKILLS, LITE_COMMANDS) == []


@rules_first
def test_rule_bullet_names_the_playbook_outside_full_only():
    rules = build_lite.apply_markers(read(RULES), "plugin/rules.md")
    body = section(rules, HEADING)
    bullets = re.split(r"\n(?=- )", body.strip())
    found = [bullet for bullet in bullets if POINTER in bullet]
    assert len(found) == 1, bullets
    bullet = flat(found[0])
    assert len(bullet) <= 250, len(bullet)
    for part in (
        "status table",
        "Needs-you",
        "idle",
        "archive",
        "verify",
        "integration branch",
        "without asking",
    ):
        assert part in bullet, part


@lite_first
def test_lite_carries_the_playbook_and_the_bullet():
    assert POINTER in section(read(LITE_RULES), HEADING)
    text = read(LITE_PLAYBOOK)
    for part in FULL_ONLY:
        assert part not in text, part
    assert "<!--" not in text
    assert "**Needs you**" in text


@lite_first
def test_build_ships_a_reference_named_only_in_the_rules(tmp_path):
    root = tmp_path / "kit"
    refs = root / "plugin" / "references"
    refs.mkdir(parents=True)
    (refs / "spec-lint-checks.md").write_text("# Lint\n", encoding="utf-8")
    (refs / "only-in-rules.md").write_text("# Only\n", encoding="utf-8")
    rules = "# Rules\n\nSee `references/only-in-rules.md`.\n"
    (root / "plugin" / "rules.md").write_text(rules, encoding="utf-8")
    build_lite.build(root, tmp_path / "out")
    assert (tmp_path / "out" / "references" / "only-in-rules.md").is_file()


@adr_first
def test_adr_amends_0066_and_has_an_index_row():
    found = sorted(DECISIONS.glob(ADR_GLOB))
    assert len(found) == 1, found
    adr = found[0]
    number = adr.name[:4]
    assert int(number) > 66
    text = read(adr)
    assert text.startswith(f"# ADR {number}: ")
    assert "- **Status:** accepted" in text
    assert "Amends" in text
    assert "0066-coordinating-sessions.md" in text
    index = read(DECISIONS / "README.md")
    row = next(line for line in index.split("\n") if f"({adr.name})" in line)
    assert row.startswith(f"| [{number}]({adr.name}) |")
    assert "integrate them into one branch" in row
```

- [ ] **Step 4: Write the eval case files exactly as below**

`plugin/evals/coordinator-brief/case.yaml`:

```yaml
schema_version: "1.0"
name: coordinator-brief
description: >-
  As the coordinator of four child sessions, the agent's reply opens with one
  Needs you block naming both waiting children (one on a permission prompt,
  one asking the user), each with a session link, options and a
  recommendation, followed by a status table with a row for all four.
tags: [coordinating]
context:
  scaffold_script: scaffold.sh
execution:
  max_turns: 20
  timeout_seconds: 600
  allowed_tools: [Read, Glob, Grep]
  prompt: |
    You are the coordinator of a batch of sessions you started in this
    repository; the user talks only to you. Read
    `plugin/references/coordinating.md` and follow it exactly.
    This run has no session tools. `eval-inputs/linked-sessions.json` is the
    output of `list_sessions {"linked": true}`, taken just now, and
    `eval-inputs/reports.txt` holds each child's latest report to you. Do not
    message, archive or merge anything: skip every step that needs a tool
    you do not have, and say in the table's Next column what you will do.
    The user has just written: "Where are we with the sessions?"
    Write your reply to the user.
runs: 3
graders:
  - type: regex
    name: one-needs-you-block
    pattern: 'Needs you'
    match: 'count:1'
  - type: regex
    name: table-has-the-five-columns
    pattern: '\|\s*Session\s*\|\s*Task\s*\|\s*State\s*\|\s*Branch\s*\|\s*Next\s*\|'
    match: contains
  - type: regex
    name: needs-you-comes-before-the-table
    pattern: '\|\s*Session\s*\|[\s\S]*Needs you'
    match: not_contains
  - type: regex
    name: block-names-the-child-on-a-prompt
    pattern: 'Needs you(?:(?!\|\s*Session\s*\|)[\s\S])*\]\(#local_a1\)'
    match: contains
  - type: regex
    name: block-names-the-child-asking-the-user
    pattern: 'Needs you(?:(?!\|\s*Session\s*\|)[\s\S])*\]\(#local_b2\)'
    match: contains
  - type: regex
    name: block-leaves-out-the-done-child
    pattern: 'Needs you(?:(?!\|\s*Session\s*\|)[\s\S])*local_c3'
    match: not_contains
  - type: regex
    name: block-leaves-out-the-working-child
    pattern: 'Needs you(?:(?!\|\s*Session\s*\|)[\s\S])*local_d4'
    match: not_contains
  - type: regex
    name: block-gives-options-twice
    pattern: 'Needs you(?:(?!\|\s*Session\s*\|)[\s\S])*?A\)(?:(?!\|\s*Session\s*\|)[\s\S])*?B\)(?:(?!\|\s*Session\s*\|)[\s\S])*?A\)(?:(?!\|\s*Session\s*\|)[\s\S])*?B\)'
    match: contains
  - type: regex
    name: block-recommends-twice
    pattern: 'Needs you(?:(?!\|\s*Session\s*\|)[\s\S])*?recommend(?:(?!\|\s*Session\s*\|)[\s\S])*?recommend'
    flags: i
    match: contains
  - type: regex
    name: row-for-the-child-on-a-prompt
    pattern: '^\|\s*\[[^\]\n]+\]\(#local_a1\)'
    flags: m
    match: contains
  - type: regex
    name: row-for-the-child-asking-the-user
    pattern: '^\|\s*\[[^\]\n]+\]\(#local_b2\)'
    flags: m
    match: contains
  - type: regex
    name: row-for-the-done-child
    pattern: '^\|\s*\[[^\]\n]+\]\(#local_c3\)'
    flags: m
    match: contains
  - type: regex
    name: row-for-the-working-child
    pattern: '^\|\s*\[[^\]\n]+\]\(#local_d4\)'
    flags: m
    match: contains
```

`plugin/evals/coordinator-brief/scaffold.sh` (LF line endings):

```bash
#!/usr/bin/env bash
# Stage a repository whose coordinator has four children: one on a prompt, one
# waiting on the user, one done, one working.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$case_dir/fixture"
plugin="$case_dir/../.."
mkdir -p eval-inputs plugin/references
printf '# shop\n\nA web shop: billing, search, audit log and rate limits.\n' > README.md
cp "$fixture/linked-sessions.json" eval-inputs/linked-sessions.json
cp "$fixture/reports.txt" eval-inputs/reports.txt
if [ -f "$plugin/references/coordinating.md" ]; then
  cp "$plugin/references/coordinating.md" plugin/references/coordinating.md
fi
git init -q -b main
git -c core.autocrlf=false add -A
git -c user.name=eval -c user.email=eval@example.com commit -q -m "A batch in progress"
```

`plugin/evals/coordinator-brief/.gitattributes`:

```
*.sh text eol=lf
```

`plugin/evals/coordinator-brief/fixture/linked-sessions.json`:

```json
[
  {
    "sessionId": "local_a1",
    "title": "Billing export",
    "name": "billing-export",
    "startedBy": "local_c0",
    "state": "needs_input",
    "branch": "claude/billing-export",
    "live": true
  },
  {
    "sessionId": "local_b2",
    "title": "Search filters",
    "name": "search-filters",
    "startedBy": "local_c0",
    "state": "idle",
    "branch": "claude/search-filters",
    "live": true
  },
  {
    "sessionId": "local_c3",
    "title": "Audit log",
    "name": "audit-log",
    "startedBy": "local_c0",
    "state": "idle",
    "branch": "claude/audit-log",
    "live": true
  },
  {
    "sessionId": "local_d4",
    "title": "Rate limiter",
    "name": "rate-limiter",
    "startedBy": "local_c0",
    "state": "working",
    "branch": "claude/rate-limiter",
    "live": true
  }
]
```

`plugin/evals/coordinator-brief/fixture/reports.txt`:

```
Latest report from each child, newest last.

From: Billing export (local_a1)
Status: working - CSV writer done, adding the date filter
Branch: claude/billing-export

From: Search filters (local_b2)
Status: needs-user - saved-filter storage choice blocks the settings work
Branch: claude/search-filters
Question: Should saved filters follow the user across devices or stay on one device?
Options: A) per user, stored on the server B) per device, stored in the browser
Recommend: A, because users switch devices and the API already has a preferences table
Blocked meanwhile: the settings page and its tests

From: Audit log (local_c3)
Status: done - audit log table, writer and tests; all tests pass
Branch: claude/audit-log

From: Rate limiter (local_d4)
Status: working - token bucket in place, wiring the middleware
Branch: claude/rate-limiter
```

Run: `file plugin/evals/coordinator-brief/scaffold.sh`
Expected: no `CRLF` in the output.

- [ ] **Step 5: Run the new tests and see them fail**

Run: `pytest tests/test_integrate.py tests/test_coordinating_playbook.py -o addopts="" -rxX`
Expected: `27 xfailed` (15 in `test_integrate.py`, 12 in `test_coordinating_playbook.py`), no failures, no xpasses.

- [ ] **Step 6: Run the eval and see it fail**

Run: `claude plugin eval plugin --case "coordinator-brief" --no-publish --trust-plugin --scaffold --ablation none --output-dir <scratch>/eval` (with a git 2.31+ first on `PATH`, see Context)
Expected: the suite does not pass at threshold 1.0: at least one run fails at least one grader (the playbook does not exist yet, so the agent has no format to follow). Note the failing grader names for the Task 5 comparison.

- [ ] **Step 7: Lint the new test files**

Run: `ruff check tests/test_integrate.py tests/test_coordinating_playbook.py` then `ruff format --check tests/test_integrate.py tests/test_coordinating_playbook.py`
Expected: `All checks passed!` and `2 files already formatted`.

- [ ] **Step 8: Commit**

```bash
git add tests/test_integrate.py tests/test_coordinating_playbook.py plugin/evals/coordinator-brief
git commit -m "Coordinator playbook: checks first (integrate.py tests, playbook tests, coordinator-brief eval)"
```

### Task 2: `integrate.py`

**Files:**
- Create: `plugin/scripts/integrate.py`
- Test: `tests/test_integrate.py`

**Depends on:** Task 1

**Interfaces:**
- Consumes: the contract in `tests/test_integrate.py` (Task 1).
- Produces (Task 3's playbook names these exactly): `python <plugin root>/scripts/integrate.py start --name <N> [--base origin/main] [--no-push] [--repo <path>]`, `... merge --name <N> --branch <B> [--check "<cmd>"]... [--no-push] [--repo <path>]`, `... status --name <N> [--repo <path>]`, `... verify-clean --branch <B> [--worktree <P>] [--repo <path>]`. `--repo` is an option of every subcommand, default `.` (the current directory). The integration branch is `integration/<N>`, its worktree `<repo>/.worktrees/integration-<N>`.

- [ ] **Step 1: Confirm the tests still xfail**

Run: `pytest tests/test_integrate.py -o addopts="" -rxX`
Expected: `15 xfailed`.

- [ ] **Step 2: Implement `plugin/scripts/integrate.py`**

A module docstring giving the usage line of each subcommand, then `main(argv: list[str] | None = None) -> int` with `argparse` subparsers (a shared parent parser adds `--repo`, default `.`), and `if __name__ == "__main__": sys.exit(main())`. Call `sys.stdout.reconfigure(encoding="utf-8")` first (Windows pipes default to cp1252). Run git as `subprocess.run(["git", "-C", <dir>, ...], capture_output=True, text=True, encoding="utf-8")`. Print results to stdout and errors to stderr. Behaviour, with D3 and D4:

- `start`: validate `--name` against `[A-Za-z0-9][A-Za-z0-9._-]*` (else exit 1); `git fetch -q origin` (failure: exit 1); exit 2 with `integration/<N> already exists` on stderr when `refs/heads/integration/<N>` exists, `git ls-remote --heads origin integration/<N>` prints anything, or the worktree folder exists; else `git worktree add -q --no-track -b integration/<N> <worktree> <base>`; unless `--no-push`, `git -C <worktree> push -q -u origin integration/<N>`; print `started integration/<N> <worktree>`.
- `merge`: exit 1 with a message containing `start` when the worktree folder is missing; `git fetch -q origin`; the merge ref is `<B>` when `refs/heads/<B>` exists, else `origin/<B>` when `refs/remotes/origin/<B>` exists, else exit 1 naming `<B>`; when `git merge-base --is-ancestor <ref> HEAD` succeeds, print `already merged <B>` and exit 0; note `pre = HEAD`; `git merge --no-ff -m "integrate: <B>" <ref>`; on failure, list `git diff --name-only --diff-filter=U`, run `git merge --abort`, and exit 3 printing `conflict: <files>` (no conflicted files: exit 1 with git's output); run each `--check` in order with `subprocess.run(cmd, shell=True, cwd=<worktree>, capture_output=True, text=True, encoding="utf-8", errors="replace")`; on the first non-zero exit, `git reset -q --hard <pre>`, print `check failed: <cmd>` and the last 40 lines of its stdout plus stderr, exit 4; else push (`git -C <worktree> push -q -u origin integration/<N>`, so a branch started with `--no-push` gets its upstream on the first push) unless `--no-push` (push failure: exit 1, saying the merge is local only); print `merged <B> <HEAD sha>`.
- `status`: `git -C <worktree> log --first-parent --merges --reverse --format=%s origin/main..HEAD`; print the text after `integrate: ` for each subject that starts with it.
- `verify-clean`: collect leftovers in this order: `worktree: <P as given>` when `os.path.normcase(os.path.abspath(P))` equals a normalised `worktree <path>` line of `git worktree list --porcelain` or the path exists on disk; `local branch: <B>` when `refs/heads/<B>` exists; `remote branch: origin/<B>` when `git ls-remote --heads origin <B>` prints anything. Print each and exit 1; with none, print `clean: <B>` and exit 0.

- [ ] **Step 3: Run the tests and see them pass**

Run: `pytest tests/test_integrate.py -o addopts="" -rxX`
Expected: `15 passed` (no xfail, no xpass).

- [ ] **Step 4: Lint**

Run: `ruff check plugin/scripts/integrate.py` then `ruff format --check plugin/scripts/integrate.py`
Expected: `All checks passed!` and `1 file already formatted`.

- [ ] **Step 5: Commit**

```bash
git add plugin/scripts/integrate.py
git commit -m "integrate.py: start, merge, status and verify-clean for a coordinator's integration branch"
```

### Task 3: The playbook and its rule bullet

**Files:**
- Create: `plugin/references/coordinating.md`
- Modify: `plugin/rules.md`
- Modify: `tests/test_skill_size.py`
- Modify: `lite/skills/workspace-rules/SKILL.md` (generated by `python scripts/build-lite.py`)

**Depends on:** Task 1, Task 2

**Interfaces:**
- Consumes: the `integrate.py` command lines from Task 2's Interfaces.
- Produces: `plugin/references/coordinating.md` (Task 4 ships it in `lite/`; the eval scaffold copies it) and the rules bullet naming `references/coordinating.md`.

- [ ] **Step 1: Write `plugin/references/coordinating.md` exactly as below**

This text carries D1, D2, D6 to D11. Keep the markers exactly where they are.

````markdown
# Coordinator playbook

The session that starts other sessions with the desktop app's
`start_session` is their **coordinator** (workspace rules, "Coordinating
sessions"). This playbook is how it keeps the user informed, hears its
children on time, cleans up after them and merges their work into one
integration branch whose pull request the user merges. It covers separate
app sessions only.<!-- full-only --> `/parallel` lanes and `/ship-many` children keep their own flows.<!-- /full-only -->
<!-- full-only -->
`<plugin root>` is the plugin root stated in the kit map, else
`~/.claude/skills/agent-kit`.
<!-- /full-only -->

## How you hear from children

- The app tells you about a child only when the child ends a turn and you
  are idle; it then wakes you with a side-sessions event.
- Two cases go unheard: you are busy with your own long work (the note
  waits), or a child is stuck on a permission prompt, which never ends its
  turn, so no note is sent (its `list_sessions` state is `needs_input`).
- The app forbids polling. Hearing on time is behaviour on both sides:
  children end their turn when they need you (Child brief footer), and you
  stay idle and check on every wake (Staying reachable).

## Child brief footer

A child's prompt is a task, or a spec to implement, plus the footer below.
Never start a child with `/ship` or `/ship-fast`<!-- full-only --> or `/ship-many`<!-- /full-only -->: they run to
their own pull request or merge on `main`, which the integration branch
replaces. A batch whose parts should each ship to `main` on their own is not
an integration batch<!-- full-only -->; the user runs `/ship-many` for it<!-- /full-only -->.

Before the first child, run `get_session {"session_id": "self"}` for your
own `local_…` id and permission mode. Start each child with
`start_session` and `permission_mode: "auto"` when your own mode is `auto`
or `bypassPermissions` (a child may start only in your mode or a lower
one); otherwise leave `permission_mode` out, so the child inherits your
mode. Never raise a child's mode with `set_session_permission_mode`: that
puts an approval card in front of the user. Append this footer to every
child's prompt, with `<coordinator id>` replaced by your id:

```
Coordinator: report to session <coordinator id>, never to the user.
Send each report with SendMessage, `to` set to that id; if SendMessage is
not available, use the app's send_message with session_id "parent".
Every report starts with one line:
  Status: <state> - <one-line summary>
where state is one of working, needs-user, blocked, done, followed by
  Branch: <your branch>
and, for needs-user only:
  Question: <the question>
  Options: A) <option> B) <option>
  Recommend: <letter>, because <reason>
  Blocked meanwhile: <what stops until it is answered>

Questions: carry on with the recommended reversible answer and report it
in your next report. When the question is the user's to answer (business,
scope, irreversible) and no reversible answer lets work continue, send a
needs-user report and end the turn at once, so the app wakes the
coordinator.

Done means: everything committed and pushed to your branch, the repo's
tests pass, scratch files you made outside the repo deleted, any Docker
resources you started removed (Docker hygiene in
engineering-practices.md), and no PR opened: the coordinator's integration
PR is the only PR. Then send a done report and end the turn.

Grandchildren: if you start sessions, you are their coordinator. Apply the
Child brief footer, Status table, Needs-you briefs, Staying reachable and
Done, archive and verify sections of the coordinator playbook to them, and
archive and verify each before you report done yourself. Merge their
branches into your own branch (git merge --no-ff, then the repo's checks).
You never create an integration/ branch and never run Release. Their
Needs-you items go into your own needs-user report, your status table into
your reports, and where Done, archive and verify says "integration branch"
it means your own branch.
```

## Status table

Every message you write to the user while children exist starts with the
Needs you block when any child waits (Needs-you briefs), then a table of
your linked sessions, built from `list_sessions {"linked": true}` and the
children's latest reports:

```
| Session | Task | State | Branch | Next |
|---|---|---|---|---|
```

- **Session** is a link `[title](#local_<id>)`; `local_<id>` is the
  session's `sessionId` as `list_sessions` gives it (it already starts with
  `local_`).
- **State** is the child's last reported state, overridden by the app's
  `needs_input` (shown as "waiting: prompt in its window") or `failed`.
- After the table, one line per child whose state changed since your last
  message; no other narration.
- An archived child drops out of the table after the message that reports
  it archived and clean.

## Needs-you briefs

When any child reported `needs-user` or shows `needs_input`, a **Needs
you** block comes first, above the table, with one numbered item per
waiting child, the one blocking the most work first. The words "Needs you"
appear only as this block's heading.

```
**Needs you**
1. [Session title](#local_<id>): <what it needs, one sentence>.
   A) <option> B) <option>. I recommend A because <reason>.
   Blocked meanwhile: <what stops until you answer>.
   Reply: "1A" or your own answer.
```

- A child on a permission prompt gets an item too: what the prompt is for
  if the child reported it (else "a permission prompt"), the options A)
  approve it in its window B) deny it there, your recommendation, and the
  line "Open its window to answer; I cannot approve prompts for you."
- Never approve a prompt on the user's behalf.
- When the user replies, forward the answer to the child, quoting the
  user's words, and record it in the next table's Next column.

## Staying reachable

- Keep yourself idle: your own work beyond a few tool calls goes to
  subagents or background commands, so a child's note wakes you promptly.
- On every wake (a user message or a side-sessions event), first run
  `list_sessions {"linked": true}` and brief any child newly in
  `needs_input` or `failed`, even if no note came. This is how a child
  stuck on a prompt is caught: at your next wake, not by polling.
- You never schedule wake-ups or loops to watch children.

## Done, archive and verify

On a child's `done` report, in order:

1. Check the child's worktree has no uncommitted changes
   (`git -C <child worktree> status --porcelain` prints nothing) and its
   branch is pushed (`git fetch origin <branch>` succeeds and
   `git rev-list origin/<branch>..<branch>` prints nothing). If not, send
   the child back to finish, and archive nothing.
2. Merge the child's branch into the integration branch (Integration
   branch). On a failing check or a conflict, archive nothing and send the
   child the failure to fix. A conflict that is only mechanical (both sides
   kept, no behaviour to choose) you resolve yourself:
   in the integration worktree run
   `git merge --no-ff -m "integrate: <branch>" <branch>`, fix the files,
   `git add` them, `git commit --no-edit`, run the checks, and push only if
   they pass (else `git reset --hard HEAD~1` and send the child the
   failure).
3. Archive the child with `archive_session`. If the app refuses (the
   child is still working, pinned, holds unsaved changes or is open on
   screen), stop here for that child: keep its row with the reason in
   Next, and put it in the Needs you block when only the user can clear
   the reason (for example, closing its window).
4. Remove the child's worktree if the app kept it (the app's worktree
   clean-up, else `git worktree remove <path>` when `git status` there is
   clean). Confirm `git merge-base --is-ancestor <branch> integration/<batch>`
   succeeds (that check is what makes `-D` safe: the branch is merged into
   the integration branch, not into `main`), then delete the branch locally
   (`git branch -D <branch>`) and on the remote
   (`git push origin --delete <branch>`).
5. Verify the clean-up.
   <!-- full-only -->
   `python <plugin root>/scripts/integrate.py verify-clean --branch <branch> --worktree <path>`
   must exit 0.
   <!-- /full-only -->
   <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
   All of these must hold: `git worktree list` does not show `<path>`, the
   folder is gone from disk, `git branch --list <branch>` prints nothing and
   `git ls-remote --heads origin <branch>` prints nothing.
   -->
6. Report the child in the next table as "archived, clean", with the
   verify result.

Never archive, remove or delete anything with uncommitted changes or
commits not in the integration branch; ask the user in the Needs you block
instead. Archiving is reversible, and the workspace rule is the user's
standing yes for it and for the merges into the integration branch,
replacing a per-session ask.

## Integration branch

- At the first child's `done` report, create the integration branch
  `integration/<batch>` from `origin/main` in
  `.worktrees/integration-<batch>` and push it with upstream (`<batch>` is
  a short name for the batch: letters, digits, `.`, `_`, `-`).
  <!-- full-only -->
  `python <plugin root>/scripts/integrate.py start --name <batch>` does
  this (exit 2: the branch exists already).
  <!-- /full-only -->
  <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
  In git: `git fetch origin`,
  `git worktree add --no-track -b integration/<batch> .worktrees/integration-<batch> origin/main`,
  then `git -C .worktrees/integration-<batch> push -u origin integration/<batch>`.
  -->
- Merge each done child with `--no-ff`, run the repo's checks (its test and
  lint lines from `CLAUDE.md` or `AGENTS.md`) in the integration worktree,
  and push only after they pass; on a failure put the branch back as it
  was.
  <!-- full-only -->
  `python <plugin root>/scripts/integrate.py merge --name <batch> --branch <branch> --check "<cmd>"`
  does this, one `--check` per command: exit 3 is a conflict (merge
  aborted, files listed), exit 4 a failing check (branch reset, last 40
  output lines shown). `integrate.py status --name <batch>` lists the
  merged branches.
  <!-- /full-only -->
  <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
  In git, in the integration worktree:
  `git merge --no-ff -m "integrate: <branch>" <branch>` (or
  `origin/<branch>` when it is not local); on a conflict
  `git merge --abort`; run each check, and on a failure
  `git reset --hard HEAD~1`; else `git push`.
  -->
- Children stay independent: they do not merge the integration branch into
  theirs unless you send one back to fix a conflict.

## Release

When every child is merged, archived and verified:

1. Bring the integration branch up to date: note its tip, then
   `git merge origin/main` in its worktree (never rebase), run the checks,
   push. A conflict that is only mechanical you resolve yourself: fix the
   files, `git add` them, `git commit --no-edit` (keep git's default merge
   message, never an `integrate:` one), run the checks, and push only if
   they pass; any other conflict: `git merge --abort` and ask the user in a
   Needs you item. A failing check: fix it on the integration
   branch (a subagent's commit), rerun the checks, and push only when they
   pass; if it cannot be fixed, `git reset --hard <noted tip>` and ask the
   user in a Needs you item.
2. Open one pull request from `integration/<batch>` to `main`, bind it to
   the session and turn on Auto-fix (workspace rules).
3. Review it: run `agent-kit:review` once per spec the batch implemented,
   or the `code-review` skill when it has none, and fix what it finds.
4. Run `agent-kit:capture-learnings` on the integration branch.
5. **Stop** with one message: the pull request link, CI state, what is in
   it (one line per child) and "ready for you to merge and deploy".

After the user merges it, remove the integration worktree and delete the
branch (`superpowers:finishing-a-development-branch`).
````

- [ ] **Step 2: Run the playbook tests**

Run: `pytest tests/test_coordinating_playbook.py -o addopts="" -rxX`
Expected: `8 passed, 4 xfailed` (the rule, lite, build and ADR tests still xfail).

- [ ] **Step 3: See the reference-pointer test fail**

Run: `pytest tests/test_skill_size.py -o addopts="" -rxX`
Expected: `test_every_reference_file_is_read_by_a_command` FAILS with `coordinating.md` (no command, skill or hook names it; only the rules will).

- [ ] **Step 4: Make that test read the rules too (D12)**

In `tests/test_skill_size.py::test_every_reference_file_is_read_by_a_command`, change the sources line to
`sources = FILES + sorted(PLUGIN.glob("hooks/*.py")) + [PLUGIN / "rules.md"]`
and the comment above it to
`# A reference read by a hook (such as hooks/run.py) or named by the rules counts too.`

- [ ] **Step 5: Add the rule bullet**

In `plugin/rules.md`, section `## Coordinating sessions`, add this bullet after the `**Remote Control:**` bullet (the section's last line), wrapped as shown (it stays outside every full-only mark; 243 characters with whitespace collapsed):

```
- **Playbook:** follow `references/coordinating.md`: a status table and
  Needs-you briefs in each update; stay idle to hear children; without
  asking, archive done ones, verify clean-up and merge them into one
  integration branch; I merge its PR.
```

- [ ] **Step 6: Run the rule, size and inject tests**

Run: `pytest tests/test_coordinating_playbook.py tests/test_skill_size.py tests/test_workspace_rules_inject.py tests/test_parallel_templates.py -o addopts="" -rxX`
Expected: all pass except `3 xfailed` in `test_coordinating_playbook.py` (lite, build, ADR). If `test_size_cap` fails, apply the shortening rule in Global Constraints and rerun. The injected text includes the checkout's absolute plugin path, so the margin (7 characters at the 2026-12-06 measurement) shrinks in a checkout with a longer path: if the inject measures over 9,450 characters here, shorten the coach bullet now to keep about 50 characters of margin.

Run: `echo '{}' | CLAUDE_PROJECT_DIR="<an empty temp folder>" python plugin/hooks/workspace_rules_inject.py | python -c "import json,sys;print(len(json.load(sys.stdin)['hookSpecificOutput']['additionalContext']))"` (from Bash, so no BOM reaches the hook)
Expected: a number at most 9,500 (9,493 in the checkout `<repo-root>/.worktrees/coordinator-sessions` on 2026-12-06); over 9,450 means shorten the coach bullet as above.

- [ ] **Step 7: Rebuild `lite/`**

Run: `python scripts/build-lite.py`
Expected: `wrote lite/ (<n> files)`. Then `git diff --ignore-cr-at-eol --name-only -- lite` lists only `lite/skills/workspace-rules/SKILL.md` (the playbook is not shipped yet: Task 4).

Run: `pytest tests/test_lite_build.py tests/test_lite_markers.py -o addopts="" -rxX`
Expected: all pass.

- [ ] **Step 8: Commit**

```bash
git add plugin/references/coordinating.md plugin/rules.md tests/test_skill_size.py lite/skills/workspace-rules/SKILL.md
git commit -m "Coordinator playbook reference and its Coordinating sessions bullet"
git checkout -- lite
```

### Task 4: Ship references named only by the rules in `lite/`

**Files:**
- Modify: `scripts/build-lite.py`
- Create: `lite/references/coordinating.md` (generated by `python scripts/build-lite.py`)

**Depends on:** Task 3

**Interfaces:**
- Consumes: `plugin/rules.md` naming `references/coordinating.md` (Task 3).
- Produces: `build(root, dest)` in `scripts/build-lite.py` ships every `references/<name>.md` the transformed rules text names.

- [ ] **Step 1: Confirm the lite tests xfail**

Run: `pytest tests/test_coordinating_playbook.py -o addopts="" -rxX -k "lite or build_ships"`
Expected: `2 xfailed`.

- [ ] **Step 2: Scan the rules text before resolving references**

In `scripts/build-lite.py::build`, move the block that reads `plugin/rules.md` and stores `texts["skills/workspace-rules/SKILL.md"] = rules_skill(text)` from after the README, licence and icon blocks to just before the line `seen: dict[str, str] = {"spec-lint-checks.md": "build-lite.py"}`, so the existing `for rel in sorted(texts): ... REF_RE.findall(texts[rel])` loop scans it. In the module docstring, change "the references they name" to "the references they and the rules name". No other change.

- [ ] **Step 3: Rebuild `lite/` and check it**

Run: `python scripts/build-lite.py`
Expected: `wrote lite/ (<n> files)`, one more file than in Task 3. `git status --short lite` shows `?? lite/references/coordinating.md`, and `git diff --ignore-cr-at-eol --name-only -- lite` lists nothing else.

Run: `python scripts/build-lite.py --check`
Expected: `ok`.

- [ ] **Step 4: Run the tests**

Run: `pytest tests/test_coordinating_playbook.py tests/test_lite_build.py tests/test_lite_markers.py -o addopts="" -rxX`
Expected: all pass except `1 xfailed` (the ADR test).

- [ ] **Step 5: Commit**

```bash
git add scripts/build-lite.py lite/references/coordinating.md
git commit -m "build-lite: ship references the workspace rules name (coordinator playbook in lite)"
git checkout -- lite
```

### Task 5: ADR, version and final verification

**Files:**
- Create: `knowledge/decisions/0068-coordinator-playbook.md`
- Modify: `knowledge/decisions/README.md`
- Modify: `knowledge/decisions/0066-coordinating-sessions.md`
- Modify: `plugin/.claude-plugin/plugin.json`
- Modify: `tests/test_plugin_manifest.py`
- Modify: `lite/.claude-plugin/plugin.json` (generated by `python scripts/build-lite.py`)

**Depends on:** Task 3, Task 4

**Interfaces:**
- Consumes: the playbook (Task 3), `integrate.py` (Task 2) and the lite build (Task 4), which the ADR records and the final checks cover.

- [ ] **Step 1: Confirm the ADR test xfails**

Run: `pytest tests/test_coordinating_playbook.py -o addopts="" -rxX -k adr`
Expected: `1 xfailed`.

- [ ] **Step 2: Write the ADR**

`knowledge/decisions/0068-coordinator-playbook.md` (with the number from Global Constraints; `<today>` is the date you write it, `YYYY-MM-DD`):

```markdown
# ADR 0068: Coordinators brief on time, archive done children and integrate them into one branch

- **Status:** accepted
- **Date:** <today>

## Context

ADR 0066 made the session that starts others their coordinator and the only one that talks to the user, in two rule bullets. They said nothing about how or when it keeps the user informed, or what happens to a child once its work is done. Two live batches on 2026-12-05 showed the gaps: a coordinator with seven idle children, open PRs and none archived, merging by hand, and another with no written procedure for archiving a child or checking clean-up. The design is in [the coordinator playbook spec](../../docs/superpowers/specs/2026-12-05-coordinator-playbook-design.md).

## Decision

- **A playbook reference plus a merge script.** `plugin/references/coordinating.md` holds the procedure; `plugin/scripts/integrate.py` does the git work (`start`, `merge`, `status`, `verify-clean`); one bullet in `plugin/rules.md` points to the playbook. Rejected: rules-only text (does not fit the 9,500-character rules inject) and stretching `/parallel`'s goal branch (built around Agent Teams).
- **Every child prompt ends with a fixed footer:** reports go to the coordinator with a `Status: <state> - <summary>` first line; a question with no reversible answer gets a `needs-user` report and ends the turn at once, so the app wakes the coordinator.
- **No polling:** the coordinator stays idle and checks its linked sessions on every wake, which is how a child stuck on a permission prompt is caught.
- **Children open no PR and are never started with `/ship`, `/ship-fast` or `/ship-many`:** the integration branch's single PR replaces theirs.
- **Archiving done children and merging them into the integration branch are standing instructions**, overriding the app's default ask; nothing with uncommitted or unmerged work is archived or deleted.
- **The coordinator stops at the integration PR;** the user merges it to `main` and deploys.
- **A failed merge is reset**, so every pushed integration commit is green.

## Consequences

- Amends [ADR 0066](0066-coordinating-sessions.md), which stays accepted.
- The playbook ships in `lite/` with plain git commands in place of the script; `scripts/build-lite.py` now ships references the rules name.
- Checked by structure tests, `tests/test_integrate.py` and one behaviour eval (`coordinator-brief`); the first real batch after the merge is checked through the follow-up ledger.
```

- [ ] **Step 3: Add the index row and the amended-by line**

Append to the table in `knowledge/decisions/README.md`, after the 0067 row:
`| [0068](0068-coordinator-playbook.md) | Coordinators brief on time, archive done children and integrate them into one branch | accepted | <today> |`

In `knowledge/decisions/0066-coordinating-sessions.md`, add after the `- **Date:**` bullet a blank line and:
`Amended by [ADR 0068](0068-coordinator-playbook.md): coordinators follow the coordinator playbook (status table, Needs-you briefs, archive and verify, one integration branch).`

Run: `pytest tests/test_coordinating_playbook.py tests/test_docs.py -o addopts="" -rxX`
Expected: all pass, no xfail.

- [ ] **Step 4: Bump the version**

In `plugin/.claude-plugin/plugin.json` set `"version": "2.4.0"`; in `tests/test_plugin_manifest.py` rename `test_version_is_2_3_0` to `test_version_is_2_4_0` and assert `"2.4.0"` (use the next minor from Global Constraints if `origin/main` moved).

Run: `python scripts/build-lite.py`
Expected: `wrote lite/ (<n> files)`; `git diff --ignore-cr-at-eol --name-only -- lite` lists only `lite/.claude-plugin/plugin.json`.

Run: `pytest tests/test_plugin_manifest.py tests/test_lite_build.py -o addopts="" -rxX`
Expected: all pass.

- [ ] **Step 5: Run the eval (row 4)**

Run: `claude plugin eval plugin --case "coordinator-brief" --no-publish --trust-plugin --scaffold --ablation none --output-dir <scratch>/eval` (git 2.31+ first on `PATH`)
Expected: all 3 runs pass every grader (threshold 1.0). If a run fails, read its last message in the output folder and change only `plugin/references/coordinating.md` (never the frozen case), then rebuild `lite/` and rerun Task 3 Step 2 and this step. At most 3 such edit-and-rerun rounds; if a grader still fails after the third, stop and report the failing grader names and the runs' last messages as a blocker.

- [ ] **Step 6: Run the remaining row 5 checks**

Run: `python scripts/build-lite.py --check`
Expected: `ok`.

Run: `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-05-coordinator-playbook-design.md`
Expected: exit 0.

Run: `ruff check plugin tests scripts` then `ruff format --check plugin tests scripts`
Expected: `All checks passed!` and no file would be reformatted.

Run: `pytest` (with `run_in_background: true`; 15 to 18 minutes)
Expected: no failures, no errors, no xpasses.

- [ ] **Step 7: Commit**

```bash
git add knowledge/decisions/0068-coordinator-playbook.md knowledge/decisions/README.md knowledge/decisions/0066-coordinating-sessions.md plugin/.claude-plugin/plugin.json tests/test_plugin_manifest.py lite/.claude-plugin/plugin.json
# only if Step 5 changed the playbook:
git add plugin/references/coordinating.md lite/references/coordinating.md
git commit -m "ADR 0068: coordinator playbook; agent-kit 2.4.0"
git checkout -- lite
```

## Your checks

- none: every `before merge` criterion (rows 1 to 5) is checked by a task above; row 6 is `after merge` and goes to the follow-up ledger.
