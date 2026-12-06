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
