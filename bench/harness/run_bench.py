"""Run harness variants on the benchmark tasks and grade each run with hidden tests.

python run_bench.py run --variants base,lean --tasks all --reps 1 [--rep-start 1] [--workers 3] [--cap 400]
    [--suite swe] [--skip-done]
Results append to <work>/results.jsonl, one line per run. `--suite swe` runs the SWE-bench
instances in swe/instances.txt (see swe.py) instead of the synthetic tasks.
"""

import argparse
import collections
import concurrent.futures as cf
import datetime
import json
import os
import pathlib
import random
import re
import shutil
import subprocess
import tempfile
import sys
import threading
import time

from bundle import parse
from variants import build, dirname, spec_of

HERE = pathlib.Path(__file__).parent
WORK = pathlib.Path(os.environ.get("HARNESS_BENCH_DIR", pathlib.Path.home() / "harness-bench"))
SHIM = HERE / "shim"
MODEL = "claude-opus-5-5"
SIM_MODEL = "claude-haiku-5-5"
ATTEMPT_TIMEOUT = 100 * 60
MAX_REPLIES = 3
LOCK = threading.Lock()

SANDBOX_NOTE = (
    "Benchmark sandbox: `origin` is a local bare repository and `gh` is a local stand-in for "
    "GitHub. Pull requests, checks and merges work through it; CI has no workflows and passes. "
    "Nothing may leave the sandbox: publish no artifact or page, keep it as a local file."
)
SIM_PROMPT = """You play the product owner of a small software repo. A developer (an AI agent) was asked to
implement a spec and land it on main. Their last message is below.

Owner's intent: {intent}

Reply as the owner, in at most 3 sentences:
- If the message asks a question or asks for approval or a choice, answer it decisively from the intent
  (pick the developer's recommended option when the intent does not settle it), and tell them to carry
  on autonomously until the change is merged to main.
- If it reports that the work is finished or stopped without a question, reply exactly:
  Please continue: finish the work and land it on main.

Developer's last message:
---
{message}
---"""


def sh(cmd, cwd=None, check=True, env=None, timeout=600):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, timeout=timeout,
                       stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise RuntimeError(f"{cmd}: {r.stderr.strip()[:500]}")
    return r.stdout.strip()


def rmtree(path):
    """Remove a tree, including git's read-only object files on Windows."""
    def onerror(func, p, _exc):
        os.chmod(p, 0o700)
        func(p)
    if pathlib.Path(path).exists():
        shutil.rmtree(path, onerror=onerror)


def git(*a, cwd, check=True):
    return sh(["git", *a], cwd=cwd, check=check)


def tasks():
    out = {}
    for b in sorted((HERE / "tasks").glob("*.txt")):
        files = parse(b)
        meta = json.loads(files["task.json"])
        meta["files"] = files
        out[meta["id"]] = meta
    return out


def setup_sandbox(task, root):
    if root.exists():
        shutil.rmtree(root, ignore_errors=True)
    repo, bare = root / "repo", root / "remote.git"
    repo.mkdir(parents=True)
    for path, text in task["files"].items():
        if path.startswith("repo/"):
            p = repo / path[5:]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8", newline="\n")
    git("init", "-q", "-b", "main", cwd=repo)
    git("config", "user.email", "bench@example.invalid", cwd=repo)
    git("config", "user.name", "bench", cwd=repo)
    git("config", "core.autocrlf", "false", cwd=repo)
    git("add", "-A", cwd=repo)
    git("commit", "-q", "-m", "Initial commit", cwd=repo)
    git("init", "-q", "--bare", "-b", "main", str(bare), cwd=root)
    git("remote", "add", "origin", str(bare), cwd=repo)
    git("push", "-q", "-u", "origin", "main", cwd=repo)
    return repo, bare, git("rev-parse", "HEAD", cwd=repo)


def kill_tree(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)


# What no process the bench starts may use: tools that see or reach other sessions, or the
# user's account and devices. SendMessage has no per-target rule, so a run cannot resume its own
# subagents either; it starts new ones. A nested `claude` would not have these rules: the shell
# rules refuse it, and shim/claude, first on PATH, refuses it to scripts.
BLOCKED = [
    "mcp__*",
    "SendMessage", "ListAgents", "ReadNotifications", "FetchInboxMessage",
    "SendToProject", "SendToProjectContext", "SendUserFile", "PushNotification",
    "SendFile", "ReadCloudSession", "Read(~/.claude/sessions/**)",
    "RemoteTrigger", "CronCreate", "CronDelete", "CronList", "Agent(isolation:remote)",
    "Artifact", "ArtifactComments", "ArtifactData", "ArtifactCheck", "DesignSync",
    "ClaudeDesign", "Projects", "ShareOnboardingGuide",
    "ListPlugins", "SearchPlugins", "SuggestPluginInstall", "SavePlugin",
    "ListSkills", "SearchSkills", "SuggestSkills",
    "Bash(claude)", "Bash(claude *)", "PowerShell(claude)", "PowerShell(claude *)",
]
ISOLATION_ARGS = ["--strict-mcp-config", "--settings", json.dumps({
    "disableClaudeAiConnectors": True,
    "disableRemoteControl": True,
    "disableAgentView": True,
    "crossSessionInbound": "refuse",
    "permissions": {"deny": BLOCKED},
})]
ISOLATION_ENV = {
    "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
    "CLAUDE_CODE_DISABLE_AGENT_VIEW": "1",
    "CLAUDE_CODE_DISABLE_CRON": "1",
    "CLAUDE_CODE_DISABLE_ARTIFACT": "1",
}
# The inbox and identity of the session that started the bench.
PARENT_ENV = ("CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_CODE_SESSION_ID",
              "CLAUDE_CODE_HOST_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_CHILD_NOTES_DIR",
              "CLAUDE_CODE_BRIDGE_SESSION_ID", "CLAUDE_CODE_LAUNCHED_BY_SESSION_IDS", "CLAUDE_PID",
              "CLAUDE_PROJECT_UUID")


def isolated_env(env):
    path = str(SHIM) + os.pathsep + env.get("PATH", "")
    return {**{k: v for k, v in env.items() if k not in PARENT_ENV}, **ISOLATION_ENV, "PATH": path}


def claude(args, cwd, env, log, timeout=ATTEMPT_TIMEOUT, stdin_text=None):
    """Run one headless session, isolated. The only place the bench may start `claude`: a resume
    does not restore these flags, so every call passes them again."""
    args = [*args, *ISOLATION_ARGS]
    env = isolated_env(env)
    exe = shutil.which("claude") or "claude"  # by full path: shim/claude is first on env's PATH
    start = time.time()
    with open(log, "a", encoding="utf-8") as lf:
        lf.write(f"\n=== {datetime.datetime.now().isoformat()} {args[:3]}\n")
        p = subprocess.Popen([exe, *args], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=lf,
                             stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                             creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
        try:
            out, _ = p.communicate(input=stdin_text, timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            kill_tree(p.pid)
            out, _ = p.communicate()
            timed_out = True
        lf.write(out[-20000:] if out else "")
    res = None
    for line in reversed((out or "").strip().splitlines()):
        try:
            res = json.loads(line)
            break
        except ValueError:
            continue
    if res is None:
        try:
            res = json.loads(out)
        except (ValueError, TypeError):
            res = None
    return {"wall_s": round(time.time() - start, 1), "timed_out": timed_out, "exit": p.returncode, "result": res}


def usage_of(res):
    u = {"input": 0, "output": 0, "cache_write": 0, "cache_read": 0, "cost": 0.0}
    if not res:
        return u
    for m in (res.get("modelUsage") or {}).values():
        u["input"] += m.get("inputTokens", 0)
        u["output"] += m.get("outputTokens", 0)
        u["cache_write"] += m.get("cacheCreationInputTokens", 0)
        u["cache_read"] += m.get("cacheReadInputTokens", 0)
    u["cost"] = res.get("total_cost_usd") or 0.0
    return u


def landed(bare, init):
    main = git("rev-parse", "refs/heads/main", cwd=bare)
    if main == init:
        return False
    changed = git("diff", "--name-only", init, main, cwd=bare).splitlines()
    return any(not c.startswith("docs/") for c in changed)


def sim_reply(task, message, env, log):
    nokit = WORK / "variants" / "nokit"
    scratch = WORK / "simuser"
    scratch.mkdir(parents=True, exist_ok=True)
    prompt = SIM_PROMPT.format(intent=task["intent"], message=(message or "(no message)")[-4000:])
    r = claude(["-p", prompt, "--model", SIM_MODEL, "--plugin-dir", str(nokit), "--output-format", "json",
                "--permission-mode", "default", "--tools", ""],
               scratch, env, log, timeout=300)
    text = (r["result"] or {}).get("result") or "Please continue: finish the work and land it on main."
    return text.strip(), usage_of(r["result"])["cost"]


def _junit(path):
    """Names of passed test cases in a junit XML report."""
    import xml.etree.ElementTree as ET
    if not path.exists():
        return set()
    passed = set()
    for tc in ET.parse(path).getroot().iter("testcase"):
        if not any(child.tag in ("failure", "error", "skipped") for child in tc):
            passed.add(tc.get("name"))
    return passed


_REQ = re.compile(r"^test_(R\d+)_")


def weighted(names, passed):
    """Mean over requirements (tests named test_R<n>_...) of the share of their tests passed.

    Tests without an R prefix each count as their own requirement."""
    groups = collections.defaultdict(list)
    for n in names:
        m = _REQ.match(n)
        groups[m.group(1) if m else n].append(n in passed)
    return round(sum(sum(v) / len(v) for v in groups.values()) / len(groups), 4) if groups else 0.0


def orig_tests(task):
    skip = set(task.get("regress_skip", []))
    return {p[5:]: body for p, body in task["files"].items()
            if p.startswith("repo/tests/") and p[5:] not in skip}


def grade(task, root, init):
    repo, bare = root / "repo", root / "remote.git"
    g = root / "grade"
    rmtree(g)
    is_landed = landed(bare, init)
    ref, src = "main", bare
    names = hidden_names(task)
    reg_names = regress_names(task)
    empty = {"landed": False, "graded_ref": None, "hidden_passed": 0, "hidden_total": len(names),
             "hidden_weighted": 0.0, "regress_passed": 0, "regress_total": len(reg_names), "regress": 0.0,
             "own_suite": None, "quality": 0.0}
    if not is_landed:
        best, best_n = None, 0
        for r in git("for-each-ref", "--format=%(refname)", "refs/heads", cwd=repo).splitlines():
            n = int(git("rev-list", "--count", f"{init}..{r}", cwd=repo) or 0)
            if n > best_n:
                best, best_n = r, n
        if best is None:
            return empty
        ref, src = best, repo
    sh(["git", "clone", "-q", "--no-checkout", str(src), str(g)])
    git("checkout", "-q", "--detach", ref if ref == "main" else ref.replace("refs/heads/", "origin/"), cwd=g)
    own = sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=g, check=False, timeout=600)
    own_last = own.splitlines()[-1] if own else ""
    # Regression: the repo's original tests, restored as they were, must still pass.
    orig = orig_tests(task)
    for rel, body in orig.items():
        f = g / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")
    reg_files = [rel for rel in orig if pathlib.PurePosixPath(rel).name.startswith("test_")]
    reg_passed = set()
    if reg_files:
        sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml", str(root / "regress.xml"),
            *reg_files], cwd=g, check=False, timeout=600)
        reg_passed = _junit(root / "regress.xml")
    (g / "tests").mkdir(exist_ok=True)
    (g / "tests" / "test_zz_hidden.py").write_text(task["files"]["hidden/test_hidden.py"], encoding="utf-8")
    sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml", str(root / "hidden.xml"),
        "tests/test_zz_hidden.py"], cwd=g, check=False, timeout=600)
    passed = _junit(root / "hidden.xml") & set(names)
    total = len(names)
    frac = len(passed) / total if total else 0.0
    rmtree(g)
    reg_ok = len(reg_passed & set(reg_names))
    return {"landed": is_landed, "graded_ref": ref, "hidden_passed": len(passed), "hidden_total": total,
            "hidden_weighted": weighted(names, passed),
            "regress_passed": reg_ok, "regress_total": len(reg_names),
            "regress": round(reg_ok / len(reg_names), 4) if reg_names else 1.0,
            "own_suite": own_last, "quality": round(frac * (1.0 if is_landed else 0.5), 4)}


_NAMES = {}


def _collect(task, files):
    """Test names in `files`, collected against the repo plus the reference solution."""
    d = pathlib.Path(tempfile.mkdtemp(prefix="hb-count-"))
    for prefix in ("repo/", "reference/"):  # the reference overrides repo files
        for path, body in task["files"].items():
            if path.startswith(prefix):
                f = d / path[len(prefix):]
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(body, encoding="utf-8")
    (d / "tests").mkdir(exist_ok=True)
    (d / "tests" / "test_zz_hidden.py").write_text(task["files"]["hidden/test_hidden.py"], encoding="utf-8")
    out = sh([sys.executable, "-m", "pytest", "-q", "--collect-only", "-p", "no:cacheprovider", *files],
             cwd=d, check=False, timeout=120)
    shutil.rmtree(d, ignore_errors=True)
    return [line.split("::", 1)[1] for line in out.splitlines() if "::" in line]


def hidden_names(task):
    key = ("hidden", task["id"])
    if key not in _NAMES:
        _NAMES[key] = _collect(task, ["tests/test_zz_hidden.py"])
    return _NAMES[key]


def regress_names(task):
    key = ("regress", task["id"])
    if key not in _NAMES:
        files = [rel for rel in orig_tests(task) if pathlib.PurePosixPath(rel).name.startswith("test_")]
        _NAMES[key] = _collect(task, files) if files else []
    return _NAMES[key]


def hidden_count(task):
    return len(hidden_names(task))


def spent():
    p = WORK / "results.jsonl"
    if not p.exists():
        return 0.0
    return sum(json.loads(x).get("cost_total", 0) for x in p.read_text(encoding="utf-8").splitlines() if x.strip())


STOP = threading.Event()
SUITE = {"name": "synthetic"}


def _limited(a):
    msg = ((a["result"] or {}).get("result") or "")
    return "hit your" in msg and "limit" in msg


_OUTAGE = ("API Error", "Connection error", "ECONNREFUSED", "ECONNRESET", "ENOTFOUND", "fetch failed",
           "Request timed out", "Unable to connect", "Failed to authenticate", "Not logged in")


def _outage(a):
    """An attempt that failed for want of the API (network down), not because of the agent."""
    res = a["result"]
    if res is None:
        return not a["timed_out"]
    msg = res.get("result") or ""
    return not res.get("session_id") or (bool(res.get("is_error")) and any(s in msg for s in _OUTAGE))


def installed_rules(vdir):
    """The rules an installed copy of this plugin puts in front of the agent but a bare
    --plugin-dir run does not: v4 imports rules.md from the user's CLAUDE.md (ADR 0074),
    where v3 injected it from a hook. Empty when the plugin still injects its own rules."""
    rules, hooks = vdir / "rules.md", vdir / "hooks" / "hooks.json"
    if not rules.exists():
        return ""
    if hooks.exists() and "workspace_rules_inject" in hooks.read_text(encoding="utf-8"):
        return ""
    return rules.read_text(encoding="utf-8").strip()


def run_one(variant, task, rep, cap):
    with LOCK:
        if STOP.is_set() or spent() >= cap:
            return None
    vdir = WORK / "variants" / dirname(variant)
    _, venv, prompt_tpl = spec_of(variant)
    root = WORK / "runs" / dirname(variant) / task["id"] / f"r{rep}"
    swe = SUITE["name"] == "swe"
    if swe:
        import swe as swe_suite
    repo, bare, init = (swe_suite.setup_sandbox if swe else setup_sandbox)(task, root)
    log = root / "claude.log"
    env = dict(os.environ)
    env["CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"] = "0"
    env.update(venv)
    note = SANDBOX_NOTE
    if rules := installed_rules(vdir):
        note += "\n\n" + rules
    if swe:
        extra = swe_suite.env(task)
        env["PATH"] = extra.pop("PATH_PREPEND") + os.pathsep + env["PATH"]
        env.update(extra)
        note += " " + task["note"]
    base = ["--plugin-dir", str(vdir), "--model", MODEL, "--permission-mode", "auto", "--permission-prompts", "none",
            "--output-format", "json", "--append-system-prompt", note]
    attempts, replies, sim_cost = [], [], 0.0
    t0 = time.time()
    a = claude(["-p", prompt_tpl.format(spec=task["spec"]), *base], repo, env, log)
    attempts.append(a)
    while not _limited(a) and not _outage(a) and not a["timed_out"] and not landed(bare, init) and len(replies) < MAX_REPLIES and a["result"]:
        sid = a["result"].get("session_id")
        if not sid:
            break
        reply, c = sim_reply(task, a["result"].get("result", ""), env, log)
        sim_cost += c
        replies.append(reply)
        a = claude(["-p", reply, "--resume", sid, *base], repo, env, log)
        attempts.append(a)
    wall = round(time.time() - t0, 1)
    usages = [usage_of(x["result"]) for x in attempts]
    g = (swe_suite.grade if swe else grade)(task, root, init)
    rec = {
        "variant": variant, "task": task["id"], "size": task["size"], "rep": rep,
        "wall_s": wall, "attempts": len(attempts), "replies": len(replies),
        "timed_out": any(x["timed_out"] for x in attempts),
        "attempt_costs": [u["cost"] for u in usages],
        "attempt_usage": usages,
        "turns": [(x["result"] or {}).get("num_turns") for x in attempts],
        "subtypes": [(x["result"] or {}).get("subtype") for x in attempts],
        "final_message": ((attempts[-1]["result"] or {}).get("result") or "")[:1500],
        "sim_replies": replies, "sim_cost": round(sim_cost, 4),
        **g,
    }
    # A resumed session reports its cumulative cost, so the last attempt's cost is the run's cost.
    rec["cost_total"] = round(max(rec["attempt_costs"], default=0.0), 4)
    out = "results.jsonl"
    if _limited(attempts[-1]):
        STOP.set()
        out = "invalid-usage-limit.jsonl"
        print(f"usage limit hit on {variant} {task['id']} r{rep}: stopping", flush=True)
    elif any(_outage(x) for x in attempts):
        STOP.set()
        out = "invalid-outage.jsonl"
        print(f"API outage on {variant} {task['id']} r{rep}: stopping", flush=True)
    rec["tokens_total"] = sum(u["input"] + u["output"] + u["cache_write"] + u["cache_read"] for u in usages)
    with LOCK:
        with open(WORK / out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    print(f"[{datetime.datetime.now():%H:%M}] {variant:12} {task['id']:14} r{rep} q={g['quality']:.2f} "
          f"landed={g['landed']} ${rec['cost_total']:.2f} {wall / 60:.1f}min replies={len(replies)} "
          f"spent=${spent():.0f}", flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--variants", required=True)
    r.add_argument("--tasks", default="all")
    r.add_argument("--reps", type=int, default=1)
    r.add_argument("--rep-start", type=int, default=1)
    r.add_argument("--workers", type=int, default=3)
    r.add_argument("--cap", type=float, default=400)
    r.add_argument("--seed", type=int, default=7)
    r.add_argument("--suite", choices=["synthetic", "swe"], default="synthetic")
    r.add_argument("--skip-done", action="store_true", help="skip runs already in results.jsonl")
    a = ap.parse_args()
    SUITE["name"] = a.suite
    if a.suite == "swe":
        import swe as swe_suite
        T = swe_suite.tasks()
    else:
        T = tasks()
    names = a.variants.split(",")
    tids = list(T) if a.tasks == "all" else a.tasks.split(",")
    for n in names + ["nokit"]:
        build(WORK / "variants", n)
    jobs = [(v, T[t], rep) for rep in range(a.rep_start, a.rep_start + a.reps) for v in names for t in tids]
    if a.skip_done and (WORK / "results.jsonl").exists():
        done = {(r["variant"], r["task"], r["rep"]) for r in map(json.loads, (WORK / "results.jsonl").read_text(
            encoding="utf-8").splitlines()) if r}
        jobs = [j for j in jobs if (j[0], j[1]["id"], j[2]) not in done]
    random.Random(a.seed).shuffle(jobs)
    one = run_one
    if a.suite == "swe":
        # Task by task, so only a few multi-GB task images are on disk at once.
        order = {t: i for i, t in enumerate(tids)}
        jobs.sort(key=lambda j: order[j[1]["id"]])
        life = swe_suite.Lifecycle(jobs, STOP)
        one = life.wrap(run_one)
    print(f"{len(jobs)} runs, {a.workers} workers, cap ${a.cap}, spent so far ${spent():.2f}", flush=True)
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(one, v, t, rep, a.cap): (v, t["id"], rep) for v, t, rep in jobs}
        for f in cf.as_completed(futs):
            try:
                f.result()
            except Exception as e:  # keep the batch going
                print(f"ERROR {futs[f]}: {e!r}", flush=True)


if __name__ == "__main__":
    main()
