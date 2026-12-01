import subprocess

from helpers import CONVENTIONS, PLUGIN, REPO

REVIEW = PLUGIN / "skills" / "review"
SMELLS = (
    "Mysterious Name",
    "Duplicated Code",
    "Feature Envy",
    "Data Clumps",
    "Primitive Obsession",
    "Repeated Switches",
    "Shotgun Surgery",
    "Divergent Change",
    "Speculative Generality",
    "Message Chains",
    "Middle Man",
    "Refused Bequest",
)
SURGICAL_RULES = (
    "Trace every line",
    "Mention unrelated dead code",
    "Remove only your own leftovers",
    "Nothing speculative",
    "Deleting is a win",
    "Ask during design",
)


def read(name):
    return (REVIEW / name).read_text(encoding="utf-8")


def flat(name):
    return " ".join(read(name).split())


def frontmatter(text):
    assert text.startswith("---\n")
    out = {}
    for line in text.split("---", 2)[1].strip().splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def test_frontmatter():
    front = frontmatter(read("SKILL.md"))
    assert front["name"] == "review"
    assert front["description"].startswith("Use when")
    assert "/ship" in front["description"]
    assert len(front["description"]) <= 1024
    assert front["argument-hint"] == '"[base-ref] [spec.md] [plan.md]"'
    assert "disable-model-invocation" not in front


def test_skill_dispatches_both_reviewers_in_one_message():
    text = flat("SKILL.md")
    for phrase in (
        "standards-reviewer.md",
        "spec-reviewer.md",
        "in one message",
        "general-purpose",
        "## Standards",
        "## Spec",
        "git diff <base>...HEAD",
        "origin/main",
        "Spec: no spec found",
        "never merged or reranked",
    ):
        assert phrase in text, phrase


def test_skill_runs_frozen_check_before_dispatch():
    text = flat("SKILL.md")
    for phrase in (
        "frozen-check.py",
        "--base <base>",
        "<plugin root>/scripts/frozen-check.py",
        "Frozen: skipped (no spec or plan)",
    ):
        assert phrase in text, phrase
    assert text.index("frozen-check.py") < text.index("in one message")


def test_process_files_are_never_scope_creep():
    text = flat("SKILL.md")
    for phrase in (
        "never scope creep",
        "gate records",
        "ADRs",
        "docs/superpowers/README.md",
        "Capture learnings",
    ):
        assert phrase in text, phrase
    assert "never scope creep" in flat("spec-reviewer.md")


def test_standards_reviewer_baseline():
    text = flat("standards-reviewer.md")
    for phrase in (
        *SMELLS,
        *SURGICAL_RULES,
        "`hard`",
        "`judgement`",
        "wins over the baseline",
        "linter or formatter",
        "frozen: changed",
        "<frozen-check output>",
        "Under 400 words",
    ):
        assert phrase in text, phrase


def test_spec_reviewer_axes():
    text = flat("spec-reviewer.md")
    for phrase in (
        "missing or partial",
        "scope creep",
        "implemented but wrong",
        "Quote the spec line",
        "Under 400 words",
        "<spec path>",
    ):
        assert phrase in text, phrase


def collapsed(path):
    return " ".join(path.read_text(encoding="utf-8").split())


def test_engineering_practices_name_the_surgical_rules():
    text = collapsed(CONVENTIONS / "engineering-practices.md")
    for phrase in (
        "### Surgical diffs and simplicity",
        *(f"**{name}.**" for name in SURGICAL_RULES),
        "The diff is surgical: every changed line traces to the spec or task.",
        "No dead or commented-out code introduced by the change.",
        "no dead code introduced by the change",
        "ADR 0044",
    ):
        assert phrase in text, phrase


def test_knowledge_layer_names_the_reviewer_only_file():
    text = collapsed(CONVENTIONS / "knowledge-layer.md")
    assert "knowledge/review-standards.md" in text
    assert "never link it from `CLAUDE.md`" in text


ADRS = (
    "0041-two-axis-review-in-ship.md",
    "0042-frozen-evaluator-diff-check.md",
    "0043-harden-in-capture-learnings.md",
    "0044-surgical-diffs-and-simplicity.md",
    "0045-merge-danger-in-pr-bodies.md",
    "0060-review-inputs-and-delta-check.md",
)


def test_adrs_exist_and_are_indexed():
    decisions = REPO / "knowledge" / "decisions"
    index = (decisions / "README.md").read_text(encoding="utf-8")
    for adr in ADRS:
        assert (decisions / adr).is_file(), adr
        assert f"]({adr})" in index, adr
    assert "0037" in (decisions / ADRS[0]).read_text(encoding="utf-8")


def test_readme_names_the_review_skill_and_frozen_check():
    readme = " ".join((REPO / "README.md").read_text(encoding="utf-8").split())
    assert "`review`" in readme and "frozen-check.py" in readme


def test_standards_follow_imports_and_nested_files():
    text = flat("SKILL.md")
    for phrase in (
        "root `CLAUDE.md` and `AGENTS.md`",
        "`@<path>`",
        "outside code spans and code fences",
        "importing file's folder",
        "5 import hops",
        "each listed once",
        "repo root (excluded)",
        "not a generated path",
        "outside the repo root",
        "Only files that exist",
    ):
        assert phrase in text, phrase
    assert text.index("generated paths") < text.index("**Find the standards.**")


def test_generated_paths_are_left_out_of_both_diffs():
    text = flat("SKILL.md")
    for phrase in (
        "git check-attr --stdin linguist-generated",
        "`set` or `true`",
        "git diff <base>...HEAD -- . ':(exclude)<path>'",
        "one exclude per generated path",
        "or the plain command when there are none",
        "<generated paths>",
        "never out of the frozen check",
    ):
        assert phrase in text, phrase
    assert text.index("linguist-generated") < text.index("in one message")
    for name in ("standards-reviewer.md", "spec-reviewer.md"):
        prompt = flat(name)
        assert "Left out (generated): `<generated paths>`" in prompt, name
        assert (
            "These changed, but are build output: do not review them, and do "
            "not report them as missing or unregenerated."
        ) in prompt, name


def test_both_prompts_rank_findings_under_the_word_limit():
    for name, first in (
        ("standards-reviewer.md", "List `hard` findings first"),
        ("spec-reviewer.md", "List (a) and (c) findings first"),
    ):
        prompt = flat(name)
        assert "Under 400 words" in prompt, name
        assert first in prompt, name
        assert "end with `Left out: <n> lower-priority findings`" in prompt, name


def test_spec_reviewer_gets_the_plan_record():
    skill = flat("SKILL.md")
    assert "`<plan record>`" in skill
    assert "`docs/superpowers/gates/plans/<plan file name>`" in skill
    assert "else `none`" in skill
    prompt = flat("spec-reviewer.md")
    for phrase in (
        "Plan record: `<plan record>`",
        "When the plan record has a `Decisions approved:` line, behaviour that "
        "a decision under its `## Plan-introduced decisions` adds is not scope "
        "creep (b).",
    ):
        assert phrase in prompt, phrase


def _check_attr(path):
    return subprocess.run(
        ["git", "check-attr", "linguist-generated", "--", path],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def test_gitattributes_marks_lite_as_generated():
    attrs = (REPO / ".gitattributes").read_text(encoding="utf-8")
    assert "lite/** linguist-generated=true" in attrs.splitlines()
    assert _check_attr("lite/README.md").endswith(": true")
    assert _check_attr("plugin/rules.md").endswith(": unspecified")


def test_adr_0041_is_amended_by_0060():
    decisions = REPO / "knowledge" / "decisions"
    text = (decisions / "0041-two-axis-review-in-ship.md").read_text(encoding="utf-8")
    assert "- **Status:** accepted\n" in text
    assert "Amended by ADR 0060" in text
