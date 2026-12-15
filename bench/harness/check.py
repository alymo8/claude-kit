"""A two-level harness check: a candidate kit against a baseline, one verdict line.

python check.py quick [--candidate HEAD] [--baseline origin/main] [--reps 1] [--cap 40]
                      [--tasks t1-slugify,t11-semver] [--workers 6]
python check.py full  [--candidate HEAD] [--baseline origin/main] [--reps 2] [--cap 140]

quick runs the 6 hard synthetic tasks on both arms; full adds 6 SWE-bench instances (Docker).
Each arm is the plugin at a commit, unedited (a `<label>@<hash>` ref variant). The check
passes when, in every suite, the candidate's quality is within 0.02 of the baseline's and its
median paired per-task cost and time ratios are at most 1.20. See ADR 0072.
"""

import argparse
import datetime
import json
import os
import pathlib
import shutil
import statistics
import subprocess
import sys

from report import load

HERE = pathlib.Path(__file__).parent
REPO = HERE.parents[1]

SYNTHETIC = ["h1-orders", "h2-ledger", "h3-erasure", "h4-billing", "h5-reportgen", "h6-jobq"]
SWE = ["django__django-14011", "django__django-16263", "sympy__sympy-14248", "sympy__sympy-16597",
       "sympy__sympy-17630", "sphinx-doc__sphinx-7590"]
QUALITY_MIN, RATIO_MAX = -0.02, 1.20
NARROW_QUALITY, NARROW_RATIO = -0.03, 1.25
RUN_RESERVE, JUDGE_RESERVE = 10, 3
RERUN = {"synthetic": "python bench/harness/check.py quick --reps 2 --cap 60",
         "swe": "python bench/harness/check.py full --reps 3 --cap 200"}
INVALID = ("invalid-usage-limit.jsonl", "invalid-outage.jsonl")


# The verdict


def _task_values(rows, variant):
    by = {}
    for r in rows:
        if r["variant"] == variant:
            by.setdefault(r["task"], []).append(r)
    return {t: {"quality": statistics.mean(r["quality"] for r in rs),
                "cost": statistics.mean(r["cost_total"] for r in rs),
                "time": statistics.mean(r["wall_s"] for r in rs),
                "landed": f"{sum(bool(r['landed']) for r in rs)}/{len(rs)}"}
            for t, rs in by.items()}


def suite_result(name, rows, cand, base, expected):
    """The three rules for one suite, on tasks where both arms have a run (mean over reps)."""
    c, b = _task_values(rows, cand), _task_values(rows, base)
    both = [t for t in expected if t in c and t in b]
    missing = [t for t in expected if t not in both]
    res = {"suite": name, "expected": list(expected), "missing": missing,
           "incomplete": not both or 3 * len(missing) > len(expected),
           "cand": c, "base": b, "quality": None, "cost": None, "time": None, "failed": []}
    if both:
        res["quality"] = statistics.mean(c[t]["quality"] - b[t]["quality"] for t in both)
        res["cost"] = statistics.median(max(c[t]["cost"], 0.01) / max(b[t]["cost"], 0.01) for t in both)
        res["time"] = statistics.median(max(c[t]["time"], 1) / max(b[t]["time"], 1) for t in both)
        res["failed"] = ([k for k in ("quality",) if res["quality"] < QUALITY_MIN]
                         + [k for k in ("cost", "time") if res[k] > RATIO_MAX])
    return res


def overall(results):
    if any(r["failed"] for r in results):
        return "FAIL"
    if any(r["incomplete"] for r in results):
        return "INCOMPLETE"
    return "PASS"


def _narrow(r, rule):
    return r[rule] >= NARROW_QUALITY if rule == "quality" else r[rule] <= NARROW_RATIO


def hints(results):
    """Rerun commands for suites whose failed rules all missed by a small margin."""
    return [RERUN[r["suite"]] for r in results
            if r["failed"] and all(_narrow(r, k) for k in r["failed"])]


def _metric(r, k):
    return f"quality {r['quality']:+.3f}" if k == "quality" else f"{k} ×{r[k]:.2f}"


def _failure(r, k):
    if k == "quality":
        return f"{_metric(r, k)} < {QUALITY_MIN:.2f}"
    return f"{_metric(r, k)} > {RATIO_MAX:.2f}"


def _missing(r):
    return f"{len(r['missing'])} of {len(r['expected'])} tasks without runs on both arms"


def verdict_line(level, results, cand, base, runs, spend):
    status = overall(results)
    tail = f"candidate {cand[:7]} vs baseline {base[:7]}, {runs} runs, ${spend:.2f}"
    keys = ("quality", "cost", "time")
    head = f"check {level}: {status}  "
    if level == "quick":
        r = results[0]
        if status == "PASS":
            return head + "  ".join(_metric(r, k) for k in keys) + f"  ({tail})"
        if status == "FAIL":
            rest = ", ".join(_metric(r, k) for k in keys if k not in r["failed"])
            return head + "  ".join(_failure(r, k) for k in r["failed"]) + f"  ({rest}; {tail})"
        vals = ", ".join(_metric(r, k) for k in keys) + "; " if r["quality"] is not None else ""
        return head + f"{r['suite']}: {_missing(r)}  ({vals}{tail})"

    def metrics(r):
        return f"{r['suite']}: " + " ".join(_metric(r, k) for k in keys)

    if status == "PASS":
        return head + " | ".join(metrics(r) for r in results) + f"  ({tail})"
    if status == "FAIL":
        fails = "; ".join(f"{r['suite']}: " + (" ".join(_failure(r, k) for k in r["failed"])
                                               if r["failed"] else _missing(r))
                          for r in results if r["failed"] or r["incomplete"])
        held = [f"{r['suite']}: " + " ".join(_metric(r, k) for k in keys if k not in r["failed"])
                for r in results if r["quality"] is not None and len(r["failed"]) < 3]
        rest = " | ".join(held)
        return head + fails + f"  ({rest + '; ' if rest else ''}{tail})"
    gaps = "; ".join(f"{r['suite']}: {_missing(r)}" for r in results if r["incomplete"])
    rest = "; ".join(metrics(r) for r in results if not r["incomplete"])
    return head + gaps + f"  ({rest + '; ' if rest else ''}{tail})"


# Budget


def _jsonl(path):
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def spent(work):
    """Everything this check has spent: runs (valid or not), simulated replies and judging."""
    total = 0.0
    for d in [work, *[p for p in work.iterdir() if p.is_dir()]] if work.exists() else []:
        for name in ("results.jsonl", *INVALID):
            total += sum(r.get("cost_total", 0) + r.get("sim_cost", 0) for r in _jsonl(d / name))
        total += sum(r.get("judge_cost", 0) for r in _jsonl(d / "reviews.jsonl"))
    return total


def run_cap(cap, spent_so_far):
    return cap - spent_so_far - RUN_RESERVE


def judge_cap(cap, spent_so_far):
    return cap - spent_so_far - JUDGE_RESERVE


# The command


def git(*a, check=True):
    r = subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True)
    if r.returncode:
        if check:
            raise SystemExit(r.stderr.strip() or f"git {' '.join(a)} failed")
        return None
    return r.stdout.strip()


def bench_dir():
    return pathlib.Path(os.environ.get("HARNESS_BENCH_DIR", pathlib.Path.home() / "harness-bench"))


def stage(script, args, suite_dir):
    """Run one bench script with the suite folder as its work dir."""
    env = dict(os.environ, HARNESS_BENCH_DIR=str(suite_dir))
    cmd = [sys.executable, str(HERE / script), *args]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, env=env, cwd=HERE, check=False)


def preflight_docker(work):
    if subprocess.run(["docker", "info"], capture_output=True).returncode:
        raise SystemExit("check full: Docker does not answer; start it and rerun")
    if subprocess.run([sys.executable, "-c", "import swebench"], capture_output=True).returncode:
        raise SystemExit("check full: swebench does not import; pip install swebench")
    # Docker hygiene: record what existed before, for the clean-up check; swe.Lifecycle
    # removes each task image once its runs are done.
    base = {k: subprocess.run(["docker", *cmd], capture_output=True, text=True).stdout.split()
            for k, cmd in {"containers": ["ps", "-aq"], "images": ["images", "-q"],
                           "volumes": ["volume", "ls", "-q"], "networks": ["network", "ls", "-q"]}.items()}
    (work / "docker-baseline.json").write_text(json.dumps(base, indent=1), encoding="utf-8")


def _table(r, cand, base):
    lines = [f"### {r['suite']}", "",
             "| Task | Arm | Quality | Cost $ | Time min | Landed |", "|---|---|---|---|---|---|"]
    for t in r["expected"]:
        for arm, vals in ((cand, r["cand"]), (base, r["base"])):
            v = vals.get(t)
            lines.append(f"| {t} | {arm} | " + (f"{v['quality']:.3f} | {v['cost']:.2f} | {v['time'] / 60:.1f} | "
                                                 f"{v['landed']} |" if v else "– | – | – | – |"))
    lines += ["", "| Rule | Value | Limit | Result |", "|---|---|---|---|"]
    for k, limit in (("quality", f"≥ {QUALITY_MIN:+.2f}"), ("cost", f"≤ ×{RATIO_MAX:.2f}"),
                     ("time", f"≤ ×{RATIO_MAX:.2f}")):
        val = "–" if r[k] is None else (f"{r[k]:+.3f}" if k == "quality" else f"×{r[k]:.2f}")
        res = "–" if r[k] is None else ("fail" if k in r["failed"] else "pass")
        lines.append(f"| {k} | {val} | {limit} | {res} |")
    if r["missing"]:
        lines += ["", f"Left out (no valid run on both arms): {', '.join(r['missing'])}"
                  + (" — suite incomplete." if r["incomplete"] else ".")]
    return lines + [""]


def write_report(work, level, results, cand, base, names, line):
    lines = [f"# Harness check ({level}), {work.name}", "",
             f"- Candidate: `{cand}` (`{names[0]}`)", f"- Baseline: `{base}` (`{names[1]}`)", ""]
    for r in results:
        lines += _table(r, *names)
    for h in hints(results):
        lines.append(f"A failed rule missed by a small margin: rerun with more reps: `{h}`")
    lines += ["", "## Verdict", "", f"`{line}`", ""]
    (work / "report.md").write_text("\n".join(lines), encoding="utf-8")


def parse(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sp = ap.add_subparsers(dest="level", required=True)
    for level, reps, cap in (("quick", 1, 40), ("full", 2, 140)):
        p = sp.add_parser(level)
        p.add_argument("--candidate", default="HEAD")
        p.add_argument("--baseline", default="origin/main")
        p.add_argument("--reps", type=int, default=reps)
        p.add_argument("--cap", type=float, default=cap)
        p.add_argument("--tasks", help="comma-separated synthetic task ids (default: the 6 hard ones)")
        p.add_argument("--workers", type=int, default=2)
    return ap.parse_args(argv)


def main(argv=None):
    a = parse(argv)
    if git("status", "--porcelain", "--", "plugin"):
        raise SystemExit("check: uncommitted changes under plugin/; commit them first "
                         "(a ref variant sees only commits)")
    if git("fetch", "-q", "origin", check=False) is None:
        print("note: git fetch origin failed; using the local refs", flush=True)
    cand = git("rev-parse", "--verify", f"{a.candidate}^{{commit}}")
    base = git("rev-parse", "--verify", f"{a.baseline}^{{commit}}")
    names = (f"cand@{cand[:12]}", f"base@{base[:12]}")
    work = bench_dir() / f"check-{datetime.datetime.now():%Y%m%d-%H%M%S}"
    work.mkdir(parents=True)
    synthetic = a.tasks.split(",") if a.tasks else SYNTHETIC
    suites = [("synthetic", synthetic, a.reps if a.level == "quick" else 1)]
    if a.level == "full":
        preflight_docker(work)
        suites.append(("swe", SWE, a.reps))
    stopped = False
    results, runs = [], 0
    for suite, task_ids, reps in suites:
        d = work / suite
        d.mkdir(exist_ok=True)
        cache = bench_dir() / "swe-cache" / "verified_full.json"
        if suite == "swe" and cache.exists():
            shutil.copy(cache, d / "verified_full.json")
        cap = run_cap(a.cap, spent(work))
        if not stopped and cap > 0:
            args = ["run", "--variants", ",".join(names), "--tasks", ",".join(task_ids),
                    "--reps", str(reps), "--workers", str(a.workers), "--cap", f"{cap:.2f}"]
            stage("run_bench.py", args + (["--suite", "swe"] if suite == "swe" else []), d)
            stopped = any((d / f).exists() for f in INVALID)
        elif not stopped:
            print(f"budget spent: no {suite} runs", flush=True)
        if suite == "swe" and (d / "verified_full.json").exists() and not cache.exists():
            cache.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(d / "verified_full.json", cache)
        jcap = judge_cap(a.cap, spent(work))
        if (d / "results.jsonl").exists() and jcap > 0:
            stage("judge.py", ["--samples", "1", "--cap", f"{jcap:.2f}"]
                  + (["--suite", "swe"] if suite == "swe" else []), d)
        rows = load(d / "results.jsonl", 1, set(names)) if (d / "results.jsonl").exists() else []
        runs += len(rows)
        results.append(suite_result(suite, rows, *names, task_ids))
    line = verdict_line(a.level, results, cand, base, runs, spent(work))
    write_report(work, a.level, results, cand, base, names, line)
    print(f"report: {work / 'report.md'}", flush=True)
    for h in hints(results):
        print(f"narrow miss: rerun with `{h}`", flush=True)
    print(line, flush=True)
    return 0 if line.split()[2] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
