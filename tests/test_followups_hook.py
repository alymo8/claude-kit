"""Tests for plugin/hooks/followups_due.py (follow-up ledger spec, row 2)."""

from __future__ import annotations

import json
import subprocess

import pytest
from helpers import PLUGIN, run_script

HOOK = PLUGIN / "hooks" / "followups_due.py"
FOLDER = "docs/superpowers/followups"
COMMAND = 'python "${CLAUDE_PLUGIN_ROOT}/hooks/followups_due.py"'

pytestmark = pytest.mark.xfail(
    not HOOK.exists(),
    reason="checks first: Task 3 creates followups_due.py",
    strict=True,
)


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip()


def commit(root, message="change"):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def publish(root):
    git(root, "update-ref", "refs/remotes/origin/main", "HEAD")


def entry(trigger, criterion="It works"):
    return (
        f"# Follow-up: {criterion}\n"
        "\n"
        "- **Spec:** docs/superpowers/specs/2026-01-01-x-design.md\n"
        "- **Row:** 3\n"
        "- **Check:** test\n"
        "- **Command:** `pytest`\n"
        "- **Pass:** exit 0\n"
        f"- **Trigger:** {trigger}\n"
        "- **Status:** open\n"
        "\n"
        "## Evidence\n"
        "\n"
        "## Decision\n"
    )


def write(root, name, text):
    path = root / FOLDER / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "config", "commit.gpgsign", "false")
    (root / "README.md").write_text("# Repo\n", encoding="utf-8")
    commit(root, "init")
    publish(root)
    return root


def run_hook(cwd, raw=None):
    event = {"cwd": str(cwd), "source": "startup"}
    stdin = json.dumps(event) if raw is None else raw
    return run_script(HOOK, stdin=stdin, cwd=cwd)


def test_lists_the_due_entries(repo):
    write(repo, "b.md", entry("on 2026-01-01", criterion="B works"))
    write(repo, "a.md", entry("on 2026-01-01", criterion="A works"))
    write(repo, "c.md", entry("on 2099-01-01", criterion="C works"))
    commit(repo)
    publish(repo)
    result = run_hook(repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        "Follow-ups due (2), run /follow-ups:\n"
        f"- {FOLDER}/a.md: A works (on 2026-01-01)\n"
        f"- {FOLDER}/b.md: B works (on 2026-01-01)\n"
    )


def test_lists_the_due_entries_from_a_subfolder(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    sub = repo / "src"
    sub.mkdir()
    result = run_hook(sub)
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("Follow-ups due (1), run /follow-ups:\n")


def test_prints_nothing_when_none_is_due(repo):
    write(repo, "c.md", entry("on 2099-01-01"))
    commit(repo)
    publish(repo)
    result = run_hook(repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_prints_nothing_outside_a_git_repository(tmp_path):
    folder = tmp_path / "plain"
    write(folder, "a.md", entry("on 2026-01-01"))
    result = run_hook(folder)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_prints_nothing_without_the_ledger_folder(repo):
    result = run_hook(repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_bad_stdin_still_exits_0(repo):
    result = run_hook(repo, raw="not json")
    assert result.returncode == 0, result.stderr


def test_never_writes(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    result = run_hook(repo)
    assert result.returncode == 0, result.stderr
    assert "Follow-ups due (1)" in result.stdout
    assert git(repo, "status", "--porcelain") == ""


def test_hooks_json_registers_the_hook_for_startup_and_clear():
    path = PLUGIN / "hooks" / "hooks.json"
    hooks = json.loads(path.read_text(encoding="utf-8"))
    groups = [
        group
        for group in hooks["hooks"]["SessionStart"]
        if any(hook.get("command") == COMMAND for hook in group["hooks"])
    ]
    assert len(groups) == 1
    assert groups[0].get("matcher") == "startup|clear"
