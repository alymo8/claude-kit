"""Two or three working versions of a UI change on one page (ADR 0083)."""

from __future__ import annotations

import json
import re

import pytest
from helpers import PLUGIN, run_script
from test_evidence import SCRIPT, png

SHIP = PLUGIN / "skills" / "ship"


def flat(path):
    return " ".join(path.read_text(encoding="utf-8").split())


def version(name, **changes):
    return {
        "name": name,
        "title": f"Idea {name}",
        "tradeoff": f"Trade-off of {name}",
        "ref": f"versions/x-{name.lower()} {name * 7}",
        **changes,
    }


def build(tmp_path, names="AB", drop=(), **changes):
    """A page of today's screen and one capture per version."""
    png(tmp_path / "today.png", 40, 30)
    item = {"caption": "Look at the filters", "before": "today.png"}
    for n, name in enumerate(names):
        png(tmp_path / f"{name}.png", 40, 30, shade=10 + n)
        item[name] = f"{name}.png"
    data = {
        "title": "Three ways to filter",
        "summary": "Each one filters the same list.",
        "before_ref": "origin/main 1111111",
        "versions": [version(name) for name in names],
        "recommend": {"version": "B", "why": "Fewest clicks"},
        "items": [item],
        "not_checked": ["Safari"],
        **changes,
    }
    for key in drop:
        del data[key]
    manifest = tmp_path / "evidence.json"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    res = run_script(SCRIPT, str(manifest), cwd=tmp_path)
    page = tmp_path / "evidence.html"
    return res, page.read_text(encoding="utf-8") if page.exists() else None


@pytest.mark.parametrize("names", ["AB", "ABC"])
def test_today_and_every_version_share_one_page(tmp_path, names):
    res, page = build(tmp_path, names)
    assert res.returncode == 0, res.stderr
    assert page.count("data:image/png;base64,") == len(names) + 1
    captions = re.findall(r"<figcaption><b>([^<]+)</b>", page)
    assert captions == ["Today", *names]
    for name in names:
        for text in (f"Idea {name}", f"Trade-off of {name}", name * 7):
            assert text in page, text
    assert re.search(r"Recommended.*Fewest clicks", page, re.S)
    assert page.count("Recommended") == 1
    assert "Recommended" in re.search(r"<li><strong>B:.*?</li>", page, re.S)[0]
    assert re.search(r"Not checked.*Safari", page, re.S)
    assert not re.search(r"""(?:src|href)=["'](?!data:)""", page)


def test_tall_screens_share_one_row_and_wide_ones_take_two(tmp_path):
    _, page = build(tmp_path, "ABC")
    assert 'class="pair two"' in page and 'class="pair four"' not in page
    for name in ("today", "A", "B", "C"):
        png(tmp_path / f"tall-{name}.png", 30, 40, shade=ord(name[0]))
    item = {"caption": "Phone", "before": "tall-today.png"}
    item |= {name: f"tall-{name}.png" for name in "ABC"}
    _, page = build(tmp_path, "ABC", items=[item])
    assert 'class="pair four"' in page


def test_the_page_says_how_to_answer_and_what_is_deleted(tmp_path):
    _, page = build(tmp_path, "ABC")
    assert "A, B or C" in page
    assert "a mix" in page and "none" in page
    assert "deleted" in page and "none deletes them all" in page
    assert "approves merging that version as shown" in page
    _, page = build(tmp_path, "AB")
    assert "A or B" in page


def test_text_from_the_manifest_is_escaped(tmp_path):
    versions = [
        version("A", tradeoff="<b>x</b>", ref="<u>r</u>"),
        version("B", title="<i>y</i>"),
    ]
    recommend = {"version": "B", "why": "<s>w</s>"}
    res, page = build(tmp_path, versions=versions, recommend=recommend)
    assert res.returncode == 0, res.stderr
    for text in ("<b>x</b>", "<i>y</i>", "<u>r</u>", "<s>w</s>"):
        assert text not in page, text


def test_a_pr_only_page_asks_for_no_merge(tmp_path):
    res, page = build(tmp_path, pr_only=True)
    assert res.returncode == 0, res.stderr
    assert "approves merging" not in page and "deleted" in page


def test_a_version_that_looks_like_today_is_named(tmp_path):
    item = {"caption": "c", "before": "today.png", "A": "today.png", "B": "B.png"}
    _, page = build(tmp_path, items=[item])
    assert "Identical to today: A." in page


def test_a_version_with_no_capture_at_all_is_refused(tmp_path):
    item = {"caption": "c", "before": "today.png", "A": "A.png", "B_missing": "x"}
    res, page = build(tmp_path, items=[item])
    assert res.returncode == 1 and page is None
    assert "version B has no capture" in res.stderr


@pytest.mark.parametrize("key", ["C", "after", "run"])
def test_a_capture_that_no_column_shows_is_refused(tmp_path, key):
    item = {"caption": "c", "before": "today.png", "A": "A.png", "B": "B.png"}
    res, page = build(tmp_path, items=[{**item, key: "A.png"}])
    assert res.returncode == 1 and page is None
    assert repr(key) in res.stderr


def test_a_recommendation_needs_versions(tmp_path):
    res, page = build(tmp_path, drop=["versions"])
    assert res.returncode == 1 and page is None
    assert "'recommend' needs 'versions'" in res.stderr


def test_a_name_that_is_not_unicode_gives_no_traceback(tmp_path):
    item = {"caption": "c", "before": "\ud83d.png", "A": "A.png", "B": "B.png"}
    res, page = build(tmp_path, items=[item])
    assert res.returncode == 1 and page is None
    assert "Traceback" not in res.stderr


@pytest.mark.parametrize("name", ["today.png", "A.png", "B.png"])
def test_every_capture_of_a_screen_has_the_same_size(tmp_path, name):
    build(tmp_path)
    (tmp_path / "evidence.html").unlink()
    png(tmp_path / "odd.png", 41, 30)
    item = {"caption": "c", "before": "today.png", "A": "A.png", "B": "B.png"}
    items = [{k: "odd.png" if v == name else v for k, v in item.items()}]
    res, page = build(tmp_path, items=items)
    assert res.returncode == 1 and page is None
    assert "40x30" in res.stderr and "41x30" in res.stderr


def test_versions_that_look_the_same_are_refused(tmp_path):
    items = [{"caption": "c", "before": "today.png", "A": "A.png", "B": "A.png"}]
    res, page = build(tmp_path, items=items)
    assert res.returncode == 1 and page is None
    assert "A and B" in res.stderr and "same" in res.stderr


def test_versions_may_share_one_screen_when_another_differs(tmp_path):
    same = {"caption": "c", "before": "today.png", "A": "A.png", "B": "A.png"}
    other = {"caption": "d", "before": "today.png", "A": "A.png", "B": "B.png"}
    res, _ = build(tmp_path, items=[same, other])
    assert res.returncode == 0, res.stderr


def test_a_version_without_a_capture_needs_its_reason(tmp_path):
    item = {"caption": "c", "before": "today.png", "A": "A.png"}
    res, page = build(tmp_path, items=[item])
    assert res.returncode == 1 and page is None
    assert "B_missing" in res.stderr
    item["B_missing"] = "This version has no such screen"
    other = {"caption": "d", "before": "today.png", "A": "A.png", "B": "B.png"}
    res, page = build(tmp_path, items=[item, other])
    assert res.returncode == 0, res.stderr
    assert "This version has no such screen" in page


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"versions": [version("A")]}, "two or three"),
        ({"versions": [version(n) for n in "ABCD"]}, "two or three"),
        ({"versions": "AB"}, "two or three"),
        ({"versions": [version("A"), "B"]}, "version 2"),
        ({"versions": [version("A"), version("C")]}, "A, B"),
        ({"versions": [version("A"), version("B", tradeoff=" ")]}, "tradeoff"),
        ({"versions": [version("A"), version("B", tradeoff="a\nb")]}, "one line"),
        ({"versions": [version("A", title=""), version("B")]}, "title"),
        ({"versions": [version("A", ref=""), version("B")]}, "ref"),
        ({"recommend": {"version": "C", "why": "x"}}, "recommend"),
        ({"recommend": {"version": "A", "why": ""}}, "recommend"),
        ({"recommend": "A"}, "recommend"),
        ({"after_ref": "feat/x 2222222"}, "after_ref"),
        ({"versions": [version("A"), version("B", tradeoff=["x"])]}, "one line"),
        ({"versions": [version("A"), version("B", ref="a\u2028b")]}, "one line"),
        ({"not_checked": []}, "not_checked"),
    ],
)
def test_an_incomplete_comparison_is_refused(tmp_path, changes, message):
    res, page = build(tmp_path, **changes)
    assert res.returncode == 1 and page is None
    assert message in res.stderr
    assert "Traceback" not in res.stderr


def test_a_missing_recommendation_is_refused(tmp_path):
    res, page = build(tmp_path, drop=["recommend"])
    assert res.returncode == 1 and page is None
    assert "recommend" in res.stderr


def test_help_shows_the_versions_manifest():
    out = run_script(SCRIPT, "--help").stdout
    for key in ('"versions"', '"tradeoff"', '"recommend"', '"A"'):
        assert key in out, key


def test_ship_reads_the_procedure_only_when_versions_are_wanted():
    ship = flat(SHIP / "SKILL.md")
    assert "`versions.md`" in ship
    head = (SHIP / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
    assert "versions of a UI change" in head


def test_versions_are_offered_rarely_and_in_one_place():
    spec = flat(PLUGIN / "skills" / "spec" / "SKILL.md")
    assert "versions" in spec and "has to see to decide" in spec
    holders = [
        p.parent.name
        for p in PLUGIN.rglob("SKILL.md")
        if re.search(r"two or three (working )?versions", flat(p))
    ]
    assert sorted(holders) == ["ship", "spec"]
    text = flat(SHIP / "versions.md")
    assert "Never for a small or already decided change" in text
    assert "costs about one more build" in text


def test_versions_are_isolated_and_held_to_the_same_checks():
    text = flat(SHIP / "versions.md")
    for part in (
        "two by default",
        "never only in colour or wording",
        "the tests every version must pass",
        "-b versions/<slug>-a feat/<slug>",
        "its own port",
        "its own copy of the data",
        "seeded the same",
        "full suite",
        "Never push",
        "same screens",
        "seed or test data",
    ):
        assert part.lower() in text.lower(), part


def test_the_question_names_the_merge_and_the_deletion():
    text = flat(SHIP / "versions.md")
    question = text[text.index("**Ask") : text.index("**Ship the pick")]
    assert "yes to merging that version as shown" in question
    assert "will be deleted" in question
    assert "a mix" in question and "none" in question
    assert "needs-user" in question
    assert "Without an answer, keep everything" in question
    assert "None deletes them all" in question
    assert "With `--pr-only`, leave out the merge sentence" in question


def test_the_pick_covers_only_what_the_user_saw():
    text = flat(SHIP / "versions.md")
    assert "show the new page and ask again" in text
    assert "A mix always needs its own yes" in text
    assert "data, permissions or money" in text
    assert "a pick under `versions.md`" in flat(SHIP / "SKILL.md")


def test_a_release_rule_never_skips_the_pick():
    text = flat(SHIP / "versions.md")
    ship_pick = text[text.index("**Ship the pick") : text.index("**Clean up")]
    assert "release rule never skips the pick or this second look" in ship_pick


def test_a_resumed_run_knows_its_own_versions():
    text = flat(SHIP / "versions.md")
    assert "List each branch, before you create it" in text
    assert "not in your list" in text
    assert "each version's commit in your list" in text
    assert "the picked branch in your list" in text
    ship = flat(SHIP / "SKILL.md")
    verify = ship[ship.index("**Verify and clean up.**") :]
    assert "`.agent-kit/versions/<slug>.md` exists" in verify


def test_the_page_behind_the_pick_is_kept():
    text = flat(SHIP / "versions.md")
    assert ".agent-kit/evidence/<slug>-versions/" in text


def test_ship_may_stop_for_the_pick():
    ship = flat(SHIP / "SKILL.md")
    stop = ship[ship.index("**Stop** only") : ship.index("Then write `.agent-kit")]
    assert "a pick" in stop
    assert "the user or the brief asks for options or versions" in ship


def test_only_this_runs_versions_are_deleted_and_after_the_merge():
    text = flat(SHIP / "versions.md")
    clean = text[text.index("**Clean up") :]
    assert "after the merge" in clean
    assert "only the branches and worktrees in your list" in clean
    assert "nothing uncommitted" in clean
    keep = clean.index("git update-ref refs/agent-kit/versions/")
    assert keep < clean.index("then delete")
    assert "git branch <name> <commit>" in clean
    assert "stop their servers" in clean
    assert ".agent-kit/versions/<slug>.md" in text


def test_the_procedure_is_portable():
    from test_kit import CLAUDE_ONLY

    assert not CLAUDE_ONLY.search((SHIP / "versions.md").read_text(encoding="utf-8"))
