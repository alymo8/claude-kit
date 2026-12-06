#!/usr/bin/env python3
"""A coordinator's integration branch: merge children's branches into one.

    python integrate.py start --name N [--base origin/main] [--no-push] [--repo P]
    python integrate.py merge --name N --branch B [--check CMD]... [--no-push]
                              [--repo P]
    python integrate.py status --name N [--repo P]
    python integrate.py verify-clean --branch B [--worktree P] [--repo P]

The branch is ``integration/N``, its worktree ``<repo>/.worktrees/integration-N``.

Exit codes: 0 ok; 1 error; 2 start: the branch or worktree already exists;
3 merge: conflict (the merge is aborted); 4 merge: a check failed (the merge
is reset away); verify-clean exits 1 when anything is left over.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def git(cwd: Path | str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def err(message: str) -> None:
    print(message, file=sys.stderr)


def push(tree: Path, branch: str, failure: str) -> bool:
    """Push the integration branch with upstream; on failure print `failure`."""
    pushed = git(tree, "push", "-q", "-u", "origin", branch)
    if pushed.returncode:
        err(failure.format(stderr=pushed.stderr.strip()))
        return False
    return True


def worktree_of(repo: Path, name: str) -> Path:
    return repo / ".worktrees" / f"integration-{name}"


def ref_exists(cwd: Path | str, ref: str) -> bool:
    return git(cwd, "rev-parse", "-q", "--verify", ref).returncode == 0


class RemoteError(Exception):
    pass


def remote_has(cwd: Path | str, branch: str) -> bool:
    listed = git(cwd, "ls-remote", "--heads", "origin", branch)
    if listed.returncode:
        raise RemoteError(f"git ls-remote failed: {listed.stderr.strip()}")
    return bool(listed.stdout.strip())


def cmd_start(args: argparse.Namespace) -> int:
    if not NAME_RE.fullmatch(args.name):
        err(f"invalid --name: {args.name}")
        return 1
    repo = Path(args.repo).resolve()
    branch = f"integration/{args.name}"
    tree = worktree_of(repo, args.name)
    fetched = git(repo, "fetch", "-q", "origin")
    if fetched.returncode:
        err(f"git fetch failed: {fetched.stderr.strip()}")
        return 1
    if (
        ref_exists(repo, f"refs/heads/{branch}")
        or remote_has(repo, branch)
        or tree.exists()
    ):
        err(f"{branch} already exists")
        return 2
    added = git(
        repo, "worktree", "add", "-q", "--no-track", "-b", branch, str(tree), args.base
    )
    if added.returncode:
        err(f"git worktree add failed: {added.stderr.strip()}")
        return 1
    if not args.no_push:
        hint = f"finish with: git -C {tree} push -u origin {branch}"
        if not push(tree, branch, "git push failed: {stderr}\n" + hint):
            return 1
    print(f"started {branch} {tree}")
    return 0


def cmd_merge(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    branch = f"integration/{args.name}"
    tree = worktree_of(repo, args.name)
    if not tree.is_dir():
        err(f"no worktree at {tree}: run start --name {args.name} first")
        return 1
    fetched = git(tree, "fetch", "-q", "origin")
    if fetched.returncode:
        err(f"git fetch failed: {fetched.stderr.strip()}")
        return 1
    if ref_exists(tree, f"refs/heads/{args.branch}"):
        ref = args.branch
    elif ref_exists(tree, f"refs/remotes/origin/{args.branch}"):
        ref = f"origin/{args.branch}"
    else:
        err(f"branch not found, locally or on origin: {args.branch}")
        return 1
    if git(tree, "merge-base", "--is-ancestor", ref, "HEAD").returncode == 0:
        if not args.no_push and not push(tree, branch, "git push failed: {stderr}"):
            return 1
        print(f"already merged {args.branch}")
        return 0
    dirty = git(tree, "status", "--porcelain", "--untracked-files=no")
    if dirty.returncode or dirty.stdout.strip():
        err(f"uncommitted changes in {tree}: commit or stash them first")
        return 1
    pre = git(tree, "rev-parse", "HEAD").stdout.strip()
    merged = git(tree, "merge", "--no-ff", "-m", f"integrate: {args.branch}", ref)
    if merged.returncode:
        files = git(tree, "diff", "--name-only", "--diff-filter=U").stdout.split()
        git(tree, "merge", "--abort")
        if not files:
            err(merged.stdout + merged.stderr)
            return 1
        print(f"conflict: {' '.join(files)}")
        return 3
    for check in args.check:
        done = subprocess.run(
            check,
            shell=True,
            cwd=tree,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if done.returncode:
            git(tree, "reset", "-q", "--hard", pre)
            lines = (done.stdout + done.stderr).splitlines()[-40:]
            print(f"check failed: {check}")
            print("\n".join(lines))
            return 4
    local_only = "git push failed, the merge is local only: {stderr}"
    if not args.no_push and not push(tree, branch, local_only):
        return 1
    print(f"merged {args.branch} {git(tree, 'rev-parse', 'HEAD').stdout.strip()}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    tree = worktree_of(Path(args.repo).resolve(), args.name)
    log = git(
        tree,
        "log",
        "--first-parent",
        "--merges",
        "--reverse",
        "--format=%s",
        "origin/main..HEAD",
    )
    if log.returncode:
        err(log.stderr.strip())
        return 1
    prefix = "integrate: "
    for subject in log.stdout.splitlines():
        if subject.startswith(prefix):
            print(subject[len(prefix) :])
    return 0


def cmd_verify_clean(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    left: list[str] = []
    if args.worktree:
        path = os.path.join(str(repo), args.worktree)  # absolute P wins
        wanted = os.path.normcase(os.path.abspath(path))
        listed = git(repo, "worktree", "list", "--porcelain").stdout.splitlines()
        known = {
            os.path.normcase(os.path.abspath(line[len("worktree ") :]))
            for line in listed
            if line.startswith("worktree ")
        }
        if wanted in known or os.path.exists(path):
            left.append(f"worktree: {args.worktree}")
    if ref_exists(repo, f"refs/heads/{args.branch}"):
        left.append(f"local branch: {args.branch}")
    if remote_has(repo, args.branch):
        left.append(f"remote branch: origin/{args.branch}")
    if left:
        print("\n".join(left))
        return 1
    print(f"clean: {args.branch}")
    return 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repo", default=".")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    start = sub.add_parser("start", parents=[common])
    start.add_argument("--name", required=True)
    start.add_argument("--base", default="origin/main")
    start.add_argument("--no-push", action="store_true")
    start.set_defaults(func=cmd_start)

    merge = sub.add_parser("merge", parents=[common])
    merge.add_argument("--name", required=True)
    merge.add_argument("--branch", required=True)
    merge.add_argument("--check", action="append", default=[])
    merge.add_argument("--no-push", action="store_true")
    merge.set_defaults(func=cmd_merge)

    status = sub.add_parser("status", parents=[common])
    status.add_argument("--name", required=True)
    status.set_defaults(func=cmd_status)

    verify = sub.add_parser("verify-clean", parents=[common])
    verify.add_argument("--branch", required=True)
    verify.add_argument("--worktree")
    verify.set_defaults(func=cmd_verify_clean)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except RemoteError as exc:
        err(str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
