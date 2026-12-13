"""SWE-bench suite for the harness bench: real issues, graded in each task's own container.

Each instance in swe/instances.txt becomes a sandbox like the synthetic tasks: the repo at its
base commit (exported from the SWE-bench image), a local bare `origin`, the `gh` shim, and a
spec in kit format written from the issue text only (swe/specs/<id>.md). The agent runs tests
with `swe-test <command>` (shim-swe/), which applies its working tree to the task's image.

Grading runs SWE-bench's own eval script in the task's image on the landed diff:
FAIL_TO_PASS is the hidden-test share, PASS_TO_PASS the regression share.

python swe.py check [ids...]      # gold patch scores 1.0, the base commit ~0 on FAIL_TO_PASS
python swe.py pull|rmi [ids...]   # fetch or remove the task images
python swe.py quarantine          # move runs hit by an API outage out of results.jsonl

Needs `pip install swebench` (for the dataset and log parsers) and Docker.
"""

import collections
import json
import locale
import pathlib
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import uuid

from run_bench import WORK, git, rmtree
from variants import dirname

HERE = pathlib.Path(__file__).parent
LABEL = "claude-kit.task=swe-bench"
SPEC_DATE = "2026-12-10"
EVAL_TIMEOUT = 45 * 60
MIN_FREE = 15 * 2**30  # pause image pulls below this much free disk
EXCLUDE = ["docs/superpowers", "knowledge", "CLAUDE.md", "AGENTS.md", ".claude", ".worktrees"]
APPLY = ["git apply --verbose", "git apply --verbose --3way", "patch --batch --forward --fuzz=5 -p1 -i"]
INTENT = ("The owner wants the issue in the spec fixed in the library at its cause, with regression "
          "tests, keeping existing behaviour and public APIs. If asked: pick the developer's "
          "recommended option; no new dependencies.")
EXAMPLES = {
    "django/django": "./tests/runtests.py --settings=test_sqlite --parallel 1 <test app>",
    "sympy/sympy": "bin/test sympy/core/tests/test_basic.py",
}
NOTE = (
    "This project's tests do not run on the local Python. Run them with `swe-test <command>` from "
    "the repository or any worktree of it: it copies your working tree (committed or not) into the "
    "project's prepared Linux test environment (Docker) and runs <command> at the same relative "
    "directory with the project's environment active. Example: `swe-test {example}`."
)
_PULL = threading.Lock()


def ids():
    lines = (HERE / "swe" / "instances.txt").read_text(encoding="utf-8").splitlines()
    return [x.split()[0] for x in lines if x.strip() and not x.startswith("#")]


def dataset():
    cache = WORK / "verified_full.json"
    if not cache.exists():
        from swebench.harness.utils import load_swebench_dataset
        WORK.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps([dict(x) for x in load_swebench_dataset("SWE-bench/SWE-bench_Verified", "test")]))
    return {d["instance_id"]: d for d in json.loads(cache.read_text())}


def tasks():
    ds = dataset()
    out = {}
    for i in ids():
        inst = ds[i]
        out[i] = {
            "id": i, "size": "swe", "kind": "swe", "intent": INTENT, "instance": inst, "image": inst["image"],
            "spec": f"docs/superpowers/specs/{SPEC_DATE}-{i}.md",
            "spec_text": (HERE / "swe" / "specs" / f"{i}.md").read_text(encoding="utf-8"),
            "note": NOTE.format(example=EXAMPLES.get(inst["repo"], "python -m pytest -q <test file>")),
        }
    return out


def docker(*a, check=True, timeout=600, **kw):
    return subprocess.run(["docker", *a], capture_output=True, check=check, timeout=timeout, **kw)


def have_image(image):
    return docker("image", "inspect", image, check=False).returncode == 0


def pull(task, tries=4):
    with _PULL:
        for n in range(tries):
            if have_image(task["image"]):
                return
            if docker("pull", "-q", task["image"], check=False, timeout=3600).returncode == 0:
                return
            if n < tries - 1:
                time.sleep(120)
        raise RuntimeError(f"docker pull failed {tries} times: {task['image']}")


def rmi(task):
    docker("rmi", task["image"], check=False)


def source_tar(task):
    """The repo's tracked files at the base commit, exported from the task image."""
    tar = WORK / "src" / f"{task['id']}.tar"
    if not tar.exists():
        pull(task)
        tar.parent.mkdir(parents=True, exist_ok=True)
        tmp = tar.with_suffix(".part")
        with open(tmp, "wb") as f:
            subprocess.run(["docker", "run", "--rm", "--label", LABEL, "--entrypoint", "", task["image"],
                            "git", "-C", "/testbed", "archive", "--format=tar", "HEAD"],
                           stdout=f, check=True, timeout=600)
        tmp.replace(tar)
    return tar


def setup_sandbox(task, root):
    if root.exists():
        rmtree(root)
    repo, bare = root / "repo", root / "remote.git"
    repo.mkdir(parents=True)
    with tarfile.open(source_tar(task)) as tf:
        for m in tf.getmembers():
            if m.isfile():
                p = repo / m.name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(tf.extractfile(m).read())
    spec = repo / task["spec"]
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text(task["spec_text"], encoding="utf-8", newline="\n")
    git("init", "-q", "-b", "main", cwd=repo)
    for k, v in (("user.email", "bench@example.invalid"), ("user.name", "bench"), ("core.autocrlf", "false"),
                 ("core.filemode", "false"), ("core.longpaths", "true")):
        git("config", k, v, cwd=repo)
    git("add", "-A", cwd=repo)
    git("commit", "-q", "-m", "Initial commit", cwd=repo)
    git("init", "-q", "--bare", "-b", "main", str(bare), cwd=root)
    git("remote", "add", "origin", str(bare), cwd=repo)
    git("push", "-q", "-u", "origin", "main", cwd=repo)
    return repo, bare, git("rev-parse", "HEAD", cwd=repo)


def env(task):
    return {"SWE_IMAGE": task["image"], "PATH_PREPEND": str(HERE / "shim-swe")}


def patch_of(src, init, ref):
    spec = ["--", "."] + [f":(exclude){x}" for x in EXCLUDE]
    r = subprocess.run(["git", "diff", "--binary", init, ref, *spec], cwd=src, capture_output=True, check=True)
    return r.stdout


def run_eval(task, patch, log):
    """Apply `patch` (bytes) in the task image, run SWE-bench's eval script, grade its log."""
    from swebench.harness.constants import EvalType
    from swebench.harness.grading import get_eval_tests_report, get_logs_eval
    from swebench.harness.utils import make_test_spec

    inst = task["instance"]
    ts = make_test_spec(inst)
    f2p, p2p = ts.FAIL_TO_PASS, ts.PASS_TO_PASS
    res = {"f2p_total": len(f2p), "p2p_total": len(p2p), "f2p_passed": 0, "p2p_passed": 0, "applied": False}
    pull(task)
    name = f"swe-grade-{uuid.uuid4().hex[:10]}"
    log = pathlib.Path(log)
    work = log.parent
    (work / "grade.patch").write_bytes(patch)
    (work / "eval.sh").write_text(ts.eval_script, encoding="utf-8", newline="\n")
    docker("run", "-d", "--name", name, "--label", LABEL, "--entrypoint", "", task["image"], "sleep", "infinity")
    try:
        applied = not patch.strip()
        if not applied:
            docker("cp", str(work / "grade.patch"), f"{name}:/tmp/patch.diff")
            for cmd in APPLY:
                r = docker("exec", "-w", "/testbed", name, "bash", "-c", f"{cmd} /tmp/patch.diff", check=False)
                if r.returncode == 0:
                    applied = True
                    break
                docker("exec", "-w", "/testbed", name, "bash", "-c", "git checkout -- . ; git clean -fdq", check=False)
        res["applied"] = applied
        if not applied:
            log.write_text("APPLY FAILED\n", encoding="utf-8")
            return res
        docker("cp", str(work / "eval.sh"), f"{name}:/eval.sh")
        try:
            r = docker("exec", name, "bash", "/eval.sh", check=False, timeout=EVAL_TIMEOUT)
            out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            out = "TIMEOUT\n"
        # swebench reads the log with the default encoding (cp1252 on Windows unless PYTHONUTF8=1).
        log.write_text(out, encoding=locale.getpreferredencoding(False), errors="replace")
    finally:
        docker("rm", "-f", name, check=False)
    sm, found = get_logs_eval(ts, str(log))
    if not found:
        return res
    rep = get_eval_tests_report(sm, {"FAIL_TO_PASS": f2p, "PASS_TO_PASS": p2p}, eval_type=EvalType(ts.eval_type))
    res["f2p_passed"] = len(rep["FAIL_TO_PASS"]["success"])
    res["p2p_passed"] = len(rep["PASS_TO_PASS"]["success"])
    return res


def tests(task, key):
    """FAIL_TO_PASS or PASS_TO_PASS of the instance: a JSON string in some dataset rows, a list in others."""
    v = task["instance"][key]
    return json.loads(v) if isinstance(v, str) else v


def grade(task, root, init):
    from run_bench import landed
    repo, bare = root / "repo", root / "remote.git"
    is_landed = landed(bare, init)
    ref, src = "main", bare
    if not is_landed:
        best, best_n = None, 0
        for r in git("for-each-ref", "--format=%(refname)", "refs/heads", cwd=repo).splitlines():
            n = int(git("rev-list", "--count", f"{init}..{r}", cwd=repo) or 0)
            if n > best_n:
                best, best_n = r, n
        ref, src = best, repo
    res = {"f2p_total": len(tests(task, "FAIL_TO_PASS")), "f2p_passed": 0, "p2p_passed": 0, "applied": False}
    patch = patch_of(src, init, ref) if ref else b""
    if patch.strip():
        res = run_eval(task, patch, root / "eval.log")
    if is_landed:  # the bare remote holds everything the judge needs; a real repo's checkout is large
        try:
            rmtree(repo)
        except OSError as e:  # a background swe-test the agent left running can hold the folder on Windows
            print(f"note: could not trim {repo}: {e}", flush=True)
    f2p = res["f2p_passed"] / res["f2p_total"] if res.get("f2p_total") else 0.0
    p2p_total = res.get("p2p_total") or len(tests(task, "PASS_TO_PASS"))
    p2p = res["p2p_passed"] / p2p_total if p2p_total else (1.0 if res["applied"] else 0.0)
    return {"landed": is_landed, "graded_ref": ref, "patch_applied": res["applied"],
            "hidden_passed": res["f2p_passed"], "hidden_total": res.get("f2p_total"),
            "hidden_weighted": round(f2p, 4), "regress_passed": res["p2p_passed"], "regress_total": p2p_total,
            "regress": round(p2p, 4), "own_suite": None,
            "quality": round(f2p * (1.0 if is_landed else 0.5), 4)}


def prepare(task):
    """Pull the image, export the source, and check grading once: the gold patch must pass FAIL_TO_PASS."""
    pull(task)
    source_tar(task)
    path = WORK / "checks.jsonl"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            c = json.loads(line)
            if c["task"] == task["id"]:
                return c["ok"]
    out = WORK / "checks"
    out.mkdir(parents=True, exist_ok=True)
    gold = run_eval(task, task["instance"]["patch"].encode("utf-8"), out / f"{task['id']}-gold.log")
    base = run_eval(task, b"", out / f"{task['id']}-base.log")
    ok = gold["f2p_passed"] == gold["f2p_total"] and base["f2p_passed"] < base["f2p_total"]
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps({"task": task["id"], "ok": ok, "gold": gold, "base": base}) + "\n")
    print(f"check {task['id']}: gold f2p {gold['f2p_passed']}/{gold['f2p_total']} p2p {gold['p2p_passed']}/"
          f"{gold['p2p_total']}, base f2p {base['f2p_passed']}/{base['f2p_total']} -> {'ok' if ok else 'SKIP'}",
          flush=True)
    return ok


class Lifecycle:
    """Pull each task's image ahead of its runs, check its grading once, and remove it after its last run."""

    AHEAD = 3

    def __init__(self, jobs, stop):
        self.stop = stop
        self.left = collections.Counter(t["id"] for _, t, _ in jobs)
        self.order = list(dict.fromkeys(t["id"] for _, t, _ in jobs))
        self.tasks = {t["id"]: t for _, t, _ in jobs}
        self.ready = {i: threading.Event() for i in self.order}
        self.ok = {}
        self.done = set()
        self.cv = threading.Condition()
        threading.Thread(target=self._prefetch, daemon=True).start()

    def _prefetch(self):
        for n, i in enumerate(self.order):
            if self.stop.is_set():  # the batch is stopping: release the waiting jobs without pulling
                self.ok[i] = False
                self.ready[i].set()
                continue
            with self.cv:
                self.cv.wait_for(lambda n=n: sum(j not in self.done for j in self.order[:n]) < self.AHEAD)
            warned = False
            while not have_image(self.tasks[i]["image"]) and shutil.disk_usage(WORK).free < MIN_FREE:
                # Finished images are already removed: wait for the running tasks to finish instead.
                if not warned:
                    print(f"PAUSED pulls: under {MIN_FREE // 2**30} GB free before {i}", flush=True)
                    warned = True
                with self.cv:
                    self.cv.wait(timeout=60)
            if warned:
                print(f"RESUMED pulls: {shutil.disk_usage(WORK).free // 2**30} GB free", flush=True)
            try:
                self.ok[i] = prepare(self.tasks[i])
            except Exception as e:  # likely the network: stop like a usage limit, rerun later
                print(f"prepare {i} failed: {e!r}; stopping", flush=True)
                self.stop.set()
                self.ok[i] = False
            self.ready[i].set()

    def wrap(self, fn):
        def one(variant, task, rep, cap):
            i = task["id"]
            self.ready[i].wait()
            try:
                return fn(variant, task, rep, cap) if self.ok[i] else None
            finally:
                with self.cv:
                    self.left[i] -= 1
                    if self.left[i] == 0:
                        self.done.add(i)
                        rmi(task)
                        self.cv.notify_all()
        return one


def quarantine():
    """Move runs that hit an API outage (no session, $0, or an API/connection error) to
    invalid-outage.jsonl and set their sandboxes aside, so they are rerun instead of scoring 0."""
    from run_bench import _OUTAGE
    path = WORK / "results.jsonl"
    keep, bad = [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        hit = (r.get("cost_total", 0) == 0 or None in r.get("subtypes", [None])
               or any(s in (r.get("final_message") or "") for s in _OUTAGE))
        (bad if hit else keep).append(line)
    for line in bad:
        r = json.loads(line)
        root = WORK / "runs" / dirname(r["variant"]) / r["task"] / f"r{r['rep']}"
        if root.exists():
            root.rename(root.with_name(f"{root.name}-outage-{uuid.uuid4().hex[:6]}"))
        print("quarantined", r["variant"], r["task"], r["rep"], flush=True)
    if bad:
        with open(WORK / "invalid-outage.jsonl", "a", encoding="utf-8") as f:
            f.write("\n".join(bad) + "\n")
        path.write_text("".join(x + "\n" for x in keep), encoding="utf-8")
    print(f"{len(bad)} quarantined, {len(keep)} kept", flush=True)


def check(task_ids):
    T = tasks()
    out = WORK / "checks"
    out.mkdir(parents=True, exist_ok=True)
    for i in task_ids:
        t = T[i]
        gold = run_eval(t, t["instance"]["patch"].encode("utf-8"), out / f"{i}-gold.log")
        base = run_eval(t, b"", out / f"{i}-base.log")
        print(f"{i:36} gold f2p {gold['f2p_passed']}/{gold['f2p_total']} p2p {gold['p2p_passed']}/{gold['p2p_total']}"
              f" | base f2p {base['f2p_passed']}/{base['f2p_total']} p2p {base['p2p_passed']}/{base['p2p_total']}",
              flush=True)


if __name__ == "__main__":
    cmd, rest = sys.argv[1], sys.argv[2:] or ids()
    if cmd == "check":
        check(rest)
    elif cmd == "quarantine":
        quarantine()
    elif cmd in ("pull", "rmi"):
        T = tasks()
        for i in rest:
            (pull if cmd == "pull" else rmi)(T[i])
            print(cmd, i, flush=True)
    else:
        raise SystemExit(__doc__)
