"""The two-level harness check (bench/harness/check.py) and ref variants."""

import subprocess
import sys

import pytest
from helpers import REPO

HARNESS = REPO / "bench" / "harness"
sys.path.insert(0, str(HARNESS))

import check  # noqa: E402
import judge  # noqa: E402
import run_bench  # noqa: E402
import variants  # noqa: E402

# Ref variants


def test_spec_of_ref_variant_is_unedited_ship_prompt():
    assert variants.spec_of("cand@1a2b3c4") == ([], {}, variants.SHIP_PROMPT)


def test_spec_of_fixed_variant_is_its_entry():
    assert variants.spec_of("teams") == variants.VARIANTS["teams"]
    assert variants.spec_of("nokit")[2] == variants.NOKIT_PROMPT


def test_dirname_sanitises():
    assert variants.dirname("cand@1a2b3c4") == "cand_1a2b3c4"
    assert variants.dirname("rules+gates") == "rules_gates"
    assert variants.dirname("x@origin/main~1") == "x_origin_main_1"


def _at_head(rel):
    out = subprocess.run(
        ["git", "show", f"HEAD:plugin/{rel}"], cwd=REPO, capture_output=True, check=True
    ).stdout
    return out.replace(b"\r\n", b"\n")


def test_ref_variant_builds_plugin_at_ref_unedited(tmp_path):
    a = variants.build(tmp_path, "cand@HEAD")
    b = variants.build(tmp_path, "base@HEAD")
    assert a != b and a.is_dir() and b.is_dir()
    # git archive applies the checkout's line-ending setting; compare the text.
    got = (a / "rules.md").read_bytes().replace(b"\r\n", b"\n")
    assert got == _at_head("rules.md")
    ship = (b / "skills" / "ship" / "SKILL.md").read_bytes().replace(b"\r\n", b"\n")
    assert ship == _at_head("skills/ship/SKILL.md")


def test_unknown_ref_fails(tmp_path):
    with pytest.raises(SystemExit) as e:
        variants.build(tmp_path, "cand@no-such-ref-zz9")
    assert "no-such-ref-zz9" in str(e.value)


def test_run_one_uses_spec_of():
    src = (HARNESS / "run_bench.py").read_text(encoding="utf-8")
    assert "VARIANTS[" not in src
    assert "spec_of(variant)" in src


def test_judge_finds_ref_variant_runs():
    rec = {"variant": "cand@1a2b3c4", "task": "h1-orders", "rep": 1}
    root, diff = judge.diff_of(rec)
    assert root == run_bench.WORK / "runs" / "cand_1a2b3c4" / "h1-orders" / "r1"
    assert diff == ""


def test_swe_quarantine_uses_dirname():
    src = (HARNESS / "swe.py").read_text(encoding="utf-8")
    assert 'replace("+", "_")' not in src
    assert "dirname(" in src


# The verdict

C, B = "cand@c", "base@b"
SIX = [f"t{i}" for i in range(1, 7)]


def row(variant, task, quality=0.8, cost=2.0, wall=600, landed=True):
    return {
        "variant": variant,
        "task": task,
        "rep": 1,
        "quality": quality,
        "cost_total": cost,
        "wall_s": wall,
        "landed": landed,
    }


def pair(task, cq=0.8, bq=0.8, cc=2.0, bc=2.0, ct=600, bt=600):
    return [row(C, task, cq, cc, ct), row(B, task, bq, bc, bt)]


def rows_for(tasks, **kw):
    return [r for t in tasks for r in pair(t, **kw)]


def test_equal_arms_pass():
    r = check.suite_result("synthetic", rows_for(SIX), C, B, SIX)
    assert r["failed"] == [] and not r["incomplete"]
    assert r["quality"] == pytest.approx(0.0)
    assert r["cost"] == pytest.approx(1.0) and r["time"] == pytest.approx(1.0)
    assert check.overall([r]) == "PASS"


def test_quality_rule():
    r = check.suite_result("synthetic", rows_for(SIX, cq=0.77), C, B, SIX)
    assert r["failed"] == ["quality"]
    r = check.suite_result("synthetic", rows_for(SIX, cq=0.785), C, B, SIX)
    assert r["failed"] == []


def test_cost_and_time_rules_are_paired_medians():
    # Costs differ tenfold between tasks; each task's ratio is 1.1, so it passes.
    rows = []
    for i, t in enumerate(SIX):
        base = 1.0 if i % 2 else 10.0
        rows += pair(t, cc=base * 1.1, bc=base, ct=660, bt=600)
    r = check.suite_result("synthetic", rows, C, B, SIX)
    assert r["cost"] == pytest.approx(1.1) and r["time"] == pytest.approx(1.1)
    assert r["failed"] == []
    r = check.suite_result("synthetic", rows_for(SIX, cc=2.5, ct=800), C, B, SIX)
    assert r["failed"] == ["cost", "time"]


def test_task_value_is_mean_over_reps():
    rows = [row(C, "t1", 0.6), row(C, "t1", 1.0), row(B, "t1", 0.8)]
    r = check.suite_result("synthetic", rows, C, B, ["t1"])
    assert r["quality"] == pytest.approx(0.0)


def test_incomplete_past_one_third():
    two_missing = rows_for(SIX[:4])
    r = check.suite_result("swe", two_missing, C, B, SIX)
    assert r["missing"] == ["t5", "t6"] and not r["incomplete"]
    three_missing = rows_for(SIX[:3]) + [row(C, "t4")]
    r = check.suite_result("swe", three_missing, C, B, SIX)
    assert r["missing"] == ["t4", "t5", "t6"] and r["incomplete"]
    assert check.overall([r]) == "INCOMPLETE"
    r = check.suite_result("swe", [], C, B, SIX)
    assert r["incomplete"] and r["quality"] is None


def test_overall_fail_over_incomplete_over_pass():
    ok = check.suite_result("synthetic", rows_for(SIX), C, B, SIX)
    bad = check.suite_result("synthetic", rows_for(SIX, ct=900), C, B, SIX)
    inc = check.suite_result("swe", rows_for(SIX[:2]), C, B, SIX)
    assert check.overall([ok, inc]) == "INCOMPLETE"
    assert check.overall([bad, inc]) == "FAIL"
    assert check.overall([ok, ok]) == "PASS"


def test_rerun_hint_on_narrow_miss_only():
    narrow = check.suite_result("synthetic", rows_for(SIX, ct=740), C, B, SIX)
    assert check.hints([narrow]) == [
        "python bench/harness/check.py quick --reps 2 --cap 60"
    ]
    wide = check.suite_result("synthetic", rows_for(SIX, ct=900), C, B, SIX)
    assert check.hints([wide]) == []
    swe = check.suite_result("swe", rows_for(SIX, cq=0.775), C, B, SIX)
    assert swe["failed"] == ["quality"]
    assert check.hints([swe]) == [
        "python bench/harness/check.py full --reps 3 --cap 200"
    ]


CAND, BASE = "1a2b3c4d5e6f7a8b", "5d6e7f8a9b0c1d2e"


def test_quick_lines():
    ok = check.suite_result("synthetic", rows_for(SIX), C, B, SIX)
    line = check.verdict_line("quick", [ok], CAND, BASE, 12, 19.4)
    assert line == (
        "check quick: PASS  quality +0.000  cost ×1.00  time ×1.00  "
        "(candidate 1a2b3c4 vs baseline 5d6e7f8, 12 runs, $19.40)"
    )
    bad = check.suite_result("synthetic", rows_for(SIX, ct=786), C, B, SIX)
    line = check.verdict_line("quick", [bad], CAND, BASE, 12, 19.4)
    assert line == (
        "check quick: FAIL  time ×1.31 > 1.20  (quality +0.000, cost ×1.00; "
        "candidate 1a2b3c4 vs baseline 5d6e7f8, 12 runs, $19.40)"
    )


def test_full_lines():
    syn = check.suite_result("synthetic", rows_for(SIX), C, B, SIX)
    swe = check.suite_result("swe", rows_for(SIX, ct=552), C, B, SIX)
    line = check.verdict_line("full", [syn, swe], CAND, BASE, 36, 101.0)
    assert line == (
        "check full: PASS  synthetic: quality +0.000 cost ×1.00 time ×1.00 | "
        "swe: quality +0.000 cost ×1.00 time ×0.92  "
        "(candidate 1a2b3c4 vs baseline 5d6e7f8, 36 runs, $101.00)"
    )
    inc = check.suite_result("swe", rows_for(SIX[:3]), C, B, SIX)
    line = check.verdict_line("full", [syn, inc], CAND, BASE, 18, 40.0)
    assert line == (
        "check full: INCOMPLETE  swe: 3 of 6 tasks without runs on both arms  "
        "(synthetic: quality +0.000 cost ×1.00 time ×1.00; "
        "candidate 1a2b3c4 vs baseline 5d6e7f8, 18 runs, $40.00)"
    )
    bad = check.suite_result("swe", rows_for(SIX, cc=3.0), C, B, SIX)
    line = check.verdict_line("full", [syn, bad], CAND, BASE, 36, 90.0)
    assert line.startswith("check full: FAIL  swe: cost ×1.50 > 1.20  (")


# Budget and the command


def test_caps_keep_reserves():
    assert check.run_cap(40, 0) == 30
    assert check.judge_cap(40, 25.5) == pytest.approx(11.5)
    assert check.run_cap(140, 45) == 85


def test_spent_counts_runs_sims_and_judging(tmp_path):
    syn = tmp_path / "synthetic"
    syn.mkdir()
    (syn / "results.jsonl").write_text(
        '{"cost_total": 2.0, "sim_cost": 0.5}\n{"cost_total": 3.0}\n',
        encoding="utf-8",
    )
    (syn / "invalid-outage.jsonl").write_text('{"cost_total": 1.0}\n', "utf-8")
    (syn / "reviews.jsonl").write_text('{"judge_cost": 0.25}\n', encoding="utf-8")
    assert check.spent(tmp_path) == pytest.approx(6.75)


def test_check_stops_on_uncommitted_plugin_changes(tmp_path, monkeypatch):
    def git(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / "plugin").mkdir()
    (tmp_path / "plugin" / "rules.md").write_text("x\n", encoding="utf-8")
    monkeypatch.setattr(check, "REPO", tmp_path)
    calls = []
    monkeypatch.setattr(check, "stage", lambda *a, **k: calls.append(a))
    with pytest.raises(SystemExit) as e:
        check.main(["quick"])
    assert "commit" in str(e.value) and "plugin/" in str(e.value)
    assert calls == []


def test_quick_end_to_end_with_stubbed_runs(tmp_path, monkeypatch, capsys):
    import json

    def fake_git(*a, check=True):
        if a[0] == "status":
            return ""
        if a[0] == "rev-parse":
            return CAND if a[-1].startswith("HEAD") else BASE
        return ""

    calls = []

    def fake_stage(script, args, suite_dir):
        calls.append((script, args))
        if script == "run_bench.py":
            names = args[args.index("--variants") + 1].split(",")
            with open(suite_dir / "results.jsonl", "w", encoding="utf-8") as f:
                for v in names:
                    for t in check.SYNTHETIC:
                        f.write(json.dumps(row(v, t, cost=1.0)) + "\n")

    monkeypatch.setenv("HARNESS_BENCH_DIR", str(tmp_path))
    monkeypatch.setattr(check, "git", fake_git)
    monkeypatch.setattr(check, "stage", fake_stage)
    assert check.main(["quick"]) == 0
    run, judged = calls
    assert run[0] == "run_bench.py" and judged[0] == "judge.py"
    assert run[1][run[1].index("--cap") + 1] == "30.00"
    assert run[1][run[1].index("--variants") + 1] == (
        f"cand@{CAND[:12]},base@{BASE[:12]}"
    )
    assert judged[1][judged[1].index("--cap") + 1] == "25.00"
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last.startswith("check quick: PASS  ") and "12 runs, $12.00" in last
    (report,) = tmp_path.glob("check-*/report.md")
    text = report.read_text(encoding="utf-8")
    assert CAND in text and BASE in text and last in text


def test_quick_tasks_and_workers_reach_run_bench(tmp_path, monkeypatch):
    import json

    def fake_git(*a, check=True):
        return "" if a[0] != "rev-parse" else (CAND if "HEAD" in a[-1] else BASE)

    calls = []

    def fake_stage(script, args, suite_dir):
        calls.append(args)
        if script == "run_bench.py":
            names = args[args.index("--variants") + 1].split(",")
            with open(suite_dir / "results.jsonl", "w", encoding="utf-8") as f:
                for v in names:
                    f.write(json.dumps(row(v, "t1-slugify", cost=1.0)) + "\n")

    monkeypatch.setenv("HARNESS_BENCH_DIR", str(tmp_path))
    monkeypatch.setattr(check, "git", fake_git)
    monkeypatch.setattr(check, "stage", fake_stage)
    assert check.main(["quick", "--tasks", "t1-slugify", "--workers", "6"]) == 0
    run = calls[0]
    assert run[run.index("--tasks") + 1] == "t1-slugify"
    assert run[run.index("--workers") + 1] == "6"


def test_no_rerun_hint_when_a_failed_rule_misses_widely():
    rows = rows_for(SIX, cc=4.0, ct=740)
    r = check.suite_result("synthetic", rows, C, B, SIX)
    assert r["failed"] == ["cost", "time"]
    assert check.hints([r]) == []


def test_full_fail_names_incomplete_suite_and_only_held_rules():
    bad = check.suite_result("synthetic", rows_for(SIX, cc=3.0), C, B, SIX)
    empty = check.suite_result("swe", [], C, B, SIX)
    line = check.verdict_line("full", [bad, empty], CAND, BASE, 12, 20.0)
    assert line == (
        "check full: FAIL  synthetic: cost ×1.50 > 1.20; "
        "swe: 6 of 6 tasks without runs on both arms  "
        "(synthetic: quality +0.000 time ×1.00; "
        "candidate 1a2b3c4 vs baseline 5d6e7f8, 12 runs, $20.00)"
    )


def test_full_runs_synthetic_once_and_swe_at_reps(tmp_path, monkeypatch):
    import json

    def fake_git(*a, check=True):
        if a[0] == "status":
            return ""
        return CAND if a[0] == "rev-parse" else ""

    calls = []

    def fake_stage(script, args, suite_dir):
        calls.append((script, args, suite_dir.name))
        if script == "run_bench.py":
            names = args[args.index("--variants") + 1].split(",")
            tids = args[args.index("--tasks") + 1].split(",")
            with open(suite_dir / "results.jsonl", "w", encoding="utf-8") as f:
                for v in names:
                    for t in tids:
                        f.write(json.dumps(row(v, t, cost=1.0)) + "\n")

    monkeypatch.setenv("HARNESS_BENCH_DIR", str(tmp_path))
    monkeypatch.setattr(check, "git", fake_git)
    monkeypatch.setattr(check, "stage", fake_stage)
    monkeypatch.setattr(check, "preflight_docker", lambda work: None)
    assert check.main(["full", "--reps", "3"]) == 0
    runs = [c for c in calls if c[0] == "run_bench.py"]
    judges = [c for c in calls if c[0] == "judge.py"]
    assert [c[2] for c in runs] == ["synthetic", "swe"]
    syn, swe = (c[1] for c in runs)
    assert syn[syn.index("--reps") + 1] == "1" and "--suite" not in syn
    assert swe[swe.index("--reps") + 1] == "3" and swe[-2:] == ["--suite", "swe"]
    assert swe[swe.index("--tasks") + 1].split(",") == check.SWE
    assert "--suite" not in judges[0][1] and judges[1][1][-2:] == ["--suite", "swe"]


def test_stop_skips_later_runs_but_still_judges(tmp_path, monkeypatch):
    def fake_stage(script, args, suite_dir):
        calls.append((script, suite_dir.name))
        if script == "run_bench.py":
            (suite_dir / "results.jsonl").write_text("", encoding="utf-8")
            (suite_dir / "invalid-usage-limit.jsonl").write_text("", "utf-8")

    calls = []
    monkeypatch.setenv("HARNESS_BENCH_DIR", str(tmp_path))
    monkeypatch.setattr(
        check, "git", lambda *a, check=True: "" if a[0] != "rev-parse" else CAND
    )
    monkeypatch.setattr(check, "stage", fake_stage)
    monkeypatch.setattr(check, "preflight_docker", lambda work: None)
    assert check.main(["full"]) == 1
    assert calls == [("run_bench.py", "synthetic"), ("judge.py", "synthetic")]


def test_v4_plugin_rules_reach_the_bench_prompt(tmp_path):
    (tmp_path / "hooks").mkdir()
    (tmp_path / "rules.md").write_text("# Rules\n- one\n", encoding="utf-8")
    (tmp_path / "hooks" / "hooks.json").write_text("{}", encoding="utf-8")
    assert run_bench.installed_rules(tmp_path) == "# Rules\n- one"
    (tmp_path / "hooks" / "hooks.json").write_text(
        '{"x": "workspace_rules_inject.py"}', encoding="utf-8"
    )
    assert run_bench.installed_rules(tmp_path) == ""


@pytest.mark.parametrize(
    "msg",
    [
        "Failed to authenticate: this login reached its time limit",
        "Not logged in · Please run /login",
    ],
)
def test_a_failed_login_is_an_outage_not_a_result(msg):
    attempt = {
        "timed_out": False,
        "result": {"session_id": "s", "is_error": True, "result": msg},
    }
    assert run_bench._outage(attempt)
