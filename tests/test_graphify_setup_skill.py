"""Structure tests for the graphify-setup skill: its privacy defaults."""

from __future__ import annotations

import re

from helpers import PLUGIN

SKILL = PLUGIN / "skills" / "graphify-setup" / "SKILL.md"
GLOBAL_INSTALL = re.compile(r"graphify install(?! --project)")


def text():
    return SKILL.read_text(encoding="utf-8")


def frontmatter(body):
    assert body.startswith("---\n")
    out = {}
    for line in body.split("---", 2)[1].strip().splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def test_frontmatter():
    front = frontmatter(text())
    assert front["name"] == "graphify-setup"
    description = front["description"]
    assert description.startswith("Use when")
    assert description.startswith(
        "Use when the user asks to set up, add or try Graphify"
    )
    assert len(description) <= 1024


def test_body_names_the_privacy_defaults():
    body = text()
    for phrase in (
        "graphifyy",
        "info/exclude",
        "git hash-object",
        "--project",
        "--code-only",
        "GRAPHIFY_BACKEND=none",
    ):
        assert phrase in body, phrase


def test_hosted_mcp_is_never_set_up():
    lines = [line for line in text().splitlines() if "api.graphify.com" in line]
    assert lines
    for line in lines:
        assert "does not set up" in line, line


def test_global_install_only_with_ask_or_yes():
    for line in text().splitlines():
        if GLOBAL_INSTALL.search(line):
            lowered = line.lower()
            assert "ask" in lowered or "yes" in lowered, line
