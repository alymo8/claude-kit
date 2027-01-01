import subprocess

from helpers import PLUGIN, REPO, broken_links

# Plans embed snippets of other files; template links resolve only once rendered.
# bench/harness/variants/ holds plugin-relative copies the bench drops into a
# plugin folder, so their links resolve there, not in place.
SKIP_DIRS = (
    "docs/superpowers/plans/",
    "plugin/extras/new-project/templates/",
    "bench/harness/variants/",
)


def tracked_markdown():
    out = subprocess.run(
        ["git", "ls-files", "--", "*.md"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [
        REPO / line
        for line in out.splitlines()
        if line and not line.startswith(SKIP_DIRS)
    ]


def test_relative_markdown_links_resolve():
    assert not broken_links(tracked_markdown())


def test_broken_links_skips_inline_code_spans(tmp_path):
    md = tmp_path / "a.md"
    md.write_text(
        "Quoted: `[x](gone.md)` and `a\n[y](gone2.md) b`.\n\n"
        "Live: [z](missing.md), an open ` tick\n\nthen [w](lost.md).\n",
        encoding="utf-8",
    )
    assert broken_links([md]) == [f"{md} -> missing.md", f"{md} -> lost.md"]


def test_claude_md_is_the_agents_stub():
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    assert text.strip() == "@AGENTS.md"
    assert len(text.splitlines()) == 1


def test_kit_dev_notes_keep_the_public_repo_rules():
    text = " ".join((REPO / "AGENTS.md").read_text(encoding="utf-8").split())
    kit_dev = text.split("## Developing the kit", 1)[1]
    assert "Never write the names of private repos" in kit_dev
    assert "fold it into an existing flow step" in kit_dev
    assert "build-lite" not in kit_dev


ADR = "0074-portable-thin-kit.md"
SUPERSEDED = ("0015", "0016", "0021", "0031", "0032", "0058", "0062", "0064")
AMENDED = ("0050", "0066", "0071", "0073")


def test_adr_0074_is_indexed_and_supersedes():
    decisions = REPO / "knowledge" / "decisions"
    text = (decisions / ADR).read_text(encoding="utf-8")
    assert "- **Status:** accepted" in text
    index = (decisions / "README.md").read_text(encoding="utf-8")
    assert f"]({ADR})" in index
    for number in SUPERSEDED + AMENDED:
        old = next(decisions.glob(f"{number}-*.md"))
        row = next(line for line in index.splitlines() if f"]({old.name})" in line)
        assert "0074" in row, number
        status = next(
            line
            for line in old.read_text(encoding="utf-8").splitlines()
            if line.startswith("- **Status:**")
        )
        assert "by 0074" in status, number


def test_readme_covers_install_per_agent_and_rollback():
    for path in (REPO / "README.md", PLUGIN / "README.md"):
        text = " ".join(path.read_text(encoding="utf-8").split())
        for needle in ("install.py", "--agent", "v3.1.1", "git checkout v3.1.1 --"):
            assert needle in text, (path, needle)
        for agent in ("Codex", "Cursor", "Pi", "Vibe"):
            assert agent in text, (path, agent)


def test_ci_runs_once_per_pr_commit_and_in_parallel():
    ci = (REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    triggers = ci.split("jobs:")[0]
    # An unfiltered push trigger runs the matrix a second time on every PR commit.
    assert "  push:\n    branches: [main]\n" in triggers
    # A paths filter here would leave a required check waiting forever.
    assert triggers.rstrip().endswith("pull_request:")
    assert "pytest-xdist" in ci
    assert "- run: pytest -n auto" in ci
