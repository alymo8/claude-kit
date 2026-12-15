"""token-report.py --parallel --from/--to counts only a run's window (row 1).

Spec: docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest
from helpers import PLUGIN, load_module, run_script

SCRIPT = PLUGIN / "extras" / "token-report" / "scripts" / "token-report.py"
FROM = "2026-12-05T10:00:00Z"
TO = "2026-12-05T10:30:00Z"
EARLY = "2000-01-01T00:00:00Z"
LATE = "2100-01-01T00:00:00Z"
PARALLEL_CALL = (
    "<command-message>agent-kit:parallel</command-message>\n"
    "<command-name>/agent-kit:parallel</command-name>\n"
    "<command-args>docs/superpowers/specs/x-design.md</command-args>"
)

pytestmark = pytest.mark.xfail(
    "--from" not in SCRIPT.read_text(encoding="utf-8"),
    reason="checks first: Task 2 adds the run's window to token-report.py",
    strict=False,
)


def at(time: str) -> datetime:
    return datetime.fromisoformat(f"2026-12-05T{time}+00:00")


def stamped(record: dict, time: str | None) -> str:
    if time is None:
        return json.dumps(record)
    return json.dumps({**record, "timestamp": f"2026-12-05T{time}Z"})


def said(text: str, mid: str, inp: int, time: str | None) -> str:
    usage = {
        "input_tokens": inp,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
        "output_tokens": 0,
    }
    content = [{"type": "text", "text": text}]
    message = {"id": mid, "usage": usage, "content": content}
    return stamped({"type": "assistant", "message": message}, time)


def typed(text: str, time: str) -> str:
    return stamped({"type": "user", "message": {"content": text}}, time)


def write_lines(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def append(path: Path, line: str) -> None:
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def make_project(root: Path) -> Path:
    folder = root / "C--proj"
    write_lines(
        folder / "win1.jsonl",
        [
            typed(PARALLEL_CALL, "09:00:00"),
            said("Before the window?", "m1", 100, "09:01:00"),
            typed("Answer in the window.", "10:00:00"),
            said("Which file?", "m2", 200, "10:05:00"),
            typed("File x.", "10:12:00"),
            said("Merged.\n\nWaiting on you\n\n1. Ship it?", "m3", 300, "10:20:00"),
            typed("yes", "10:24:00"),
            said("Should I run azd provision?", "m4", 400, "10:30:00"),
            typed("no", "11:00:00"),
            said("OK.", "m5", 500, "11:05:00"),
        ],
    )
    write_lines(
        folder / "win1" / "subagents" / "agent-a.jsonl",
        [
            said("Lane a before.", "s1", 1_000, "09:30:00"),
            said("Lane a inside.", "s2", 2_000, "10:10:00"),
            said("Lane a after.", "s3", 4_000, "10:45:00"),
        ],
    )
    write_lines(
        folder / "late.jsonl",
        [
            typed(PARALLEL_CALL, "12:00:00"),
            said("Later run.", "m9", 50, "12:01:00"),
        ],
    )
    return folder


def rows(folder: Path, start=None, end=None) -> dict:
    mod = load_module(SCRIPT, "token_report")
    found = mod.parallel_rows(sorted(folder.glob("*.jsonl")), start, end)
    return {r.sid: r for r in found}


def cli(root: Path, *flags: str):
    return run_script(SCRIPT, "--all", "--root", str(root), "--parallel", *flags)


def test_the_window_counts_only_cost_inside_it(tmp_path):
    folder = make_project(tmp_path)
    row = rows(folder, at("10:00:00"), at("10:30:00"))["win1"]
    assert row.main == 200 + 300 + 400
    assert row.teammates == 2_000
    assert row.start == FROM
    assert row.end == TO
    assert row.date == "2026-12-05"


def test_the_window_counts_owner_messages_minutes_and_asks_inside_it(tmp_path):
    folder = make_project(tmp_path)
    row = rows(folder, at("10:00:00"), at("10:30:00"))["win1"]
    # "Answer in the window.", "File x." and "yes".
    assert row.owner_messages == 3
    # 0 (no counted assistant record before it) + 7 + 4
    assert row.active_minutes == pytest.approx(11.0)
    # "Which file?" only: the ask before --from and the one answered after
    # --to do not count.
    assert row.unblocked_asks == 1


def test_a_session_with_no_record_in_the_window_has_no_row(tmp_path):
    folder = make_project(tmp_path)
    assert set(rows(folder, at("10:00:00"), at("10:30:00"))) == {"win1"}


def test_without_a_window_every_record_counts(tmp_path):
    folder = make_project(tmp_path)
    found = rows(folder)
    assert set(found) == {"win1", "late"}
    row = found["win1"]
    assert row.main == 1_500
    assert row.teammates == 7_000
    assert row.owner_messages == 5
    # 0 + 10 (59, capped) + 7 + 4 + 10 (30, capped)
    assert row.active_minutes == pytest.approx(31.0)
    assert row.unblocked_asks == 3
    assert (row.start, row.end) == ("2026-12-05T09:00:00Z", "2026-12-05T11:05:00Z")


def test_a_lone_flag_leaves_the_other_end_open(tmp_path):
    folder = make_project(tmp_path)
    after = rows(folder, at("10:00:00"), None)
    assert set(after) == {"win1", "late"}
    assert after["win1"].main == 200 + 300 + 400 + 500
    assert after["win1"].end == "2026-12-05T11:05:00Z"
    before = rows(folder, None, at("10:30:00"))
    assert set(before) == {"win1"}
    assert before["win1"].main == 100 + 200 + 300 + 400
    assert before["win1"].start == "2026-12-05T09:00:00Z"


def test_a_record_with_no_timestamp_counts_only_without_flags(tmp_path):
    folder = make_project(tmp_path)
    append(folder / "win1.jsonl", said("No time.", "m0", 9_000, None))
    assert rows(folder)["win1"].main == 1_500 + 9_000
    wide = rows(folder, at("00:00:00"), at("23:59:59"))
    assert wide["win1"].main == 1_500


def test_a_millisecond_after_the_window_does_not_count(tmp_path):
    folder = make_project(tmp_path)
    append(folder / "win1.jsonl", said("Just after.", "m7", 70, "10:30:00.500"))
    row = rows(folder, at("10:00:00"), at("10:30:00"))["win1"]
    assert row.main == 200 + 300 + 400
    assert row.end == TO


def test_cli_window_prints_only_the_runs_rows(tmp_path):
    make_project(tmp_path)
    out = cli(tmp_path, "--from", FROM, "--to", TO)
    assert out.returncode == 0, out.stderr
    assert "win1" in out.stdout and "late" not in out.stdout
    for value in (FROM, TO, "2,000", "2,900"):
        assert value in out.stdout, value


def test_cli_reads_offsets_and_reads_a_time_without_one_as_utc(tmp_path):
    make_project(tmp_path)
    utc = cli(tmp_path, "--from", FROM, "--to", TO)
    offset = cli(
        tmp_path,
        "--from",
        "2026-12-05T05:00:00-05:00",
        "--to",
        "2026-12-05T05:30:00-05:00",
    )
    naive = cli(
        tmp_path,
        "--from",
        "2026-12-05T10:00:00",
        "--to",
        "2026-12-05T10:30:00",
    )
    assert utc.returncode == offset.returncode == naive.returncode == 0
    assert offset.stdout == utc.stdout
    assert naive.stdout == utc.stdout


def test_cli_without_flags_is_unchanged_by_an_enclosing_window(tmp_path):
    make_project(tmp_path)
    plain = cli(tmp_path)
    wide = cli(tmp_path, "--from", EARLY, "--to", LATE)
    assert plain.returncode == 0, plain.stderr
    assert wide.stdout == plain.stdout
    for value in ("2026-12-05T09:00:00Z", "2026-12-05T11:05:00Z", "7,000", "8,500"):
        assert value in plain.stdout, value


@pytest.mark.parametrize("flags", [("--from", FROM), ("--to", TO)])
def test_cli_refuses_a_window_without_parallel(tmp_path, flags):
    make_project(tmp_path)
    out = run_script(SCRIPT, "--all", "--root", str(tmp_path), *flags)
    assert out.returncode == 2
    assert "--parallel" in out.stderr


def test_cli_refuses_a_time_it_cannot_read(tmp_path):
    make_project(tmp_path)
    out = cli(tmp_path, "--from", "yesterday")
    assert out.returncode == 2
    assert "yesterday" in out.stderr
