#!/usr/bin/env python3
"""Find the after-merge checks that are due, and record what each run found.

  python due-checks.py list
  python due-checks.py record owner/name#12 --result pass --evidence FILE
  python due-checks.py record owner/name#12 --result fail --evidence FILE
                              [--next YYYY-MM-DD]

A check is an open GitHub issue with the label `after-merge-check`. It is due
on the last `Next check: YYYY-MM-DD` line in the account's own comments, else
the earliest `Due: YYYY-MM-DD` line in the body, else `by YYYY-MM-DD` in the
title, else 14 days after it was opened.

`list` prints JSON: `due` (what to check), `later` (how many are not due yet),
`skipped` (issues someone else wrote or edited: their text is left out) and
`errors`. Other people's comments are never printed. Exit 1 means at least one
repository could not be read, so the list is incomplete.

`record` posts the evidence as a comment. `pass` then closes the issue. `fail`,
`unclear`, `needs-user` and `waiting` (what it needs has not happened yet)
leave it open and name the next look: a week from today, or --next, at most 90
days away. It refuses secrets anywhere, and private details on a public
repository.

The repositories are in ~/.agent-kit/repos.json (or --config FILE):
  {"repos": [{"repo": "owner/name", "path": "C:/code/name"}]}
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LABEL = "after-merge-check"
CONFIG = Path.home() / ".agent-kit" / "repos.json"
RESULTS = ("pass", "fail", "unclear", "needs-user", "waiting")
PAGE = 100
UNDATED_DAYS, NEXT_DAYS, MAX_DAYS = 14, 7, 90

DATE = r"(\d{4}-\d{2}-\d{2})\b"
DUE = re.compile(rf"^\W*due\W*?{DATE}", re.I | re.M)
BY = re.compile(rf"\bby {DATE}", re.I)
NEXT = re.compile(rf"^Next check: {DATE}", re.M)
REPO = re.compile(r"[\w.-]+/[\w.-]+")
ISSUE = re.compile(rf"({REPO.pattern})#(\d+)")

SECRET = re.compile(
    r"\bgh[pousr]_\w{20,}|\bgithub_pat_\w{20,}|\bsk-[\w-]{20,}|\bAKIA[0-9A-Z]{16}\b"
    r"|\bxox[abprs]-[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY"
)
PRIVATE = (
    ("a home folder path", re.compile(r"[\\/](?:users|home)[\\/]+[^\\/\s]+", re.I)),
    ("an email address", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
)

FIELDS = """number title url state body createdAt author{login}
labels(first:50){nodes{name}}
userContentEdits(first:100){totalCount nodes{editor{login}}}
comments(last:100){totalCount nodes{author{login} body}}"""
LIST_QUERY = f"""query($owner:String!,$name:String!,$label:String!){{
viewer{{login}} repository(owner:$owner,name:$name){{visibility
issues(states:OPEN,first:{PAGE},labels:[$label]){{totalCount nodes{{{FIELDS}}}}}}}}}"""
ISSUE_QUERY = f"""query($owner:String!,$name:String!,$number:Int!){{
viewer{{login}} repository(owner:$owner,name:$name){{visibility
issue(number:$number){{{FIELDS}}}}}}}"""
VISIBILITY_QUERY = """query($owner:String!,$name:String!){
viewer{login} repository(owner:$owner,name:$name){visibility}}"""


class GhError(Exception):
    """gh failed; the message is its error output."""


class Refused(Exception):
    """The request breaks a rule; nothing was written."""


def run_gh(args: list[str]) -> str:
    try:
        done = subprocess.run(
            ["gh", *args], capture_output=True, text=True, encoding="utf-8", timeout=120
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GhError(str(exc)) from exc
    if done.returncode:
        raise GhError(done.stderr.strip() or f"gh exited with {done.returncode}")
    return done.stdout


def today() -> datetime.date:
    return datetime.date.today()


def load_config(path: Path) -> list[dict]:
    try:
        repos = json.loads(path.read_text(encoding="utf-8-sig"))["repos"]
        if repos and all(REPO.fullmatch(r["repo"]) for r in repos):
            return repos
    except (OSError, ValueError, KeyError, TypeError):
        pass
    example = '{"repos": [{"repo": "owner/name", "path": "C:/code/name"}]}'
    raise Refused(f"{path} must list the repositories, like {example}")


def query(text: str, repo: str, **variables: str | int) -> tuple[str, dict]:
    """The signed-in account and the repository node."""
    owner, name = repo.split("/")
    args = ["api", "graphql", "-f", f"query={text}"]
    args += ["-f", f"owner={owner}", "-f", f"name={name}"]
    for key, value in variables.items():
        args += ["-F" if isinstance(value, int) else "-f", f"{key}={value}"]
    try:
        data = json.loads(run_gh(args))["data"]
        return data["viewer"]["login"], data["repository"] or {}
    except (ValueError, KeyError, TypeError) as exc:
        raise GhError(f"unexpected answer from gh: {exc!r}") from exc


def login(actor: dict | None) -> str | None:
    return actor["login"] if actor else None  # None: a deleted account


def trusted(issue: dict, viewer: str) -> bool:
    """Whether the account wrote the issue and nobody else edited it."""
    edits = issue["userContentEdits"]
    editors = [login(e["editor"]) for e in edits["nodes"]]
    return (
        login(issue["author"]) == viewer and editors == [viewer] * edits["totalCount"]
    )


def own_comments(issue: dict, viewer: str) -> list[str]:
    nodes = issue["comments"]["nodes"]
    return [c["body"] for c in nodes if login(c["author"]) == viewer]


def dates(pattern: re.Pattern, text: str) -> list[datetime.date]:
    found = []
    for value in pattern.findall(text):
        try:
            found.append(datetime.date.fromisoformat(value))
        except ValueError:
            pass  # not a real date, such as 2027-13-40
    return found


def due_date(issue: dict, viewer: str) -> datetime.date:
    for body in reversed(own_comments(issue, viewer)):
        # The last line counts: the evidence above it may quote an older one.
        if looks := dates(NEXT, body.replace("\r", "")):
            return looks[-1]
    found = dates(DUE, issue["body"] or "") or dates(BY, issue["title"])
    if found:
        return min(found)
    opened = datetime.date.fromisoformat(issue["createdAt"][:10])
    return opened + datetime.timedelta(days=UNDATED_DAYS)


def list_due(repos: list[dict]) -> dict:
    out: dict = {"due": [], "later": 0, "skipped": [], "errors": []}
    for entry in repos:
        repo = entry["repo"]
        try:
            viewer, node = query(LIST_QUERY, repo, label=LABEL)
            issues = node["issues"]
        except (GhError, KeyError) as exc:
            out["errors"].append(f"{repo}: {exc}")
            continue
        if issues["totalCount"] > PAGE:
            out["errors"].append(f"{repo}: only the first {PAGE} checks were read")
        for issue in issues["nodes"]:
            if not trusted(issue, viewer):
                reason = "someone else wrote or edited it"
                skipped = {"repo": repo, "number": issue["number"]}
                out["skipped"].append(
                    {**skipped, "url": issue["url"], "reason": reason}
                )
                continue
            due = due_date(issue, viewer)
            if due > today():
                out["later"] += 1
                continue
            out["due"].append(
                {
                    "repo": repo,
                    "path": entry.get("path"),
                    "public": node["visibility"] == "PUBLIC",
                    "number": issue["number"],
                    "url": issue["url"],
                    "due": due.isoformat(),
                    "title": issue["title"],
                    "body": issue["body"],
                    "own_comments": own_comments(issue, viewer),
                }
            )
    return out


def private_details(text: str, repos: list[dict]) -> list[str]:
    """What in the text may not appear on a public repository."""
    found = [name for name, pattern in PRIVATE if pattern.search(text)]
    if re.search(rf"\b{re.escape(Path.home().name)}\b", text, re.I):
        found.append("this machine's username")
    for entry in repos:
        _, node = query(VISIBILITY_QUERY, entry["repo"])
        name = entry["repo"].split("/")[1]
        named = re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text, re.I)
        if node.get("visibility") != "PUBLIC" and named:
            found.append("the name of a private repository")
    return found


def next_look(value: str | None) -> datetime.date:
    if value is None:
        return today() + datetime.timedelta(days=NEXT_DAYS)
    try:
        day = datetime.date.fromisoformat(value)
    except ValueError as exc:
        raise Refused(f"--next: {exc}") from exc
    if not 0 < (day - today()).days <= MAX_DAYS:
        raise Refused(f"--next must be 1 to {MAX_DAYS} days from today")
    return day


def record(args: argparse.Namespace, repos: list[dict]) -> None:
    match = ISSUE.fullmatch(args.issue)
    if not match or match[1] not in [r["repo"] for r in repos]:
        raise Refused(f"{args.issue} is not an issue of a listed repository")
    repo, number = match[1], match[2]
    try:
        evidence = args.evidence.read_text(encoding="utf-8-sig").strip()
    except (OSError, ValueError) as exc:
        raise Refused(f"cannot read the evidence: {exc}") from exc
    if not evidence:
        raise Refused("a result needs its evidence; the file is empty")
    text = f"**After-merge check, {today()}.** Result: {args.result}\n\n{evidence}\n"
    if args.result != "pass":
        text += f"\nNext check: {next_look(args.next)}\n"
    if SECRET.search(text):
        raise Refused("the evidence holds what looks like a secret")

    viewer, node = query(ISSUE_QUERY, repo, number=int(number))
    issue = node.get("issue")
    if (
        not issue
        or issue["state"] != "OPEN"
        or LABEL not in [label["name"] for label in issue["labels"]["nodes"]]
        or not trusted(issue, viewer)
        or due_date(issue, viewer) > today()
    ):
        raise Refused(f"{args.issue} is not a due check this account wrote")
    if node["visibility"] == "PUBLIC" and (found := private_details(text, repos)):
        raise Refused(f"private details on a public repository: {', '.join(found)}")

    with tempfile.TemporaryDirectory() as folder:
        body = Path(folder) / "comment.md"
        body.write_text(text, encoding="utf-8")
        run_gh(["issue", "comment", number, "--repo", repo, "--body-file", str(body)])
    if args.result == "pass":
        run_gh(["issue", "close", number, "--repo", repo, "--reason", "completed"])


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--config", type=Path, default=CONFIG)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    rec = commands.add_parser("record")
    rec.add_argument("issue", help="owner/name#12")
    rec.add_argument("--result", choices=RESULTS, required=True)
    rec.add_argument("--evidence", type=Path, required=True)
    rec.add_argument("--next", help="YYYY-MM-DD; default a week from today")
    args = parser.parse_args(argv)
    try:
        repos = load_config(args.config)
        if args.command == "record":
            record(args, repos)
            print(f"Recorded {args.result} on {args.issue}.")
            return 0
        out = list_due(repos)
    except (GhError, Refused) as exc:
        print(f"due-checks.py: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 1 if out["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
