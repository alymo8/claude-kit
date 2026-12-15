"""Tests for plugin/skills/parallel/scripts/parallel-plan.py."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from helpers import PLUGIN, load_module, run_script

SCRIPT = PLUGIN / "skills" / "parallel" / "scripts" / "parallel-plan.py"
FIXTURES = Path(__file__).parent / "fixtures" / "parallel" / "specs"
pp = load_module(SCRIPT, "parallel_plan")


def brief(*paths, out=()):
    """A brief whose Scope In names ``paths`` and whose Out label names ``out``."""
    text = "# S\n\n- **Status:** draft\n\n## Scope\n\n**In:**\n\n"
    text += "".join(f"- `{p}`: x.\n" for p in paths)
    text += "\n**Out:**\n\n" + "".join(f"- `{p}`: later.\n" for p in out)
    return text


def depends(names, *paths):
    """A brief with a ``Depends on`` header line naming ``names``."""
    return brief(*paths).replace(
        "- **Status:** draft\n", f"- **Status:** draft\n- **Depends on:** {names}\n"
    )


def grouped(*texts, max_size=3):
    """(waves, overlaps) for briefs named a, b, c, ..."""
    named = [(name, text) for name, text in zip("abcdef", texts, strict=False)]
    waves, found, _warnings, problems = pp.plan(named, max_size)
    assert problems == []
    return waves, found


def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


# --- paths ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("span", "path"),
    [
        ("CLAUDE.md", "CLAUDE.md"),
        (".gitignore", ".gitignore"),
        ("smoke/", "smoke/"),
        ("plugin/a.py:12-20", "plugin/a.py"),
        ("tests/x.py::test_a", "tests/x.py"),
        ("./CLAUDE.md", "CLAUDE.md"),
        ("0001", None),
        ("0.8.0", None),
        ("origin/main", None),
        ("docs/<slug>.md", None),
        ("a b.py", None),
        ("--max", None),
        ("~/x.md", None),
        ("https://x.io/a.md", None),
        ("$HOME/a.md", None),
        ("*.py", None),
    ],
)
def test_as_path(span, path):
    assert pp.as_path(span) == path


def test_paths_anywhere_outside_out_sections():
    text = (
        "# T\n\n- **Status:** draft\n\nTouches `a/one.py` and `b/`.\n\n"
        "## Design\n\n- `c.md`: edited.\n"
    )
    assert pp.brief_paths(text) == {"a/one.py", "b/", "c.md"}


@pytest.mark.parametrize(
    "heading", ["## Out of scope", "## Non-goals", "### Not in scope", "## Out"]
)
def test_out_section_paths_are_ignored(heading):
    text = (
        f"# T\n\n## Scope\n\n- `a.py`\n\n{heading}\n\n- `b.py`\n\n## Next\n\n- `c.py`\n"
    )
    assert pp.brief_paths(text) == {"a.py", "c.py"}


def test_out_label_skips_until_the_next_heading():
    text = (
        "# T\n\n## Scope\n\n**In:**\n\n- `a.py`\n\n**Out:**\n\n- `b.py`\n"
        "- more `c.py`\n\n## Design\n\n- `d.py`\n"
    )
    assert pp.brief_paths(text) == {"a.py", "d.py"}


def test_out_label_as_a_bullet_and_with_suffix():
    text = "# T\n\n## Scope\n\n- `a.py`\n- **Out (later):** `b.py`\n- `c.py`\n"
    assert pp.brief_paths(text) == {"a.py"}


def test_paths_in_code_fences_are_ignored():
    text = (
        "# T\n\n- `a.py`\n\n```text\n`b.py`\n## Out\n```\n\n- `c.py`\n"
        "~~~\n`d.py`\n~~~\n"
    )
    assert pp.brief_paths(text) == {"a.py", "c.py"}


def test_spec_index_is_ignored():
    assert pp.brief_paths("- `docs/superpowers/README.md`\n") == set()


def test_crlf_brief_gives_the_same_paths():
    text = brief("x/a.py", "y/", out=["z.py"])
    assert pp.brief_paths(text.replace("\n", "\r\n")) == pp.brief_paths(text)


# --- waves and overlaps --------------------------------------------------


def test_disjoint_briefs_share_a_wave():
    assert grouped(brief("x/a.py"), brief("x/b.py")) == ([["a", "b"]], [])


def test_shared_path_splits_and_is_listed():
    waves, found = grouped(brief("x/a.py"), brief("x/a.py"))
    assert waves == [["a"], ["b"]]
    assert found == [["a", "b", ["x/a.py"]]]


def test_folder_holding_a_file_overlaps():
    waves, found = grouped(brief("src/"), brief("src/x.py"))
    assert waves == [["a"], ["b"]]
    assert found == [["a", "b", ["src/"]]]


def test_line_suffix_still_overlaps():
    assert grouped(brief("a.py:1-5"), brief("a.py"))[0] == [["a"], ["b"]]


def test_shared_root_file_splits():
    assert grouped(brief("CLAUDE.md"), brief("CLAUDE.md"))[0] == [["a"], ["b"]]


def test_leading_dot_slash_is_normalised():
    assert grouped(brief("./CLAUDE.md"), brief("CLAUDE.md"))[0] == [["a"], ["b"]]


def test_spec_index_alone_never_splits():
    index = "docs/superpowers/README.md"
    assert grouped(brief(index), brief(index)) == ([["a", "b"]], [])


def test_same_numbered_adr_files_split():
    first = brief("knowledge/decisions/0019-one.md")
    second = brief("knowledge/decisions/0019-two.md")
    waves, found = grouped(first, second)
    assert waves == [["a"], ["b"]]
    assert found == [["a", "b", ["knowledge/decisions/0019-one.md"]]]


def test_different_adr_numbers_do_not_split():
    first = brief("knowledge/decisions/0019-one.md")
    second = brief("knowledge/decisions/0020-two.md")
    assert grouped(first, second)[0] == [["a", "b"]]


def test_paths_after_out_are_ignored():
    texts = (brief("x/a.py"), brief("x/b.py", out=["x/a.py"]))
    assert grouped(*texts)[0] == [["a", "b"]]


def test_path_only_in_a_fence_does_not_overlap():
    second = brief("x/b.py") + "\n```\n`x/a.py`\n```\n"
    assert grouped(brief("x/a.py"), second)[0] == [["a", "b"]]


def test_max_caps_a_wave():
    texts = [brief(f"x/{n}.py") for n in "abcd"]
    assert grouped(*texts)[0] == [["a", "b", "c"], ["d"]]
    assert grouped(*texts, max_size=2)[0] == [["a", "b"], ["c", "d"]]
    assert grouped(*texts, max_size=1)[0] == [["a"], ["b"], ["c"], ["d"]]


def test_brief_without_paths_overlaps_nothing_and_warns():
    named = [("a", "# S\n\nNo paths.\n"), ("b", brief("x/a.py"))]
    waves, found, warnings, problems = pp.plan(named, 3)
    assert waves == [["a", "b"]] and found == [] and problems == []
    assert warnings == ["a names no paths, so it overlaps nothing"]


def test_overlaps_are_ordered_and_sorted():
    texts = (brief("x/b.py", "x/a.py"), brief("x/a.py", "x/b.py"), brief("x/a.py"))
    waves, found = grouped(*texts)
    assert waves == [["a"], ["b"], ["c"]]
    assert found == [
        ["a", "b", ["x/a.py", "x/b.py"]],
        ["a", "c", ["x/a.py"]],
        ["b", "c", ["x/a.py"]],
    ]


# --- Depends on ----------------------------------------------------------


def test_depends_on_header_forces_a_later_wave():
    named = [
        ("docs/s/2026-01-01-base-design.md", brief("x/a.py")),
        ("docs/s/2026-01-01-top-design.md", depends("`2026-01-01-base-design.md`")),
        ("docs/s/2026-01-01-free-design.md", brief("x/c.py")),
    ]
    waves, found, _warnings, problems = pp.plan(named, 3)
    assert waves == [
        ["docs/s/2026-01-01-base-design.md", "docs/s/2026-01-01-free-design.md"],
        ["docs/s/2026-01-01-top-design.md"],
    ]
    assert found == [] and problems == []


def test_depends_on_matches_without_md_and_ignores_unknown_and_none():
    named = [
        ("a/base.md", brief("x/a.py")),
        ("a/top.md", depends("base, gone-design.md", "x/t.py")),
        ("a/other.md", depends("none", "x/o.py")),
    ]
    waves, _found, warnings, problems = pp.plan(named, 3)
    assert waves == [["a/base.md", "a/other.md"], ["a/top.md"]]
    assert problems == []
    assert warnings == [
        "a/top.md depends on gone-design, which is not in this batch; ignored"
    ]


def test_depends_names_parses_the_header_only():
    assert pp.depends_names(depends("`one.md`, `two`")) == ["one", "two"]
    assert pp.depends_names(depends("none")) == []
    late = brief("x/a.py") + "\n## Later\n\n- **Depends on:** `base.md`\n"
    assert pp.depends_names(late) == []


def test_depends_on_a_later_brief_is_a_problem():
    named = [("a/top.md", depends("`base.md`")), ("a/base.md", brief("x/a.py"))]
    problems = pp.plan(named, 3)[3]
    assert problems == ["a/top.md depends on a/base.md, which is listed after it"]


def test_depends_on_in_a_fence_is_ignored():
    text = brief("x/b.py") + "\n```\n- **Depends on:** `base.md`\n```\n"
    named = [("a/base.md", brief("x/a.py")), ("a/top.md", text)]
    assert pp.plan(named, 3)[0] == [["a/base.md", "a/top.md"]]


# --- command line --------------------------------------------------------


def test_cli_prints_json_with_names_as_given(tmp_path):
    first = write(tmp_path, "one.md", brief("x/a.py"))
    second = write(tmp_path, "two.md", brief("x/a.py"))
    result = run_script(SCRIPT, str(first), str(second))
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {
        "waves": [[str(first)], [str(second)]],
        "overlaps": [[str(first), str(second), ["x/a.py"]]],
    }


def test_cli_fixture_briefs():
    names = [str(FIXTURES / f"{n}.md") for n in "abc"]
    result = run_script(SCRIPT, *names)
    assert result.returncode == 0, result.stderr
    shared = "plugin/skills/parallel/scripts/parallel-plan.py"
    assert json.loads(result.stdout) == {
        "waves": [[names[0], names[1]], [names[2]]],
        "overlaps": [[names[0], names[2], [shared]]],
    }


def test_cli_max(tmp_path):
    paths = [str(write(tmp_path, f"{n}.md", brief(f"x/{n}.py"))) for n in "abc"]
    result = run_script(SCRIPT, *paths, "--max", "2")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["waves"] == [paths[:2], paths[2:]]


def test_cli_depends_on_a_later_brief_exits_one(tmp_path):
    top = write(tmp_path, "top.md", depends("`base.md`"))
    base = write(tmp_path, "base.md", brief("x/a.py"))
    result = run_script(SCRIPT, str(top), str(base))
    assert result.returncode == 1
    assert "listed after it" in result.stderr
    assert result.stdout == ""


def test_cli_warns_on_a_depends_name_outside_the_batch(tmp_path):
    top = write(tmp_path, "top.md", depends("`foo`", "x/a.py"))
    result = run_script(SCRIPT, str(top))
    assert result.returncode == 0
    assert "warning: " in result.stderr
    assert "depends on foo, which is not in this batch" in result.stderr


def test_cli_warns_on_a_brief_without_paths(tmp_path):
    empty = write(tmp_path, "empty.md", "# E\n\nNo paths.\n")
    full = write(tmp_path, "full.md", brief("x/a.py"))
    result = run_script(SCRIPT, str(empty), str(full))
    assert result.returncode == 0
    assert "names no paths" in result.stderr and str(empty) in result.stderr


def test_cli_unreadable_file_exits_two(tmp_path):
    missing = run_script(SCRIPT, str(tmp_path / "no.md"))
    assert missing.returncode == 2
    assert "cannot read" in missing.stderr
    bad = tmp_path / "bad.md"
    bad.write_bytes(b"\xff\xfe\x00bad")
    assert run_script(SCRIPT, str(bad)).returncode == 2


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["{brief}", "--max", "0"],
        ["{brief}", "--max", "x"],
        ["{brief}", "--nope"],
        # The old subcommand is now read as a brief file that does not exist.
        ["waves", "{brief}"],
    ],
)
def test_cli_bad_usage_exits_two(tmp_path, args):
    path = write(tmp_path, "one.md", brief("x/a.py"))
    argv = [arg.format(brief=path) for arg in args]
    assert run_script(SCRIPT, *argv).returncode == 2


@pytest.mark.parametrize(
    "text",
    [
        "## Design\n- **Output:** `out.json`\n- `a.py`\n",
        "## Rolling out\n- `a.py`\n",
        "## Outcome\n- `a.py`\n",
    ],
)
def test_words_starting_with_out_do_not_skip_paths(text):
    assert "a.py" in pp.brief_paths(text)
