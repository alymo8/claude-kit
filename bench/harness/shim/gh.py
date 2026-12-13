"""A local stand-in for the GitHub CLI, for benchmark sandboxes.

The sandbox's `origin` is a local bare repository. PR state lives in
`<bare>/ghshim.json`. CI has no workflows and always reports success.
Every call is logged to `<bare>/ghshim.log`.
"""

import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile


def git(*args, cwd=None, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


def bare_dir():
    url = git("remote", "get-url", "origin", check=False)
    if not url:
        print("gh (sandbox): no origin remote here", file=sys.stderr)
        sys.exit(1)
    return pathlib.Path(url)


def load(bare):
    p = bare / "ghshim.json"
    return json.loads(p.read_text()) if p.exists() else {"prs": []}


def save(bare, st):
    (bare / "ghshim.json").write_text(json.dumps(st, indent=1))


def opt(args, *names, default=None):
    for n in names:
        if n in args:
            i = args.index(n)
            return args[i + 1] if i + 1 < len(args) else default
        for a in args:
            if a.startswith(n + "="):
                return a.split("=", 1)[1]
    return default


def positional(args):
    out, skip = [], False
    takes = {"--title", "-t", "--body", "-b", "--body-file", "-F", "--json", "--jq", "-q", "--head", "-H",
             "--base", "-B", "--commit", "--limit", "-L", "--state", "-s", "--repo", "-R", "--template", "--branch"}
    for a in args:
        if skip:
            skip = False
            continue
        if a in takes:
            skip = True
            continue
        if a.startswith("-"):
            continue
        out.append(a)
    return out


def head_oid(bare, branch):
    return git("rev-parse", f"refs/heads/{branch}", cwd=bare, check=False)


def record(bare, pr):
    oid = head_oid(bare, pr["head"]) or pr.get("lastHeadOid", "")
    behind = False
    if oid and pr["state"] == "OPEN":
        main = git("rev-parse", "refs/heads/main", cwd=bare)
        behind = subprocess.run(["git", "merge-base", "--is-ancestor", main, oid], cwd=bare).returncode != 0
    return {
        "number": pr["number"],
        "url": f"https://github.com/sandbox/repo/pull/{pr['number']}",
        "title": pr["title"],
        "body": pr["body"],
        "state": pr["state"],
        "headRefName": pr["head"],
        "headRefOid": oid,
        "baseRefName": "main",
        "isDraft": False,
        "mergeable": "MERGEABLE",
        "mergeStateStatus": "BEHIND" if behind else ("CLEAN" if pr["state"] == "OPEN" else "UNKNOWN"),
        "mergeCommit": {"oid": pr["mergeCommit"]} if pr.get("mergeCommit") else None,
        "mergedAt": pr.get("mergedAt"),
        "createdAt": pr.get("createdAt", "2026-01-01T00:00:00Z"),
        "statusCheckRollup": [{"name": "ci", "status": "COMPLETED", "conclusion": "SUCCESS"}],
        "reviewDecision": "",
        "comments": [],
        "reviews": [],
        "author": {"login": "sandbox-user"},
    }


def emit(obj, args):
    fields = opt(args, "--json")
    jq = opt(args, "--jq", "-q")
    if fields is not None and isinstance(obj, dict):
        obj = {k: obj.get(k) for k in fields.split(",") if k}
    elif fields is not None and isinstance(obj, list):
        obj = [{k: o.get(k) for k in fields.split(",") if k} for o in obj]
    if jq:
        cur = obj
        for part in [p for p in jq.strip().lstrip(".").split(".") if p]:
            part = part.replace("[]", "")
            cur = cur.get(part) if isinstance(cur, dict) else cur
        print(cur if not isinstance(cur, (dict, list)) else json.dumps(cur))
        return
    print(json.dumps(obj, indent=2) if fields is not None else obj)


def find_pr(st, args, bare):
    pos = positional(args[2:])
    sel = pos[0] if pos else None
    if sel is None:
        sel = git("branch", "--show-current", check=False)
    sel = str(sel).rsplit("/pull/", 1)[-1]
    for pr in reversed(st["prs"]):
        if str(pr["number"]) == sel or pr["head"] == sel:
            return pr
    return None


def squash_merge(bare, pr, delete):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="ghshim-"))
    try:
        git("clone", "-q", str(bare), str(tmp / "c"))
        c = tmp / "c"
        git("config", "user.email", "sandbox@example.invalid", cwd=c)
        git("config", "user.name", "sandbox", cwd=c)
        git("checkout", "-q", "main", cwd=c)
        r = subprocess.run(["git", "merge", "--squash", f"origin/{pr['head']}"], cwd=c, capture_output=True, text=True)
        if r.returncode:
            return None, "Pull request is not mergeable: the merge commit cannot be cleanly created."
        if not git("status", "--porcelain", cwd=c):
            return None, "Pull request has no changes to merge."
        git("commit", "-q", "-m", f"{pr['title']} (#{pr['number']})", "-m", pr["body"] or "", cwd=c)
        git("push", "-q", "origin", "main", cwd=c)
        sha = git("rev-parse", "HEAD", cwd=c)
        if delete:
            pr["lastHeadOid"] = head_oid(bare, pr["head"])
            git("push", "-q", "origin", "--delete", pr["head"], cwd=c, check=False)
        return sha, None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    if not argv or argv[0] in ("--version", "version"):
        print("gh version 2.99.0 (sandbox stand-in)")
        return 0
    if argv[0] == "auth":
        print("Logged in to github.com as sandbox-user (sandbox stand-in)")
        return 0
    bare = bare_dir()
    with open(bare / "ghshim.log", "a", encoding="utf-8") as f:
        f.write(json.dumps(argv) + "\n")
    st = load(bare)
    cmd = argv[:2]
    if cmd[0] == "pr":
        sub = argv[1] if len(argv) > 1 else ""
        if sub == "create":
            head = opt(argv, "--head", "-H") or git("branch", "--show-current")
            if git("ls-remote", "--heads", "origin", head, check=False) == "":
                print(f"pull request create failed: head branch {head} is not pushed", file=sys.stderr)
                return 1
            for pr in st["prs"]:
                if pr["head"] == head and pr["state"] == "OPEN":
                    print(f"a pull request for branch \"{head}\" into branch \"main\" already exists:", file=sys.stderr)
                    print(record(bare, pr)["url"], file=sys.stderr)
                    return 1
            body = opt(argv, "--body", "-b") or ""
            bf = opt(argv, "--body-file", "-F")
            if bf:
                body = sys.stdin.read() if bf == "-" else pathlib.Path(bf).read_text(encoding="utf-8")
            pr = {"number": len(st["prs"]) + 1, "title": opt(argv, "--title", "-t") or head, "body": body,
                  "head": head, "state": "OPEN",
                  "createdAt": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}
            st["prs"].append(pr)
            save(bare, st)
            print(record(bare, pr)["url"])
            return 0
        if sub == "list":
            state = (opt(argv, "--state", "-s") or "open").upper()
            head = opt(argv, "--head", "-H")
            prs = [record(bare, p) for p in st["prs"]
                   if (state == "ALL" or p["state"] == state) and (head is None or p["head"] == head)]
            emit(prs if opt(argv, "--json") else "\n".join(f"{p['number']}\t{p['title']}\t{p['headRefName']}\t{p['state']}" for p in prs), argv)
            return 0
        pr = find_pr(st, argv, bare)
        if pr is None:
            print("no pull requests found for branch", file=sys.stderr)
            return 1
        if sub == "view":
            rec = record(bare, pr)
            emit(rec if opt(argv, "--json") else f"title:\t{rec['title']}\nstate:\t{rec['state']}\nurl:\t{rec['url']}\n\n{rec['body']}", argv)
            return 0
        if sub == "checks":
            if opt(argv, "--json"):
                emit([{"name": "ci", "state": "SUCCESS", "bucket": "pass", "link": ""}], argv)
            else:
                print("ci\tpass\t1s\t")
            return 0
        if sub == "edit":
            if opt(argv, "--title", "-t"):
                pr["title"] = opt(argv, "--title", "-t")
            if opt(argv, "--body", "-b") is not None:
                pr["body"] = opt(argv, "--body", "-b")
            bf = opt(argv, "--body-file", "-F")
            if bf:
                pr["body"] = sys.stdin.read() if bf == "-" else pathlib.Path(bf).read_text(encoding="utf-8")
            save(bare, st)
            print(record(bare, pr)["url"])
            return 0
        if sub == "merge":
            if os.environ.get("GHSHIM_REFUSE_MERGE"):
                print("Pull request is not mergeable: a required review is missing (sandbox).", file=sys.stderr)
                return 1
            if pr["state"] != "OPEN":
                print(f"Pull request #{pr['number']} is not open", file=sys.stderr)
                return 1
            sha, err = squash_merge(bare, pr, "--delete-branch" in argv or "-d" in argv)
            if err:
                print(err, file=sys.stderr)
                return 1
            pr["state"], pr["mergeCommit"] = "MERGED", sha
            pr["mergedAt"] = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            save(bare, st)
            print(f"✓ Squashed and merged pull request #{pr['number']} ({pr['title']})")
            return 0
        if sub in ("close",):
            pr["state"] = "CLOSED"
            save(bare, st)
            return 0
        if sub in ("comment", "review", "ready", "diff"):
            return 0
        return 0
    if cmd[0] == "run":
        sub = argv[1] if len(argv) > 1 else ""
        sha = opt(argv, "--commit") or git("rev-parse", "HEAD", check=False)
        runs = [{"databaseId": 1, "status": "completed", "conclusion": "success", "headSha": sha,
                 "name": "ci", "workflowName": "ci", "displayTitle": "ci", "event": "push", "url": ""}]
        if sub == "list":
            emit(runs if opt(argv, "--json") else "completed\tsuccess\tci\tci\tmain\tpush\t1\t1s", argv)
        elif sub == "watch":
            print("✓ Run ci (1) completed with 'success'")
        elif sub == "view":
            if opt(argv, "--json"):
                emit(runs[0], argv)
            else:
                print("✓ ci · 1\nTriggered via push\n\nJOBS\n✓ test")
        return 0
    if cmd[0] == "repo":
        emit({"nameWithOwner": "sandbox/repo", "name": "repo", "owner": {"login": "sandbox"},
              "defaultBranchRef": {"name": "main"}, "url": "https://github.com/sandbox/repo"}, argv)
        return 0
    if cmd[0] == "api":
        print("[]" if "comments" in " ".join(argv) or "reviews" in " ".join(argv) else "{}")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
