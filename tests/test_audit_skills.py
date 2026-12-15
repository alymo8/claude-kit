"""Structure tests for the audit and audit-deep skills."""

from __future__ import annotations

from helpers import PLUGIN, load_module

EXTRAS = PLUGIN / "extras"
AUDIT = EXTRAS / "audit"
DEEP = EXTRAS / "audit-deep"
CHECKER_REL = "scripts/check-findings.py"
DEEP_CHECKER_REL = "../audit/scripts/check-findings.py"

cf = load_module(
    PLUGIN / "extras" / "audit" / "scripts" / "check-findings.py", "check_findings_s"
)


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), path
    out = {}
    for line in text.split("---", 2)[1].strip().splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def read(path):
    return path.read_text(encoding="utf-8")


def test_audit_frontmatter():
    front = frontmatter(AUDIT / "SKILL.md")
    assert front["name"] == "audit"
    assert front["description"].startswith("Use when")
    assert len(front["description"]) <= 1024
    assert "disable-model-invocation" not in front


def test_rules_define_the_checker_format():
    rules = read(AUDIT / "rules.md")
    for field in cf.FIELDS:
        assert f"**{field}:**" in rules
    for severity in cf.SEVERITIES:
        assert severity in rules
    assert "(absent)" in rules
    assert "(history <sha>)" in rules
    assert "Does it work" in rules and "Is it built well" in rules


def test_rules_point_at_the_checker():
    rules = read(AUDIT / "rules.md")
    assert CHECKER_REL in rules
    assert (AUDIT / CHECKER_REL).resolve().is_file()


def test_audit_skill_uses_rules_and_names_its_output():
    body = read(AUDIT / "SKILL.md")
    assert "rules.md" in body
    assert "docs/audit/audit.md" in body
    assert "## What is missing" in body
    assert "## Fix first" in body


def test_no_hand_made_conventions_file():
    for path in EXTRAS.glob("audit*/**/*.md"):
        assert "CLAUDE.md.local" not in read(path), path


PHASES = [
    "A-map.md",
    "B-quality.md",
    "C-context.md",
    "D-security.md",
    "E-design.md",
    "F-onboarding.md",
    "G-report.md",
]
OUTPUTS = [
    "00-repo-map.md",
    "01-product.md",
    "02-quality.md",
    "03-context-engineering.md",
    "04-security.md",
    "05-design.md",
    "06-onboarding.md",
    "07-duplicates.md",
    "report.html",
]


def test_deep_frontmatter():
    front = frontmatter(DEEP / "SKILL.md")
    assert front["name"] == "audit-deep"
    assert front["description"].startswith("Use when")
    assert len(front["description"]) <= 1024
    assert front["disable-model-invocation"] == "true"


def test_deep_references_resolve():
    body = read(DEEP / "SKILL.md")
    assert "../audit/rules.md" in body
    assert (DEEP / "../audit/rules.md").resolve().is_file()
    assert DEEP_CHECKER_REL in body
    assert (DEEP / DEEP_CHECKER_REL).resolve().is_file()


def test_every_phase_file_exists_and_is_referenced():
    body = read(DEEP / "SKILL.md")
    on_disk = sorted(p.name for p in (DEEP / "phases").glob("*.md"))
    assert on_disk == sorted(PHASES)
    for name in PHASES:
        assert name in body, name


def test_deep_names_every_output():
    body = read(DEEP / "SKILL.md")
    for name in OUTPUTS:
        assert name in body, name


def test_deep_stops_after_the_map():
    body = read(DEEP / "SKILL.md")
    assert "**stop**" in body.lower()


def test_area_phases_end_with_missing_and_top_10():
    for name in PHASES[1:5]:
        text = read(DEEP / "phases" / name)
        assert "## What is missing" in text, name
        assert "## Top 10" in text, name


def test_report_phase_is_offline_and_source_blind():
    text = read(DEEP / "phases" / "G-report.md")
    assert "No CDN" in text
    assert "Do not read the source" in text


def test_rules_name_one_scratch_location():
    rules = read(AUDIT / "rules.md")
    assert "audit-scratch" in rules
    body = " ".join(read(DEEP / "SKILL.md").split())
    assert "Write nothing else, anywhere" not in body
    assert "Scratch files only where RULES section 1 allows" in body


def test_report_phase_may_read_its_own_instructions():
    assert "other than this file" in read(DEEP / "phases" / "G-report.md")


DUPES = AUDIT / "duplicates.md"
CATALOG_REL = "scripts/function-catalog.py"
COUNTS_LINE = (
    "<n> functions catalogued; <u> of <t> compare units dispatched; "
    "groups: <h> HIGH, <m> MEDIUM, <l> LOW"
)


def flat(path):
    return " ".join(read(path).split())


def test_audit_skill_has_pass_4_and_section():
    body = read(AUDIT / "SKILL.md")
    assert "## Pass 4: duplicate intent" in body
    assert "duplicates.md" in body
    assert body.index("## Pass 3") < body.index("## Pass 4")
    assert body.index("`## Duplicate intent`") < body.index("`## What is missing`")
    assert "duplicated blocks inside functions" in flat(AUDIT / "SKILL.md")


def test_duplicates_procedure_names_its_limits():
    text = flat(DUPES)
    for phrase in (
        "function-catalog.py",
        "model: haiku",
        "no model override",
        "general-purpose",
        "20-function threshold",
        "3,000-function limit",
        "batches of 150",
        "at most 150",
        "at most 12",
        "audit-scratch",
        "HIGH",
        "MEDIUM",
        "LOW",
        COUNTS_LINE,
        "Skipped: <n> functions, below the 20-function threshold.",
        "Skipped: <n> functions, above the 3,000-function limit; audit a smaller repo.",
        "Skipped: function-catalog.py exited <code>",
        "Grouping gap:",
        "other: <subdomain>",
        "Duplicate intent: <intent>",
    ):
        assert phrase in text, phrase


def test_catalog_path_from_duplicates_resolves():
    assert CATALOG_REL in read(DUPES)
    assert (AUDIT / CATALOG_REL).resolve().is_file()


def test_deep_has_phase_h_between_e_and_f():
    body = read(DEEP / "SKILL.md")
    h = body.index("## Phase H: duplicate intent (this session)")
    assert body.index("Wait for all four") < h < body.index("## Phase F")
    assert "../audit/duplicates.md" in body
    assert (DEEP / "../audit/duplicates.md").resolve().is_file()


def test_deep_overwrite_list_and_g_inputs_name_duplicates():
    body = read(DEEP / "SKILL.md")
    setup = body.split("## Setup", 1)[1].split("## Phase A", 1)[0]
    assert "07-duplicates.md" in setup
    assert "00-repo-map.md to 06-onboarding.md and 07-duplicates.md" in (
        " ".join(body.split())
    )
    assert "07-duplicates.md" in read(DEEP / "phases" / "G-report.md")


def test_design_phase_leaves_duplicate_functions_to_phase_h():
    text = flat(DEEP / "phases" / "E-design.md")
    assert "Phase H" in text
    assert "duplicated blocks inside functions" in text


def test_audit_skill_has_user_mode():
    body = read(AUDIT / "SKILL.md")
    front = frontmatter(AUDIT / "SKILL.md")
    assert "--user" in body and "user-mode.md" in body
    assert "--user" in front["description"]
    assert "--user" in front["argument-hint"]
    assert (AUDIT / "user-mode.md").is_file()


def test_user_mode_names_script_report_and_checker():
    text = read(AUDIT / "user-mode.md")
    assert "user-config-inventory.py" in text
    assert "~/.claude/claude-kit/audit/user-config.md" in text
    assert "check-findings.py" in text
    assert "never inside a repo" in text
    assert "`~/.claude/claude-kit/audit/` replaces `<repo>/docs/audit/`" in text
    assert (
        "Never read `.claude/settings.json`, `.claude/settings.local.json` "
        "or `.claude.json` in full"
    ) in text
    assert (
        PLUGIN / "extras" / "audit" / "scripts" / "user-config-inventory.py"
    ).is_file()


def test_user_mode_self_check_searches_report_for_env_values():
    self_check = read(AUDIT / "user-mode.md").split("## Self-check", 1)[1]
    assert "prints only counts and key names, never a value" in self_check
    assert "<redacted: KEY>" in self_check


def test_rules_staleness_check():
    rules = " ".join(read(AUDIT / "rules.md").split())
    section = rules.split("## 4.", 1)[1].split("## 5.", 1)[0]
    built_well = section.split("### Is it built well", 1)[1]
    assert "Stale learnings" in built_well
    assert "`last_updated`" in built_well
    assert "git log -1 --format=%cs -- <path>" in built_well
    assert "inferred (from: git log)" in built_well
    assert "not `knowledge/decisions/`" in built_well
    assert "only a `knowledge/` folder" in section
    assert "no `last_updated` is flagged only for its stale entries" in built_well
