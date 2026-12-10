import re

from helpers import PLUGIN, REPO, command_text

SHIP = command_text("ship-full", "references")


def _step(n):
    match = re.search(rf"^{n}\. (.*?)(?=^\d+\. |\Z)", SHIP, re.M | re.S)
    assert match, n
    return " ".join(match.group(1).split())


def test_feature_branch_is_cut_from_origin_main():
    assert re.search(r"feat/<slug>.{0,40}origin/main", _step(2), re.S)


def test_step_2_defines_the_slug():
    step = _step(2)
    assert "2026-11-15-user-config-audit-design.md" in step
    assert "user-config-audit" in step and "`-design`" in step


def test_unclean_local_main_is_not_a_stop_rule():
    stops = SHIP.split("## Stop rules", 1)[1].split("## Steps", 1)[0]
    assert "pre-flight" not in stops.lower()
    assert "clean tree" not in _step(1)


def test_uncommitted_spec_moves_into_the_worktree():
    step = _step(2)
    assert "untracked" in step and "identical" in step


def test_main_is_verified_in_a_temporary_worktree_not_the_main_checkout():
    assert "git worktree add --detach" in _step(10)
    assert "git pull" not in SHIP


def test_cleanup_does_not_run_inside_the_main_checkout():
    step = _step(11)
    assert "git -C" in step
    assert "From the main checkout" not in step
    # Local main moves only by a guarded fast-forward, after leaving the worktree.
    assert "merge --ff-only origin/main" in step and "clean tree" in step
    assert step.index("ExitWorktree") < step.index("merge --ff-only")


def test_step_zero_requires_a_valid_gate_record():
    step = _step(0)
    assert "spec-lint.py" in step and "--verify-record" in step
    assert "agent-kit:spec-gate" in step


def test_failed_gate_is_a_stop_rule():
    stops = SHIP.split("## Stop rules", 1)[1].split("## Steps", 1)[0]
    assert "gate fails" in stops.lower()


def test_gate_record_moves_into_the_worktree_with_the_spec():
    assert "docs/superpowers/gates/" in _step(2)


def test_gated_spec_is_marked_approved_even_when_the_record_is_valid():
    step = _step(0)
    ok_branch = step.split("Otherwise", 1)[0]
    assert "approved" in ok_branch


def _stops():
    return SHIP.split("## Stop rules", 1)[1].split("## Steps", 1)[0]


def test_step_three_gates_the_plan():
    step = _step(3)
    assert "agent-kit:plan-gate" in step
    assert "docs/superpowers/gates/plans/" in step


def test_step_three_resumes_an_existing_plan_by_its_spec_line():
    step = _step(3)
    assert "**Spec:**" in step
    assert "decisions not approved" in step
    assert "never approval" not in step


def test_step_four_verifies_the_plan_record():
    step = _step(4)
    assert "--verify-record" in step and "plan" in step


def test_plan_gate_is_a_stop_rule():
    stops = _stops().lower()
    assert "plan gate" in stops
    assert "`fail`" in stops
    assert "decisions approved" in stops


def test_stop_rule_fires_on_irreversible_decisions():
    stops = " ".join(_stops().lower().split())  # phrases may wrap across lines
    assert "irreversible" in stops
    assert "decisions not approved" in stops
    assert "only irreversible plan-introduced decisions need the user" in stops
    assert "returns `pass-with-decisions` or `fail`" not in stops
    assert "approves the spec, not decisions a plan adds later" not in stops


def test_step_three_auto_approves_decisions():
    step = _step(3)
    assert "- **Decisions approved:** <today>" in step
    assert "- **Approved by:** /ship (auto)" in step
    assert "Ruling:" in step
    assert "irreversible" in step


def test_step_three_does_not_edit_the_plan_for_adrs():
    step = _step(3)
    assert "MUST trigger" in step
    assert "Do not edit the plan" in step


def test_step_three_sub_steps_stay_inside_step_three():
    step = _step(3)
    for label in ("(3a)", "(3b)", "(3c)", "(3d)", "(3e)"):
        assert label in step
    assert "**Plan gate:**" in step and "**Implement.**" not in step


def test_pr_lists_auto_approved_decisions():
    step = _step(7)
    assert "Plan decisions (auto-approved)" in step
    assert "- **Approved by:** /ship (auto)" in step
    assert "`Plan decisions` otherwise" in step


def test_rerun_does_not_reapprove_a_stopped_record():
    step = _step(3)
    stops = " ".join(_stops().split())
    assert "- **Stopped on irreversible:** <today>" in step
    assert "Stopped on irreversible" in stops
    assert "rerunning `/ship` is not an answer" in stops


def test_user_approval_still_writes_adrs():
    stops = " ".join(_stops().split())
    assert "on approval, do (3c) and (3d)" in stops


def test_adr_trigger_list_uses_the_kit_map():
    step = _step(3)
    assert "../conventions/decision-log.md" not in step
    assert "kit map" in step


def test_report_lists_auto_approved_decisions():
    assert "Plan decisions (auto-approved)" in _step(12)


def test_pr_links_the_plan_gate_record():
    assert "docs/superpowers/gates/plans/" in _step(7)


def test_step_3_adds_depends_on_lines():
    assert "**Depends on:**" in _step(3)


def test_step_4_picks_waves_and_falls_back():
    step = _step(4)
    assert "parallel-plan.py" in step and "waves" in step
    assert "agent-kit:parallel-tasks" in step
    assert "non-zero" in step and "not a stop rule" in step


def test_git_lock_retry_rule():
    rule = SHIP.split("## Git lock retry", 1)[1].split("## Steps", 1)[0]
    assert "Unable to create '...lock': File exists" in rule
    assert "cannot lock ref" in rule


def test_step_7_titles_the_pr_with_a_single_quoted_title():
    step = _step(7)
    assert "--title '<title>'" in step and "'\\''" in step
    assert "$(" not in step  # no command substitution: worktree guards refuse it
    assert "gh pr view --json title" in step and "gh pr edit" in step
    assert "first line outside code fences" in step


def test_title_mismatch_is_a_stop_rule():
    stops = SHIP.split("## Stop rules", 1)[1].split("## Git lock retry", 1)[0]
    assert "PR title does not match the spec's title" in stops


def test_step_9_regenerates_the_spec_index():
    step = _step(9)
    assert "spec-index.py" in step
    assert "git add docs/superpowers/README.md" in step


def test_step_7_uses_the_bash_tool():
    assert "Bash tool" in _step(7)


def test_plan_writer_answers_the_spec_records_plan_questions():
    step = _step(3)
    assert "## Plan questions" in step
    assert "docs/superpowers/gates/<spec file name>" in step


def test_learnings_are_captured_before_the_pr():
    step = _step(7)
    assert "agent-kit:capture-learnings" in step
    assert step.index("agent-kit:capture-learnings") < step.index("gh pr create")


def test_learnings_commit_is_tested_before_push():
    step = _step(7)
    learn = step.index("agent-kit:capture-learnings")
    assert learn < step.index("full test suite") < step.index("git push")
    assert step.index("git push") < step.index("gh pr create")


def test_report_lists_learnings():
    assert "Learnings summary from step 7" in _step(12)


def test_rebase_dedupes_learnings_and_renumbers_adrs():
    step = _step(9)
    assert "Capture learnings" in step
    assert "duplicate" in step and "renumber" in step


def _raw_step(n):
    match = re.search(rf"^{n}\. (.*?)(?=^\d+\. |\Z)", SHIP, re.M | re.S)
    assert match, n
    return match.group(1)


def _quoted(n):
    lines = [line.strip() for line in _raw_step(n).splitlines()]
    return " ".join(" ".join(x[1:] for x in lines if x.startswith(">")).split())


def _unquoted(n):
    lines = [line.strip() for line in _raw_step(n).splitlines()]
    return " ".join(" ".join(x for x in lines if not x.startswith(">")).split())


def test_step_three_dispatches_a_plan_subagent():
    assert "general-purpose subagent" in _step(3)
    prompt = _quoted(3)
    for needle in (
        "superpowers:writing-plans",
        "agent-kit:plan-gate",
        "steps 1 to 6",
        "Verdict:",
        "Record:",
    ):
        assert needle in prompt, needle


def test_step_three_does_not_write_the_plan_itself():
    assert "superpowers:writing-plans" not in _unquoted(3)


def test_step_four_always_implements_in_subagents():
    step = _step(4)
    assert "superpowers:subagent-driven-development" in step
    assert "agent-kit:parallel-tasks" in step
    assert "non-zero" in step and "not a stop rule" in step
    assert "executing-plans" not in step
    assert "finishing-a-development-branch" in step and "not run" in step


def test_reviewed_sha_is_recorded_as_a_ledger_line():
    for n in (4, 6):
        assert "`Reviewed: <HEAD_SHA>` ledger line" in " ".join(_step(n).split())
    assert "last `Reviewed:` ledger line" in " ".join(_step(6).split())


def test_step_six_reuses_step_four_final_review():
    step = _step(6)
    assert "final whole-branch review" in step
    assert "superpowers:requesting-code-review" in step


def test_ship_never_names_executing_plans():
    assert "executing-plans" not in SHIP


def test_decision_findings_stop_even_inside_sdd():
    step = _step(4)
    assert "scope, product or behaviour decision" in step
    assert "stop rule" in step.split("scope, product or behaviour decision", 1)[1]


def test_rerunning_the_plan_gate_goes_through_step_three():
    assert "through step 3's subagent" in " ".join(_stops().split())


def test_cleanup_reports_docker_disk_line():
    step = _step(11)
    assert "scripts/docker-disk.py" in step
    assert step.index("docker buildx rm <slug>") < step.index("docker-disk.py")
    assert "its verdict is not a stop rule" in step
    assert "If the task used Docker, then run" in step
    assert "Never run a prune without a" in step
    assert "never remove anything in the baseline" in step
    assert "docker disk:" in _step(12)


def _frozen():
    rule = SHIP.split("## Frozen check", 1)[1].split("## Steps", 1)[0]
    return " ".join(rule.split())


def test_frozen_check_runs_before_every_push():
    rule = _frozen()
    for needle in (
        'frozen-check.py" <spec> <plan>',
        "superpowers:systematic-debugging",
        "not a stop rule",
        "step 8's fix loop",
    ):
        assert needle in rule, needle
    for n in (5, 6, 7, 9):
        assert "frozen check" in _step(n), n


def test_frozen_violation_is_a_stop_rule():
    stops = " ".join(_stops().split())
    for needle in (
        "`frozen-check.py` exits 1",
        "git commit --allow-empty",
        "Frozen-change-approved: <path>",
        "Implementers and subagents never write that trailer",
    ):
        assert needle in stops, needle


def test_plan_prompt_copies_the_frozen_bullet():
    assert "**Frozen:**" in _quoted(3)


def test_step_four_passes_the_frozen_constraint():
    step = _step(4)
    assert "Files under Frozen (`<list>`) that exist are read-only" in step
    assert "created once, exactly as the plan gives it" in step


def test_step_six_runs_the_two_axis_review_every_run():
    step = _step(6)
    assert "on every run, run the `agent-kit:review` skill" in step
    for needle in ("`hard`", "`judgement`", "scope creep"):
        assert needle in step, needle
    review = step.index("agent-kit:review")
    assert step.index("superpowers:requesting-code-review") < review


def test_pr_body_follows_the_reference():
    step = _step(7)
    for needle in (
        "references/pr-body.md",
        "**Door:**",
        "**Blast radius:**",
        "Merge danger",
        "Hardening proposals",
    ):
        assert needle in step, needle


def test_capture_learnings_runs_in_auto_mode():
    needle = "`agent-kit:capture-learnings` skill with the argument `--auto`"
    assert needle in _step(7)


def test_report_lists_review_axes():
    step = _step(12)
    assert "agent-kit:review" in step
    assert "`judgement`" in step


def test_ship_md_stays_under_its_size_budget():
    # Measured as a CRLF checkout, which reads larger than the LF blob CI sees:
    # 19,798 bytes before step 3's prompts moved to references/ship-plan.md.
    data = (PLUGIN / "references" / "ship-full.md").read_bytes().replace(b"\r\n", b"\n")
    assert len(data) + data.count(b"\n") < 19_798


DELTA_SKIP = "Delta review: skipped (no code changed after the final review)"


def test_step_six_runs_one_delta_check_after_the_two_axis_review():
    step = _step(6)
    for needle in (
        "`<reviewed-sha>`",
        "once per run",
        "`git diff --name-only <reviewed-sha>..HEAD`",
        "process files and generated paths",
        DELTA_SKIP,
        "Its fixes are not reviewed again.",
        "Critical and Important",
    ):
        assert needle in step, needle
    two_axis = step.index("on every run, run the `agent-kit:review` skill")
    delta = step.index("`<reviewed-sha>`")
    assert two_axis < delta < step.rindex("run the frozen check, push")
    assert step.count("push") == 1


def test_pr_body_and_report_carry_the_delta_review_line():
    body = (PLUGIN / "references" / "pr-body.md").read_text(encoding="utf-8")
    body = " ".join(body.split())
    for needle in (
        "`Delta review: <n> fixed, <n> left (<reviewed-sha short>..<head short>)`",
        DELTA_SKIP,
        "`unverified`",
    ):
        assert needle in body, needle
    report = _step(12)
    assert "`Delta review:` line" in report


def _invoking():
    start = SHIP.index("Invoking `/ship`")
    return " ".join(SHIP[start : SHIP.index("\n\n", start)].split())


def test_open_questions_take_the_recommended_answer():
    para = _invoking()
    for needle in (
        "recommended (else the simplest) answer",
        "keeps the change reversible",
        "`Question:` ledger line",
        "**Your questions**",
    ):
        assert needle in para, needle


def test_your_checks_is_a_stop_rule():
    stops = " ".join(_stops().split())
    assert "`## Your checks` section has at least one bullet" in stops
    assert "no `Checks-passed:` trailer covers `HEAD` (step 8b)" in stops


def test_stop_message_starts_with_a_status_line():
    stops = " ".join(_stops().split())
    needle = "`Stopped: <the stop rule, in a few words>; handoff at <path>.`"
    assert needle in stops


def test_step_8b_sits_between_green_ci_and_merge():
    green = SHIP.index("8. **Green CI.**")
    checks = SHIP.index("8b. **Your checks.**")
    merge = SHIP.index("9. **Merge.**")
    assert green < checks < merge
    step = " ".join(SHIP[checks:merge].split())
    for needle in (
        "no bullet under `## Your checks`",
        "`Checks-passed: <YYYY-MM-DD>`",
        "touches no file (`git commit --allow-empty`)",
        "no commit after it touches a file",
        "`git log --format= --name-only <c>..HEAD`",
        "--grep='^Checks-passed: ' origin/main..HEAD`",
        "prints nothing, no trailer covers `HEAD`",
        "every check as written in the plan, numbered",
        "`/ship <spec> checks: all pass`",
        "never a subagent",
        "returns to step 8",
        "no delta review",
    ):
        assert needle in step, needle


def test_rebase_with_conflicts_drops_checks_passed_commits():
    step = _step(9)
    assert "resolved at least one conflict" in step
    assert "drop every `Checks-passed:` commit" in step
    assert "`git rebase --onto <c>^ <c>`" in step


def test_questions_reach_the_pr_body_before_the_merge():
    step = _step(9)
    assert "`Question:` ledger line" in step
    assert step.index("gh pr edit") < step.index("gh pr merge --squash")


def test_rerun_carries_the_checks_answer():
    lean = (PLUGIN / "commands" / "ship.md").read_text(encoding="utf-8")
    front = lean.split("---", 2)[1]
    hint = (
        '"[--full] [path-to-spec.md] '
        '[checks: all pass | fail <n> <seen> (with --full)]"'
    )
    assert f"argument-hint: {hint}" in front
    head = " ".join(SHIP.split("## Stop rules", 1)[0].split())
    assert "first token of `$ARGUMENTS`" in head
    assert "`checks: all pass`" in head and "`checks: fail" in head
    step = _step(1)
    for needle in ("`checks:` answer", "headRefOid", "step 8b", "steps 2 to 8"):
        assert needle in step, needle


def test_report_opens_with_a_status_line():
    step = _step(12)
    for needle in (
        "nothing before it",
        "`Done: merged #<PR> (<short sha>), cleaned up, no questions for you.`",
        "question(s) for you below.",
        "first 7 characters of the squash commit",
        "**Your questions**",
    ):
        assert needle in step, needle


def test_pr_body_lists_your_questions_after_plan_decisions():
    body = (PLUGIN / "references" / "pr-body.md").read_text(encoding="utf-8")
    part = body.split("## /ship body", 1)[1].split("## /ship-fast body", 1)[0]
    assert part.index("Plan decisions") < part.index("`Your questions`")
    assert part.index("`Your questions`") < part.index("Merge danger")


def test_plan_prompt_sends_user_only_checks_to_your_checks():
    step = _step(3).replace(" > ", " ")
    needle = "goes under a closing `## Your checks` section, never in a task"
    assert needle in step


def test_checks_jump_names_where_the_slug_comes_from():
    assert "(`<slug>` as in step 2)" in _step(1)


def test_checks_answer_counts_once():
    step = " ".join(SHIP[SHIP.index("8b. **Your checks.**") :].split())
    assert "counts once as the user's answer" in step


def test_report_after_a_checks_jump_reads_the_pr_body():
    step = _step(12)
    assert "On a `checks:` jump" in step
    assert "from the PR body" in step


def test_adr_0061_links_its_spec():
    name = "0061-ship-runs-without-midrun-waits.md"
    adr = PLUGIN.parent / "knowledge" / "decisions" / name
    spec = "docs/superpowers/specs/2026-12-01-ship-without-midrun-waits-design.md"
    assert f"(../../{spec})" in adr.read_text(encoding="utf-8")


EVAL_ROWS = PLUGIN / "references" / "eval-rows.md"


def test_step_5_runs_eval_rows_before_each_push():
    step = _step(5)
    assert "references/eval-rows.md" in step
    assert "steps 5 to 9" in step


def test_eval_rows_reference_names_the_run_rules():
    text = " ".join(EVAL_ROWS.read_text(encoding="utf-8").split())
    for needle in (
        "--no-publish",
        "--trust-plugin",
        "--ablation none",
        "--scaffold",
        "--output-dir",
        "--report",
        "CLAUDE_KIT_EVAL_MAX_USD",
        "`Eval-passed: <row #> <HEAD_SHA>`",
        "`git diff --name-only <sha> HEAD`",
        "`Eval-fix: <row #> <attempt> <HEAD_SHA>`",
        "`Stopped: eval rows below threshold after 3 fix attempts`",
        "`Stopped: eval rows could not run (no plugin root)`",
        "(threshold below 1.0 or fewer than 3 runs)",
        "separate from the CI counter",
    ):
        assert needle in text, needle
    assert "Evals not run" not in text


def test_eval_rows_is_a_stop_rule():
    stops = " ".join(_stops().split())
    assert (
        "Eval rows could not run, or stay below threshold after 3 fix attempts "
        "(see `references/eval-rows.md`)."
    ) in stops
    assert "These are the only reasons to stop" in stops


def test_pr_body_lists_after_merge_checks():
    body = (PLUGIN / "references" / "pr-body.md").read_text(encoding="utf-8")
    ship = body.split("## /ship body, in this order", 1)[1]
    ship = ship.split("## /ship-fast body", 1)[0]
    assert "**After-merge checks**" in ship
    assert ship.index("**After-merge checks**") < ship.index("Verification")


def test_gitignore_ignores_eval_results():
    lines = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "plugin/evals/results/" in lines


FOLLOWUPS = PLUGIN / "references" / "followups.md"
FULL_ONLY_RE = re.compile(r"<!-- full-only -->.*?<!-- /full-only -->", re.S)


def test_followups_reference_holds_the_entry_format_and_commit():
    raw = FOLLOWUPS.read_text(encoding="utf-8")
    text = " ".join(raw.split())
    for needle in (
        "`docs/superpowers/followups/<spec-slug>-<row>.md`",
        "- **Trigger:**",
        "- **Status:** open",
        "## Evidence",
        "## Decision",
        "`Add follow-up ledger entries`",
        "before `gh pr create`",
        "left as it is",
    ):
        assert needle in text, needle
    assert "/follow-ups" in raw
    lite = FULL_ONLY_RE.sub("", raw)
    assert "/follow-ups" not in lite
    assert "followups.py" not in lite


def test_pr_body_writes_entries_and_names_their_paths():
    body = (PLUGIN / "references" / "pr-body.md").read_text(encoding="utf-8")
    ship = body.split("## /ship body, in this order", 1)[1]
    ship = " ".join(ship.split("## /ship-fast body", 1)[0].split())
    assert "references/followups.md" in ship
    assert "`#<row>: <criterion> (<trigger>) → <entry path>`" in ship


def test_report_carries_the_follow_ups_line():
    step = _step(12)
    assert "`Follow-ups: <n> entries written`" in step
    assert "`Follow-ups: none`" in step


def test_eval_rows_grants_edit_and_write_but_no_shell():
    text = " ".join(EVAL_ROWS.read_text(encoding="utf-8").split())
    assert "`--allow-tools`" in text
    assert "`Edit`" in text
    assert "`Write`" in text
    assert "never `Bash` or `PowerShell`" in text


SHIP_PLAN = PLUGIN / "references" / "ship-plan.md"


def _ship_plan():
    lines = SHIP_PLAN.read_text(encoding="utf-8").splitlines()
    return " ".join(" ".join(line.strip().lstrip(">") for line in lines).split())


def _writer():
    return _ship_plan().split("**Writer.**", 1)[1].split("**Gate runner.**", 1)[0]


def _gate_runner():
    return _ship_plan().split("**Gate runner.**", 1)[1]


def test_step_three_points_at_the_ship_plan_reference():
    raw = (PLUGIN / "references" / "ship-full.md").read_text(encoding="utf-8")
    step = raw.split("\n3. **Plan.**", 1)[1].split("\n4. **Implement.**", 1)[0]
    assert "${CLAUDE_PLUGIN_ROOT}/references/ship-plan.md" in step
    assert "> If the existing plan is `none`" not in step


def test_writer_prompt_does_not_run_the_plan_gate():
    writer = _writer()
    for needle in (
        "superpowers:writing-plans",
        "## Plan questions",
        "**Frozen:**",
        "**Depends on:**",
        "## Your checks",
        "Do not offer an execution choice.",
        "Do not run the plan gate, do not commit.",
        "Return exactly one line: `Plan: <repo-relative path>`.",
    ):
        assert needle in writer, needle
    assert "agent-kit:plan-gate" not in writer
    assert "Existing plan:" not in writer


def test_gate_runner_prompt_caps_the_rounds():
    gate = _gate_runner()
    for needle in (
        "Run the `agent-kit:plan-gate` skill on the plan, steps 1 to 6 only,",
        "with at most 2 discovery rounds and at most 1 verification round.",
        "Do not run step 7, do not ask anything, do not commit.",
        "`Verdict: pass | pass-with-decisions | fail`",
        "`Record: none`",
        "`P4-spec-gated`",
    ):
        assert needle in gate, needle
    assert "superpowers:writing-plans" not in gate


def test_ship_plan_checks_each_result_and_retries_once():
    text = _ship_plan()
    for needle in (
        "general-purpose subagent",
        "(no `model` override)",
        "`**Spec:**` line names the spec",
        "the reported verdict matches the record's `Verdict` line",
        "copy the plan and its record (if any) to the scratchpad",
        "dispatch once more with the same prompt",
        "not a stop rule",
        "docs/superpowers/gates/<spec file name>",
    ):
        assert needle in text, needle


def test_ship_plan_has_no_numbered_lines():
    # _step(n) splits at every column-0 "<digits>. " line, and command_text
    # inlines this file inside step 3.
    text = SHIP_PLAN.read_text(encoding="utf-8")
    assert not re.search(r"^\d+\. ", text, re.M)


def test_step_four_sends_a_red_suite_to_a_fix_subagent():
    step = _step(4)
    for needle in (
        "keeping only each command's last lines",
        "fix subagent",
        "`Fixed: <sha>`",
        "`Blocked: <reason>`",
        "one more fix subagent",
        "superpowers:systematic-debugging",
    ):
        assert needle in step, needle
    assert "debugged and fixed in the main session" not in step


def test_fix_loops_do_not_read_source_or_test_files():
    step = _step(4)
    assert "it does not read source or test files to work out a problem" in step
    rule = step.index("does not read source or test files")
    assert rule < step.index("parallel-plan.py")


def test_blocked_on_a_decision_is_a_stop_rule():
    assert "fix subagent's `Blocked:`" in " ".join(_stops().split())


def test_step_five_sends_red_ci_to_the_fix_subagent():
    step = _step(5)
    for needle in (
        "--log-failed",
        "scratchpad",
        "fix subagent",
        "count one attempt",
        "counts no attempt",
    ):
        assert needle in step, needle


def test_step_eight_ci_loop_uses_the_fix_subagent():
    step = _step(8)
    assert "step-5 fix loop" in step and "fix subagent" in step


LEAN = (PLUGIN / "commands" / "ship.md").read_text(encoding="utf-8")


def test_lean_ship_routes_full_to_the_gated_pipeline():
    first = LEAN.split("---", 2)[2].strip().split("\n\n", 1)[0]
    assert "`--full`" in first
    assert "${CLAUDE_PLUGIN_ROOT}/references/ship-full.md" in first


def test_lean_ship_asks_nothing_and_has_three_stop_rules():
    flat = " ".join(LEAN.split())
    assert "do not ask anything" in flat
    assert "tests stay red after 3 fix attempts" in flat
    assert "product decision" in flat and "`gh pr merge` refuses" in flat


def test_lean_ship_steps_in_order():
    flat = " ".join(LEAN.split())
    labels = [
        "1. **Worktree.**",
        "2. **Build.**",
        "3. **Review.**",
        "4. **PR.**",
        "5. **Merge.**",
        "6. **Verify and clean up.**",
        "7. **Report.**",
    ]
    positions = [flat.index(label) for label in labels]
    assert positions == sorted(positions)
    assert "origin/main" in flat and "--squash --delete-branch" in flat
    assert "Done: merged #<PR>" in flat


def test_lean_ship_stays_small():
    assert len(LEAN.split()) < 600
