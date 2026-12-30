#!/usr/bin/env python3
"""Build the before/after page `ship` shows the user before a merge.

Usage: python evidence.py <folder>/evidence.json
       python evidence.py --release <new folder>/evidence.html
           --since <last release> --commit <commit to release>
           [--missing "13=why PR 13 has no evidence"]... 12=<folder>...

Run it from the branch's worktree. The page is written next to the manifest as
evidence.html: one file with no outside resources. The manifest:

{
  "title": "The finding, as one short sentence",
  "summary": "Two or three lines: what changed and how it now behaves",
  "items": [
    {"caption": "What to look at", "run": "pytest tests/test_new.py",
     "copy": ["tests/test_new.py"]},
    {"caption": "Look at the Save button", "before": "home-before.png",
     "after": "home-after.png"},
    {"caption": "New screen", "after": "new.png",
     "before_missing": "Why there is no capture"}
  ],
  "not_checked": ["What nobody checked"]
}

"run" makes both captures itself: it runs the command in a temporary worktree
of origin/main, after copying the branch's "copy" files (the new tests) there,
and then on the branch. It prints the end of both outputs: check that "before"
fails for the right reason, not for packages the bare worktree lacks.

"before" and "after" are your own captures, relative to the manifest: a PNG or
JPEG screenshot, or a UTF-8 text file holding a command's real output (redirect
its error stream too). The two screenshots of one item must have the same size.

To compare two or three versions of one UI change (versions.md), add
these two keys and give each item one capture of the same size per letter:

  "versions": [
    {"name": "A", "title": "What it is", "tradeoff": "One line: gain and cost",
     "ref": "<branch> <sha>"},
    {"name": "B", ...}
  ],
  "recommend": {"version": "A", "why": "One line"},
  "items": [{"caption": "What to look at", "before": "today.png",
             "A": "a.png", "B_missing": "Why there is no capture"}]

Each version needs a capture somewhere; "run" and "after" do not go with them.
"pr_only": true drops the line saying that a letter approves the merge.

"before_ref" (default origin/main) and "after_ref" (default HEAD) name the two
sides on the page. Exit 1 names every problem and writes no page.

--release joins the pages of one release into one, for the user's yes to it. It
reads the merged PRs from git (--since and --commit take a tag or a SHA) and
refuses to leave one out: give each PR's evidence folder, or say why it has
none. A commit without a PR goes by its short SHA.
"""

from __future__ import annotations

import argparse
import base64
import codecs
import html
import itertools
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

IMAGES = {".png", ".jpg", ".jpeg"}
PNG, JPEG = b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff"
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
LETTERS = ("A", "B", "C")
SIDES = ("before", "after")
BASE = "origin/main"
RUN_LIMIT = 900  # seconds
KEEP = 20_000  # characters of one command's output
STYLE = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#15171a);
--ink:light-dark(#16181b,#eceef0);--soft:light-dark(#5a6068,#a5acb5);
--line:light-dark(#d5d9de,#3a3f46);--before:light-dark(#a33a12,#ff9d75);
--after:light-dark(#0b6b3a,#6fd79c);--note:light-dark(#fff3cf,#3a3115)}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0 auto;max-width:1400px;padding:28px 20px 48px;background:var(--bg);
color:var(--ink);font:16px/1.5 system-ui,"Segoe UI",sans-serif}
h1{font-size:34px;line-height:1.15;margin:0 0 10px}
h2{font-size:20px;line-height:1.3;margin:0 0 12px}
p,ul{max-width:70ch}
.summary{white-space:pre-line;margin:0}
section{margin-top:36px;padding-top:24px;border-top:1px solid var(--line)}
.pair{display:grid;gap:16px;grid-template-columns:repeat(2,minmax(0,1fr))}
.pair:has(>input:checked){grid-template-columns:minmax(0,1fr)}
.pair>label,.pair>input{grid-row:1}
.pair>input{position:absolute;opacity:0}
.pair>label{grid-column:1/-1;justify-self:start;padding:8px 14px;cursor:pointer;
border:1px solid var(--line);border-radius:6px;font-size:14px}
.pair>input:focus-visible+label{outline:2px solid var(--after)}
.pair>input:checked+label{background:var(--ink);color:var(--bg)}
figure{margin:0}
figcaption{font-weight:600;margin-bottom:6px;overflow-wrap:anywhere}
figcaption span{font-weight:400;font-size:14px;color:var(--soft)}
.before figcaption b{color:var(--before)}.after figcaption b{color:var(--after)}
img{display:block;width:100%;height:auto;border:1px solid var(--line)}
pre{margin:0;padding:12px;max-height:480px;overflow:auto;font-size:13px;
border:1px solid var(--line)}
.missing{border:1px dashed var(--line);padding:16px;margin:0}
.same{color:var(--soft);margin:10px 0 0}
.unchecked{background:var(--note);border:0;padding:20px}
.unchecked ul{margin:0;padding-left:20px}
.three{grid-template-columns:repeat(3,minmax(0,1fr))}
.four{grid-template-columns:repeat(4,minmax(0,1fr))}
.versions ul{display:grid;gap:12px 24px;margin:0 0 16px;padding:0;max-width:none;
grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));list-style:none}
.versions i{font-style:normal;font-size:14px;font-weight:600;color:var(--after)}
@media(max-width:900px){.three,.four{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:560px){.pair{grid-template-columns:minmax(0,1fr)}
.pair>label{display:none}}
"""


def image_size(data: bytes) -> tuple[int, int] | None:
    """Width and height of a PNG or JPEG, or None when it is neither."""
    if data.startswith(PNG) and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if not data.startswith(JPEG):
        return None
    at = 2
    while at + 9 <= len(data) and data[at] == 0xFF:
        marker = data[at + 1]
        if marker == 0xFF:  # a fill byte
            at += 1
            continue
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[at + 5 : at + 9])
            return width, height
        at += 2 + struct.unpack(">H", data[at + 2 : at + 4])[0]
    return None


def decode(data: bytes) -> str:
    """Captured text; Windows PowerShell 5.1 redirects to UTF-16."""
    wide = data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE))
    text = data.decode("utf-16" if wide else "utf-8-sig")
    if "\0" in text:
        raise ValueError("binary data")
    return ANSI.sub("", text).replace("\r\n", "\n").replace("\r", "\n")


def read_side(item: dict, side: str, folder: Path, where: str, errors: list) -> dict:
    """One capture: its bytes, its size for a picture, or why there is none."""
    name = item.get(side)
    if not name:
        reason = str(item.get(f"{side}_missing") or "").strip()
        if not reason:
            errors.append(f"{where}: no {side!r}; give the file or '{side}_missing'")
        return {"missing": reason}
    path = folder / str(name)
    try:
        data = path.read_bytes()
    except (OSError, ValueError):
        errors.append(f"{where}: cannot read {name}")
        return {"missing": ""}
    if path.suffix.lower() in IMAGES or data.startswith((PNG, JPEG)):
        size = image_size(data)
        if size is None:
            errors.append(f"{where}: {name} is not a PNG or JPEG")
        mime = "image/png" if data.startswith(PNG) else "image/jpeg"
        return {"path": path, "data": data, "mime": mime, "size": size}
    try:
        text = decode(data)
    except ValueError:
        errors.append(f"{where}: {name} is neither a PNG, a JPEG nor UTF-8 text")
        return {"missing": ""}
    if not text.strip():
        errors.append(f"{where}: {name} is empty")
    return {"path": path, "data": data, "text": text}


def one_line(value: object) -> bool:
    return isinstance(value, str) and len(value.strip().splitlines()) == 1


def check_versions(data: dict, errors: list) -> list[str]:
    """The letters being compared, with every problem in what describes them."""
    versions = data["versions"]
    if not isinstance(versions, list) or len(versions) not in (2, 3):
        errors.append("'versions' must list two or three versions")
        return []
    letters = list(LETTERS[: len(versions)])
    for n, version in enumerate(versions, 1):
        if not isinstance(version, dict):
            errors.append(f"version {n} is not an object")
            continue
        errors += [
            f"version {n}: {key!r} must be one line"
            for key in ("title", "tradeoff", "ref")
            if not one_line(version.get(key))
        ]
    if [v.get("name") for v in versions if isinstance(v, dict)] != letters:
        errors.append(f"name the versions {', '.join(letters)}, in that order")
    pick = data.get("recommend")
    if (
        not isinstance(pick, dict)
        or pick.get("version") not in letters
        or not one_line(pick.get("why"))
    ):
        errors.append(
            "'recommend' needs a 'version' from the list and a one-line 'why'"
        )
    if data.get("after_ref"):
        errors.append("'after_ref' does not go with 'versions'; each has its 'ref'")
    return letters


def same_versions(items: list, letters: list) -> list[str]:
    """An error for each pair of versions with the same captures throughout."""
    shown = {
        letter: [item["sides"][n].get("data") for item in items]
        for n, letter in enumerate(letters, 1)
    }
    empty = [letter for letter in letters if not any(shown[letter])]
    if empty:
        return [f"version {letter} has no capture on any screen" for letter in empty]
    return [
        f"{a} and {b} look the same on every screen; versions must differ"
        for a, b in itertools.combinations(letters, 2)
        if shown[a] == shown[b]
    ]


def load(manifest: Path) -> tuple[dict, list[str]]:
    """The manifest with its captures read, and every problem found."""
    try:
        data = json.loads(manifest.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError) as exc:
        return {}, [f"cannot read {manifest}: {exc}"]
    if not isinstance(data, dict):
        return {}, [f"{manifest} is not a JSON object"]
    errors = [
        f"{key!r} is empty"
        for key in ("title", "summary")
        if not str(data.get(key) or "").strip()
    ]
    for key in ("items", "not_checked"):
        if not isinstance(data.get(key), list) or not data[key]:
            errors.append(f"{key!r} must be a list with at least one entry")
            data[key] = []
    if any(not str(x or "").strip() for x in data["not_checked"]):
        errors.append("'not_checked' has a blank entry")
    versions = "versions" in data
    letters = check_versions(data, errors) if versions else []
    if "recommend" in data and not versions:
        errors.append("'recommend' needs 'versions'")
    sides = ["before", *(letters or ["after"])]
    for n, item in enumerate(data["items"], 1):
        where = f"item {n}"
        if not isinstance(item, dict):
            errors.append(f"{where} is not an object")
            continue
        if not str(item.get("caption") or "").strip():
            errors.append(f"{where}: no 'caption' saying what to look at")
        if item.get("run") and not versions:
            continue
        extra = [k for k in ("run", "after", *LETTERS) if k in item and k not in sides]
        if versions and extra:
            errors.append(f"{where}: {extra[0]!r} does not go with these versions")
        captures = [
            read_side(item, side, manifest.parent, where, errors) for side in sides
        ]
        item["sides"] = captures
        sized = [
            (s, c["size"])
            for s, c in zip(sides, captures, strict=True)
            if c.get("size")
        ]
        if len({size for _, size in sized}) > 1:
            found = " and ".join(f"{s} is {w}x{h}" for s, (w, h) in sized)
            errors.append(f"{where}: {found}; capture all at the same size")
    if letters and not errors:
        errors += same_versions(data["items"], letters)
    return data, errors


def tracked_by_git(path: Path, cwd: Path | None = None) -> bool:
    """Whether git would offer to commit this path."""
    cwd = cwd or path.parent
    try:
        inside = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=cwd,
            capture_output=True,
            text=True,
        )
        if inside.stdout.strip() != "true":
            return False
        ignored = subprocess.run(["git", "check-ignore", "-q", str(path)], cwd=cwd)
    except OSError:
        return False
    return ignored.returncode != 0


def git(*args: str) -> str:
    """Output of a git command in the current folder; raises when it fails."""
    res = subprocess.run(["git", *args], capture_output=True)
    if res.returncode:
        raise RuntimeError(res.stderr.decode("utf-8", "replace").strip())
    return res.stdout.decode("utf-8", "replace").strip()


def name_refs(data: dict) -> None:
    """Fill in the two sides' names from git."""
    for key, ref in (("before_ref", BASE), ("after_ref", "HEAD")):
        if key == "after_ref" and "versions" in data:
            continue
        if not str(data.get(key) or "").strip():
            sha = git("rev-parse", "--short", ref)
            name = ref
            if ref == "HEAD":
                name = git("rev-parse", "--abbrev-ref", ref)
            data[key] = f"{name} {sha}"


def run(command: str, cwd: Path) -> dict:
    """A command's real output and exit code, as a capture."""
    try:
        res = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=RUN_LIMIT,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{command!r} ran over {RUN_LIMIT} seconds") from None
    text = ANSI.sub("", res.stdout.decode("utf-8", "replace"))
    text = text.replace("\r\n", "\n").replace("\r", "\n").rstrip()
    if len(text) > KEEP:
        text = f"[only the last {KEEP} characters]\n{text[-KEEP:]}"
    text = f"$ {command}\n{text}\nexit code {res.returncode}"
    return {"data": text.encode("utf-8"), "text": text}


def run_both_sides(items: list[dict]) -> None:
    """Capture every "run" item on origin/main and on the branch."""
    top = Path(git("rev-parse", "--show-toplevel"))
    if git("status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError("the branch has uncommitted changes; commit them first")
    temp = Path(tempfile.mkdtemp(prefix="evidence-"))
    base = temp / "base"
    try:
        git("worktree", "add", "--detach", str(base), BASE)
        for item in items:
            for name in item.get("copy") or []:
                if not (top / name).is_file():
                    raise RuntimeError(f"cannot copy {name}: no such file")
                (base / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(top / name, base / name)
            command = str(item["run"])
            item["sides"] = (run(command, base), run(command, top))
    finally:
        subprocess.run(
            ["git", "worktree", "remove", "--force", str(base)], capture_output=True
        )
        shutil.rmtree(temp, ignore_errors=True)
        subprocess.run(["git", "worktree", "prune"], capture_output=True)


def figure(side: str, label: str, ref: str, capture: dict) -> str:
    if "mime" in capture:
        body = base64.b64encode(capture["data"]).decode("ascii")
        shown = f'<img alt="{label}" src="data:{capture["mime"]};base64,{body}">'
    elif "text" in capture:
        text = html.escape(capture["text"])
        shown = f'<pre tabindex="0">{text}</pre>'
    else:
        shown = f'<p class="missing">No capture: {html.escape(capture["missing"])}</p>'
    return (
        f'<figure class="{side}"><figcaption><b>{label}</b> '
        f"<span>{html.escape(ref)}</span></figcaption>{shown}</figure>"
    )


def choices(data: dict) -> str:
    """What each version is, the recommendation, and how to answer."""
    pick = data["recommend"]
    rows = []
    for version in data["versions"]:
        name, title, tradeoff = (
            html.escape(str(version[key])) for key in ("name", "title", "tradeoff")
        )
        why = ""
        if name == pick["version"]:
            why = f"<br><i>Recommended: {html.escape(str(pick['why']))}</i>"
        rows.append(f"<li><strong>{name}: {title}</strong><br>{tradeoff}{why}</li>")
    merges = " A letter also approves merging that version as shown."
    if data.get("pr_only"):
        merges = ""
    *first, last = (version["name"] for version in data["versions"])
    return (
        '<section class="versions"><h2>The versions</h2>'
        f"<ul>{''.join(rows)}</ul>"
        f"<p>Reply in the chat with {', '.join(first)} or {last}, describe a mix, or "
        f"say none.{merges} The versions you do not pick will be deleted; "
        "answering none deletes them all.</p></section>"
    )


def render(data: dict) -> str:
    title = html.escape(str(data["title"]))
    columns = [("before", "Before", data["before_ref"])]
    parts = []
    if "versions" in data:
        columns = [("before", "Today", data["before_ref"])]
        columns += [("after", v["name"], v["ref"]) for v in data["versions"]]
        parts.append(choices(data))
    else:
        columns.append(("after", "After", data["after_ref"]))
    for n, item in enumerate(data["items"], 1):
        before, *others = item["sides"]
        # Four wide screens in one row are too small to read; tall ones fit.
        sizes = [c["size"] for c in item["sides"] if c.get("size")]
        tall = bool(sizes) and all(height > width for width, height in sizes)
        count = len(columns) if len(columns) < 4 or tall else 2
        layout = "pair " + {2: "two", 3: "three", 4: "four"}[count]
        zoom = ""
        if any("mime" in capture for capture in item["sides"]):
            zoom = f'<input type="checkbox" id="z{n}"><label for="z{n}">Larger</label>'
        shown = "".join(
            figure(side, label, str(ref), capture)
            for (side, label, ref), capture in zip(columns, item["sides"], strict=True)
        )
        same = [
            label
            for (_, label, _), capture in zip(columns[1:], others, strict=True)
            if before.get("data") is not None and before["data"] == capture.get("data")
        ]
        note = "Identical before and after."
        if "versions" in data:
            note = f"Identical to today: {', '.join(same)}."
        parts.append(
            f"<section><h2>{html.escape(str(item['caption']))}</h2>"
            f'<div class="{layout}">{zoom}{shown}</div>'
            + (f'<p class="same">{note}</p>' if same else "")
            + "</section>"
        )
    unchecked = "".join(f"<li>{html.escape(str(x))}</li>" for x in data["not_checked"])
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        f"<title>{title}</title>"
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<style>{STYLE}</style></head><body>\n<h1>{title}</h1>\n"
        f'<p class="summary">{html.escape(str(data["summary"]))}</p>\n'
        + "\n".join(parts)
        + f'\n<section class="unchecked"><h2>Not checked</h2><ul>{unchecked}</ul>'
        "</section>\n</body></html>\n"
    )


def merged_between(since: str, commit: str) -> tuple[str, dict[str, str]]:
    """The commit's short SHA, and what was merged since: {PR or SHA: title}."""
    since, sha = (
        git("rev-parse", "--verify", "--short", f"{ref}^{{commit}}")
        for ref in (since, commit)
    )
    log = git("log", "--first-parent", "--reverse", "--format=%h %s", f"{since}..{sha}")
    merged = {}
    for line in log.splitlines():
        short, _, subject = line.partition(" ")
        pr = re.search(r"\(#(\d+)\)$|^Merge pull request #(\d+)", subject)
        merged[(pr[1] or pr[2]) if pr else short] = subject
    return sha, merged


def release_page(sha: str, changes: list[tuple[str, str]], gaps: list[str]) -> str:
    """One page out of the pages `render` wrote, for one yes to a release."""
    listed, parts = [], []
    for n, (label, page) in enumerate(changes, 1):
        body = page.split("<body>", 1)[1].rsplit("</body>", 1)[0].strip()
        body = re.sub(r'\b(id|for)="(z\d+)"', rf'\1="c{n}\2"', body)
        body = body.replace("<h1>", f"<h1>{html.escape(label)}: ", 1)
        name = re.search(r"<h1>(.*?)</h1>", body, re.S).group(1)
        listed.append(f'<li><a href="#c{n}">{name}</a></li>')
        parts.append(f'<article id="c{n}">\n{body}\n</article>')
    unseen = "".join(f"<li>{html.escape(x)}</li>" for x in gaps)
    if unseen:
        unseen = (
            '<section class="unchecked"><h2>Without evidence</h2>'
            f"<ul>{unseen}</ul></section>"
        )
    title = f"Release of {sha}"
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        f"<title>{title}</title>"
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<style>{STYLE}article{{margin-top:64px}}a{{color:inherit}}</style>"
        f"</head><body>\n<h1>{title}</h1>\n<ul>{''.join(listed)}</ul>\n{unseen}\n"
        + "\n".join(parts)
        + "\n</body></html>\n"
    )


def build_release(args: argparse.Namespace) -> int:
    page = args.release.resolve()
    errors, given = [], {}
    try:
        sha, merged = merged_between(args.since, args.commit)
    except (OSError, RuntimeError) as exc:
        print(f"evidence.py: {args.since}..{args.commit}: {exc}", file=sys.stderr)
        return 1
    named = [(str(x), "folder") for x in args.paths]
    named += [(x, "reason") for x in args.missing]
    for text, kind in named:
        key, _, value = text.partition("=")
        if not value.strip():
            errors.append(f"{text!r}: write it as <PR>=<{kind}>")
        elif key in given:
            errors.append(f"{key} is named twice")
        elif key not in merged:
            errors.append(f"{key} is not in {args.since}..{sha}")
        given[key] = (kind, value)
    changes, gaps = [], []
    for key, subject in merged.items():
        label = f"PR {key}" if key.isdigit() and f"#{key}" in subject else key
        kind, value = given.get(key, ("", ""))
        if kind == "reason":
            gaps.append(f"{label}, {subject}: {value}")
        elif kind == "folder":
            source = (Path(value) / "evidence.html").resolve()
            try:
                text = source.read_text(encoding="utf-8")
            except (OSError, ValueError):
                text = ""
            if "<body>" not in text or "<h1>" not in text:
                errors.append(f"{label}: {value} has no evidence.html; use --missing")
            changes.append((label, text))
        else:
            errors.append(
                f"{label} ({subject}) was merged too: give {key}=<folder> "
                f'or --missing "{key}=<why it has no evidence>"'
            )
    if not merged:
        errors.append(f"nothing was merged in {args.since}..{sha}")
    if page.is_dir() or page.with_name("evidence.json").exists():
        errors.append(f"{page} belongs to one change: write to a new folder")
    parent = page.parent
    while not parent.exists():
        parent = parent.parent
    if tracked_by_git(page, parent):
        errors.append(f"git would track {page}: put it under .agent-kit/")
    if errors:
        print("\n".join(f"evidence.py: {e}" for e in errors), file=sys.stderr)
        return 1
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(release_page(sha, changes, gaps), "utf-8", newline="\n")
    print(f"{sha}: {len(changes)} with evidence, {len(gaps)} without")
    print(page)
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("paths", nargs="*", metavar="manifest or PR=folder")
    parser.add_argument("--release", type=Path, metavar="PAGE")
    parser.add_argument("--since", metavar="COMMIT")
    parser.add_argument("--commit")
    parser.add_argument("--missing", action="append", default=[], metavar="PR=WHY")
    args = parser.parse_intermixed_args(argv)
    if args.release:
        if not args.since or not args.commit:
            parser.error("--release needs --since and --commit")
        return build_release(args)
    if args.since or args.commit or args.missing:
        parser.error("--since, --commit and --missing go with --release")
    if len(args.paths) != 1:
        parser.error("give one manifest")
    manifest = Path(args.paths[0]).resolve()
    page = manifest.with_name("evidence.html")
    data, errors = load(manifest)
    body = b""
    if not errors:
        runs = [item for item in data["items"] if item.get("run")]
        try:
            name_refs(data)
            if runs:
                run_both_sides(runs)
        except (OSError, RuntimeError) as exc:
            errors.append(str(exc))
    if not errors:
        captures = [c for item in data["items"] for c in item["sides"] if "path" in c]
        for path in [page, manifest, *(c["path"] for c in captures)]:
            if tracked_by_git(path):
                errors.append(
                    f"git would track {path}: move the folder out of the repository, "
                    "or under .agent-kit/ with that folder in .git/info/exclude"
                )
        try:
            body = render(data).encode("utf-8")
        except UnicodeEncodeError:
            errors.append(f"{manifest} holds text that is not valid Unicode")
    if errors:
        print("\n".join(f"evidence.py: {e}" for e in errors), file=sys.stderr)
        return 1
    page.write_bytes(body)
    for item in runs:
        for side, capture in zip(SIDES, item["sides"], strict=True):
            print(f"--- {side}:", *capture["text"].splitlines()[-6:], sep="\n")
    print(page)
    return 0


if __name__ == "__main__":
    sys.exit(main())
