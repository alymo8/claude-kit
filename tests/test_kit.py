"""The v4 kit's shape: a portable core, extras, hooks and the marketplace entry.

Spec: docs/superpowers/specs/2026-12-15-portable-thin-kit-design.md (ADR 0074).
"""

from __future__ import annotations

import json
import re
import subprocess

import pytest
from helpers import FENCE_RE, LINK_RE, PLUGIN, REPO, RULES

CORE = ("coordinate", "handoff", "parallel", "ship", "spec")
EXTRAS = (
    "audit",
    "audit-deep",
    "docker-compact",
    "due-checks",
    "eval-factory",
    "graphify-setup",
    "learn-corrections",
    "new-project",
    "pr-review-respond",
    "present",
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
    assert data["version"] == "4.12.0"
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


def test_core_skills_are_exactly_the_five():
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


def skill_text(name):
    path = PLUGIN / "skills" / name / "SKILL.md"
    return " ".join(path.read_text(encoding="utf-8").split())


def test_rules_approve_ship_and_name_the_chain():
    flat = " ".join(RULES.read_text(encoding="utf-8").split())
    assert "approves the whole `ship` flow" in flat
    assert "user's own repos" in flat
    assert "the `Coordinator:` in your prompt, else the session that started" in flat
    assert "else an open `Coordinator: <repo>`" in flat
    assert "then the manager, then the user" in flat
    assert "irreversible" in flat


def test_ship_can_be_started_by_a_session_and_fixes_every_finding():
    meta = frontmatter(PLUGIN / "skills" / "ship" / "SKILL.md")
    assert "disable-model-invocation" not in meta
    flat = skill_text("ship")
    assert "Fix every finding you can confirm, Minor ones included" in flat
    assert "no CI" in flat
    assert "Ready to archive" in flat
    assert "never bypass" in flat.lower()
    assert "not just none reported yet" in flat
    assert "or the repo is not the user's" in flat
    assert "irreversible that the task does not name" in flat
    assert "not the headless runner" in flat


def test_coordinate_holds_both_roles_and_their_limits():
    flat = skill_text("coordinate")
    for part in ("`Manager`", "`Coordinator: <repo>`", "Needs you", "word for word"):
        assert part in flat, part
    assert "never a second one" in flat
    assert "is not the user's approval" in flat
    assert "Archive a session only when the user says so" in flat
    assert "`Coordinator: <how to reach it>`" in flat
    assert "the task in the user's own words" in flat
    assert "green for `--pr-only`" in flat


def test_coordinators_start_without_being_asked():
    flat = skill_text("coordinate")
    assert "The user never has to ask for a coordinator" in flat
    assert "two or more main sessions with unfinished work" in flat
    assert "without asking" in flat and "on each user message" in flat
    assert "With no manager open" in flat
    assert "title already set, before the coding session" in flat
    assert "never on a turn another session's message started" in flat
    assert "If another open session has yours" in flat
    assert "every open session directly below you" in flat
    assert "compare the files" in flat
    assert "Release the waiting one" in flat


def test_a_session_the_user_opened_tells_its_coordinator():
    flat = skill_text("ship")
    assert "tell the repo's open `Coordinator: <repo>`" in flat
    assert "do not wait for a reply" in flat
    assert "When none is open, see Start work" in flat


def test_report_format_is_the_same_in_coordinate_and_parallel():
    status = "Status: <done | stopped | needs-user> - <one-line summary>"
    for name in ("coordinate", "parallel"):
        assert status in skill_text(name), name
        for field in ("Question", "Options", "Recommend", "Blocked meanwhile"):
            assert field in skill_text(name), (name, field)


def test_parallel_does_not_archive_unasked():
    flat = skill_text("parallel")
    assert "ready to archive" in flat
    assert "Archive a finished session child where your agent can" not in flat
    assert "approvals stay the user's" in flat
    assert "only starts when" not in flat


WAITS = "Merges that wait for the user's yes"


def test_ship_shows_evidence_before_every_merge():
    flat = skill_text("ship")
    evidence = flat.index("**Evidence.**")
    assert flat.index("**PR.**") < evidence < flat.index("**Merge.**")
    for part in (
        "from `origin/main`",
        "same screens",
        "same window size",
        "same seed data",
        "failing on `origin/main` and passing on the branch",
        "Never mock or retype",
        "never real customer or patient data or secrets",
        "private artifact",
        "two or three lines",
        "Never commit",
        "python scripts/evidence.py",
    ):
        assert part in flat, part


def test_which_merges_wait_is_said_in_one_place():
    holders = [
        p.relative_to(PLUGIN).as_posix()
        for p in PLUGIN.rglob("*.md")
        if WAITS in " ".join(p.read_text(encoding="utf-8").split())
    ]
    assert holders == ["skills/ship/SKILL.md"]
    assert skill_text("ship").count(WAITS) == 1
    rules = " ".join(RULES.read_text(encoding="utf-8").split())
    assert "`ship` shows evidence before each merge" in rules
    assert "says which merges wait" in rules


def test_only_visible_or_sensitive_merges_wait():
    # The user's decision of 2026-12-29 (ADR 0079).
    flat = skill_text("ship")
    rule = "changes that users see, or that touch data, permissions or money"
    assert f"{WAITS}:** {rule}. Every other merge goes ahead" in flat
    everywhere = " ".join(
        " ".join(p.read_text(encoding="utf-8").split()) for p in PLUGIN.rglob("*.md")
    )
    assert everywhere.count(rule) == 1
    description = frontmatter(PLUGIN / "skills" / "ship" / "SKILL.md")["description"]
    assert "without further check-ins" not in description


def test_only_the_users_own_yes_releases_a_waiting_merge():
    flat = skill_text("ship")
    assert "Only the user's own yes to this PR counts" in flat
    assert "quoted word for word" in flat
    assert "capture and ask again" in flat
    assert "or in the stop marker" in flat
    assert "the commit it shows" in flat
    assert "a merge that waits" in skill_text("parallel")
    flat = skill_text("coordinate")
    assert "decisions, a merge that waits, or a failure" in flat
    assert "Never give that yes yourself" in flat
    assert "stop marker" in skill_text("parallel")


def test_evidence_goes_up_the_chain():
    line = "Evidence: <link or file path>"
    for name in ("coordinate", "parallel", "ship"):
        assert line in skill_text(name), name
    assert "keep the evidence" in skill_text("ship")


def test_ship_step_references_point_at_the_right_steps():
    text = (PLUGIN / "skills" / "ship" / "SKILL.md").read_text(encoding="utf-8")
    steps = re.findall(r"^(\d)\. \*\*([\w ]+)\.\*\*", text, re.M)
    assert [name for _, name in steps] == [
        "Worktree",
        "Build",
        "Review",
        "PR",
        "Evidence",
        "Merge",
        "Verify and clean up",
        "Report",
    ]
    flat = " ".join(text.split())
    assert "--state merged`), go to step 7" in flat
    assert "With `--pr-only`, go to step 8" in flat
    assert "waits for the user's yes (step 6)" in flat


def test_a_visible_change_waits_for_the_release_where_the_repo_says_so():
    # The user's decision of 2026-12-29 (ADR 0080).
    flat = skill_text("ship")
    rule = flat[flat.index(WAITS) : flat.index("**Verify and clean up.**")]
    assert "only visible to users" in rule
    assert (
        "`AGENTS.md` or `CLAUDE.md` says that releases need the user's own yes" in rule
    )
    assert "unless merging alone puts it in front of them" in rule
    assert "If any of this is unclear, it waits" in rule
    assert "evidence.py --release" not in rule
    release = flat[flat.index("**Release.**") :]
    assert flat.index("**Report.**") < flat.index("**Release.**")
    for part in (
        "Only when the user or the repo's own steps start one, never as part of",
        "Ask the user once",
        "every PR merged since the last release",
        "python scripts/evidence.py --release",
        "refuses to leave one out",
        "covers the commit the page names",
        "cannot be undone needs it in this session",
        "On a no, fix forward",
    ):
        assert part in release, part
    assert "a visible change that waits for the release" in flat


def test_only_the_manager_writes_to_the_user():
    flat = skill_text("coordinate")
    manager = flat[flat.index("## Manager") : flat.index("## Limits")]
    assert "Always answer the user. Unasked, write only for" in manager
    assert "a permission prompt" in manager
    assert "a failure nobody below can fix or a finished release" in manager
    assert "one daily summary" in manager
    assert "On any other wake, end the turn without a message" in manager
    assert "With no manager open, the coordinator takes that part" in flat
    assert "with neither, the session itself does" in flat
    assert "it answers there" in flat
    coordinator = flat[flat.index("## Coordinator") : flat.index("## Manager")]
    assert "Report to the manager, never the user" in coordinator


def test_the_daily_summary_needs_no_schedule():
    flat = skill_text("coordinate")
    assert "on the first wake of a new day" in flat
    assert "if anything changed since the last one" in flat
    assert "at most ten lines" in flat
    assert "never poll" in flat


def test_an_answer_is_shared_before_the_work_starts():
    flat = skill_text("coordinate")
    assert "before starting the work" in flat
    assert "coordinator and the manager" in flat
    assert "close it everywhere it was asked" in flat
    assert "closes only in the session that waits" in flat
    assert "Before repeating a question, check with the session that owns it" in flat
    assert "is not the user's approval" in flat
    rules = " ".join(RULES.read_text(encoding="utf-8").split())
    assert "Pass the user's decisions up before acting on them" in rules


def test_parallel_does_not_message_on_every_wake():
    flat = skill_text("parallel")
    assert "When one waits or ended without merging, send the user one message" in flat
    assert "A wave ends when each child has ended, merged or not" in flat


def test_rules_close_a_task_clearly():
    """ADR 0084: a verdict, nothing lost, a link to act on."""
    text = RULES.read_text(encoding="utf-8")
    lines = [" ".join(line.split()) for line in text.split("\n- ")]
    done = next(line for line in lines if line.startswith("A feature is done"))
    assert "End a task with `Ready to archive.` or what is left and who does it" in done
    record = next(line for line in lines if line.startswith("Record lasting"))
    assert "Save parked work or research in an issue before ending" in record
    assert "(public repo: ask first, else report it)" in record
    link = "Link directly to whatever the user must open, sign in to or answer."
    assert link in lines


def ship_step(name, following):
    flat = skill_text("ship")
    return flat[flat.index(f"**{name}.**") : flat.index(f"**{following}.**")]


def test_ship_runs_the_full_suite_once_before_the_merge():
    """ADR 0085: related tests while building, one full run on what merges."""
    for step in (ship_step("Build", "Review"), ship_step("Review", "PR")):
        assert "run the related tests" in step
        assert "run the full suite, commit" not in step
        assert "run the suite, commit" not in step
    assert "unsure which: the full suite" in ship_step("Build", "Review")
    pr = ship_step("PR", "Evidence")
    assert pr.index("git merge origin/main") < pr.index("git push")
    assert "**Full run**" in pr and "once, on the commit to merge" in pr
    assert "With no CI that runs the tests" in pr
    assert "run the full suite locally" in pr
    # A moved main is a new version, so it needs its own full run.
    evidence = ship_step("Evidence", "Merge")
    assert (
        "if `HEAD` lacks `origin/main`, merge it, push and repeat the full" in evidence
    )
    assert "update as in step 5" in ship_step("Merge", "Verify and clean up")


def test_ship_skips_the_run_after_the_merge_only_for_the_same_files():
    verify = ship_step("Verify and clean up", "Report")
    assert "the merged PR's head passed the full run and" in verify
    assert "`git diff --quiet <that head> origin/main` succeeds" in verify
    # CI that only lints, or never runs on main, does not stand in for the tests.
    assert "green CI on `main` if it runs the tests there, else run the suite" in verify
    assert verify.index("git diff --quiet") < verify.index("delete `feat/<slug>`")
    assert "as in `ship` step 7, from the last merged PR" in skill_text("parallel")


def test_a_resumed_run_cannot_merge_without_the_full_run():
    assert "comment `Full run: <commit>` on the PR" in ship_step("PR", "Evidence")
    merge = ship_step("Merge", "Verify and clean up")
    gate = "Merge only a `HEAD` that passed the full run"
    assert merge.index(gate) < merge.index("gh pr merge")
    assert "CI passed the tests on its commit" in ship_step("Worktree", "Build")


def test_word_budget():
    core = [RULES, *sorted((PLUGIN / "skills").glob("*/SKILL.md"))]
    assert words(core) <= 5000
    everything = [p for p in PLUGIN.rglob("*.md") if "templates" not in p.parts]
    # 16000, plus 1500 for eval-factory (ADR 0075), 1000 for coordinate
    # (ADR 0076) and 650 for UI versions (ADR 0083), each with the user's OK.
    assert words(everything) <= 19150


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
