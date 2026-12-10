import re
import subprocess

from helpers import CONVENTIONS, PLUGIN, REPO, RULES, broken_links

SCRIPT_REF_RE = re.compile(r"python <plugin root>/(\S+\.py)")
# Plans embed snippets of other files; template links resolve only once rendered.
# vendor/ is an unchanged upstream copy.
# bench/harness/variants/ holds plugin-relative copies the bench drops into a
# plugin folder, so their links resolve there, not in place.
SKIP_DIRS = (
    "docs/superpowers/plans/",
    "plugin/templates/",
    "vendor/",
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


def test_claude_md_script_paths_exist():
    text = RULES.read_text(encoding="utf-8")
    refs = SCRIPT_REF_RE.findall(text)
    assert refs, "rules.md should reference the renderer as python <plugin root>/"
    missing = [r for r in refs if not (PLUGIN / r).exists()]
    assert not missing, missing


def test_claude_md_is_the_agents_stub():
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    assert text.strip() == "@AGENTS.md"
    assert len(text.splitlines()) == 1


def _claude_md_section(title):
    text = RULES.read_text(encoding="utf-8")
    body = text.split(f"\n## {title}\n", 1)[1]
    return body.split("\n## ", 1)[0]


def test_claude_md_gates_plans():
    assert "agent-kit:plan-gate" in _claude_md_section("Specs and plans")


def test_claude_md_has_no_per_section_design_approval():
    section = " ".join(_claude_md_section("Designing a spec").split())
    assert "no approval pause between design sections" in section


def test_docs_wire_ship_fast():
    adr = "0021-ship-fast-skips-gates.md"
    assert (REPO / "knowledge" / "decisions" / adr).is_file()
    index = (REPO / "knowledge" / "decisions" / "README.md").read_text(encoding="utf-8")
    assert f"]({adr})" in index
    conv = (CONVENTIONS / "spec-driven-development.md").read_text(encoding="utf-8")
    assert "/ship-fast" in conv and adr in conv
    for path in (REPO / "README.md", RULES):
        assert "/ship-fast" in path.read_text(encoding="utf-8"), path
    skill = (REPO / "plugin" / "skills" / "parallel-tasks" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "`/ship` or `/ship-fast`" in skill
    assert "committed in `/ship` step 3" not in skill


def _paragraphs_with(text, needle):
    return [p for p in text.replace("\r\n", "\n").split("\n\n") if needle in p]


def test_docs_wire_ship_fast_interview():
    adr = "0022-ship-fast-user-driven-spec.md"
    decisions = REPO / "knowledge" / "decisions"
    assert (decisions / adr).is_file()
    index = (decisions / "README.md").read_text(encoding="utf-8")
    assert f"]({adr})" in index
    row_0021 = next(
        line for line in index.splitlines() if "0021-ship-fast-skips-gates.md" in line
    )
    assert "amended by 0022" in row_0021
    adr_0021 = (decisions / "0021-ship-fast-skips-gates.md").read_text("utf-8")
    assert "amended by 0022" in adr_0021 and adr in adr_0021
    for path in (REPO / "README.md", RULES, CONVENTIONS / "spec-driven-development.md"):
        text = path.read_text(encoding="utf-8")
        paragraphs = _paragraphs_with(text, "/ship-fast")
        assert any("interview" in p for p in paragraphs), path


def test_learnings_capture_is_part_of_finishing():
    claude = RULES.read_text(encoding="utf-8")
    para = claude.split(
        "**A feature is not finished until its workspace is gone.**", 1
    )[1]
    para = para.split("\n\n", 1)[0]
    assert "agent-kit:capture-learnings" in para
    convention = (CONVENTIONS / "project-memory.md").read_text(encoding="utf-8")
    assert "## Capturing learnings" in convention
    assert "capture-learnings" in convention.split("## Capturing learnings", 1)[1]


def test_claude_md_has_rules_moved_from_memory():
    rules = " ".join(RULES.read_text(encoding="utf-8").split())
    assert "never suggests deleting" in rules
    text = " ".join((REPO / "AGENTS.md").read_text(encoding="utf-8").split())
    kit_dev = text.split("## Developing the kit", 1)[1]
    assert "Never write the names of private repos" in kit_dev
    assert "fold it into an existing flow step" in kit_dev


def test_team_setup_adrs_indexed():
    decisions = REPO / "knowledge" / "decisions"
    index = (decisions / "README.md").read_text(encoding="utf-8")
    for name in (
        "0033-cross-platform-installer.md",
        "0034-workspace-rules-inject.md",
        "0035-process-rules-in-claude-md.md",
    ):
        assert (decisions / name).is_file(), name
        assert f"]({name})" in index, name
    row = next(line for line in index.splitlines() if "0005-kit-is" in line)
    assert "amended by 0033" in row
    adr = (decisions / "0005-kit-is-a-skills-dir-plugin.md").read_text("utf-8")
    assert "amended by 0033" in adr


def _tracked_plugin_text():
    """Every tracked text file under plugin/ (binary files are skipped)."""
    out = subprocess.run(
        ["git", "ls-files", "plugin"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    for line in out.splitlines():
        try:
            yield (REPO / line).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue


def test_setup_guide_exists_and_is_linked():
    assert (REPO / "docs" / "setup.md").is_file()
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert "](docs/setup.md)" in readme


def test_setup_guide_lists_every_env_switch():
    guide = (REPO / "docs" / "setup.md").read_text(encoding="utf-8")
    names = set()
    for text in _tracked_plugin_text():
        names |= set(re.findall(r"CLAUDE_KIT_[A-Z][A-Z_]*", text))
    names.add("CLAUDE_KIT_WORKSPACE_RULES")
    missing = sorted(name for name in names if name not in guide)
    assert not missing, missing


def test_setup_guide_names_prerequisites_and_installer():
    guide = (REPO / "docs" / "setup.md").read_text(encoding="utf-8")
    assert "superpowers@claude-plugins-official" in guide
    assert "install.py" in guide
    assert "ExecutionPolicy" in guide
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert "ExecutionPolicy" not in readme
    assert "ten hooks" in readme
    assert "CLAUDE_KIT_VAULT" not in readme
    assert "CLAUDE_KIT_WORKSPACE_RULES=0" in readme


def test_agent_agnostic_adr_amends_0034_and_0035():
    decisions = REPO / "knowledge" / "decisions"
    adr = "0050-agent-agnostic-kit.md"
    assert (decisions / adr).is_file()
    index = (decisions / "README.md").read_text(encoding="utf-8")
    assert f"]({adr})" in index
    amended = ("0034-workspace-rules-inject.md", "0035-process-rules-in-claude-md.md")
    for old in amended:
        row = next(line for line in index.splitlines() if old in line)
        assert "amended by 0050" in row, old
        assert "amended by 0050" in (decisions / old).read_text("utf-8"), old


def test_vault_adrs_moved_by_0051():
    decisions = REPO / "knowledge" / "decisions"
    adr = "0051-vault-tooling-split.md"
    assert (decisions / adr).is_file()
    index = (decisions / "README.md").read_text(encoding="utf-8")
    assert f"]({adr})" in index
    for old in ("0040-personal-vault.md", "0047-untrusted-vault-content.md"):
        row = next(line for line in index.splitlines() if old in line)
        assert "| moved |" in row, old
        text = (decisions / old).read_text("utf-8")
        assert "- **Status:** moved" in text, old
        assert "ADR 0051" in text, old


def test_docs_cover_other_agents():
    guide = (REPO / "docs" / "setup.md").read_text(encoding="utf-8")
    section = guide.split("## Using the kit with Vibe, Codex or Cursor", 1)[1]
    section = section.split("\n## ", 1)[0]
    for needle in ("--agent vibe", "--agent codex", "--agent cursor", "/hooks"):
        assert needle in section, needle
    for needle in ("vendor-superpowers.py", "agent-skills.py", "/ship-many"):
        assert needle in section, needle
    readme = " ".join((REPO / "README.md").read_text(encoding="utf-8").split())
    para = readme.split("Mistral Vibe", 1)[1][:400]
    assert "Codex" in para and "Cursor" in para and "docs/setup.md" in para


MARKETPLACE_LINES = (
    "/plugin install superpowers@claude-plugins-official",
    "/plugin marketplace add alymo8/claude-kit",
    "/plugin install agent-kit@agent-kit",
)


def _setup_section(heading):
    """The body of a docs/setup.md section, up to the next heading of its level."""
    guide = (REPO / "docs" / "setup.md").read_text(encoding="utf-8")
    level = len(heading.split(" ", 1)[0])
    body = guide.split(f"\n{heading}\n", 1)[1]
    ends = [body.find(f"\n{'#' * n} ") for n in range(1, level + 1)]
    ends = [e for e in ends if e != -1]
    return body[: min(ends)] if ends else body


def test_docs_lead_with_marketplace_install():
    for path in (REPO / "README.md", REPO / "docs" / "setup.md"):
        text = path.read_text(encoding="utf-8")
        positions = [text.find(line) for line in MARKETPLACE_LINES]
        assert all(p != -1 for p in positions), path
        assert positions == sorted(positions), path
        assert text.find("/agent-kit:statusline", positions[-1]) != -1, path
        if path.name == "setup.md":
            assert positions[-1] < text.find("python plugin/install.py"), path


def test_admin_snippet():
    section = _setup_section("### For your company admin")
    for needle in (
        "strictKnownMarketplaces",
        "anthropics/claude-plugins-official",
        "alymo8/claude-kit",
        '"skills-dir"',
        "extraKnownMarketplaces",
        "agent-kit@agent-kit",
        "superpowers@claude-plugins-official",
        "https://code.claude.com/docs/en/plugins/org.md",
    ):
        assert needle in section, needle
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert "For your company admin" in readme


def test_other_agents_rerun_installer_after_update():
    section = _setup_section("## Using the kit with Vibe, Codex or Cursor")
    assert "rerun the installer after updating" in " ".join(section.split())


def test_published_plugin_adr_amends_others():
    decisions = REPO / "knowledge" / "decisions"
    adr = "0052-published-plugin.md"
    text = (decisions / adr).read_text(encoding="utf-8")
    assert "- **Status:** accepted" in text
    assert "- **Date:** 2026-11-23" in text
    index = (decisions / "README.md").read_text(encoding="utf-8")
    assert f"]({adr})" in index
    for number in ("0005", "0032", "0033", "0034", "0050"):
        old = next(decisions.glob(f"{number}-*.md"))
        row = next(line for line in index.splitlines() if f"]({old.name})" in line)
        assert re.search(r"amended by [\d, ]*0052", row), number
        assert "amended by 0052" in old.read_text(encoding="utf-8"), number


def test_docs_cover_vibe_plugins():
    heading = "## Using the kit with Vibe, Codex or Cursor"
    section = " ".join(_setup_section(heading).split())
    for needle in (
        "~/.vibe/plugins/",
        'disabled_plugins = ["agent-kit"]',
        "/reload-plugins",
        "twice",
    ):
        assert needle in section, needle
    assert "until a native Vibe plugin exists" not in section
    tools = (PLUGIN / "references" / "agent-tools.md").read_text(encoding="utf-8")
    assert "`agent-kit:<name>`" in tools and "`/agent-kit:ship`" in tools
    readme = " ".join((REPO / "README.md").read_text(encoding="utf-8").split())
    assert readme.count("~/.vibe/plugins/") >= 2
    agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    assert "python plugin/install.py --agent vibe" in agents


def test_vibe_plugin_adr_0054():
    decisions = REPO / "knowledge" / "decisions"
    adr = "0054-vibe-native-plugin.md"
    text = (decisions / adr).read_text(encoding="utf-8")
    assert "- **Status:** accepted" in text and "- **Date:** 2026-11-23" in text
    assert "0050" in text and "drift" in text
    index = (decisions / "README.md").read_text(encoding="utf-8")
    assert f"]({adr})" in index
    for number, word in (("0050", "amended"), ("0052", "extended")):
        old = next(decisions.glob(f"{number}-*.md"))
        row = next(line for line in index.splitlines() if f"]({old.name})" in line)
        assert f"{word} by" in row and "0054" in row, number
        lines = old.read_text(encoding="utf-8").splitlines()
        status = next(line for line in lines if line.startswith("- **Status:**"))
        assert f"{word} by 0054" in status, number
