import json
from pathlib import Path

import pytest
from helpers import PLUGIN, load_module, run_script

SCRIPT = PLUGIN / "scripts" / "token-report.py"


def assistant(ctx: int, tool: dict | None = None) -> str:
    content = [tool] if tool else []
    usage = {
        "input_tokens": 10,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": ctx - 10,
    }
    msg = {"type": "assistant", "message": {"usage": usage, "content": content}}
    return json.dumps(msg)


def result(tool_use_id: str, text: str) -> str:
    block = {"type": "tool_result", "tool_use_id": tool_use_id, "content": text}
    return json.dumps({"type": "user", "message": {"content": [block]}})


def make_project(root: Path) -> Path:
    folder = root / "C--proj"
    folder.mkdir(parents=True)
    bash = {
        "type": "tool_use",
        "id": "t1",
        "name": "Bash",
        "input": {"command": "cat x"},
    }
    read = {"type": "tool_use", "id": "t2", "name": "Read", "input": {"file_path": "f"}}
    s1 = [
        assistant(50_000, bash),
        result("t1", "a" * 20_000),
        assistant(80_000, read),
        result("t2", "b" * 100),
        assistant(120_000),
    ]
    s2 = [assistant(10_000), assistant(400_000)]
    s1_text = "\n".join(s1) + "\n"
    s2_text = "\n".join(s2) + "\n"
    (folder / "s1.jsonl").write_text(s1_text, encoding="utf-8", newline="\n")
    (folder / "s2.jsonl").write_text(s2_text, encoding="utf-8", newline="\n")
    return folder


def test_encode_project_matches_claude_code_scheme():
    mod = load_module(SCRIPT, "token_report")
    assert mod.encode_project(Path("C:/Users/x/Desktop/Github")) == (
        "C--Users-x-Desktop-Github"
    )


def test_scan_counts_turns_tokens_and_tool_output(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    folder = make_project(tmp_path)
    report = mod.scan(sorted(folder.glob("*.jsonl")))
    assert report.sessions == 2
    assert report.turns == 5
    assert report.input_tokens == 50_000 + 80_000 + 120_000 + 10_000 + 400_000
    assert report.tool_chars["Bash"] == 20_000
    assert report.tool_chars["Read"] == 100
    assert report.families["cat"] == 20_000
    assert [b[0] for b in report.big_results] == [20_000]


def test_simulate_restarts_at_cap():
    mod = load_module(SCRIPT, "token_report")
    contexts = [[100, 200, 300]]
    assert mod.simulate(contexts, cap=1_000, restart=45) == 600
    # cap 250: turn 3 (300) restarts -> counted as 45, later turns offset by 255
    expected = 100 + 200 + 45 + 65
    assert mod.simulate([[100, 200, 300, 320]], cap=250, restart=45) == expected


def test_cli_prints_report_and_simulation(tmp_path):
    make_project(tmp_path)
    out = run_script(SCRIPT, "--all", "--root", str(tmp_path), "--cap", "100000")
    assert out.returncode == 0, out.stderr
    assert "sessions: 2" in out.stdout
    assert "avg context per call" in out.stdout
    assert "cap 100,000" in out.stdout
    assert "Bash" in out.stdout and "cat" in out.stdout


def test_cli_empty_root_is_graceful(tmp_path):
    out = run_script(SCRIPT, "--all", "--root", str(tmp_path / "missing"))
    assert out.returncode == 0
    assert "no transcripts found" in out.stdout


def ship_assistant(mid: str, inp: int, cc: int, cr: int, out: int) -> str:
    usage = {
        "input_tokens": inp,
        "cache_creation_input_tokens": cc,
        "cache_read_input_tokens": cr,
        "output_tokens": out,
    }
    message = {"id": mid, "usage": usage, "content": []}
    return json.dumps({"type": "assistant", "message": message})


def ship_user(text: str) -> str:
    record = {
        "type": "user",
        "timestamp": "2026-10-20T10:00:00Z",
        "message": {"content": text},
    }
    return json.dumps(record)


def write_lines(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def make_ship_project(root: Path, subagents: bool = True) -> Path:
    folder = root / "C--proj"
    write_lines(
        folder / "ship1.jsonl",
        [
            ship_user("<command-name>/agent-kit:ship</command-name> spec.md"),
            ship_assistant("m1", 100, 1_000, 10_000, 10),
            ship_assistant("m1", 100, 1_000, 10_000, 10),
            ship_assistant("m2", 200, 0, 20_000, 20),
        ],
    )
    if subagents:
        write_lines(
            folder / "ship1" / "subagents" / "agent-a.jsonl",
            [ship_assistant("m3", 1_000, 2_000, 0, 100)],
        )
    write_lines(
        folder / "plain.jsonl",
        [ship_user("hello"), ship_assistant("m9", 5, 0, 0, 1)],
    )
    return folder


def test_message_cost_weights_usage():
    mod = load_module(SCRIPT, "token_report")
    usage = {
        "input_tokens": 100,
        "cache_creation_input_tokens": 1_000,
        "cache_read_input_tokens": 10_000,
        "output_tokens": 10,
    }
    assert mod.message_cost(usage) == 2_400


def test_ship_rows_cost_main_subagents_and_peak(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    folder = make_ship_project(tmp_path)
    rows = mod.ship_rows(sorted(folder.glob("*.jsonl")))
    assert [r.sid for r in rows] == ["ship1"]
    row = rows[0]
    assert row.date == "2026-10-20"
    assert row.main == 2_400 + 2_300  # m1 counted once
    assert row.subagents == 4_000
    assert row.total == 8_700
    assert row.peak == 20_200


def test_ship_row_without_subagents(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    folder = make_ship_project(tmp_path, subagents=False)
    (row,) = mod.ship_rows(sorted(folder.glob("*.jsonl")))
    assert row.subagents == 0
    assert row.total == row.main


def test_cli_ship_lists_only_ship_sessions(tmp_path):
    make_ship_project(tmp_path)
    out = run_script(SCRIPT, "--all", "--root", str(tmp_path), "--ship")
    assert out.returncode == 0, out.stderr
    assert "ship1" in out.stdout and "plain" not in out.stdout
    for value in ("4,700", "4,000", "8,700", "20,200"):
        assert value in out.stdout, value
    assert out.stdout.strip().splitlines()[-1].startswith("median")
    assert "restart simulation" not in out.stdout


def test_render_ship_keeps_large_values_in_separate_columns():
    mod = load_module(SCRIPT, "token_report")
    rows = [
        mod.ShipRow("abcdef12", "2026-10-20", 12_345_678, 6_000_000, 391_000),
        mod.ShipRow("bbbbbbbb", "2026-10-19", 1_900_000, 100, 1_000),
    ]
    lines = mod.render_ship(rows).splitlines()
    assert all(len(line.split()) == 6 for line in lines[2:]), lines
    assert lines[3].split()[2:] == ["12,345,678", "6,000,000", "18,345,678", "391,000"]


PER_TOKEN = {k: 1e6 for k in ("input", "write", "read", "output")}


def test_dollar_cost_prices_each_usage_kind():
    mod = load_module(SCRIPT, "token_report")
    usages = [[(1_000_000, 1_000_000, 1_000_000, 1_000_000)]]
    cost = mod.simulate_dollars(usages, None, mod.OPUS_5_5_PRICES)
    assert cost == pytest.approx(4.0 + 5.0 + 0.2 + 20.0)


def test_simulate_dollars_restart_rewrites_handoff_and_drops_reads():
    mod = load_module(SCRIPT, "token_report")
    session = [(0, 100, 0, 0), (0, 100, 100, 0), (0, 100, 200, 0)]
    assert mod.simulate_dollars([session], None, PER_TOKEN, restart=50) == 600
    # third call crosses the 250 cap: it writes the 50-token handoff plus its
    # own 100 new tokens and reads nothing.
    assert mod.simulate_dollars([session], 250, PER_TOKEN, restart=50) == 450


def test_scan_keeps_one_usage_per_message_id(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    usage = {
        "input_tokens": 1,
        "cache_creation_input_tokens": 2,
        "cache_read_input_tokens": 3,
        "output_tokens": 4,
    }
    rec = {"type": "assistant", "message": {"id": "m1", "usage": usage}}
    path = tmp_path / "s.jsonl"
    path.write_text(json.dumps(rec) + "\n" + json.dumps(rec) + "\n", encoding="utf-8")
    report = mod.scan([path])
    assert report.usages == [[(1, 2, 3, 4)]]


def test_cli_dollars_prints_cost_split_and_restart_savings(tmp_path):
    make_project(tmp_path)
    out = run_script(SCRIPT, "--all", "--root", str(tmp_path), "--dollars")
    assert "dollar cost" in out.stdout
    assert "cache reads" in out.stdout
    assert "restart at 150,000: $" in out.stdout


def stamped(record: dict, time: str) -> str:
    return json.dumps({**record, "timestamp": f"2026-12-04T{time}Z"})


def said(text: str, mid: str, inp: int, read: int, out: int, time: str) -> str:
    usage = {
        "input_tokens": inp,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": read,
        "output_tokens": out,
    }
    content = [{"type": "text", "text": text}]
    message = {"id": mid, "usage": usage, "content": content}
    return stamped({"type": "assistant", "message": message}, time)


def typed(content, time: str, **extra) -> str:
    return stamped({"type": "user", "message": {"content": content}, **extra}, time)


PARALLEL_CALL = (
    "<command-message>agent-kit:parallel</command-message>\n"
    "<command-name>/agent-kit:parallel</command-name>\n"
    "<command-args>docs/superpowers/specs/x-design.md</command-args>"
)
REMINDER = "<system-reminder>\nLinked sessions now.\n</system-reminder>"


def make_parallel_project(root: Path) -> Path:
    folder = root / "C--proj"
    tool_result = [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]
    hook = {"type": "attachment", "attachment": {"type": "hook_success"}}
    write_lines(
        folder / "par1.jsonl",
        [
            typed("<command-name>/handoff</command-name>", "10:00:00"),
            typed("Expanded command text.", "10:00:05", isMeta=True),
            said("Handoff written.", "m1", 100, 0, 10, "10:01:00"),
            typed(PARALLEL_CALL, "10:03:00"),
            said("Which lane should own the report?", "m2", 200, 0, 20, "10:04:00"),
            typed("Lane a.", "10:30:00"),
            typed('<teammate-message teammate_id="a">verified: a1 abc', "10:31:00"),
            typed("<task-notification>\n<task-id>x</task-id>", "10:31:30"),
            typed(tool_result, "10:32:00"),
            stamped(hook, "10:32:10"),
            typed(REMINDER, "10:32:20"),
            typed("<local-command-stdout>done</local-command-stdout>", "10:32:30"),
            said(
                "Merged a1.\n\nWaiting on you\n\n1. Show blocked proposals?",
                "m3",
                300,
                0,
                0,
                "10:40:00",
            ),
            typed(
                [{"type": "text", "text": REMINDER}, {"type": "text", "text": "yes"}],
                "10:45:00",
            ),
            said("Done.", "m4", 0, 1_000, 0, "10:50:00"),
        ],
    )
    write_lines(
        folder / "par1" / "subagents" / "agent-a.jsonl",
        [said("Lane a working.", "m5", 1_000, 0, 100, "10:05:00")],
    )
    write_lines(
        folder / "ship1.jsonl",
        [ship_user("<command-name>/agent-kit:ship</command-name> spec.md")],
    )
    write_lines(
        folder / "plain.jsonl",
        [ship_user("please run /parallel later"), ship_assistant("m9", 5, 0, 0, 1)],
    )
    return folder


def test_parallel_rows_list_only_parallel_sessions(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    folder = make_parallel_project(tmp_path)
    rows = mod.parallel_rows(sorted(folder.glob("*.jsonl")))
    assert [r.sid for r in rows] == ["par1"]


def test_parallel_row_times_and_costs(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    folder = make_parallel_project(tmp_path)
    (row,) = mod.parallel_rows(sorted(folder.glob("*.jsonl")))
    assert row.start == "2026-12-04T10:00:00Z"
    assert row.end == "2026-12-04T10:50:00Z"
    assert row.date == "2026-12-04"
    assert row.main == 150 + 300 + 300 + 100
    assert row.teammates == 1_500
    assert row.total == 2_350


def test_parallel_row_counts_owner_messages_minutes_and_unblocked_asks(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    folder = make_parallel_project(tmp_path)
    (row,) = mod.parallel_rows(sorted(folder.glob("*.jsonl")))
    # /handoff, /agent-kit:parallel, "Lane a." and "yes"; nothing else counts.
    assert row.owner_messages == 4
    # 0 (no assistant record before) + 2 + 10 (26, capped) + 5
    assert row.active_minutes == pytest.approx(17.0)
    # Only "Which lane should own the report?" was asked outside a block.
    assert row.unblocked_asks == 1


def test_cli_parallel_prints_the_header_rows_and_a_total(tmp_path):
    make_parallel_project(tmp_path)
    out = run_script(SCRIPT, "--all", "--root", str(tmp_path), "--parallel")
    assert out.returncode == 0, out.stderr
    assert "par1" in out.stdout
    assert "ship1" not in out.stdout and "plain" not in out.stdout
    assert "capped at 10 min" in out.stdout and "proxy" in out.stdout
    for value in ("2026-12-04T10:00:00Z", "2026-12-04T10:50:00Z", "1,500", "2,350"):
        assert value in out.stdout, value
    assert out.stdout.strip().splitlines()[-1].startswith("total")


def test_cli_parallel_without_sessions(tmp_path):
    make_ship_project(tmp_path)
    out = run_script(SCRIPT, "--all", "--root", str(tmp_path), "--parallel")
    assert out.returncode == 0, out.stderr
    assert "no /parallel sessions found" in out.stdout


def tool_only(mid: str, time: str) -> str:
    content = [{"type": "tool_use", "id": "t9", "name": "Bash", "input": {}}]
    message = {"id": mid, "content": content}
    return stamped({"type": "assistant", "message": message}, time)


def test_owner_stats_keeps_the_last_text_across_tool_only_records(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    path = tmp_path / "t.jsonl"
    write_lines(
        path,
        [
            said("Which lane owns it?", "m1", 1, 0, 1, "10:00:00"),
            tool_only("m2", "10:00:30"),
            typed("Lane b.", "10:01:00"),
        ],
    )
    assert mod.owner_stats(path) == (1, pytest.approx(0.5), 1)


def test_owner_stats_counts_one_ask_once(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    path = tmp_path / "t.jsonl"
    write_lines(
        path,
        [
            said("Which lane owns it?", "m1", 1, 0, 1, "10:00:00"),
            typed("Lane b.", "10:01:00"),
            tool_only("m2", "10:01:30"),
            typed("Also add tests.", "10:02:00"),
        ],
    )
    messages, minutes, asks = mod.owner_stats(path)
    assert messages == 2
    assert asks == 1


def test_owner_stats_skips_compact_summaries(tmp_path):
    mod = load_module(SCRIPT, "token_report")
    path = tmp_path / "t.jsonl"
    write_lines(
        path,
        [
            said("Context is full?", "m1", 1, 0, 1, "10:00:00"),
            typed("Continued from...", "10:01:00", isCompactSummary=True),
            typed("Go on.", "10:02:00"),
        ],
    )
    messages, minutes, asks = mod.owner_stats(path)
    assert messages == 1
    assert minutes == pytest.approx(2.0)
    assert asks == 1
