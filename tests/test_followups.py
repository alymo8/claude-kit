"""Tests for plugin/scripts/followups.py (follow-up ledger spec, row 1)."""

from __future__ import annotations

import subprocess
from datetime import date

import pytest
from helpers import PLUGIN, load_module, run_script

SCRIPT = PLUGIN / "scripts" / "followups.py"
FOLDER = "docs/superpowers/followups"
TODAY = date(2026, 6, 1)

pytestmark = pytest.mark.xfail(
    not SCRIPT.exists(),
    reason="checks first: Task 2 creates followups.py",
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


def entry(trigger, status="open", extra="", criterion="It works"):
    return (
        f"# Follow-up: {criterion}\n"
        "\n"
        "- **Spec:** docs/superpowers/specs/2026-01-01-x-design.md\n"
        "- **Row:** 3\n"
        "- **Check:** test\n"
        "- **Command:** `pytest`\n"
        "- **Pass:** exit 0\n"
        f"- **Trigger:** {trigger}\n"
        f"- **Status:** {status}\n"
        f"{extra}"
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


def add_plans(root, count, first=1):
    folder = root / "docs" / "superpowers" / "plans"
    folder.mkdir(parents=True, exist_ok=True)
    for n in range(first, first + count):
        path = folder / f"2026-02-{n:02d}-plan.md"
        path.write_text("# Plan\n", encoding="utf-8")
        commit(root, f"plan {n}")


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


def due(root, today=TODAY):
    return load_module(SCRIPT, "kit_followups").due_lines(root, today)


def line(name, why, criterion="It works"):
    return f"{FOLDER}/{name}: {criterion} ({why})"


def cli(root, *args):
    return run_script(SCRIPT, "--root", str(root), *args)


def test_on_entry_is_due_on_its_date(repo):
    write(repo, "a.md", entry("on 2026-06-01"))
    commit(repo)
    publish(repo)
    assert due(repo) == [line("a.md", "on 2026-06-01")]


def test_on_entry_is_due_after_its_date(repo):
    write(repo, "a.md", entry("on 2026-06-01"))
    commit(repo)
    publish(repo)
    assert due(repo, date(2026, 7, 1)) == [line("a.md", "on 2026-06-01")]


def test_on_entry_is_not_due_before_its_date(repo):
    write(repo, "a.md", entry("on 2026-06-01"))
    commit(repo)
    publish(repo)
    assert due(repo, date(2026, 5, 31)) == []


def test_entry_not_on_the_ref_is_never_due(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    assert due(repo) == []


def test_uncommitted_entry_is_never_due(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    assert due(repo) == []


def test_decided_entry_is_skipped(repo):
    write(repo, "a.md", entry("on 2026-01-01", status="decided"))
    commit(repo)
    publish(repo)
    assert due(repo) == []


def test_counts_plan_files_added_on_the_ref_since_the_start(repo):
    write(repo, "a.md", entry("after 2 /ship runs"))
    commit(repo)
    publish(repo)
    add_plans(repo, 1)
    publish(repo)
    assert due(repo) == []
    add_plans(repo, 1, first=2)
    publish(repo)
    assert due(repo) == [line("a.md", "2 of 2 /ship runs")]


def test_plans_added_before_the_entry_do_not_count(repo):
    add_plans(repo, 3)
    write(repo, "a.md", entry("after 1 /ship runs"))
    commit(repo)
    publish(repo)
    assert due(repo) == []


def test_plans_not_on_the_ref_do_not_count(repo):
    write(repo, "a.md", entry("after 1 /ship runs"))
    commit(repo)
    publish(repo)
    add_plans(repo, 2)
    assert due(repo) == []


def test_an_edited_plan_does_not_count(repo):
    add_plans(repo, 1)
    write(repo, "a.md", entry("after 1 /ship runs"))
    commit(repo)
    publish(repo)
    plan = repo / "docs" / "superpowers" / "plans" / "2026-02-01-plan.md"
    plan.write_text("# Plan, edited\n", encoding="utf-8")
    commit(repo)
    publish(repo)
    assert due(repo) == []


def test_qualifier_is_ignored_in_the_count(repo):
    trigger = "after 2 /ship runs of specs with a `before merge` eval row"
    write(repo, "a.md", entry(trigger))
    commit(repo)
    publish(repo)
    add_plans(repo, 2)
    publish(repo)
    assert due(repo) == [line("a.md", "2 of 2 /ship runs")]


def test_re_armed_at_moves_the_count_start(repo):
    path = write(repo, "a.md", entry("after 1 /ship runs"))
    commit(repo)
    publish(repo)
    add_plans(repo, 1)
    publish(repo)
    assert due(repo) == [line("a.md", "1 of 1 /ship runs")]
    sha = git(repo, "rev-parse", "HEAD")
    extra = f"- **Re-armed at:** {sha} (2 more)\n"
    path.write_text(entry("after 1 /ship runs", extra=extra), encoding="utf-8")
    commit(repo)
    publish(repo)
    assert due(repo) == []
    add_plans(repo, 1, first=2)
    publish(repo)
    assert due(repo) == []
    add_plans(repo, 1, first=3)
    publish(repo)
    assert due(repo) == [line("a.md", "2 of 2 /ship runs since re-arm")]


def test_re_armed_until_moves_the_on_date(repo):
    extra = "- **Re-armed until:** 2026-06-15\n"
    write(repo, "a.md", entry("on 2026-01-01", extra=extra))
    commit(repo)
    publish(repo)
    assert due(repo, date(2026, 6, 14)) == []
    expected = [line("a.md", "re-armed until 2026-06-15")]
    assert due(repo, date(2026, 6, 15)) == expected


def test_unreadable_trigger_is_reported(repo):
    write(repo, "a.md", entry("when it feels right"))
    expected = [f'{FOLDER}/a.md: unreadable trigger "when it feels right"']
    assert due(repo) == expected


def test_due_lists_entries_in_path_order(repo):
    write(repo, "b.md", entry("on 2026-01-01", criterion="B"))
    write(repo, "a.md", entry("on 2026-01-01", criterion="A"))
    commit(repo)
    publish(repo)
    assert due(repo) == [
        line("a.md", "on 2026-01-01", criterion="A"),
        line("b.md", "on 2026-01-01", criterion="B"),
    ]


def test_malformed_files_never_crash_due(repo):
    folder = repo / FOLDER
    folder.mkdir(parents=True)
    (folder / "binary.md").write_bytes(b"\xff\xfe\x00 not text")
    (folder / "empty.md").write_text("", encoding="utf-8")
    write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    result = cli(repo, "--due")
    assert result.returncode == 0, result.stderr
    assert line("a.md", "on 2026-01-01") in result.stdout.splitlines()


def test_due_prints_one_line_per_due_entry(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    write(repo, "b.md", entry("on 2099-01-01"))
    commit(repo)
    publish(repo)
    result = cli(repo, "--due")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [line("a.md", "on 2026-01-01")]


def test_due_outside_a_repository_prints_nothing(tmp_path):
    result = cli(tmp_path, "--due")
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_check_passes_on_valid_entries(repo):
    write(repo, "a.md", entry("on 2026-01-01"))
    write(repo, "b.md", entry("after 2 /ship runs of specs with a table"))
    write(repo, "c.md", entry("on 2026-01-01", status="decided"))
    result = cli(repo, "--check")
    assert result.returncode == 0, result.stdout


def test_check_fails_on_a_missing_bullet(repo):
    text = entry("on 2026-01-01").replace("- **Pass:** exit 0\n", "")
    write(repo, "a.md", text)
    result = cli(repo, "--check")
    assert result.returncode == 1
    assert "a.md" in result.stdout
    assert "Pass" in result.stdout


def test_check_fails_on_a_bad_status(repo):
    write(repo, "a.md", entry("on 2026-01-01", status="pending"))
    result = cli(repo, "--check")
    assert result.returncode == 1
    assert "Status" in result.stdout


def test_check_fails_on_an_unreadable_trigger(repo):
    write(repo, "a.md", entry("someday"))
    result = cli(repo, "--check")
    assert result.returncode == 1
    assert "someday" in result.stdout


def test_check_reports_one_message_per_problem(repo):
    text = entry("on 2026-01-01").replace("- **Pass:** exit 0\n", "")
    write(repo, "a.md", text)
    write(repo, "b.md", entry("on 2026-01-01", status="pending"))
    result = cli(repo, "--check")
    assert result.returncode == 1
    lines = result.stdout.splitlines()
    assert len(lines) == 2
    assert "a.md" in lines[0]
    assert "b.md" in lines[1]


def rearm(repo, path, value):
    return cli(repo, "--rearm", str(path), value)


def re_armed(path):
    text = path.read_text(encoding="utf-8")
    return [x for x in text.splitlines() if x.startswith("- **Re-armed")]


def test_rearm_writes_re_armed_at_on_an_after_entry(repo):
    path = write(repo, "a.md", entry("after 3 /ship runs"))
    commit(repo)
    publish(repo)
    result = rearm(repo, path, "2")
    assert result.returncode == 0, result.stdout + result.stderr
    sha = git(repo, "rev-parse", "refs/remotes/origin/main")
    assert re_armed(path) == [f"- **Re-armed at:** {sha} (2 more)"]


def test_rearm_writes_re_armed_until_on_an_on_entry(repo):
    path = write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    result = rearm(repo, path, "2099-01-01")
    assert result.returncode == 0, result.stdout + result.stderr
    assert re_armed(path) == ["- **Re-armed until:** 2099-01-01"]


def test_rearm_replaces_an_earlier_bullet(repo):
    path = write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    assert rearm(repo, path, "2098-01-01").returncode == 0
    assert rearm(repo, path, "2099-01-01").returncode == 0
    assert re_armed(path) == ["- **Re-armed until:** 2099-01-01"]
    assert cli(repo, "--check").returncode == 0


def test_rearm_exits_1_on_the_wrong_form(repo):
    after = write(repo, "a.md", entry("after 3 /ship runs"))
    on = write(repo, "b.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    before = (after.read_bytes(), on.read_bytes())
    assert rearm(repo, after, "2099-01-01").returncode == 1
    assert rearm(repo, on, "2").returncode == 1
    assert (after.read_bytes(), on.read_bytes()) == before


def test_rearm_exits_1_on_a_decided_entry(repo):
    path = write(repo, "a.md", entry("on 2026-01-01", status="decided"))
    commit(repo)
    publish(repo)
    assert rearm(repo, path, "2099-01-01").returncode == 1
    assert re_armed(path) == []


def test_rearm_exits_1_on_a_date_not_after_today(repo):
    path = write(repo, "a.md", entry("on 2026-01-01"))
    commit(repo)
    publish(repo)
    assert rearm(repo, path, "2000-01-01").returncode == 1
    assert re_armed(path) == []
