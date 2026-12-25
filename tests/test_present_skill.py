"""Structure tests for the present skill and its deck checker."""

from __future__ import annotations

import re

import pytest
from helpers import PLUGIN, load_module, run_script

PRESENT = PLUGIN / "extras" / "present"
TEMPLATE = PRESENT / "template.html"
SCRIPT = PLUGIN / "extras" / "present" / "scripts" / "check-deck.py"


def frontmatter(text):
    assert text.startswith("---\n")
    out = {}
    for line in text.split("---", 2)[1].strip().splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def deck(slides: str) -> str:
    """The template with its example slides replaced by ``slides``."""
    text = TEMPLATE.read_text(encoding="utf-8")
    head, rest = text.split("<!-- SLIDES START -->", 1)
    _, tail = rest.split("<!-- SLIDES END -->", 1)
    return f"{head}<!-- SLIDES START -->\n{slides}\n<!-- SLIDES END -->{tail}"


def slide(time: str, body: str = "<h2>x</h2>") -> str:
    return f'<section class="slide" data-time="{time}">{body}</section>'


def test_frontmatter():
    front = frontmatter((PRESENT / "SKILL.md").read_text(encoding="utf-8"))
    assert front["name"] == "present"
    assert front["description"].startswith("Use when")
    assert len(front["description"]) <= 1024
    assert "disable-model-invocation" not in front
    assert front["argument-hint"]


def test_body_defines_the_contract():
    body = (PRESENT / "SKILL.md").read_text(encoding="utf-8")
    for phrase in (
        "template.html",
        "check-deck.py",
        "AskUserQuestion",
        "Planned",
        "superseded",
        "every slide",
        "data-time",
        "Out of scope",
        "readiness",
        "Unknown",
        "The ask",
        "Never invent an ask",
    ):
        assert phrase in body, phrase


def test_template_is_self_contained_and_marked():
    text = TEMPLATE.read_text(encoding="utf-8")
    assert "<!-- SLIDES START -->" in text and "<!-- SLIDES END -->" in text
    assert not re.search(r"(src|href)\s*=\s*[\"']?https?:", text)
    assert "@import" not in text and "url(http" not in text


def test_template_passes_the_checker():
    checker = load_module(SCRIPT, "check_deck")
    assert checker.problems(TEMPLATE.read_text(encoding="utf-8"), minutes=10) == []


def test_checker_counts_slides_and_times():
    checker = load_module(SCRIPT, "check_deck")
    html = deck(slide("0:00") + slide("1:30") + slide("8:45"))
    assert checker.slide_times(html) == ["0:00", "1:30", "8:45"]
    assert checker.problems(html, minutes=10) == []


def test_checker_flags_missing_and_unordered_times():
    checker = load_module(SCRIPT, "check_deck")
    html = deck(slide("0:00") + '<section class="slide"><h2>x</h2></section>')
    assert any("data-time" in p for p in checker.problems(html, minutes=10))
    html = deck(slide("0:00") + slide("3:00") + slide("2:00"))
    assert any("order" in p for p in checker.problems(html, minutes=10))


def test_checker_flags_overrun_and_external_urls():
    checker = load_module(SCRIPT, "check_deck")
    html = deck(slide("0:00") + slide("10:30"))
    assert any("10" in p for p in checker.problems(html, minutes=10))
    html = deck(slide("0:00", '<img src="https://example.com/a.png">'))
    assert any("external" in p for p in checker.problems(html, minutes=10))


def test_cli_reports_problems_without_rendering(tmp_path):
    good = tmp_path / "good.html"
    good.write_text(deck(slide("0:00") + slide("2:00")), encoding="utf-8")
    result = run_script(SCRIPT, str(good), "--minutes", "10", "--no-render")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "2 slides" in result.stdout

    bad = tmp_path / "bad.html"
    bad.write_text(deck(slide("0:00") + slide("12:00")), encoding="utf-8")
    result = run_script(SCRIPT, str(bad), "--minutes", "10", "--no-render")
    assert result.returncode == 1


# --- motion -----------------------------------------------------------------


def browser() -> str | None:
    return load_module(SCRIPT, "check_deck").find_browser()


needs_browser = pytest.mark.skipif(not browser(), reason="no Chrome or Edge")


@pytest.fixture(scope="module")
def page():
    with load_module(SCRIPT, "check_deck").Browser(browser()) as opened:
        yield opened


def audit_of(page, tmp_path, slides: str) -> dict:
    checker = load_module(SCRIPT, "check_deck")
    path = tmp_path / "deck.html"
    path.write_text(deck(slides), encoding="utf-8")
    found = checker.audit(path, page)
    assert found is not None, "the deck wrote no audit"
    return found


def test_body_covers_motion_and_presenting():
    body = (PRESENT / "SKILL.md").read_text(encoding="utf-8")
    for phrase in ("data-step", "data-morph", 'class="notes"', "theme", "Presenter"):
        assert phrase in body, phrase


def test_template_respects_reduced_motion_and_prints():
    text = TEMPLATE.read_text(encoding="utf-8")
    assert "prefers-reduced-motion" in text
    assert "@media print" in text


def luminance(colour: str) -> float:
    parts = [int(colour[n : n + 2], 16) / 255 for n in (1, 3, 5)]
    r, g, b = (
        p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts
    )
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_every_theme_is_readable():
    text = TEMPLATE.read_text(encoding="utf-8")
    themes = re.findall(r'\[data-theme="([\w-]+)"\]\s*\{(.*?)\}', text, re.S)
    assert len(themes) >= 4
    for name, block in themes:
        token = dict(re.findall(r"--t-([\w-]+):\s*(#[0-9a-fA-F]{6})", block))
        for role in ("ink", "muted", "accent", "accent2", "ok", "warn", "bad"):
            for surface in ("bg", "panel"):
                ratio = contrast(token[role], token[surface])
                assert ratio >= 4.5, f"{name}: {role} on {surface} is {ratio:.2f}"
        assert contrast(token["on"], token["accent"]) >= 4.5, name


@needs_browser
def test_steps_are_counted(page, tmp_path):
    slides = (
        slide("0:00")
        + slide("1:00", "<p data-step>a</p><p data-step>b</p>")
        + slide("2:00", "<ul data-steps><li>a</li><li>b</li><li>c</li></ul>")
        + slide("3:00", '<pre class="code" data-lines="1|2-3">a\nb\nc</pre>')
        + slide("4:00", '<p data-step="1">a</p><p data-step="1">b</p>')
    )
    found = audit_of(page, tmp_path, slides)
    assert found["steps"] == [0, 2, 3, 1, 1]
    assert found["problems"] == []


@needs_browser
@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ('<p style="position:absolute;top:880px;font-size:60px">low</p>', "outside"),
        (
            '<p style="position:absolute;top:300px">one one</p>'
            '<p style="position:absolute;top:304px">two two</p>',
            "overlap",
        ),
        (
            '<div class="card" style="height:9px;min-height:0"><p>a<br>b</p></div>',
            "panel",
        ),
        ('<img src="missing.png">', "image"),
        ('<i class="wire" data-from="x" data-to="y"></i>', "wire"),
        ("<script>throw new Error('boom')</script>", "boom"),
    ],
)
def test_audit_finds_layout_faults(page, tmp_path, body, expected):
    found = audit_of(page, tmp_path, slide("0:00", body))
    assert any(expected in line for line in found["problems"]), found["problems"]


@needs_browser
def test_swapped_elements_do_not_count_as_overlap(page, tmp_path):
    body = (
        '<p data-until="1" style="position:absolute;top:300px">before</p>'
        '<p data-step="1" style="position:absolute;top:300px">after</p>'
    )
    assert audit_of(page, tmp_path, slide("0:00", body))["problems"] == []


@needs_browser
def test_template_renders_clean_with_build_sheets(tmp_path):
    out = tmp_path / "shots"
    result = run_script(SCRIPT, str(TEMPLATE), "--slides", "1,2,4", "--out", str(out))
    assert result.returncode == 0, result.stdout + result.stderr
    names = {p.name for p in out.glob("*.png")}
    assert {"slide-01.png", "slide-02.png", "slide-04.png"} <= names
    assert "slide-04-builds.png" in names


LIVE = """new Promise(done => {
  const press = key => dispatchEvent(new KeyboardEvent('keydown', { key }));
  %s
})"""


def go_live(page, tmp_path, slides: str) -> None:
    path = tmp_path / "live.html"
    path.write_text(deck(slides), encoding="utf-8")
    page.call(
        "Emulation.setEmulatedMedia",
        features=[{"name": "prefers-reduced-motion", "value": "no-preference"}],
    )
    page.open(path.resolve().as_uri())


@needs_browser
def test_motion_ends_in_the_resting_state(page, tmp_path):
    go_live(
        page,
        tmp_path,
        slide("0:00", '<h1 data-in="words">Two words</h1>')
        + slide("1:00", '<b data-count>1,240</b><p data-step data-in="left">x</p>'),
    )
    seen = page.run(
        LIVE
        % """press('ArrowRight');
        setTimeout(() => {
          const mid = document.querySelector('b').textContent;
          press('ArrowRight');  // an early click completes what is moving
          setTimeout(() => {
            const p = document.querySelector('p');
            done([mid, document.querySelector('b').textContent, location.hash,
                  getComputedStyle(p).visibility, getComputedStyle(p).opacity]);
          }, 1500);
        }, 700);"""
    )
    assert seen[0] != "1,240", "the number did not count"
    assert seen[1:] == ["1,240", "#2.1", "visible", "1"]


@needs_browser
def test_fast_clicks_land_on_the_right_slide(page, tmp_path):
    go_live(page, tmp_path, "".join(slide(f"{n}:00") for n in range(9)))
    seen = page.run(
        LIVE
        % """for (let k = 0; k < 6; k++) press('PageDown');
        press('PageUp');
        setTimeout(() => done([location.hash,
          document.querySelectorAll('.slide.active').length]), 1500);"""
    )
    assert seen == ["#6", 1]


@needs_browser
def test_going_back_shows_the_finished_slide(page, tmp_path):
    steps = "<p data-step>a</p><p data-step>b</p>"
    go_live(page, tmp_path, slide("0:00", steps) + slide("1:00"))
    seen = page.run(
        LIVE
        % """for (let k = 0; k < 3; k++) press('ArrowRight');
        setTimeout(() => { press('ArrowLeft');
          setTimeout(() => done([location.hash,
            document.querySelectorAll('.slide.active .off').length]), 1200);
        }, 1200);"""
    )
    assert seen == ["#1.2", 0]


@needs_browser
def test_leaving_elements_fade_out(page, tmp_path):
    go_live(page, tmp_path, slide("0:00", '<p data-until="1">old</p>'))
    seen = page.run(
        LIVE
        % """press('ArrowRight');
        const look = () => getComputedStyle(document.querySelector('p')).visibility;
        setTimeout(() => {
          const early = look();
          setTimeout(() => done([early, look()]), 1200);
        }, 80);"""
    )
    assert seen == ["visible", "hidden"]
