#!/usr/bin/env python3
"""Where do the tokens go? Measure Claude Code transcripts and simulate restarts.

Usage:
  token-report.py [--project DIR] [--root DIR] [--cap N ...]   one project
  token-report.py --all [--root DIR] [--cap N ...]              all projects
  token-report.py --ship [--project DIR | --all] [--root DIR]
                                                                /ship cost per plan task
  token-report.py --parallel [--project DIR | --all] [--root DIR]
                  [--from TIME] [--to TIME]                     /parallel coordinators

Transcripts live under ``~/.claude/projects/<encoded cwd>/*.jsonl``. Prints
sessions, turns, total input tokens, average context per call, the largest
sessions, tool output by tool and by Bash command family, results over 15k
characters, and total input tokens under a "restart with a 45k handoff at N
tokens" policy for each ``--cap``. ``--dollars`` adds the cost in dollars
(input, cache writes, cache reads, output; Opus 5.5 list prices unless
``--prices`` says otherwise) and the restart simulation in dollars, where a
restart writes the handoff to the cache and drops the earlier context's
cache reads. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

RESTART_COST = 45_000
BIG_RESULT = 15_000
SUBCOMMAND_WORDS = {
    "git",
    "gh",
    "npm",
    "npx",
    "pnpm",
    "yarn",
    "python",
    "pytest",
    "ruff",
    "node",
}
USAGE_KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
FAMILY_RE = re.compile(r"(?:cd\s+\S+\s*(?:&&|;)\s*)*(\S+)")
SHIP_COMMANDS = {"ship", "/ship", "/agent-kit:ship"}
COMMAND_RE = re.compile(r"<command-name>\s*(.*?)\s*</command-name>", re.S)
PLAN_RE = re.compile(r"docs[\\/]+superpowers[\\/]+plans[\\/]+([\w.-]+\.md)")
TASK_RE = re.compile(r"^#{2,3} Task \d+", re.M)
SPEC_LINE = "**Spec:**"
DEFAULT_REFS = ("origin/HEAD", "origin/main", "origin/master", "main")
PARALLEL_COMMANDS = {"parallel", "/parallel", "/agent-kit:parallel"}
OWNER_CAP_MINUTES = 10
NOT_TYPED = (
    "<task-notification>",
    "<teammate-message",
    "<local-command-stdout>",
    "<local-command-caveat>",
    "<user-prompt-submit-hook>",
)
REMINDER_RE = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
# Dollars per million tokens: input, cache write (5-minute), cache read, output.
OPUS_5_5_PRICES = {"input": 4.0, "write": 5.0, "read": 0.20, "output": 20.0}
PRICE_KINDS = ("input", "write", "read", "output")
COST_WEIGHTS = {
    "input_tokens": 1.0,
    "cache_creation_input_tokens": 1.25,
    "cache_read_input_tokens": 0.1,
    "output_tokens": 5.0,
}


def encode_project(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", str(path))


@dataclass
class Report:
    sessions: int = 0
    turns: int = 0
    input_tokens: int = 0
    contexts: list[list[int]] = field(default_factory=list)
    per_session: list[tuple[str, int, int, float | None]] = field(default_factory=list)
    tool_chars: Counter = field(default_factory=Counter)
    tool_calls: Counter = field(default_factory=Counter)
    families: Counter = field(default_factory=Counter)
    big_results: list[tuple[int, str, str]] = field(default_factory=list)
    # per session: (input, cache write, cache read, output), one per message.id
    usages: list[list[tuple[int, int, int, int]]] = field(default_factory=list)


def family(command: str) -> str:
    match = FAMILY_RE.match(command.strip())
    word = match.group(1) if match else "?"
    if word in SUBCOMMAND_WORDS:
        sub = re.search(re.escape(word) + r"\s+(\S+)", command)
        word = f"{word} {sub.group(1)}" if sub else word
    return word


def result_text(block: dict) -> str:
    content = block.get("content")
    if isinstance(content, list):
        return "".join(x.get("text", "") for x in content if isinstance(x, dict))
    return content if isinstance(content, str) else ""


def scan(files: list[Path]) -> Report:
    report = Report()
    for path in files:
        report.sessions += 1
        tools: dict[str, tuple[str, dict]] = {}
        contexts: list[int] = []
        usages: list[tuple[int, int, int, int]] = []
        seen: set[str] = set()
        cost: float | None = None
        with path.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(record, dict):
                    continue
                kind = record.get("type")
                message = record.get("message") or {}
                if kind == "cost-state":
                    cost = record.get("totalCostUSD")
                elif kind == "assistant":
                    usage = message.get("usage")
                    if isinstance(usage, dict):
                        ctx = sum(int(usage.get(k) or 0) for k in USAGE_KEYS)
                        contexts.append(ctx)
                        report.turns += 1
                        report.input_tokens += ctx
                        mid = message.get("id")
                        if not mid or mid not in seen:
                            if mid:
                                seen.add(mid)
                            usages.append(
                                tuple(
                                    int(usage.get(k) or 0)
                                    for k in (*USAGE_KEYS, "output_tokens")
                                )
                            )
                    for block in message.get("content") or []:
                        if isinstance(block, dict) and (
                            block.get("type") == "tool_use"
                        ):
                            tools[block.get("id", "")] = (
                                block.get("name", "?"),
                                block.get("input") or {},
                            )
                            report.tool_calls[block.get("name", "?")] += 1
                elif kind == "user" and isinstance(message.get("content"), list):
                    for block in message["content"]:
                        if not (
                            isinstance(block, dict)
                            and block.get("type") == "tool_result"
                        ):
                            continue
                        text = result_text(block)
                        name, inp = tools.get(block.get("tool_use_id", ""), ("?", {}))
                        report.tool_chars[name] += len(text)
                        if name in ("Bash", "PowerShell"):
                            report.families[family(str(inp.get("command", "")))] += len(
                                text
                            )
                        if len(text) > BIG_RESULT:
                            what = (
                                inp.get("command")
                                or inp.get("file_path")
                                or inp.get("pattern")
                                or ""
                            )
                            report.big_results.append((len(text), name, str(what)[:80]))
        if usages:
            report.usages.append(usages)
        if contexts:
            report.contexts.append(contexts)
            report.per_session.append(
                (path.stem[:8], len(contexts), contexts[-1], cost)
            )
    return report


def records(path: Path):
    """Yield each JSON object of a JSONL transcript, skipping bad lines."""
    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict):
                yield record


def message_cost(usage: dict) -> float:
    """Cost-weighted tokens of one usage dict (missing keys count 0)."""
    return sum(w * float(usage.get(k) or 0) for k, w in COST_WEIGHTS.items())


def user_text(record: dict) -> str | None:
    """Text of a user record; None for tool results or any other shape."""
    message = record.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return None
        return "".join(str(b.get("text", "")) for b in content if isinstance(b, dict))
    return None


def runs_command(path: Path, commands: set[str]) -> bool:
    """Whether a user record of the transcript names one of ``commands``."""
    for record in records(path):
        if record.get("type") != "user":
            continue
        text = user_text(record)
        if text and any(name in commands for name in COMMAND_RE.findall(text)):
            return True
    return False


def is_ship_session(path: Path) -> bool:
    return runs_command(path, SHIP_COMMANDS)


@dataclass
class ShipRow:
    sid: str
    date: str
    main: float
    subagents: float
    peak: int
    tasks: int | None = None

    @property
    def total(self) -> float:
        return self.main + self.subagents

    @property
    def per_task(self) -> float | None:
        return self.total / self.tasks if self.tasks else None


def transcript_cost(
    path: Path, start: datetime | None = None, end: datetime | None = None
) -> tuple[float, int, str]:
    """(cost, peak context, date) of one transcript, each message.id once."""
    cost = 0.0
    peak = 0
    date = "-"
    seen: set[str] = set()
    for record in windowed(path, start, end):
        stamp = record.get("timestamp")
        if date == "-" and isinstance(stamp, str):
            date = stamp[:10]
        if record.get("type") != "assistant":
            continue
        message = record.get("message")
        if not isinstance(message, dict):
            continue
        usage = message.get("usage")
        if not isinstance(usage, dict):
            continue
        mid = message.get("id")
        if mid:
            if mid in seen:
                continue
            seen.add(mid)
        cost += message_cost(usage)
        peak = max(peak, sum(int(usage.get(k) or 0) for k in USAGE_KEYS))
    return cost, peak, date


def subagent_cost(
    path: Path, start: datetime | None = None, end: datetime | None = None
) -> float:
    """Summed cost of every ``<stem>/subagents/*.jsonl`` beside a transcript."""
    folder = path.parent / path.stem / "subagents"
    return sum(
        transcript_cost(sub, start, end)[0] for sub in sorted(folder.glob("*.jsonl"))
    )


def git_out(repo: Path, *args: str) -> str | None:
    """Stdout of ``git -C repo args``; None on any failure."""
    try:
        done = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def transcript_repo(path: Path) -> Path | None:
    """The first record ``cwd`` of a transcript that is an existing directory."""
    for record in records(path):
        cwd = record.get("cwd")
        if isinstance(cwd, str) and Path(cwd).is_dir():
            return Path(cwd)
    return None


def default_ref(repo: Path) -> str | None:
    for ref in DEFAULT_REFS:
        if git_out(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"):
            return ref
    return None


def plan_tasks(path: Path, repo: Path | None = None) -> int | None:
    """Task count of the plan a run named, read from the default branch."""
    repo = repo or transcript_repo(path)
    ref = default_ref(repo) if repo else None
    if repo is None or ref is None:
        return None
    names: list[str] = []
    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            names.extend(PLAN_RE.findall(line))
    seen: set[str] = set()
    for name in reversed(names):
        if name in seen:
            continue
        seen.add(name)
        text = git_out(repo, "show", f"{ref}:docs/superpowers/plans/{name}")
        if text is not None and SPEC_LINE in text:
            return len(TASK_RE.findall(text))
    return None


def ship_rows(files: list[Path], repo: Path | None = None) -> list[ShipRow]:
    rows: list[ShipRow] = []
    for path in files:
        if not is_ship_session(path):
            continue
        main, peak, date = transcript_cost(path)
        subagents = subagent_cost(path)
        tasks = plan_tasks(path, repo)
        rows.append(ShipRow(path.stem[:8], date, main, subagents, peak, tasks))
    return rows


def render_ship(rows: list[ShipRow]) -> str:
    if not rows:
        return "no /ship sessions found"

    def num(value: float | None) -> str:
        return "-" if value is None else f"{round(value):,}"

    def line(sid: str, date: str, values: list[float | None]) -> str:
        main, subagents, total, tasks, per_task, peak = (num(v) for v in values)
        cells = (
            f"{main:>12}  {subagents:>12}  {total:>12}  {tasks:>6}"
            f"  {per_task:>12}  {peak:>10}"
        )
        return f"{sid:<8}  {date:<10}  {cells}"

    out = [
        "cost = input + 1.25 x cache writes + 0.1 x cache reads + 5 x output",
        f"{'id':<8}  {'date':<10}  {'main':>12}  {'subagents':>12}  {'total':>12}"
        f"  {'tasks':>6}  {'per task':>12}  {'peak ctx':>10}",
    ]
    for row in sorted(rows, key=lambda r: (r.date, r.sid)):
        values = [row.main, row.subagents, row.total, row.tasks, row.per_task, row.peak]
        out.append(line(row.sid, row.date, values))
    per_task = [r.per_task for r in rows if r.per_task is not None]
    medians: list[float | None] = [
        statistics.median([getattr(r, attr) for r in rows])
        for attr in ("main", "subagents", "total")
    ]
    medians += [None, statistics.median(per_task) if per_task else None]
    medians.append(statistics.median([r.peak for r in rows]))
    out.append(line("median", "-", medians))
    return "\n".join(out)


def is_parallel_session(path: Path) -> bool:
    return runs_command(path, PARALLEL_COMMANDS)


def parse_stamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp


def window_time(value: str) -> datetime:
    """An ``--from``/``--to`` time; a time with no offset reads as UTC."""
    stamp = parse_stamp(value)
    if stamp is None:
        raise argparse.ArgumentTypeError(f"not an ISO 8601 time: {value}")
    return stamp


def windowed(
    path: Path, start: datetime | None, end: datetime | None
) -> Iterator[dict]:
    """Records of a transcript inside ``[start, end]``; a None bound is open.

    With no bound at all, every record (also those with no timestamp).
    """
    if start is None and end is None:
        yield from records(path)
        return
    for record in records(path):
        stamp = parse_stamp(record.get("timestamp"))
        if stamp is None:
            continue
        if start is not None and stamp < start:
            continue
        if end is not None and stamp > end:
            continue
        yield record


def assistant_text(record: dict) -> str:
    message = record.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    last = ""
    if isinstance(content, list):
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                last = str(block.get("text", ""))
    return last


def owner_stats(
    path: Path, start: datetime | None = None, end: datetime | None = None
) -> tuple[int, float, int]:
    """(owner messages, owner active minutes, unblocked asks) of a transcript."""
    messages = 0
    minutes = 0.0
    asks = 0
    last_time: datetime | None = None
    last_text = ""
    for record in windowed(path, start, end):
        kind = record.get("type")
        if kind == "assistant":
            last_time = parse_stamp(record.get("timestamp"))
            # The last assistant text block: records without one keep it.
            last_text = assistant_text(record) or last_text
            continue
        if kind != "user" or record.get("isMeta") or record.get("isCompactSummary"):
            continue
        text = user_text(record)
        if text is None or text.lstrip().startswith(NOT_TYPED):
            continue
        if not REMINDER_RE.sub("", text).strip():
            continue
        messages += 1
        now = parse_stamp(record.get("timestamp"))
        if last_time is not None and now is not None:
            gap = (now - last_time).total_seconds() / 60
            minutes += min(max(gap, 0.0), OWNER_CAP_MINUTES)
        if last_text.rstrip().endswith("?") and "Waiting on you" not in last_text:
            asks += 1
        last_text = ""  # an ask is answered once; later messages need new text
    return messages, minutes, asks


@dataclass
class ParallelRow:
    sid: str
    start: str
    end: str
    date: str
    main: float
    teammates: float
    owner_messages: int
    active_minutes: float
    unblocked_asks: int

    @property
    def total(self) -> float:
        return self.main + self.teammates


def span(
    path: Path, start: datetime | None = None, end: datetime | None = None
) -> tuple[str, str]:
    stamps = [parse_stamp(r.get("timestamp")) for r in windowed(path, start, end)]
    found = [s for s in stamps if s is not None]
    if not found:
        return "-", "-"
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return (
        found[0].astimezone(UTC).strftime(fmt),
        found[-1].astimezone(UTC).strftime(fmt),
    )


def parallel_rows(
    files: list[Path],
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[ParallelRow]:
    rows: list[ParallelRow] = []
    for path in files:
        if not is_parallel_session(path):
            continue
        first, last = span(path, start, end)
        if (start is not None or end is not None) and first == "-":
            continue  # no main-transcript record in the window: no row
        teammates = subagent_cost(path, start, end)
        messages, minutes, asks = owner_stats(path, start, end)
        rows.append(
            ParallelRow(
                path.stem[:8],
                first,
                last,
                first[:10],
                transcript_cost(path, start, end)[0],
                teammates,
                messages,
                minutes,
                asks,
            )
        )
    return rows


def render_parallel(rows: list[ParallelRow]) -> str:
    if not rows:
        return "no /parallel sessions found"

    def line(sid, start, end, date, vals) -> str:
        main, mates, total, msgs, mins, asks = (round(v) for v in vals)
        cells = (
            f"{main:>12,}  {mates:>12,}  {total:>12,}  {msgs:>10,}"
            f"  {mins:>10,}  {asks:>14,}"
        )
        return f"{sid:<8}  {start:<20}  {end:<20}  {date:<10}  {cells}"

    out = [
        "cost = input + 1.25 x cache writes + 0.1 x cache reads + 5 x output; "
        "teammates = every subagents/*.jsonl transcript of the session "
        "(lanes and gate or review subagents)",
        "owner active minutes = for each owner message, the time since the "
        "previous assistant record, capped at 10 min (a proxy)",
        f"{'id':<8}  {'start':<20}  {'end':<20}  {'date':<10}  {'main':>12}"
        f"  {'teammates':>12}  {'total':>12}  {'owner msgs':>10}"
        f"  {'active min':>10}  {'unblocked asks':>14}",
    ]
    metrics = (
        "main",
        "teammates",
        "total",
        "owner_messages",
        "active_minutes",
        "unblocked_asks",
    )
    ordered = sorted(rows, key=lambda r: (r.start, r.sid))
    for r in ordered:
        vals = [getattr(r, a) for a in metrics]
        out.append(line(r.sid, r.start, r.end, r.date, vals))
    sums = [sum(getattr(r, a) for r in ordered) for a in metrics]
    out.append(line("total", "-", "-", "-", sums))
    return "\n".join(out)


def simulate(contexts: list[list[int]], cap: int, restart: int = RESTART_COST) -> int:
    total = 0
    for session in contexts:
        offset = 0
        for ctx in session:
            effective = ctx - offset
            if effective > cap:
                offset = ctx - restart
                effective = restart
            total += effective
    return total


def simulate_dollars(
    usages: list[list[tuple[int, int, int, int]]],
    cap: int | None,
    prices: dict[str, float],
    restart: int = RESTART_COST,
) -> float:
    """Dollar cost of the sessions, restarting with a handoff above ``cap``.

    ``cap=None`` is the cost as recorded. A restart call writes the handoff
    and its own new tokens to the cache and reads nothing; later calls read
    only what came after the restart.
    """
    p_in, p_write, p_read, p_out = (prices[k] / 1e6 for k in PRICE_KINDS)
    total = 0.0
    for session in usages:
        offset = 0
        for inp, write, read, out in session:
            fixed = p_in * inp + p_write * write + p_out * out
            if cap is not None and inp + write + read - offset > cap:
                offset = inp + write + read - restart
                total += fixed + p_write * restart
                continue
            total += fixed + p_read * max(0, read - offset)
    return total


def render_dollars(report: Report, caps: list[int], prices: dict[str, float]) -> str:
    rates = " / ".join(f"${prices[k]:g}" for k in PRICE_KINDS)
    kinds = "input / cache write / cache read / output"
    out = [f"dollar cost ({kinds} per MTok: {rates}):"]
    parts = [0.0] * 4
    for session in report.usages:
        for call in session:
            for i, kind in enumerate(PRICE_KINDS):
                parts[i] += prices[kind] * call[i] / 1e6
    base = sum(parts)
    out.append(f"  as recorded: ${base:,.2f}")
    names = ("input", "cache writes", "cache reads", "output")
    share = "  ".join(
        f"{n} {100 * v / base:.0f}%" if base else f"{n} 0%"
        for n, v in zip(names, parts, strict=True)
    )
    out.append(f"  split: {share}")
    for cap in caps:
        cost = simulate_dollars(report.usages, cap, prices)
        saved = 100 * (1 - cost / base) if base else 0
        out.append(f"  restart at {cap:,}: ${cost:,.2f}  ({saved:.0f}% less)")
    return "\n".join(out)


def render(report: Report, caps: list[int]) -> str:
    out: list[str] = []
    out.append(f"sessions: {report.sessions}   turns: {report.turns:,}")
    out.append(f"total input tokens (all turns): {report.input_tokens:,}")
    avg = report.input_tokens // report.turns if report.turns else 0
    out.append(f"avg context per call: {avg:,}")
    out.append("")
    out.append("largest sessions by end context (id, turns, end ctx, cost):")
    for sid, turns, end, cost in sorted(report.per_session, key=lambda r: -r[2])[:10]:
        cost_text = f"${cost:.2f}" if isinstance(cost, int | float) else "-"
        out.append(f"  {sid}  {turns:>5}  {end:>9,}  {cost_text}")
    out.append("")
    total_chars = sum(report.tool_chars.values()) or 1
    out.append("tool output by tool (chars, calls, share):")
    for name, chars in report.tool_chars.most_common(10):
        share = 100 * chars // total_chars
        out.append(f"  {name:22s} {chars:>12,} {report.tool_calls[name]:>6}  {share}%")
    out.append("")
    out.append("Bash output by command family (chars):")
    for name, chars in report.families.most_common(15):
        out.append(f"  {chars:>12,}  {name}")
    out.append("")
    out.append(f"results over {BIG_RESULT:,} chars: {len(report.big_results)}")
    for chars, name, what in sorted(report.big_results, reverse=True)[:10]:
        out.append(f"  {chars:>9,}  {name:10s} {what}")
    out.append("")
    out.append(f"restart simulation ({RESTART_COST:,}-token restart):")
    for cap in caps:
        simulated = simulate(report.contexts, cap)
        saved = (
            100 * (1 - simulated / report.input_tokens) if report.input_tokens else 0
        )
        out.append(f"  cap {cap:,}: {simulated:,}  ({saved:.0f}% fewer)")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--project",
        default=".",
        help="project directory (default: cwd)",
    )
    parser.add_argument("--all", action="store_true", help="scan every project folder")
    parser.add_argument(
        "--root",
        default=str(Path.home() / ".claude" / "projects"),
    )
    parser.add_argument(
        "--cap",
        type=int,
        nargs="*",
        default=[150_000, 200_000, 300_000],
    )
    parser.add_argument(
        "--ship",
        action="store_true",
        help="one row per /ship session: main, subagent and total cost, plan tasks, "
        "cost per task, peak context",
    )
    parser.add_argument(
        "--parallel",
        action="store_true",
        help="one row per /parallel coordinator session: cost, teammates, "
        "owner messages, active minutes, unblocked asks",
    )
    parser.add_argument(
        "--from",
        dest="start",
        type=window_time,
        help="with --parallel: count only records at or after this ISO 8601 time",
    )
    parser.add_argument(
        "--to",
        dest="end",
        type=window_time,
        help="with --parallel: count only records at or before this ISO 8601 time",
    )
    parser.add_argument(
        "--dollars",
        action="store_true",
        help="add the cost in dollars and the restart simulation in dollars",
    )
    parser.add_argument(
        "--prices",
        type=float,
        nargs=4,
        metavar=("INPUT", "WRITE", "READ", "OUTPUT"),
        help="dollars per MTok for --dollars (default: Opus 5.5 list prices)",
    )
    args = parser.parse_args(argv)
    if (args.start is not None or args.end is not None) and not args.parallel:
        parser.error("--from and --to need --parallel")
    if args.start is not None and args.end is not None and args.start > args.end:
        parser.error("--from is later than --to")
    root = Path(args.root)
    if args.all:
        files = sorted(root.glob("*/*.jsonl")) if root.is_dir() else []
    else:
        folder = root / encode_project(Path(args.project).resolve())
        files = sorted(folder.glob("*.jsonl")) if folder.is_dir() else []
    if not files:
        print("no transcripts found")
        return 0
    if args.parallel:
        print(render_parallel(parallel_rows(files, args.start, args.end)))
        return 0
    if args.ship:
        repo = None if args.all else Path(args.project).resolve()
        print(render_ship(ship_rows(files, repo)))
        return 0
    report = scan(files)
    print(render(report, args.cap))
    if args.dollars:
        prices = (
            dict(zip(PRICE_KINDS, args.prices, strict=True))
            if args.prices
            else OPUS_5_5_PRICES
        )
        print()
        print(render_dollars(report, args.cap, prices))
    return 0


if __name__ == "__main__":
    sys.exit(main())
