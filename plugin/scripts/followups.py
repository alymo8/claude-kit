"""List, check and re-arm the follow-up ledger entries of a repository.

Usage: followups.py [--root DIR] (--due | --check | --rearm ENTRY (K | YYYY-MM-DD))

Entries live under docs/superpowers/followups/*.md. Spec: the follow-up ledger
spec under docs/superpowers/specs/ (2026-12-04 follow-up ledger).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

FOLDER = "docs/superpowers/followups"
BULLETS = ("Spec", "Row", "Check", "Command", "Pass", "Trigger", "Status")
STATUSES = ("open", "decided")
REFS = (
    "refs/remotes/origin/main",
    "refs/remotes/origin/master",
    "refs/heads/main",
)
PLANS = "docs/superpowers/plans/"

BULLET_RE = re.compile(r"^- \*\*(.+?):\*\* ?(.*)$")
ON_RE = re.compile(r"^on (\d{4}-\d{2}-\d{2})$")
AFTER_RE = re.compile(r"^after ([1-9]\d*) /ship (runs?)(?:\s.*)?$")
REARM_AT_RE = re.compile(r"^([0-9a-f]{7,40}) \(([1-9]\d*) more\)$")
TITLE = "# Follow-up: "


def git(root: Path, *args: str) -> str | None:
    """Run git in root; return stdout, or None on any failure."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout


def repo_root(cwd: Path) -> Path | None:
    out = git(cwd, "rev-parse", "--show-toplevel")
    if not out or not out.strip():
        return None
    return Path(out.strip())


def default_ref(root: Path) -> str | None:
    for ref in REFS:
        if git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"):
            return ref
    return None


def parse_date(text: str) -> date | None:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def parse_trigger(text: str) -> tuple[str, date | int] | None:
    text = text.strip()
    m = ON_RE.match(text)
    if m:
        when = parse_date(m.group(1))
        return ("on", when) if when else None
    m = AFTER_RE.match(text)
    if m:
        n = int(m.group(1))
        if m.group(2) == "run" and n != 1:
            return None
        return ("after", n)
    return None


def parse_entry(text: str) -> tuple[str | None, dict[str, str]]:
    """Return (criterion or None, bullets); first occurrence of a key wins."""
    criterion = None
    bullets: dict[str, str] = {}
    for raw in text.split("\n"):
        ln = raw.rstrip("\r")
        if criterion is None and ln.startswith(TITLE):
            criterion = ln[len(TITLE) :]
            continue
        m = BULLET_RE.match(ln)
        if m and m.group(1) not in bullets:
            bullets[m.group(1)] = m.group(2)
    return criterion, bullets


def entry_files(root: Path) -> list[Path]:
    folder = root / FOLDER
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.md"), key=lambda p: p.name)


def rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def count_plans(root: Path, start: str, ref: str) -> int:
    out = git(
        root,
        "log",
        "--diff-filter=A",
        "--name-only",
        "--format=",
        f"{start}..{ref}",
        "--",
        PLANS,
    )
    if not out:
        return 0
    return len({x.strip() for x in out.splitlines() if x.strip()})


def due_lines(root: Path, today: date) -> list[str]:
    ref = default_ref(root)
    lines = []
    for path in entry_files(root):
        text = read_text(path)
        if text is None:
            continue
        criterion, bullets = parse_entry(text)
        if bullets.get("Status", "").strip() != "open":
            continue
        name = rel(root, path)
        trigger_text = bullets.get("Trigger", "")
        trigger = parse_trigger(trigger_text)
        if trigger is None:
            lines.append(f'{name}: unreadable trigger "{trigger_text}"')
            continue
        if ref is None:
            continue
        added = git(
            root, "log", "--diff-filter=A", "--format=%H", "-1", ref, "--", name
        )
        if not added or not added.strip():
            continue
        kind, value = trigger
        why = None
        if kind == "on":
            until = parse_date(bullets.get("Re-armed until", "").strip())
            if until is not None:
                if today >= until:
                    why = f"re-armed until {until.isoformat()}"
            elif today >= value:
                why = f"on {value.isoformat()}"
        else:
            start, need, suffix = added.strip(), value, ""
            m = REARM_AT_RE.match(bullets.get("Re-armed at", "").strip())
            if m:
                start, need, suffix = m.group(1), int(m.group(2)), " since re-arm"
            count = count_plans(root, start, ref)
            if count >= need:
                why = f"{count} of {need} /ship runs{suffix}"
        if why:
            lines.append(f"{name}: {criterion or ''} ({why})")
    return lines


def check(root: Path) -> list[str]:
    problems = []
    for path in entry_files(root):
        name = rel(root, path)
        text = read_text(path)
        if text is None:
            problems.append(f"{name}: not readable as UTF-8 text")
            continue
        criterion, bullets = parse_entry(text)
        if criterion is None:
            problems.append(f"{name}: missing '# Follow-up: <criterion>' title")
        for key in BULLETS:
            if key not in bullets:
                problems.append(f"{name}: missing bullet {key}")
        if "Status" in bullets and bullets["Status"].strip() not in STATUSES:
            problems.append(
                f'{name}: Status must be open or decided, not "{bullets["Status"]}"'
            )
        if "Trigger" in bullets and parse_trigger(bullets["Trigger"]) is None:
            problems.append(f'{name}: unreadable trigger "{bullets["Trigger"]}"')
    return problems


def rearm(root: Path, entry: str, value: str, today: date) -> str | None:
    folder = (root / FOLDER).resolve()
    candidates = (root / FOLDER / entry, root / entry, Path(entry))
    path = next((p for p in candidates if p.is_file()), None)
    if path is None or path.resolve().parent != folder:
        return f"{entry}: no such entry file under {FOLDER}"
    try:
        raw = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return f"{entry}: not readable as UTF-8 text"
    _, bullets = parse_entry(raw)
    if bullets.get("Status", "").strip() != "open":
        return f"{entry}: only an open entry can be re-armed"
    trigger = parse_trigger(bullets.get("Trigger", ""))
    if trigger is None:
        return f'{entry}: unreadable trigger "{bullets.get("Trigger", "")}"'
    if trigger[0] == "after":
        if not re.fullmatch(r"[1-9]\d*", value):
            return f"{entry}: an 'after' trigger needs a run count K, not {value!r}"
        ref = default_ref(root)
        sha = (git(root, "rev-parse", ref) or "").strip() if ref else ""
        if not sha:
            return "no origin/main, origin/master or main ref to re-arm from"
        bullet = f"- **Re-armed at:** {sha} ({value} more)"
    else:
        when = parse_date(value)
        if when is None:
            return f"{entry}: an 'on' trigger needs a date YYYY-MM-DD, not {value!r}"
        if when <= today:
            return f"{entry}: the date must be later than {today.isoformat()}"
        bullet = f"- **Re-armed until:** {when.isoformat()}"
    eol = "\r\n" if "\r\n" in raw else "\n"
    out = []
    for ln in raw.splitlines(keepends=True):
        if ln.startswith("- **Re-armed"):
            continue
        out.append(ln)
        if ln.startswith("- **Status:**"):
            if not ln.endswith("\n"):
                out[-1] = ln + eol
            out.append(bullet + eol)
    path.write_bytes("".join(out).encode("utf-8"))
    return None


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=None)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--due", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument("--rearm", nargs=2, metavar=("ENTRY", "VALUE"))
    args = parser.parse_args(argv)
    today = date.today()
    if args.due:
        try:
            root = args.root or repo_root(Path.cwd())
            if root is not None and repo_root(root) is not None:
                for ln in due_lines(root, today):
                    print(ln)
        except Exception as exc:  # noqa: BLE001 - --due never fails the caller
            print(f"[agent-kit] followups.py: {exc}", file=sys.stderr)
        return 0
    root = args.root or repo_root(Path.cwd()) or Path.cwd()
    if args.check:
        problems = check(root)
        for p in problems:
            print(p)
        if problems:
            return 1
        print(f"ok: {len(entry_files(root))} entries")
        return 0
    error = rearm(root, args.rearm[0], args.rearm[1], today)
    if error:
        print(error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
