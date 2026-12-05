import json
import re

import pytest
from helpers import PLUGIN

TASK_5 = pytest.mark.xfail(strict=True, reason="checks first: Task 5 removes this mark")
TASK_7 = pytest.mark.xfail(strict=True, reason="checks first: Task 7 removes this mark")


def test_plugin_manifest_is_valid():
    data = json.loads(
        (PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
    )
    assert data["name"] == "agent-kit"
    assert data["author"] == {"name": "alymo8"}
    assert data["version"]


def test_skill_and_renderer_live_under_plugin():
    assert (PLUGIN / "skills" / "supabase-cli" / "SKILL.md").exists()
    assert (PLUGIN / "scripts" / "render-spec.py").exists()


def test_hook_commands_reference_existing_scripts():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    commands = [
        h["command"]
        for groups in hooks["hooks"].values()
        for group in groups
        for h in group["hooks"]
    ]
    assert commands
    for command in commands:
        match = re.search(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\"]+)", command)
        assert match, command
        assert (PLUGIN / match.group(1)).exists(), command


def test_commands_exist_with_frontmatter():
    expected = {
        "new-project": "scripts/scaffold.py",
        "adopt-conventions": "scripts/scaffold.py",
        "handoff": "scripts/handoff.py",
        "ship": None,
        "ship-many": "scripts/parallel-plan.py",
        "ship-fast": "scripts/scaffold.py",
        "spec-html": "scripts/open-spec.py",
        "docker-compact": "scripts/docker-disk.py",
        "statusline": "scripts/install-statusline.py",
    }
    for name, script in expected.items():
        text = (PLUGIN / "commands" / f"{name}.md").read_text(encoding="utf-8")
        assert text.startswith("---\n"), name
        assert "description:" in text.split("---", 2)[1], name
        if script:
            assert script in text, name


def test_hooks_json_registers_session_hygiene_hooks():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    events = hooks["hooks"]
    assert any(
        "handoff_snapshot.py" in h["command"]
        for g in events["SessionEnd"]
        for h in g["hooks"]
    )
    starts = [g for g in events["SessionStart"] if g.get("matcher") == "startup|clear"]
    assert starts and "handoff_inject.py" in starts[0]["hooks"][0]["command"]
    assert any(
        "context_nudge.py" in h["command"]
        for g in events["UserPromptSubmit"]
        for h in g["hooks"]
    )


def test_lean_context_skill_exists_and_is_short():
    skill_path = PLUGIN / "skills" / "lean-context" / "SKILL.md"
    text = skill_path.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    front = text.split("---", 2)[1]
    assert "name: lean-context" in front
    assert "description:" in front
    assert len(text.splitlines()) <= 60


def test_plugin_version_bumped():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert re.fullmatch(r"\d+\.\d+\.\d+", data["version"])
    assert data["version"] != "0.5.0"
    assert "handoff" in data["description"]
    assert "/ship" in data["description"]
    assert "jev" not in data["description"]
    assert "audit-deep" in data["description"]


def test_no_jev_hook_registered():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    commands = [
        h["command"] for g in hooks["hooks"]["UserPromptSubmit"] for h in g["hooks"]
    ]
    assert not any("jev" in c for c in commands)
    assert any("context_nudge.py" in c for c in commands)


def test_session_end_hook_has_timeout_above_default_budget():
    # SessionEnd hooks share a 1.5 s budget unless a per-hook timeout raises it;
    # the snapshot measured ~1.2-1.5 s, so without this it is killed silently.
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    snapshot = [
        h
        for g in hooks["hooks"]["SessionEnd"]
        for h in g["hooks"]
        if "handoff_snapshot.py" in h["command"]
    ]
    assert snapshot and snapshot[0].get("timeout", 0) >= 20


def test_stop_hook_regenerates_spec_index():
    # Edits made through Bash never reach the PostToolUse Write|Edit matcher.
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    commands = [h["command"] for g in hooks["hooks"]["Stop"] for h in g["hooks"]]
    assert commands == ['python "${CLAUDE_PLUGIN_ROOT}/scripts/spec-index.py"']
    assert not any("CLAUDE_PROJECT_DIR" in c for c in commands)


def test_side_effecting_commands_are_user_only():
    user_only = {
        "ship",
        "ship-many",
        "ship-fast",
        "new-project",
        "adopt-conventions",
        "spec-html",
        "docker-compact",
        "statusline",
    }
    for name in user_only | {"handoff"}:
        text = (PLUGIN / "commands" / f"{name}.md").read_text(encoding="utf-8")
        frontmatter = text.split("---", 2)[1]
        flagged = "disable-model-invocation: true" in frontmatter
        assert flagged == (name in user_only), name


def test_handoff_command_has_focus_skills_and_redaction():
    text = (PLUGIN / "commands" / "handoff.md").read_text(encoding="utf-8")
    assert "argument-hint:" in text.split("---", 2)[1]
    assert "$ARGUMENTS" in text
    assert "## Suggested skills" in text
    assert text.index("## Commands that work") < text.index("## Suggested skills")
    assert text.index("## Suggested skills") < text.index("## Open questions")
    assert "Never write secrets" in text
    assert "commit or" in text and "diff" in text


def test_grill_and_teach_are_gone():
    # ADR 0063: mattpocock/skills provides grilling and teach.
    assert not (PLUGIN / "skills" / "grill").exists()
    assert not (PLUGIN / "skills" / "teach").exists()
    assert not (PLUGIN / "hooks" / "grill_inject.py").exists()
    hooks = (PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8")
    assert "grill" not in hooks
    data = json.loads(
        (PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
    )
    assert "grill" not in data["description"]
    assert "teach" not in data["description"]
    version = tuple(int(part) for part in data["version"].split("."))
    assert version >= (2, 0, 0)


def test_description_mentions_ship_fast():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "/ship-fast" in data["description"]
    version = tuple(int(part) for part in data["version"].split("."))
    assert version >= (0, 15, 0)


def test_description_mentions_present():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "/present" in data["description"]
    version = tuple(int(part) for part in data["version"].split("."))
    assert version >= (0, 17, 0)


def test_description_mentions_pr_review_respond():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "pr-review-respond" in data["description"]


@TASK_7
def test_version_is_2_2_0():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert data["version"] == "2.2.0"


def test_description_names_graphify_setup():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "graphify-setup" in data["description"]


def test_homepage_repository_and_keywords():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert data["homepage"] == "https://github.com/alymo8/claude-kit"
    assert data["repository"] == "https://github.com/alymo8/claude-kit"
    assert data["keywords"] == [
        "spec-driven",
        "workflow",
        "specs",
        "code-review",
        "git-worktrees",
        "conventions",
    ]


def test_description_mentions_review():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "review skill" in data["description"]
    assert "frozen-file check" in data["description"]


def test_description_mentions_cross_platform_installer():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "cross-platform installer" in data["description"]
    assert "workspace rules" in data["description"]


def test_description_mentions_kit_map():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "kit map" in data["description"]


def test_description_mentions_docker_compact():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "/docker-compact" in data["description"]


def test_description_omits_vault():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    description = data["description"].lower()
    for word in ("vault", "ingest", "task-prompt"):
        assert word not in description, word


def test_description_mentions_duplicate_intent():
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "duplicate-intent pass" in data["description"]
    assert "function-catalog.py" in data["description"]


def test_statusline_command_has_no_wrapper():
    assert not (PLUGIN / "agent-skills" / "statusline").exists()
    plugin_json = PLUGIN / ".claude-plugin" / "plugin.json"
    data = json.loads(plugin_json.read_text(encoding="utf-8"))
    assert "/statusline" in data["description"]


def test_argument_hints_are_quoted_strings():
    # Unquoted [..] parses as a YAML list; the directory validator flags it.
    for md in [*PLUGIN.glob("commands/*.md"), *PLUGIN.glob("skills/*/SKILL.md")]:
        front = md.read_text(encoding="utf-8").split("---", 2)[1]
        for line in front.splitlines():
            if line.startswith("argument-hint:"):
                value = line.split(":", 1)[1].strip()
                assert value.startswith('"') and value.endswith('"'), md


def test_follow_ups_command_runs_the_ledger_script():
    text = (PLUGIN / "commands" / "follow-ups.md").read_text(encoding="utf-8")
    front = text.split("---", 2)[1]
    assert "description:" in front
    assert "disable-model-invocation: true" in front
    assert "scripts/followups.py" in text
    assert "references/followups.md" in text
    for answer in ("keep", "fix forward", "simplify"):
        assert answer in text, answer


@TASK_5
def test_parallel_command_is_user_only_and_names_its_parts():
    text = (PLUGIN / "commands" / "parallel.md").read_text(encoding="utf-8")
    front = text.split("---", 2)[1]
    assert "description:" in front
    assert "disable-model-invocation: true" in front
    hint = next(x for x in front.splitlines() if x.startswith("argument-hint:"))
    assert "continue" in hint and "checks:" in hint
    flat = " ".join(text.split())
    for part in (
        "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS",
        "CLAUDE_CODE_ENABLE_TODO_TOOLS",
        ".worktrees/goal",
        "origin/main",
        "agent-kit:spec-gate",
        "agent-kit:plan-gate",
        "${CLAUDE_PLUGIN_ROOT}/references/parallel-questions.md",
        "${CLAUDE_PLUGIN_ROOT}/templates/coordination/",
        "${CLAUDE_PLUGIN_ROOT}/templates/agents/lane-worker.md",
        ".claude/agents/lane-worker.md",
        ".git/info/exclude",
        "teammate_name",
        "merge --no-ff",
        "merges.txt",
        "--first-parent --merges",
        "token-report.py",
        "--parallel",
        "Waiting on you",
        "/parallel continue",
        "Coordinating sessions",
        "steps 5 to 11",
        "/agent-kit:ship",
        "docs/coordination/archive/",
    ):
        assert part in flat, part
