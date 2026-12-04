#!/usr/bin/env python3
"""Lint a spec, hash it, or verify its gate record.

    python spec-lint.py SPEC.md [--root DIR]            # lint
    python spec-lint.py --hash SPEC.md                  # print the spec hash
    python spec-lint.py --verify-record SPEC.md [--root DIR]

Lint prints one ``SPEC:LINE: RULE message`` line per violation, then a summary.
Rules (text in fenced code blocks is ignored by all of them):

- L1-status: a ``- **Status:**`` bullet: draft, approved, implemented, superseded.
- L2-date: a ``- **Date:** YYYY-MM-DD`` bullet.
- L3-section: H2 sections Purpose, Scope, Design (or Structure), Decisions,
  Success criteria (case-insensitive prefix match).
- L4-out-of-scope: an ``**Out:**`` label (``**Out (later):**`` too) in Scope,
  or an ``## Out of scope`` section, followed by at least one list item.
- L5-placeholder: no TBD, TODO, FIXME (upper case), ??? or "as discussed" (any
  case) outside backticks and double quotes; no "etc." outside them in Scope or
  Success criteria.
- L6-empty: no heading followed by a same-or-higher-level heading (or the end of
  the file) with nothing in between.
- L7-criterion: for specs dated before 2026-12-04, each top-level list item
  under Success criteria has a backticked span or a verification word (test,
  pytest, run, command, exit, output, prints, returns, asserts, manual, verify,
  check).
- L8-path: each backticked repo path in Scope, before its Out label (the files
  the spec changes), exists under the root, unless a line of the spec has both
  that path and "(new)". Paths elsewhere may belong to another folder or repo;
  the reviewer checks those.
- L9-coverage: only when CLAUDE_KIT_GRILL=1 and the Date parses to a date on
  or after 2026-10-01: a ``## Coverage`` section with one ``- **<Area>:**``
  bullet per area in skills/grill/coverage.md (next to this script's folder),
  each with text, and ``N/A`` followed by a reason. Continuation lines count;
  unknown areas are ignored; the first of two bullets for an area is checked.
  An unreadable coverage.md, or one with no areas, is itself a violation.
- L7-table: for specs dated 2026-12-04 or later (or with no valid Date):
  Success criteria hold exactly one table with the columns # | Criterion |
  Check | Command | Pass | When and a separator row; every row has 6
  non-empty cells (``|`` inside backticks stays in its cell); # counts 1, 2,
  3 with no gaps; Check is test, eval, measure, ui, judge or manual (backticks
  allowed); Command has a backticked span unless Check is manual; When starts
  with "before merge" or "after merge", and "after merge" is followed by ":"
  and a trigger; an eval row's Pass is "all runs pass (threshold 1.0)".
- L10-eval-row: same dates: when a backticked path in Scope before its Out
  label lies in a plugin root (the nearest ancestor, up to the root, holding
  .claude-plugin/plugin.json, whether or not the path exists) and is
  skills/**/*.md, commands/*.md or under hooks/ there, the table has an eval
  row whose When starts with "before merge", or a Decisions item starts with
  "No eval:" (bold allowed) followed by a reason.

Plans (files whose folder is named ``plans``) get the plan rules instead:
P1-status, P2-date (as L1, L2); P3-header (``**Goal:**`` and one-path
``**Spec:**`` lines before the first task); P4-spec-gated (that spec has a valid
gate record); P5-tasks (``### Task N:`` numbered 1..N); P6-task-parts (each task
has a Files line; a step that runs a command - ``Run`` then a backticked
command, or a command fence - and states its output - a later ``Expected:``,
or ``Expected:`` or an arrow after the command; and "commit" in a step's bullet
line or a ``git commit`` in a fence, unless its Files line says none);
P7-placeholder (as L5, without "etc."); P8-empty (as L6); P9-path
(``- Modify:`` paths outside parentheses exist, or a Create or Test bullet of
this or an earlier task names them);
P10-depends (each task has at most one ``**Depends on:**`` line, valued
``none`` or ``Task N`` items, comma-separated, naming distinct earlier tasks);
P11-git-mv-add (no ``git add`` after a ``git mv`` in the same task names a
source the move took away; bare ``git mv``/``git add`` in fence lines and
backtick spans, split on ``&&`` and ``;``);
P12-waits-on-user (inside a task, no line outside fences and backtick spans
contains, as whole words in any case: ask(s) the user, wait(s) for the user,
wait for their, the user approves/confirms/chooses/picks/signs in/logs in,
or AskUserQuestion; ``## Your checks`` and text outside tasks are not
checked).

--hash prints the SHA-256 of the spec with line endings normalised and its
first Status bullet removed, so approving a spec keeps the same hash.
--verify-record checks docs/superpowers/gates/<spec file name> under the root:
it must exist, say ``- **Verdict:** pass`` and carry the current hash in
``- **Spec SHA-256:**``. Prints ok/missing/not passed/stale; exits 0 only for ok.

For a plan, --hash also unticks ``- [x]`` boxes outside fences, and
--verify-record checks docs/superpowers/gates/plans/<plan file name>: Verdict
pass, or pass-with-decisions with ``- **Decisions approved:** YYYY-MM-DD``, and
``- **Plan SHA-256:**`` / ``- **Spec SHA-256:**`` equal to the current hashes of
the plan and of the spec its ``**Spec:**`` line names. Prints ok, missing, not
passed, stale or decisions not approved.

The root defaults to ``git rev-parse --show-toplevel`` from the spec's folder,
else the folder three levels above it (the parent of ``docs/``). Exits 0 when
clean, 1 on violations, 2 on bad usage or an unreadable file.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shlex
import subprocess
import sys
from datetime import date
from pathlib import Path, PurePosixPath

STATUSES = ("draft", "approved", "implemented", "superseded")
REQUIRED = (
    ("Purpose", ("purpose",)),
    ("Scope", ("scope",)),
    ("Design", ("design", "structure")),
    ("Decisions", ("decisions",)),
    ("Success criteria", ("success criteria",)),
)
VERIFY_WORDS = (
    "test pytest run command exit output prints returns asserts manual verify check"
)

STATUS_RE = re.compile(r"^- \*\*Status:\*\*\s*(.*?)\s*$")
DATE_RE = re.compile(r"^- \*\*Date:\*\*\s*(.*?)\s*$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
SPAN_RE = re.compile(r"`([^`\n]+)`")
WAITS_RE = re.compile(
    r"\b(?:asks? the user|waits? for the user|wait for their"
    r"|the user (?:approves|confirms|chooses|picks|signs in|logs in)"
    r"|AskUserQuestion)\b",
    re.IGNORECASE,
)
WAITS_MESSAGE = "step waits for the user; move it to '## Your checks'"
QUOTED_RE = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”")
OUT_RE = re.compile(r"\*\*Out\b[^*\n]*:\*\*")
PLACEHOLDER_RE = re.compile(r"\b(TBD|TODO|FIXME)\b|\?\?\?|\b(?i:as discussed)\b")
ETC_RE = re.compile(r"\betc\.", re.I)
ITEM_RE = re.compile(r"^(?:[-*]|\d+\.)\s+")
VERIFY_RE = re.compile(r"\b(" + "|".join(VERIFY_WORDS.split()) + r")\b", re.I)
LINE_SUFFIX_RE = re.compile(r":\d+(-\d+)?$")
NOT_A_PATH = ("<", ">", "*", "$", "{", "://")
GATES = Path("docs") / "superpowers" / "gates"
VERDICT_PASS_RE = re.compile(r"^- \*\*Verdict:\*\*\s*pass\s*$", re.M)
RECORD_HASH_RE = re.compile(r"^- \*\*Spec SHA-256:\*\*\s*([0-9a-f]{64})\s*$", re.M)
PLAN_RULES = {
    "L1-status": "P1-status",
    "L2-date": "P2-date",
    "L5-placeholder": "P7-placeholder",
    "L6-empty": "P8-empty",
}
TASK_TITLE_RE = re.compile(r"^Task\s+(\d+)\s*:")
GOAL_RE = re.compile(r"^\*\*Goal:\*\*")
SPEC_LINE_RE = re.compile(r"^\*\*Spec:\*\*")
FILES_RE = re.compile(r"^\*\*Files:\*\*")
STEP_RE = re.compile(r"^\s*- \[[ xX]\] \*\*(Step \d+[^*]*)\*\*")
COMMIT_RE = re.compile(r"\bcommit", re.I)
RUN_RE = re.compile(r"\bRun\b")
ARROW_RE = re.compile(r"→\s*\S")  # "Run: `cmd` → result" states the output
NO_FILES_RE = re.compile(r"^\*\*Files:\*\*\s*none\b", re.I)
PARENS_RE = re.compile(r"\([^)]*\)")
COMMAND_TAGS = ("", "bash", "sh", "shell", "powershell", "pwsh", "console")
FILE_ITEM_RE = re.compile(r"^- (Create|Modify|Test):(.*)$")
CHECKED_RE = re.compile(r"^(\s*)- \[[xX]\]")
VERDICT_RE = re.compile(r"^- \*\*Verdict:\*\*\s*(\S+)\s*$", re.M)
PLAN_HASH_RE = re.compile(r"^- \*\*Plan SHA-256:\*\*\s*([0-9a-f]{64})\s*$", re.M)
APPROVED_RE = re.compile(
    r"^- \*\*Decisions approved:\*\*\s*\d{4}-\d{2}-\d{2}\s*$", re.M
)
DEPENDS_RE = re.compile(r"^\s*(?:- )?\*\*Depends on:\*\*\s*(.*?)\s*$")
DEPENDS_ITEM_RE = re.compile(r"^Task (\d+)$")
COVERAGE_FROM = date(2026, 10, 1)
TABLE_FROM = date(2026, 12, 4)
CRITERIA_COLUMNS = ("#", "Criterion", "Check", "Command", "Pass", "When")
CHECK_TYPES = ("test", "eval", "measure", "ui", "judge", "manual")
EVAL_PASS = "all runs pass (threshold 1.0)"
SEPARATOR_CELL_RE = re.compile(r"^:?-+:?$")
AFTER_MERGE_RE = re.compile(r"^after merge:\s*\S")
NO_EVAL_RE = re.compile(r"^[-*]\s+(?:\*\*)?No eval:(?:\*\*)?\s*\S")
COVERAGE_FILE = Path(__file__).resolve().parent.parent / "skills" / "grill"
COVERAGE_FILE = COVERAGE_FILE / "coverage.md"
AREA_RE = re.compile(r"^- \*\*([^*]+?):\*\*(.*)$")
NA_STRIP = ":-–—.*_ "

Line = tuple[int, str, bool]  # (line number, text, inside a code fence)


def parse(text: str) -> list[Line]:
    """Split text into numbered lines, flagging fenced code (fence lines too).

    Fences follow CommonMark: a fence closes only on a run of the same character
    at least as long with nothing after it, so a ```` fence can hold a ``` one,
    and a backtick fence's info string cannot contain a backtick.
    """
    out: list[Line] = []
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE_RE.match(line)
        if match:
            run, rest = match.groups()
            if fence is None and not (run[0] == "`" and "`" in rest):
                fence = run
                out.append((number, line, True))
                continue
            if fence and run[0] == fence[0] and len(run) >= len(fence):
                if not rest.strip():
                    fence = None
                    out.append((number, line, True))
                    continue
        out.append((number, line, fence is not None))
    return out


def headings(lines: list[Line]) -> list[tuple[int, int, str]]:
    """(line number, level, title) for every heading outside code fences."""
    found = []
    for number, line, code in lines:
        match = None if code else HEADING_RE.match(line)
        if match:
            found.append((number, len(match.group(1)), match.group(2)))
    return found


def sections(lines: list[Line]) -> dict[str, tuple[int, list[Line]]]:
    """H2 title -> (heading line, lines up to the next H1 or H2)."""
    out: dict[str, tuple[int, list[Line]]] = {}
    current = None
    for entry in lines:
        number, line, code = entry
        match = None if code else HEADING_RE.match(line)
        if match and len(match.group(1)) <= 2:
            current = match.group(2) if len(match.group(1)) == 2 else None
            if current is not None and current not in out:
                out[current] = (number, [])
            continue
        if current is not None:
            out[current][1].append(entry)
    return out


def find(secs: dict, prefixes: tuple[str, ...]) -> tuple[int, list[Line]] | None:
    for title, body in secs.items():
        if title.lower().startswith(prefixes):
            return body
    return None


def strip_spans(line: str) -> str:
    """The line without backticked spans and double-quoted text."""
    return QUOTED_RE.sub("", SPAN_RE.sub("", line))


def check_status_date(lines: list[Line]) -> list[tuple[int, str, str]]:
    out = []
    status = [(n, STATUS_RE.match(t)) for n, t, c in lines if not c]
    status = [(n, m) for n, m in status if m]
    if not status:
        out.append((1, "L1-status", "missing '- **Status:**' bullet"))
    else:
        number, match = status[0]
        word = match.group(1).split(" ")[0].strip("*").lower()
        if word not in STATUSES:
            out.append((number, "L1-status", f"invalid Status {match.group(1)!r}"))
    date = [(n, DATE_RE.match(t)) for n, t, c in lines if not c]
    date = [(n, m) for n, m in date if m]
    if not date:
        out.append((1, "L2-date", "missing '- **Date:**' bullet"))
    elif not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date[0][1].group(1)):
        out.append((date[0][0], "L2-date", "Date is not YYYY-MM-DD"))
    return out


def check_sections(secs: dict) -> list[tuple[int, str, str]]:
    out = []
    for name, prefixes in REQUIRED:
        if find(secs, prefixes) is None:
            out.append((1, "L3-section", f"missing section '## {name}'"))
    return out


def has_item_after(body: list[Line]) -> bool:
    """Whether an ``**Out...:**`` label in the body is followed by a list item."""
    seen = False
    for _, line, code in body:
        if code:
            continue
        if OUT_RE.search(line):
            seen = True
        elif seen and ITEM_RE.match(line.strip()):
            return True
    return False


def check_out_of_scope(secs: dict) -> list[tuple[int, str, str]]:
    separate = find(secs, ("out of scope",))
    if separate and any(ITEM_RE.match(t.strip()) for _, t, c in separate[1] if not c):
        return []
    scope = find(secs, ("scope",))
    if scope is None:
        return []  # already reported by L3
    if has_item_after(scope[1]):
        return []
    return [(scope[0], "L4-out-of-scope", "no '**Out:**' list in Scope")]


def check_placeholders(lines: list[Line], secs: dict) -> list[tuple[int, str, str]]:
    out = []
    for number, line, code in lines:
        if code:
            continue
        match = PLACEHOLDER_RE.search(strip_spans(line))
        if match:
            out.append((number, "L5-placeholder", f"placeholder {match.group(0)!r}"))
    for prefixes in (("scope",), ("success criteria",)):
        body = find(secs, prefixes)
        for number, line, code in body[1] if body else []:
            if not code and ETC_RE.search(strip_spans(line)):
                out.append((number, "L5-placeholder", "'etc.' in a requirement"))
    return out


def check_empty(lines: list[Line]) -> list[tuple[int, str, str]]:
    heads = headings(lines)
    head_lines = {number for number, _, _ in heads}
    out = []
    for index, (number, level, title) in enumerate(heads):
        nxt = heads[index + 1] if index + 1 < len(heads) else None
        end = nxt[0] if nxt else len(lines) + 1
        content = any(
            line.strip() and n not in head_lines
            for n, line, _ in lines
            if number < n < end
        )
        if not content and (nxt is None or nxt[1] <= level):
            out.append((number, "L6-empty", f"empty section {title!r}"))
    return out


def check_criteria(secs: dict) -> list[tuple[int, str, str]]:
    body = find(secs, ("success criteria",))
    if body is None:
        return []
    items: list[tuple[int, list[str]]] = []
    for number, line, code in body[1]:
        if not code and ITEM_RE.match(line):
            items.append((number, [line]))
        elif items:
            items[-1][1].append(line)
    out = []
    for number, text in items:
        joined = "\n".join(text)
        if not SPAN_RE.search(joined) and not VERIFY_RE.search(joined):
            out.append((number, "L7-criterion", "criterion names no verification"))
    return out


def table_rules_apply(lines: list[Line]) -> bool:
    """Whether the table rules replace L7-criterion (Date on or after the gate)."""
    when = spec_date(lines)
    return when is None or when >= TABLE_FROM


def split_row(line: str) -> list[str]:
    """Cells of a table row; ``|`` inside backticks or after ``\\`` stays in."""
    text = line.strip()
    text = text[1:] if text.startswith("|") else text
    text = text[:-1] if text.endswith("|") and not text.endswith("\\|") else text
    cells, cell, ticks, escaped = [], "", False, False
    for ch in text:
        if ch == "|" and not ticks and not escaped:
            cells.append(cell.strip())
            cell = ""
        else:
            ticks = ticks != (ch == "`")
            cell += ch
        escaped = ch == "\\" and not escaped
    cells.append(cell.strip())
    return cells


def criteria_tables(body: list[Line]) -> list[list[tuple[int, str]]]:
    """Runs of consecutive table lines (outside fences) in a section body."""
    tables: list[list[tuple[int, str]]] = []
    last = None
    for number, line, code in body:
        if code or not line.strip().startswith("|"):
            last = None
            continue
        if last is None:
            tables.append([])
        tables[-1].append((number, line))
        last = number
    return tables


def table_rows(secs: dict) -> list[tuple[int, dict[str, str]]]:
    """Rows of the criteria table as (line, column -> cell); [] if malformed."""
    body = find(secs, ("success criteria",))
    tables = criteria_tables(body[1]) if body else []
    if not tables or len(tables[0]) < 2:
        return []
    if tuple(split_row(tables[0][0][1])) != CRITERIA_COLUMNS:
        return []
    rows = []
    for number, line in tables[0][2:]:
        cells = split_row(line)
        if len(cells) == len(CRITERIA_COLUMNS):
            rows.append((number, dict(zip(CRITERIA_COLUMNS, cells, strict=True))))
    return rows


def row_problems(position: int, row: dict[str, str]) -> list[str]:
    out = [f"empty {col} cell" for col in CRITERIA_COLUMNS if not row[col]]
    if row["#"] and row["#"] != str(position):
        out.append(f"row number {row['#']}, expected {position}")
    kind = row["Check"].replace("`", "").strip()
    if row["Check"] and kind not in CHECK_TYPES:
        out.append(f"unknown check type {row['Check']}")
    if row["Command"] and kind != "manual" and not SPAN_RE.search(row["Command"]):
        out.append("Command has no backticked command")
    when = row["When"]
    if when and not when.startswith(("before merge", "after merge")):
        out.append("When must start with 'before merge' or 'after merge'")
    elif when.startswith("after merge") and not AFTER_MERGE_RE.match(when):
        out.append("after merge row names no trigger")
    if kind == "eval" and row["Pass"] and row["Pass"] != EVAL_PASS:
        out.append(f"eval row Pass must be '{EVAL_PASS}'")
    return out


def check_table(secs: dict) -> list[tuple[int, str, str]]:
    body = find(secs, ("success criteria",))
    if body is None:
        return []  # already reported by L3
    tables = criteria_tables(body[1])
    if not tables:
        return [(body[0], "L7-table", "no criteria table in Success criteria")]
    out = []
    if len(tables) > 1:
        msg = "more than one table in Success criteria"
        out.append((tables[1][0][0], "L7-table", msg))
    table = tables[0]
    if tuple(split_row(table[0][1])) != CRITERIA_COLUMNS:
        msg = "columns must be " + " | ".join(CRITERIA_COLUMNS)
        return out + [(table[0][0], "L7-table", msg)]
    sep = split_row(table[1][1]) if len(table) > 1 else []
    if len(sep) != len(CRITERIA_COLUMNS) or not all(
        SEPARATOR_CELL_RE.match(c) for c in sep
    ):
        msg = "table header has no separator row"
        return out + [(table[0][0], "L7-table", msg)]
    if len(table) < 3:
        msg = "criteria table has no rows"
        return out + [(table[0][0], "L7-table", msg)]
    for position, (number, line) in enumerate(table[2:], 1):
        cells = split_row(line)
        if len(cells) != len(CRITERIA_COLUMNS):
            msg = f"row has {len(cells)} cells, expected 6"
            if line.count("`") % 2:
                msg += " (unbalanced backtick?)"
            out.append((number, "L7-table", msg))
            continue
        row = dict(zip(CRITERIA_COLUMNS, cells, strict=True))
        out += [(number, "L7-table", m) for m in row_problems(position, row)]
    return out


def plugin_root_of(path: str, root: Path) -> PurePosixPath | None:
    """Nearest ancestor of path (up to the root) that holds a plugin manifest."""
    for parent in PurePosixPath(path).parents:
        if (root / parent / ".claude-plugin" / "plugin.json").is_file():
            return parent
    return None


def changes_prompt(path: str, root: Path) -> bool:
    """Whether path is a skill, command or hook file of a plugin."""
    base = plugin_root_of(path, root)
    if base is None:
        return False
    parts = PurePosixPath(path).relative_to(base).parts
    suffix = PurePosixPath(path).suffix
    if parts[0] == "skills":
        return len(parts) >= 2 and suffix == ".md"
    if parts[0] == "commands":
        return len(parts) == 2 and suffix == ".md"
    return parts[0] == "hooks"


def check_eval_row(secs: dict, root: Path) -> list[tuple[int, str, str]]:
    for number, line in in_scope(secs):
        for span in SPAN_RE.findall(line):
            path = LINE_SUFFIX_RE.sub("", span)
            if not looks_like_path(path) or not changes_prompt(path, root):
                continue
            for _, row in table_rows(secs):
                kind = row["Check"].replace("`", "").strip()
                if kind == "eval" and row["When"].startswith("before merge"):
                    return []
            decisions = find(secs, ("decisions",))
            for _, text, code in decisions[1] if decisions else []:
                if not code and NO_EVAL_RE.match(text):
                    return []
            msg = (
                f"{span} changes a plugin skill, command or hook: add a "
                "before merge eval row or a 'No eval:' decision"
            )
            return [(number, "L10-eval-row", msg)]
    return []


def looks_like_path(span: str) -> bool:
    if "/" not in span or any(ch.isspace() for ch in span):
        return False
    if any(bad in span for bad in NOT_A_PATH) or span.startswith(("-", "~")):
        return False
    return bool(Path(span).suffix) or span.endswith("/")


def in_scope(secs: dict) -> list[tuple[int, str]]:
    """Prose lines of the Scope section before its ``**Out...:**`` label."""
    scope = find(secs, ("scope",))
    out = []
    for number, line, code in scope[1] if scope else []:
        if not code and OUT_RE.search(line):
            break
        if not code:
            out.append((number, line))
    return out


def check_paths(
    lines: list[Line], secs: dict, root: Path
) -> list[tuple[int, str, str]]:
    prose = [(n, t) for n, t, c in lines if not c]
    new = {s for _, t in prose if "(new)" in t for s in SPAN_RE.findall(t)}
    out = []
    for number, line in in_scope(secs):
        for span in SPAN_RE.findall(line):
            if not looks_like_path(span) or span in new:
                continue
            path = LINE_SUFFIX_RE.sub("", span)
            if not (root / path).exists():
                out.append((number, "L8-path", f"path not found: {span}"))
    return out


def grill_on() -> bool:
    return os.environ.get("CLAUDE_KIT_GRILL") == "1"


def coverage_areas(path: Path | None = None) -> list[str] | None:
    """Area names from coverage.md's ``## Areas`` bullets; None if unreadable."""
    try:
        text = (path or COVERAGE_FILE).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    body = find(sections(parse(text)), ("areas",))
    if body is None:
        return []
    found = []
    for _, line, code in body[1]:
        match = None if code else AREA_RE.match(line)
        if match:
            found.append(match.group(1).strip())
    return found


def spec_date(lines: list[Line]) -> date | None:
    for _, line, code in lines:
        match = None if code else DATE_RE.match(line)
        if match:
            try:
                return date.fromisoformat(match.group(1))
            except ValueError:
                return None
    return None


def coverage_entries(body: list[Line]) -> dict[str, tuple[int, str]]:
    """Lowercased area -> (line, text incl. continuation lines); first wins."""
    entries: dict[str, tuple[int, list[str]]] = {}
    current = None
    for number, line, code in body:
        match = None if code else AREA_RE.match(line)
        if match:
            key = match.group(1).strip().lower()
            current = None if key in entries else key
            if current:
                entries[key] = (number, [match.group(2)])
        elif code or ITEM_RE.match(line):
            current = None
        elif current and line[:1].isspace() and line.strip():
            entries[current][1].append(line)
        elif line.strip():
            current = None
    return {k: (n, " ".join(t).strip()) for k, (n, t) in entries.items()}


def check_coverage(
    lines: list[Line], secs: dict, areas_file: Path | None = None
) -> list[tuple[int, str, str]]:
    if not grill_on():
        return []
    when = spec_date(lines)
    if when is None or when < COVERAGE_FROM:
        return []
    path = areas_file or COVERAGE_FILE
    areas = coverage_areas(path)
    if not areas:
        return [(1, "L9-coverage", f"cannot read coverage areas: {path}")]
    body = find(secs, ("coverage",))
    if body is None:
        return [(1, "L9-coverage", "missing section '## Coverage'")]
    entries = coverage_entries(body[1])
    out = []
    for area in areas:
        entry = entries.get(area.lower())
        if entry is None:
            out.append((body[0], "L9-coverage", f"no entry for area {area!r}"))
            continue
        number, text = entry
        text = text.strip("*_ ")  # **N/A** and _N/A_ are still N/A
        if not text:
            out.append((number, "L9-coverage", f"area {area!r} has no text"))
        elif text.upper().startswith("N/A") and not text[3:].strip(NA_STRIP):
            out.append((number, "L9-coverage", f"area {area!r}: N/A without reason"))
    return out


def lint(text: str, root: Path) -> list[tuple[int, str, str]]:
    """All violations in a spec, as (line, rule, message), sorted by line."""
    lines = parse(text)
    secs = sections(lines)
    found = (
        check_status_date(lines)
        + check_sections(secs)
        + check_out_of_scope(secs)
        + check_placeholders(lines, secs)
        + check_empty(lines)
        + (
            check_table(secs) + check_eval_row(secs, root)
            if table_rules_apply(lines)
            else check_criteria(secs)
        )
        + check_paths(lines, secs, root)
        + check_coverage(lines, secs)
    )
    return sorted(found, key=lambda v: (v[0], v[1]))


def is_plan(path: Path) -> bool:
    """Whether a file is a plan: its parent folder is named ``plans``."""
    return path.resolve().parent.name == "plans"


def task_spans(lines: list[Line]) -> list[tuple[int, int, list[Line]]]:
    """(heading line, task number, body) for each ``### Task N:`` heading.

    A task's body runs to the next heading of level 3 or higher.
    """
    heads = headings(lines)
    out = []
    for number, level, title in heads:
        match = TASK_TITLE_RE.match(title) if level == 3 else None
        if not match:
            continue
        end = next((n for n, lv, _ in heads if n > number and lv <= 3), None)
        end = end or len(lines) + 1
        body = [entry for entry in lines if number < entry[0] < end]
        out.append((number, int(match.group(1)), body))
    return out


def plan_spec(
    lines: list[Line], tasks: list[tuple[int, int, list[Line]]]
) -> tuple[list[tuple[int, str, str]], tuple[int, str] | None]:
    """P3 violations, and (line, path) of the ``**Spec:**`` line when valid."""
    first = tasks[0][0] if tasks else len(lines) + 1
    head = [(n, t) for n, t, c in lines if not c and n < first]
    out = []
    if not any(GOAL_RE.match(t) for _, t in head):
        out.append((1, "P3-header", "missing '**Goal:**' line before the first task"))
    specs = [(n, t) for n, t in head if SPEC_LINE_RE.match(t)]
    if not specs:
        out.append((1, "P3-header", "missing '**Spec:**' line before the first task"))
        return out, None
    number, line = specs[0]
    paths = [s for s in SPAN_RE.findall(line) if looks_like_path(s)]
    if len(paths) != 1:
        message = "'**Spec:**' line needs exactly one backticked path"
        out.append((number, "P3-header", message))
        return out, None
    return out, (number, paths[0])


def check_tasks(tasks: list[tuple[int, int, list[Line]]]) -> list[tuple[int, str, str]]:
    """P5: task numbers run 1..N, each compared with the previous one + 1."""
    if not tasks:
        return [(1, "P5-tasks", "no '### Task N:' headings")]
    out, expected = [], 1
    for number, task, _ in tasks:
        if task != expected:
            message = f"Task {task} where Task {expected} was expected"
            out.append((number, "P5-tasks", message))
        expected = task + 1
    return out


def fence_openers(text: str) -> dict[int, str]:
    """Line number -> info string of each line that opens a code fence.

    Uses the same fence rules as ``parse``.
    """
    out: dict[int, str] = {}
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE_RE.match(line)
        if not match:
            continue
        run, rest = match.groups()
        if fence is None and not (run[0] == "`" and "`" in rest):
            fence = run
            out[number] = rest.strip()
        elif fence and run[0] == fence[0] and len(run) >= len(fence):
            if not rest.strip():
                fence = None
    return out


def steps(body: list[Line]) -> list[list[Line]]:
    """Split a task body into steps; each starts at a ``- [ ] **Step N`` bullet."""
    out: list[list[Line]] = []
    for entry in body:
        if not entry[2] and STEP_RE.match(entry[1]):
            out.append([entry])
        elif out:
            out[-1].append(entry)
    return out


def runs_then_expects(step: list[Line], openers: dict[int, str]) -> bool:
    """Whether a command is run before its output is stated.

    A run is a command fence, or ``Run`` followed by a backticked command on the
    same line or on the next non-blank line. The output is a later
    ``Expected:``, or ``Expected:`` or an arrow after the command on its line.
    """
    seen_run = pending = False
    for number, line, code in step:
        if code:
            tag = openers.get(number)
            if tag is not None and (tag.split() or [""])[0].lower() in COMMAND_TAGS:
                seen_run = True
            pending = False
            continue
        if seen_run and "Expected:" in line:
            return True
        if pending and line.strip():
            seen_run = seen_run or line.lstrip().startswith("`")
            pending = False
        match = RUN_RE.search(line)
        if match:
            rest = line[match.end() :]
            if not SPAN_RE.search(rest):
                pending = True  # the command may be on the next line
            elif ARROW_RE.search(rest) or "Expected:" in rest:
                return True
            else:
                seen_run = True
    return False


def check_task_parts(
    tasks: list[tuple[int, int, list[Line]]], openers: dict[int, str]
) -> list[tuple[int, str, str]]:
    """P6: each task has a Files line, a Run/Expected step and a commit step."""
    out = []
    for number, task, body in tasks:
        if not any(FILES_RE.match(t) for _, t, c in body if not c):
            out.append((number, "P6-task-parts", f"Task {task}: no '**Files:**' line"))
        parts = steps(body)
        if not any(runs_then_expects(step, openers) for step in parts):
            message = f"Task {task}: no step with 'Run:' then 'Expected:'"
            out.append((number, "P6-task-parts", message))
        no_files = any(NO_FILES_RE.match(t) for _, t, c in body if not c)
        committed = any(COMMIT_RE.search(step[0][1]) for step in parts) or any(
            c and "git commit" in t for _, t, c in body
        )
        if not committed and not no_files:
            out.append((number, "P6-task-parts", f"Task {task}: no commit step"))
    return out


def check_spec_gated(
    ref: tuple[int, str] | None, root: Path
) -> list[tuple[int, str, str]]:
    """P4: the plan's spec exists and has a valid gate record."""
    if ref is None:
        return []  # P3 already reported the Spec line
    number, path = ref
    spec = root / path
    if not spec.is_file():
        return [(number, "P4-spec-gated", f"spec not found: {path}")]
    valid, message = verify_record(spec, root)
    if valid:
        return []
    reason = message.split(":", 1)[0]
    return [(number, "P4-spec-gated", f"spec gate record {reason}: {path}")]


def file_items(body: list[Line]) -> list[tuple[int, str, list[str]]]:
    """(line, kind, paths) for each Create/Modify/Test bullet under a Files line.

    A bullet's paths include those on its indented continuation lines.
    """

    def paths_in(text: str) -> list[str]:
        rest = PARENS_RE.sub("", text)  # asides are not file names
        spans = [LINE_SUFFIX_RE.sub("", s) for s in SPAN_RE.findall(rest)]
        return [s for s in spans if looks_like_path(s)]

    out = []
    in_files = in_bullet = False
    for number, line, code in body:
        if code:
            in_files = in_bullet = False
            continue
        if FILES_RE.match(line):
            in_files, in_bullet = True, False
            continue
        match = FILE_ITEM_RE.match(line) if in_files else None
        if match:
            out.append((number, match.group(1), paths_in(match.group(2))))
            in_bullet = True
        elif in_bullet and line.startswith((" ", "\t")) and line.strip():
            out[-1][2].extend(paths_in(line))  # a wrapped bullet's continuation
        else:
            if line.strip() and not line.startswith((" ", "\t")):
                in_files = False
            in_bullet = False
    return out


def check_plan_paths(
    tasks: list[tuple[int, int, list[Line]]], root: Path
) -> list[tuple[int, str, str]]:
    """P9: each Modify path exists, or a Create or Test bullet names it.

    That bullet must be in the same task or an earlier one.
    """
    out = []
    known: set[str] = set()
    for _, _, body in tasks:
        items = file_items(body)
        known.update(p for _, kind, paths in items if kind != "Modify" for p in paths)
        for number, kind, paths in items:
            for path in paths if kind == "Modify" else []:
                if path not in known and not (root / path).exists():
                    out.append((number, "P9-path", f"path not found: {path}"))
    return out


def depends_value(value: str) -> list[int] | None:
    """Task numbers in a Depends-on value: [] for ``none``, None if malformed."""
    if value == "none":
        return []
    numbers = []
    for item in value.split(","):
        match = DEPENDS_ITEM_RE.match(item.strip())
        if not match:
            return None
        numbers.append(int(match.group(1)))
    return numbers


def task_depends(body: list[Line]) -> list[tuple[int, str]]:
    """(line, value) of each ``**Depends on:**`` line in a task, outside fences."""
    out = []
    for number, line, code in body:
        match = None if code else DEPENDS_RE.match(line)
        if match:
            out.append((number, match.group(1)))
    return out


def depends_problems(
    tasks: list[tuple[int, int, list[Line]]],
) -> list[tuple[int, int, str]]:
    """(line, task, message) for each invalid ``**Depends on:**`` line."""
    numbers = {task for _, task, _ in tasks}
    out = []
    for _, task, body in tasks:
        for index, (number, value) in enumerate(task_depends(body)):
            if index:
                out.append((number, task, f"Task {task}: second Depends line"))
                continue
            deps = depends_value(value)
            if deps is None:
                message = f"Task {task}: malformed Depends value {value!r}"
            elif len(set(deps)) != len(deps):
                message = f"Task {task}: Depends repeats a task"
            elif any(d >= task or d not in numbers for d in deps):
                bad = next(d for d in deps if d >= task or d not in numbers)
                message = f"Task {task}: Task {bad} is not an earlier task"
            else:
                continue
            out.append((number, task, message))
    return out


def git_commands(text: str) -> list[tuple[str, list[str]]]:
    """(subcommand, args) of each bare ``git mv``/``git add`` in text, in order.

    Text is split on ``&&`` and ``;`` before shlex, quotes ignored, so a quoted
    ``;`` can split a command; a segment shlex cannot split is skipped.
    """
    out = []
    for segment in re.split(r"&&|;", text):
        try:
            tokens = shlex.split(segment)
        except ValueError:
            continue
        if len(tokens) >= 2 and tokens[0] == "git" and tokens[1] in ("mv", "add"):
            out.append((tokens[1], tokens[2:]))
    return out


def git_mv_add_problems(
    tasks: list[tuple[int, int, list[Line]]],
) -> list[tuple[int, str]]:
    """(line, message) for each ``git add`` naming a path an earlier ``git mv``
    of the same task moved away."""
    out = []
    for _, _, body in tasks:
        moved: dict[str, str] = {}
        for number, line, code in body:
            texts = [line] if code else SPAN_RE.findall(line)
            for text in texts:
                for sub, args in git_commands(text):
                    paths = [a for a in args if not a.startswith("-")]
                    if sub == "mv":
                        if len(paths) >= 2:
                            # A path moved back is no longer missing.
                            moved.pop(paths[-1].rstrip("/"), None)
                            for source in paths[:-1]:
                                moved[source.rstrip("/")] = paths[-1]
                        continue
                    hit = next((p for p in paths if p.rstrip("/") in moved), None)
                    if hit is not None:
                        dst = moved[hit.rstrip("/")]
                        out.append(
                            (
                                number,
                                f"`git add` names `{hit}`, which `git mv` moved; "
                                f"add the new path with `git add -A {dst} ...`",
                            )
                        )
    return out


def waits_on_user(
    tasks: list[tuple[int, int, list[Line]]],
) -> list[tuple[int, str]]:
    """(line, message) for each task line, outside fences and backtick spans,
    that has the run wait on the user; one per line at most."""
    out = []
    for _, _, body in tasks:
        for number, line, code in body:
            if not code and WAITS_RE.search(SPAN_RE.sub("", line)):
                out.append((number, WAITS_MESSAGE))
    return out


def lint_plan(text: str, root: Path) -> list[tuple[int, str, str]]:
    """All violations in a plan, as (line, rule, message), sorted by line."""
    lines = parse(text)
    tasks = task_spans(lines)
    header, ref = plan_spec(lines, tasks)
    shared = check_status_date(lines) + check_placeholders(lines, {})
    shared += check_empty(lines)
    found = (
        [(n, PLAN_RULES[rule], m) for n, rule, m in shared]
        + header
        + check_tasks(tasks)
        + check_spec_gated(ref, root)
        + check_task_parts(tasks, fence_openers(text))
        + check_plan_paths(tasks, root)
        + [(n, "P10-depends", m) for n, _, m in depends_problems(tasks)]
        + [(n, "P11-git-mv-add", m) for n, m in git_mv_add_problems(tasks)]
        + [(n, "P12-waits-on-user", m) for n, m in waits_on_user(tasks)]
    )
    return sorted(found, key=lambda v: (v[0], v[1]))


def spec_hash(text: str) -> str:
    """SHA-256 of the spec without its Status line, line endings normalised."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    kept, dropped = [], False
    for _, line, code in parse(text):
        if not dropped and not code and STATUS_RE.match(line):
            dropped = True
            continue
        kept.append(line)
    return hashlib.sha256("\n".join(kept).encode("utf-8")).hexdigest()


def plan_hash(text: str) -> str:
    """As spec_hash, with every ticked box outside code fences unticked first."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [t if c else CHECKED_RE.sub(r"\1- [ ]", t) for _, t, c in parse(text)]
    return spec_hash("\n".join(lines))


def verify_record(spec: Path, root: Path) -> tuple[bool, str]:
    """Whether the spec's gate record exists, passed, and matches its hash."""
    if is_plan(spec):
        return verify_plan_record(spec, root)
    record = root / GATES / spec.name
    if not record.is_file():
        return False, f"missing: {record}"
    body = record.read_text(encoding="utf-8-sig")
    if not VERDICT_PASS_RE.search(body):
        return False, f"not passed: {record}"
    match = RECORD_HASH_RE.search(body)
    text = read(spec)
    if not match or text is None or match.group(1) != spec_hash(text):
        return False, f"stale: {record}"
    return True, f"ok: {record}"


def plan_current(plan: Path, root: Path, body: str) -> bool:
    """Whether a plan record's hashes match the plan and the spec it names now."""
    text = read(plan)
    plan_digest = PLAN_HASH_RE.search(body)
    spec_digest = RECORD_HASH_RE.search(body)
    if text is None or not plan_digest or not spec_digest:
        return False
    if plan_digest.group(1) != plan_hash(text):
        return False
    lines = parse(text)
    _, ref = plan_spec(lines, task_spans(lines))
    spec = root / ref[1] if ref else None
    if spec is None or not spec.is_file():
        return False
    spec_text = read(spec)
    return spec_text is not None and spec_digest.group(1) == spec_hash(spec_text)


def verify_plan_record(plan: Path, root: Path) -> tuple[bool, str]:
    """Check docs/superpowers/gates/plans/<plan file name>.

    Reasons, first that applies: missing, not passed, stale, decisions not approved.
    """
    record = root / GATES / "plans" / plan.name
    if not record.is_file():
        return False, f"missing: {record}"
    body = record.read_text(encoding="utf-8-sig")
    verdict = VERDICT_RE.search(body)
    kind = verdict.group(1) if verdict else ""
    if kind not in ("pass", "pass-with-decisions"):
        return False, f"not passed: {record}"
    if not plan_current(plan, root, body):
        return False, f"stale: {record}"
    if kind == "pass-with-decisions" and not APPROVED_RE.search(body):
        return False, f"decisions not approved: {record}"
    return True, f"ok: {record}"


def default_root(spec: Path) -> Path:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=spec.resolve().parent,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0 and result.stdout.strip():
            return Path(result.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    parents = spec.resolve().parents
    return parents[3] if len(parents) > 3 else spec.resolve().parent


def read(spec: Path) -> str | None:
    try:
        return spec.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"spec-lint: cannot read {spec}: {exc}", file=sys.stderr)
        return None


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="spec-lint.py")
    parser.add_argument("spec")
    parser.add_argument("--root")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--hash", action="store_true")
    mode.add_argument("--verify-record", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    spec = Path(args.spec)
    text = read(spec)
    if text is None:
        return 2
    if args.hash:
        print(plan_hash(text) if is_plan(spec) else spec_hash(text))
        return 0
    root = Path(args.root) if args.root else default_root(spec)
    if args.verify_record:
        valid, message = verify_record(spec, root)
        print(message)
        return 0 if valid else 1
    found = (lint_plan if is_plan(spec) else lint)(text, root)
    for number, rule, message in found:
        print(f"{args.spec}:{number}: {rule} {message}")
    print(f"{len(found)} violation(s)" if found else "clean")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
