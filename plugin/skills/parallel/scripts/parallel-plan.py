#!/usr/bin/env python3
"""Group briefs into waves of work that touch disjoint files.

    python parallel-plan.py BRIEF.md [BRIEF.md ...] [--max N]

Prints one JSON object, ``{"waves": [[...], ...], "overlaps": [[earlier,
later, [paths]], ...]}``: brief names per wave, in order, and the shared paths
that put a brief after an earlier one.

A brief's paths are the backticked paths outside code fences, except in a
section whose heading names what is out of scope (``Out``, ``Non-goals``) and
after a ``**Out:**`` label until the next heading. ``docs/superpowers/README.md``
is ignored, and ADR files with the same number overlap. A path is a
backticked span without whitespace or any of ``< > * $ { ://``, not starting
with ``-`` or ``~``, with a file suffix or a trailing ``/``. Two paths overlap
when equal or when one is a folder (``/``) holding the other.

A header line ``- **Depends on:** <names>`` (backticked or comma-separated
brief file names, ``.md`` optional, ``none`` for none) puts a brief in a later
wave than each named brief listed before it; names not in the batch are
ignored with a warning. A brief joins the first wave after those it depends
on (or overlaps) that holds fewer than ``--max`` (default 3) briefs.

Exits 0 on success, 1 when a brief depends on one listed after it, 2 on bad
usage or an unreadable file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SPAN_RE = re.compile(r"`([^`\n]+)`")
LINE_SUFFIX_RE = re.compile(r":\d+(-\d+)?$")
SUFFIX_RE = re.compile(r"\.[A-Za-z]")
NOT_A_PATH = ("<", ">", "*", "$", "{", "://")
INDEX = "docs/superpowers/README.md"
ADR_RE = re.compile(r"^knowledge/decisions/(\d{4})(?!\d)")
DEPENDS_RE = re.compile(r"^- \*\*Depends on:\*\*(.*)$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.*)$")
# A heading or label that starts with Out (as a word), Non-goals or Not in scope.
OUT_HEADING_RE = re.compile(r"^(out\b|non-goals?\b|not in scope\b)", re.IGNORECASE)
OUT_LABEL_RE = re.compile(r"^\s*(- )?\*\*Out\b[^*]*\*\*", re.IGNORECASE)


def as_path(span: str) -> str | None:
    """The span as a path, or None when it is not one."""
    span = LINE_SUFFIX_RE.sub("", span.split("::", 1)[0])
    if not span or any(ch.isspace() for ch in span):
        return None
    if any(bad in span for bad in NOT_A_PATH) or span.startswith(("-", "~")):
        return None
    while span.startswith("./"):
        span = span[2:]
    if span.endswith("/"):
        return span
    name = span.rsplit("/", 1)[-1]
    return span if name.startswith(".") or SUFFIX_RE.search(name) else None


def overlaps(a: str, b: str) -> bool:
    if a == b:
        return True
    return (a.endswith("/") and b.startswith(a)) or (
        b.endswith("/") and a.startswith(b)
    )


def brief_paths(text: str) -> set[str]:
    out: set[str] = set()
    fenced = skipping = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        heading = HEADING_RE.match(line)
        if heading:
            skipping = bool(OUT_HEADING_RE.match(heading.group(1).strip()))
            continue
        if OUT_LABEL_RE.match(line):
            skipping = True
        if skipping:
            continue
        for span in SPAN_RE.findall(line):
            path = as_path(span)
            if path and path != INDEX:
                out.add(path)
    return out


def shared_paths(left: set[str], right: set[str]) -> list[str]:
    found = set()
    for a in left:
        for b in right:
            ma, mb = ADR_RE.match(a), ADR_RE.match(b)
            if overlaps(a, b) or (ma and mb and ma.group(1) == mb.group(1)):
                found.add(a)
    return sorted(found)


def stem(name: str) -> str:
    base = name.replace("\\", "/").rsplit("/", 1)[-1].strip().lower()
    return base[: -len(".md")] if base.endswith(".md") else base


def depends_names(text: str) -> list[str]:
    """Brief stems on the header's Depends on line (before the first ##)."""
    fenced = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        if line.startswith("## "):
            return []
        match = DEPENDS_RE.match(line.strip())
        if match:
            value = match.group(1).strip()
            items = SPAN_RE.findall(value) or value.split(",")
            names = [stem(item) for item in items if item.strip()]
            return [n for n in names if n and n != "none"]
    return []


def plan(named: list[tuple[str, str]], max_size: int):
    """(waves, overlaps, warnings, problems) for (name, text) pairs."""
    stems = [stem(name) for name, _ in named]
    paths = [brief_paths(text) for _, text in named]
    warnings: list[str] = []
    problems: list[str] = []
    wave_of: list[int] = []
    waves: list[list[str]] = []
    found: list[list] = []
    for j, (name, text) in enumerate(named):
        if not paths[j]:
            warnings.append(f"{name} names no paths, so it overlaps nothing")
        deps: list[int] = []
        for wanted in depends_names(text):
            if wanted not in stems:
                warnings.append(
                    f"{name} depends on {wanted}, which is not in this batch; ignored"
                )
            for i, other in enumerate(stems):
                if other != wanted or i == j:
                    continue
                if i < j:
                    deps.append(i)
                else:
                    problems.append(
                        f"{name} depends on {named[i][0]}, which is listed after it"
                    )
        for i in range(j):
            shared = shared_paths(paths[i], paths[j])
            if shared:
                found.append([named[i][0], name, shared])
                deps.append(i)
        wave = max((wave_of[i] + 1 for i in deps), default=0)
        while wave < len(waves) and len(waves[wave]) >= max_size:
            wave += 1
        if wave == len(waves):
            waves.append([])
        waves[wave].append(name)
        wave_of.append(wave)
    return waves, found, warnings, problems


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="parallel-plan.py")
    parser.add_argument("briefs", nargs="+")
    parser.add_argument("--max", type=int, default=3)
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    if args.max < 1:
        print("parallel-plan: --max must be at least 1", file=sys.stderr)
        return 2
    named = []
    for name in args.briefs:
        try:
            named.append((name, Path(name).read_text(encoding="utf-8-sig")))
        except (OSError, UnicodeDecodeError) as exc:
            print(f"parallel-plan: cannot read {name}: {exc}", file=sys.stderr)
            return 2
    waves, found, warnings, problems = plan(named, args.max)
    for warning in warnings:
        print(f"parallel-plan: warning: {warning}", file=sys.stderr)
    for problem in problems:
        print(f"parallel-plan: {problem}", file=sys.stderr)
    if problems:
        return 1
    print(json.dumps({"waves": waves, "overlaps": found}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
