#!/usr/bin/env python3
"""SessionStart hook (startup|clear): list the follow-up ledger entries that are due.

Never writes and always exits 0 (ADR 0007).
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

import followups  # noqa: E402


def render(cwd: Path, today: date) -> str:
    root = followups.repo_root(cwd)
    if root is None or not (root / followups.FOLDER).is_dir():
        return ""
    lines = followups.due_lines(root, today)
    if not lines:
        return ""
    head = f"Follow-ups due ({len(lines)}), run /follow-ups:"
    return "\n".join([head, *(f"- {line}" for line in lines)])


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        try:
            event = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            event = None
        if isinstance(event, dict):
            cwd = Path(event.get("cwd") or Path.cwd())
        else:
            cwd = Path.cwd()
        text = render(cwd, date.today())
        if text:
            print(text)
    except (Exception, SystemExit) as exc:  # a hook must never raise
        print(f"[agent-kit] followups_due error: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
