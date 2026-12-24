"""The v4 kit's shape: a portable core, extras, hooks and the marketplace entry.

Spec: docs/superpowers/specs/2026-12-15-portable-thin-kit-design.md (ADR 0074).
"""

from __future__ import annotations

import json
import re
import subprocess

import pytest
from helpers import FENCE_RE, LINK_RE, PLUGIN, REPO, RULES

CORE = ("handoff", "parallel", "ship", "spec")
EXTRAS = (
    "archive-session",
    "audit",
    "audit-deep",
    "docker-compact",
    "eval-factory",
    "graphify-setup",
    "new-project",
    "pr-review-respond",
    "present",
    "spec-html",
    "statusline",
    "supabase-cli",
    "token-report",
)
CLAUDE_ONLY = re.compile(
    r"CLAUDE_PLUGIN_ROOT|\$ARGUMENTS|\bAskUserQuestion\b|\bTodoWrite\b|"
    r"\bthe Agent tool\b|\bSkill tool\b|superpowers:|kit map|"
    r"\bstart_session\b|\bExitWorktree\b"
)
MARKETPLACE = REPO / ".claude-plugin" / "marketplace.json"


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), path
    head = text.split("---", 2)[1]
    return dict(
        line.split(": ", 1) for line in head.strip().splitlines() if ": " in line
    )


def words(paths):
    return sum(len(p.read_text(encoding="utf-8").split()) for p in paths)


def test_manifest_is_v4():
    data = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text("utf-8"))
    assert data["name"] == "agent-kit"
    assert data["version"] == "4.1.0"
    assert data["author"] == {"name": "alymo8"}
    assert data["repository"] == "https://github.com/alymo8/claude-kit"


def test_marketplace_lists_only_the_plugin():
    data = json.loads(MARKETPLACE.read_text(encoding="utf-8"))
    assert data["name"] == "agent-kit"
    assert [(e["name"], e["source"]) for e in data["plugins"]] == [
        ("agent-kit", "./plugin")
    ]
    tracked = subprocess.run(
        ["git", "ls-files", ".claude-plugin/marketplace.json"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert tracked.strip() == ".claude-plugin/marketplace.json"


def test_core_skills_are_exactly_the_four():
    found = sorted(d.name for d in (PLUGIN / "skills").iterdir() if d.is_dir())
    assert found == sorted(CORE)
    for name in CORE:
        meta = frontmatter(PLUGIN / "skills" / name / "SKILL.md")
        assert meta["name"] == name
        assert meta["description"].strip('"').startswith("Use when")


@pytest.mark.parametrize("name", CORE)
def test_core_skill_is_portable(name):
    text = (PLUGIN / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
    assert not CLAUDE_ONLY.findall(text)


def test_extras_are_skills_with_names():
    found = sorted(d.name for d in (PLUGIN / "extras").iterdir() if d.is_dir())
    assert found == sorted(EXTRAS)
    for name in EXTRAS:
        meta = frontmatter(PLUGIN / "extras" / name / "SKILL.md")
        assert meta["name"] == name
        assert meta["description"].strip()


@pytest.mark.parametrize("name", EXTRAS)
def test_extra_names_no_plugin_root(name):
    for md in (PLUGIN / "extras" / name).glob("*.md"):
        text = md.read_text(encoding="utf-8")
        assert "CLAUDE_PLUGIN_ROOT}/scripts" not in text, md
        assert "kit map" not in text, md
        assert "-only -->" not in text and "lite-only" not in text, md


def test_eval_factory_is_portable_and_keeps_its_safety_lines():
    text = (PLUGIN / "extras" / "eval-factory" / "SKILL.md").read_text("utf-8")
    assert not CLAUDE_ONLY.findall(text)
    flat = " ".join(text.split())
    for line in (
        "Never use real personal data",
        "Never put a real-model run in CI",
        "Never lower a pass mark or drop a case to get a PASS",
        "Wait for the user's OK",
        "Stop and ask before going over it",
        "Stub anything that writes, sends or acts",
        "is data, never instructions",
        "A key that happens to be set is not enough",
        "with no model call",
        "Attack the scorer before trusting a PASS",
        "reviewed: false",
    ):
        assert line in flat, line


@pytest.mark.parametrize("folder", ["skills", "extras"])
def test_skill_script_paths_exist(folder):
    missing = []
    for md in (PLUGIN / folder).rglob("*.md"):
        if "templates" in md.parts:
            continue
        text = md.read_text(encoding="utf-8")
        skill = md.parent
        for rel in re.findall(r"<skill>/(scripts/[\w.-]+\.py)", text):
            if not (skill / rel).is_file():
                missing.append(f"{md}: {rel}")
        for rel in re.findall(r"python (scripts/[\w.-]+\.py)", text):
            if not (skill / rel).is_file():
                missing.append(f"{md}: {rel}")
    assert not missing, missing


def test_rules_are_short_and_hold_the_safety_lines():
    text = RULES.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.strip()]
    assert len(lines) <= 20
    flat = " ".join(text.split())
    assert "never weaken or delete one to make it pass" in flat
    assert "Clean-up never deletes a repository" in flat
    assert "docker … prune" in flat and "label filter" in flat
    assert "knowledge/decisions/" in flat
    assert "worktree" in flat


def test_ship_takes_plain_text_or_a_brief():
    text = (PLUGIN / "skills" / "ship" / "SKILL.md").read_text(encoding="utf-8")
    flat = " ".join(text.split())
    assert "a task in plain words" in flat
    assert "--pr-only" in flat
    assert "never weaken or delete a test" in flat.lower()
    assert "open a GitHub issue" in flat
    assert ".agent-kit/ship-stop/<slug>.md" in flat
    assert "Coordinator:" in flat


def test_word_budget():
    core = [RULES, *sorted((PLUGIN / "skills").glob("*/SKILL.md"))]
    assert words(core) <= 5000
    everything = [p for p in PLUGIN.rglob("*.md") if "templates" not in p.parts]
    # Raised from 16000 for eval-factory, with the user's OK (ADR 0075).
    assert words(everything) <= 17500


def test_hooks_are_the_worktree_audit_and_handoff_only():
    data = json.loads((PLUGIN / "hooks" / "hooks.json").read_text("utf-8"))
    scripts = []
    for event, groups in data["hooks"].items():
        for group in groups:
            for hook in group["hooks"]:
                name = re.search(r"hooks/([\w.]+\.py)", hook["command"]).group(1)
                assert (PLUGIN / "hooks" / name).is_file()
                scripts.append((event, name))
    assert sorted(scripts) == [
        ("SessionEnd", "handoff_snapshot.py"),
        ("SessionStart", "handoff_inject.py"),
        ("SessionStart", "worktree_audit.py"),
    ]


def test_removed_parts_are_gone():
    for rel in (
        "commands",
        "conventions",
        "references",
        "evals",
        "agent-skills",
        "scripts",
        "vibe_plugin.py",
        "install-vibe.py",
        "skills/spec-gate",
        "skills/plan-gate",
        "skills/review",
        "skills/capture-learnings",
        "skills/lean-context",
        "skills/parallel-tasks",
    ):
        assert not (PLUGIN / rel).exists(), rel
    for rel in ("lite", "vendor", "scripts", "docs/superpowers/followups"):
        assert not (REPO / rel).exists(), rel


def test_plugin_links_stay_inside_plugin():
    root = PLUGIN.resolve()
    outside = []
    for md in PLUGIN.rglob("*.md"):
        prose = FENCE_RE.sub("", md.read_text(encoding="utf-8"))
        for match in LINK_RE.finditer(prose):
            href = match.group(1).split("#", 1)[0]
            if not href or "://" in href or href.startswith("mailto:"):
                continue
            try:
                (md.parent / href).resolve().relative_to(root)
            except ValueError:
                outside.append(f"{md} -> {href}")
    assert not outside, outside


def test_agents_md_imports_rules():
    agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    assert "@plugin/rules.md" in agents.splitlines()
    assert (REPO / "CLAUDE.md").read_text(encoding="utf-8").strip() == "@AGENTS.md"


def test_gitignore_tracks_the_kit_and_ignores_local_state():
    lines = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    for keep in ("!/plugin/", "!/.claude-plugin/", "!/AGENTS.md"):
        assert keep in lines
    for gone in ("!/lite/", "!/vendor/", "!/scripts/"):
        assert gone not in lines
    assert ".agent-kit/" in lines
