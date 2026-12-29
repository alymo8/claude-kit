"""The evidence page `ship` shows before a merge (ADR 0079)."""

from __future__ import annotations

import json
import re
import struct
import subprocess
import zlib

import pytest
from helpers import PLUGIN, run_script

SCRIPT = PLUGIN / "skills" / "ship" / "scripts" / "evidence.py"


def png(path, width, height, shade=200):
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    row = b"\x00" + bytes([shade]) * width
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(row * height))
        + chunk(b"IEND", b"")
    )


def jpeg(path, width, height):
    path.write_bytes(
        b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x0b\x08"
        + struct.pack(">HH", height, width)
        + b"\x01\x01\x11\x00\xff\xd9"
    )


def build(tmp_path, *args, **changes):
    data = {
        "title": "Save button is visible",
        "summary": "The button had no contrast. It is now dark.",
        "before_ref": "origin/main 1111111",
        "after_ref": "feat/save 2222222",
        "items": [
            {"caption": "Look at the button", "before": "a.png", "after": "b.png"}
        ],
        "not_checked": ["Safari"],
        **changes,
    }
    manifest = tmp_path / "evidence.json"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = run_script(SCRIPT, str(manifest), *args, cwd=tmp_path)
    page = tmp_path / "evidence.html"
    return res, page.read_text(encoding="utf-8") if page.exists() else None


def test_screens_sit_side_by_side_in_one_self_contained_page(tmp_path):
    png(tmp_path / "a.png", 40, 30)
    png(tmp_path / "b.png", 40, 30, shade=10)
    res, page = build(tmp_path)
    assert res.returncode == 0, res.stderr
    assert "evidence.html" in res.stdout
    assert page.startswith("<!DOCTYPE html>")
    assert page.count("data:image/png;base64,") == 2
    assert page.index("Before") < page.index("After")
    for text in ("Look at the button", "origin/main 1111111", "feat/save 2222222"):
        assert text in page
    assert re.search(r"Not checked.*Safari", page, re.S)
    assert "Identical before and after" not in page
    assert not re.search(r"""(?:src|href)=["'](?!data:)""", page)


def test_screens_of_different_sizes_are_refused(tmp_path):
    png(tmp_path / "a.png", 40, 30)
    jpeg(tmp_path / "b.jpg", 41, 30)
    items = [{"caption": "c", "before": "a.png", "after": "b.jpg"}]
    res, page = build(tmp_path, items=items)
    assert res.returncode == 1 and page is None
    assert "40x30" in res.stderr and "41x30" in res.stderr


@pytest.mark.parametrize("encoding", ["utf-8", "utf-16"])
def test_text_output_is_escaped_and_loses_colour_codes(tmp_path, encoding):
    # PowerShell 5.1 redirects to UTF-16.
    (tmp_path / "a.txt").write_text("\x1b[31m1 failed\x1b[0m <b>é", encoding=encoding)
    (tmp_path / "b.txt").write_text("1 passed", encoding=encoding)
    items = [{"caption": "New test", "before": "a.txt", "after": "b.txt"}]
    res, page = build(tmp_path, items=items)
    assert res.returncode == 0, res.stderr
    assert "1 failed &lt;b&gt;é" in page and "1 passed" in page


def test_windows_line_endings_do_not_double(tmp_path):
    (tmp_path / "a.txt").write_bytes(b"one\r\ntwo\r\n")
    (tmp_path / "b.txt").write_bytes(b"one\nthree\n")
    items = [{"caption": "c", "before": "a.txt", "after": "b.txt"}]
    res, _ = build(tmp_path, items=items)
    assert res.returncode == 0, res.stderr
    raw = (tmp_path / "evidence.html").read_bytes()
    assert b"one\ntwo\n" in raw and b"\r" not in raw


def test_unchanged_output_is_labelled(tmp_path):
    for name in ("a.txt", "b.txt"):
        (tmp_path / name).write_text("same", encoding="utf-8")
    items = [{"caption": "Refactor", "before": "a.txt", "after": "b.txt"}]
    res, page = build(tmp_path, items=items)
    assert res.returncode == 0, res.stderr
    assert "Identical before and after" in page


def test_an_impossible_capture_needs_its_reason(tmp_path):
    png(tmp_path / "b.png", 40, 30)
    item = {"caption": "New screen", "after": "b.png"}
    res, page = build(tmp_path, items=[item])
    assert res.returncode == 1 and page is None
    assert "before_missing" in res.stderr
    item["before_missing"] = "The screen is new"
    res, page = build(tmp_path, items=[item])
    assert res.returncode == 0, res.stderr
    assert "The screen is new" in page


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"not_checked": []}, "not_checked"),
        ({"items": []}, "items"),
        ({"items": [{"before": "a.txt", "after": "a.txt"}]}, "caption"),
        ({"items": [{"caption": "c", "before": "x.txt", "after": "a.txt"}]}, "x.txt"),
        ({"items": [{"caption": "c", "before": "bad.png", "after": "a.txt"}]}, "bad"),
        ({"title": ""}, "title"),
        ({"title": "\ud83d"}, "Unicode"),
        ({"not_checked": ["", None]}, "not_checked"),
        ({"items": [{"caption": "c", "before": "\0", "after": "a.txt"}]}, "read"),
        (
            {"items": [{"caption": "c", "before_missing": " ", "after": "a.txt"}]},
            "before_missing",
        ),
    ],
)
def test_incomplete_evidence_is_refused(tmp_path, changes, message):
    (tmp_path / "a.txt").write_text("ok", encoding="utf-8")
    (tmp_path / "bad.png").write_bytes(b"not a picture")
    base = {"items": [{"caption": "c", "before": "a.txt", "after": "a.txt"}]}
    res, page = build(tmp_path, **{**base, **changes})
    assert res.returncode == 1 and page is None
    assert message in res.stderr
    assert "Traceback" not in res.stderr


def test_page_is_never_written_where_git_would_track_it(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "a.txt").write_text("ok", encoding="utf-8")
    items = [{"caption": "c", "before": "a.txt", "after": "a.txt"}]
    res, page = build(tmp_path, items=items)
    assert res.returncode == 1 and page is None
    assert "git" in res.stderr
    (tmp_path / ".git" / "info").mkdir(exist_ok=True)
    (tmp_path / ".git" / "info" / "exclude").write_text("*\n", encoding="utf-8")
    res, page = build(tmp_path, items=items)
    assert res.returncode == 0, res.stderr


def test_captures_git_would_track_are_refused_too(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    exclude = tmp_path / ".git" / "info" / "exclude"
    exclude.parent.mkdir(exist_ok=True)
    exclude.write_text("*.html\n*.json\n", encoding="utf-8")
    png(tmp_path / "a.png", 4, 3)
    png(tmp_path / "b.png", 4, 3)
    res, page = build(tmp_path)
    assert res.returncode == 1 and page is None
    assert "a.png" in res.stderr


def test_a_picture_is_known_by_its_content(tmp_path):
    png(tmp_path / "a", 4, 3)
    png(tmp_path / "b", 5, 3)
    items = [{"caption": "c", "before": "a", "after": "b"}]
    res, _ = build(tmp_path, items=items)
    assert res.returncode == 1 and "4x3" in res.stderr


@pytest.mark.parametrize(
    "content",
    [b"RIFF\x10\x00\x00\x00WEBPVP8 ", b"caf\xe9", b"  \n", "ab".encode("utf-16-le")],
)
def test_unreadable_or_empty_captures_are_refused(tmp_path, content):
    (tmp_path / "a.webp").write_bytes(content)
    (tmp_path / "b.txt").write_text("ok", encoding="utf-8")
    items = [{"caption": "c", "before": "a.webp", "after": "b.txt"}]
    res, page = build(tmp_path, items=items)
    assert res.returncode == 1 and page is None
    assert "a.webp" in res.stderr


def test_jpeg_with_fill_bytes_is_read(tmp_path):
    jpeg(tmp_path / "a.jpg", 40, 30)
    data = (tmp_path / "a.jpg").read_bytes()
    (tmp_path / "b.jpg").write_bytes(data.replace(b"\xff\xc0", b"\xff\xff\xff\xc0"))
    items = [{"caption": "c", "before": "a.jpg", "after": "b.jpg"}]
    res, _ = build(tmp_path, items=items)
    assert res.returncode == 0, res.stderr


def test_a_failed_build_keeps_the_earlier_page(tmp_path):
    (tmp_path / "evidence.html").write_text("earlier", encoding="utf-8")
    res, page = build(tmp_path, items=[])
    assert res.returncode == 1 and page == "earlier"


def test_help_shows_the_manifest():
    res = run_script(SCRIPT, "--help")
    assert res.returncode == 0
    for key in (
        "before_missing",
        "not_checked",
        "caption",
        "before_ref",
        "run",
        "copy",
    ):
        assert key in res.stdout, key


def git(repo, *args):
    who = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    return subprocess.run(
        ["git", *who, *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def branch(tmp_path):
    """A repo whose branch fixes answer.txt and adds check.py, its new test."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    (repo / "answer.txt").write_text("41", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "base")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "switch", "-qc", "feat/answer")
    (repo / "answer.txt").write_text("42", encoding="utf-8")
    (repo / "check.py").write_text(
        "import sys\nn = open('answer.txt').read()\n"
        "print('got', n)\nsys.exit(n != '42')\n",
        encoding="utf-8",
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "fix")
    return repo


def run_page(repo, folder, **item):
    folder.mkdir(exist_ok=True)
    data = {
        "title": "The answer is right",
        "summary": "It was 41.",
        "items": [
            {"caption": "New check", "run": "python check.py", "copy": ["check.py"]}
            | item
        ],
        "not_checked": ["Other answers"],
    }
    manifest = folder / "evidence.json"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    return run_script(SCRIPT, str(manifest), cwd=repo)


def test_script_runs_the_new_test_on_both_sides(tmp_path, branch):
    out = tmp_path / "out"
    res = run_page(branch, out)
    assert res.returncode == 0, res.stderr
    page = (out / "evidence.html").read_text(encoding="utf-8")
    for text in ("python check.py", "got 41", "got 42", "exit code 1", "exit code 0"):
        assert text in page, text
    assert page.index("got 41") < page.index("got 42")
    assert f"origin/main {git(branch, 'rev-parse', '--short', 'origin/main')}" in page
    assert f"feat/answer {git(branch, 'rev-parse', '--short', 'HEAD')}" in page
    # The agent sees both results without opening the page.
    assert "got 41" in res.stdout and "exit code 1" in res.stdout
    assert "got 42" in res.stdout and "exit code 0" in res.stdout
    assert len(git(branch, "worktree", "list").splitlines()) == 1
    assert git(branch, "status", "--porcelain") == ""


def test_run_refuses_uncommitted_changes(tmp_path, branch):
    (branch / "answer.txt").write_text("43", encoding="utf-8")
    res = run_page(branch, tmp_path / "out")
    assert res.returncode == 1 and "uncommitted" in res.stderr


def test_run_names_a_missing_copy_and_leaves_no_worktree(tmp_path, branch):
    res = run_page(branch, tmp_path / "out", copy=["nope.py"])
    assert res.returncode == 1 and "nope.py" in res.stderr
    assert "Traceback" not in res.stderr
    assert len(git(branch, "worktree", "list").splitlines()) == 1


@pytest.fixture
def merged(tmp_path):
    """A repo with two PRs and one direct commit since v1, and both PRs' pages."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    (repo / ".git" / "info").mkdir(exist_ok=True)
    (repo / ".git" / "info" / "exclude").write_text(".agent-kit/\n", encoding="utf-8")
    subjects = ["Old (#9)", "Save (#12)", "Search, see (#3) (#13)", "By hand (no PR)"]
    for subject in subjects:
        git(repo, "commit", "-q", "--allow-empty", "-m", subject)
        if subject.startswith("Old"):
            git(repo, "tag", "v1")
    folders = {}
    for number, title in ((12, "Save is <visible>"), (13, "Search is faster")):
        folder = repo / ".agent-kit" / "evidence" / f"pr{number}"
        folder.mkdir(parents=True)
        png(folder / "a.png", 4, 3)
        png(folder / "b.png", 4, 3, shade=number)
        res, _ = build(folder, title=title)
        assert res.returncode == 0, res.stderr
        folders[number] = f"{number}={folder}"
    sha = git(repo, "rev-parse", "--short", "HEAD")
    return repo, folders, sha


def release(repo, *args, page=None, since="v1"):
    out = page or repo / ".agent-kit" / "release" / "evidence.html"
    res = run_script(
        SCRIPT, "--release", str(out), "--since", since, "--commit", "HEAD",
        *args, cwd=repo,
    )  # fmt: skip
    assert "Traceback" not in res.stderr
    return res, out


def test_release_puts_every_merged_pr_on_one_page(merged):
    repo, folders, sha = merged
    why = f"{sha}=committed <by hand>"
    res, out = release(repo, "--missing", why, folders[13], folders[12])
    assert res.returncode == 0, res.stderr
    assert str(out) in res.stdout and "2 with evidence, 1 without" in res.stdout
    page = out.read_text(encoding="utf-8")
    assert page.count("<body>") == page.count("<!DOCTYPE html>") == 1
    assert page.count("data:image/png;base64,") == 4
    # Merge order, not argument order.
    assert page.index("PR 12: Save is &lt;visible&gt;") < page.index("PR 13: Search")
    # HEAD is resolved: the yes covers one fixed commit.
    assert f"Release of {sha}" in page and "Release of HEAD" not in page
    assert "By hand (no PR): committed &lt;by hand&gt;" in page
    assert "PR 9" not in page
    assert page.count("Not checked") == 2
    ids = re.findall(r'\bid="([^"]+)"', page)
    assert len(ids) == len(set(ids))
    assert set(re.findall(r'\bfor="([^"]+)"', page)) <= set(ids)
    assert set(re.findall(r'href="#([^"]+)"', page)) <= set(ids)
    assert not re.search(r"""(?:src|href)=["'](?!data:|#)""", page)


def test_release_refuses_a_pr_nobody_named(merged):
    repo, folders, sha = merged
    res, out = release(repo, folders[12], "--missing", f"{sha}=by hand")
    assert res.returncode == 1 and not out.exists()
    assert "PR 13" in res.stderr and "--missing" in res.stderr
    assert not out.parent.exists()


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        (["13=gone"], "gone"),
        (["--missing", "13= "], "13"),
        (["13"], "<PR>=<folder>"),
    ],
)
def test_release_refuses_loose_input(merged, extra, message):
    repo, folders, sha = merged
    res, out = release(repo, folders[12], *extra, "--missing", f"{sha}=by hand")
    assert res.returncode == 1 and not out.exists()
    assert message in res.stderr


def test_release_refuses_a_pr_outside_it_or_named_twice(merged):
    repo, folders, sha = merged
    both = (folders[12], folders[13], "--missing", f"{sha}=by hand")
    folder = folders[12].split("=", 1)[1]
    res, _ = release(repo, *both, "--missing", "9=old")
    assert res.returncode == 1 and "9 is not in" in res.stderr
    res, _ = release(repo, *both, "--missing", "12=twice")
    assert res.returncode == 1 and "12 is named twice" in res.stderr
    res, _ = release(repo, *both, f"9={folder}")
    assert res.returncode == 1


def test_release_refuses_an_unknown_commit(merged):
    repo, folders, _ = merged
    res, out = release(repo, folders[12], since="v9")
    assert res.returncode == 1 and not out.exists() and "v9" in res.stderr


def test_release_never_overwrites_the_evidence_of_a_change(merged):
    repo, folders, sha = merged
    page = repo / ".agent-kit" / "evidence" / "pr12" / "evidence.html"
    before = page.read_bytes()
    args = (folders[12], folders[13], "--missing", f"{sha}=by hand")
    res, _ = release(repo, *args, page=page)
    assert res.returncode == 1 and page.read_bytes() == before
    res, _ = release(repo, *args, page=page.parent)
    assert res.returncode == 1


def test_release_page_is_never_written_where_git_would_track_it(merged):
    repo, folders, sha = merged
    args = (folders[12], folders[13], "--missing", f"{sha}=by hand")
    res, out = release(repo, *args, page=repo / "new" / "evidence.html")
    assert res.returncode == 1 and "git would track" in res.stderr
    assert not out.parent.exists()


def test_release_flags_go_together(tmp_path):
    res = run_script(SCRIPT, "--release", "x.html", "12=a", cwd=tmp_path)
    assert res.returncode == 2 and "--commit" in res.stderr
    res = run_script(SCRIPT, "evidence.json", "--commit", "HEAD", cwd=tmp_path)
    assert res.returncode == 2 and "--release" in res.stderr
