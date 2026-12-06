"""integrate.py safety fixes from the final review (I2, M1, M2, M3, M7)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from helpers import PLUGIN, clean_env, run_script
from helpers import REPO as ROOT

SCRIPT = PLUGIN / "scripts" / "integrate.py"
IDENTITY = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}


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


def run_git(env, cwd: Path, *args: str):
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def git(env, cwd: Path, *args: str) -> str:
    result = run_git(env, cwd, *args)
    assert result.returncode == 0, (args, result.stderr)
    return result.stdout.strip()


@pytest.fixture
def repo(tmp_path: Path, env) -> Path:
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


def child(env, repo: Path, branch: str, name: str) -> None:
    git(env, repo, "checkout", "-q", "-b", branch, "main")
    (repo / name).write_text(name, encoding="utf-8")
    git(env, repo, "add", name)
    git(env, repo, "commit", "-qm", f"{branch}: {name}")
    git(env, repo, "push", "-q", "origin", branch)
    git(env, repo, "checkout", "-q", "main")


def integrate(env, repo: Path, *args: str):
    return run_script(SCRIPT, *args, "--repo", str(repo), cwd=repo, env=env)


def test_merge_refuses_dirty_worktree_and_keeps_edits(env, repo):
    assert integrate(env, repo, "start", "--name", "b").returncode == 0
    child(env, repo, "feat/a", "a.txt")
    tree = repo / ".worktrees" / "integration-b"
    (tree / "README.md").write_text("edited\n", encoding="utf-8")
    result = integrate(
        env, repo, "merge", "--name", "b", "--branch", "feat/a", "--check", "exit 1"
    )
    assert result.returncode == 1
    assert "uncommitted" in result.stderr
    assert (tree / "README.md").read_text(encoding="utf-8") == "edited\n"


def test_rerun_after_failed_push_pushes(env, repo):
    assert integrate(env, repo, "start", "--name", "b").returncode == 0
    child(env, repo, "feat/a", "a.txt")
    tree = repo / ".worktrees" / "integration-b"
    merge = ("merge", "--name", "b", "--branch", "feat/a")
    assert integrate(env, repo, *merge, "--no-push").returncode == 0
    second = integrate(env, repo, *merge)
    assert second.returncode == 0
    assert "already merged feat/a" in second.stdout
    local = git(env, tree, "rev-parse", "HEAD")
    remote = git(env, repo, "ls-remote", "origin", "integration/b").split()[0]
    assert remote == local


def test_verify_clean_errors_when_remote_unreachable(env, repo, tmp_path):
    git(env, repo, "remote", "set-url", "origin", str(tmp_path / "missing.git"))
    result = integrate(env, repo, "verify-clean", "--branch", "integration/b")
    assert result.returncode == 1
    assert "clean" not in result.stdout


def test_verify_clean_relative_worktree_resolves_from_repo(env, repo, tmp_path):
    (repo / "wt").mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    result = run_script(
        SCRIPT,
        "verify-clean",
        "--branch",
        "integration/b",
        "--worktree",
        "wt",
        "--repo",
        str(repo),
        cwd=elsewhere,
        env=env,
    )
    assert result.returncode == 1
    assert "worktree: wt" in result.stdout


def test_start_push_failure_hints_how_to_finish(env, repo, tmp_path):
    git(env, repo, "remote", "set-url", "origin", str(tmp_path / "remote.git"))
    hook = tmp_path / "remote.git" / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8", newline="\n")
    hook.chmod(0o755)
    result = integrate(env, repo, "start", "--name", "b")
    assert result.returncode == 1
    assert "finish with: git -C" in result.stderr
    assert "push -u origin integration/b" in result.stderr


def test_lite_rules_skill_rewrites_references_path():
    text = (ROOT / "lite" / "skills" / "workspace-rules" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "../../references/coordinating.md" in text
