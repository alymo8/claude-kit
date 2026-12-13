"""Score benchmark runs and print a Markdown report.

score = 0.5 * quality + 0.25 * cost_score + 0.25 * time_score, per run, where
quality = hidden-test pass share (halved when the change did not land on main); for runs
graded with requirement weights (the hard tasks) quality = 0.6 * requirement-weighted hidden
share + 0.2 * share of the repo's original tests still passing + 0.2 * blind review score
(judge.py), halved when not landed,
cost_score = best / this run's API-price cost, and time_score = best / this
run's wall time, with "best" the lowest per-variant median on that task.
A variant's score is the mean over its runs; the 90% interval comes from a
bootstrap that resamples runs within each task.

python report.py [results.jsonl] [--variants a,b] [--min-rep 1]
"""

import argparse
import collections
import json
import os
import pathlib
import random
import statistics

WORK = pathlib.Path(os.environ.get("HARNESS_BENCH_DIR", pathlib.Path.home() / "harness-bench"))


def load(path, min_rep, variants):
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if r["rep"] >= min_rep and (not variants or r["variant"] in variants)]
    rp = path.parent / "reviews.jsonl"
    reviews = {}
    if rp.exists():
        for x in rp.read_text(encoding="utf-8").splitlines():
            if x.strip():
                rv = json.loads(x)
                reviews[(rv["variant"], rv["task"], rv["rep"])] = rv
    for r in rows:
        if "hidden_weighted" not in r:
            continue
        rv = reviews.get((r["variant"], r["task"], r["rep"]))
        r["review"] = rv["review"] if rv else None
        r["flag"] = rv["flag_score"] if rv else None
        parts = 0.6 * r["hidden_weighted"] + 0.2 * r["regress"]
        q = parts + 0.2 * r["review"] if rv else parts / 0.8
        r["quality"] = round(q * (1.0 if r["landed"] else 0.5), 4)
    return rows


def scored(rows):
    by_vt = collections.defaultdict(list)
    for r in rows:
        by_vt[(r["variant"], r["task"])].append(r)
    best_cost, best_time = {}, {}
    for (v, t), rs in by_vt.items():
        mc = statistics.median(max(r["cost_total"], 0.01) for r in rs)
        mt = statistics.median(max(r["wall_s"], 1) for r in rs)
        best_cost[t] = min(best_cost.get(t, mc), mc)
        best_time[t] = min(best_time.get(t, mt), mt)
    for r in rows:
        r["cost_score"] = min(1.0, best_cost[r["task"]] / max(r["cost_total"], 0.01))
        r["time_score"] = min(1.0, best_time[r["task"]] / max(r["wall_s"], 1))
        r["score"] = 0.5 * r["quality"] + 0.25 * r["cost_score"] + 0.25 * r["time_score"]
    return rows


def boot(rs, key, n=4000, seed=1):
    by_t = collections.defaultdict(list)
    for r in rs:
        by_t[r["task"]].append(r[key])
    rng = random.Random(seed)
    means = []
    for _ in range(n):
        vals = []
        for xs in by_t.values():
            vals.extend(rng.choice(xs) for _ in xs)
        means.append(sum(vals) / len(vals))
    means.sort()
    return means[int(0.05 * n)], means[int(0.95 * n)]


def paired(rows, a, b, key="score", n=4000, seed=2):
    """Bootstrap the mean per-task difference a - b (tasks both ran)."""
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        by[r["task"]][r["variant"]].append(r[key])
    tasks = [t for t in by if by[t][a] and by[t][b]]
    if not tasks:
        return None
    rng = random.Random(seed)
    point = statistics.mean(statistics.mean(by[t][a]) - statistics.mean(by[t][b]) for t in tasks)
    ds = []
    for _ in range(n):
        ts = [rng.choice(tasks) for _ in tasks]
        ds.append(statistics.mean(statistics.mean(rng.choice(by[t][a]) for _ in by[t][a])
                                  - statistics.mean(rng.choice(by[t][b]) for _ in by[t][b]) for t in ts))
    ds.sort()
    return point, ds[int(0.05 * n)], ds[int(0.95 * n)], len(tasks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", default=str(WORK / "results.jsonl"))
    ap.add_argument("--variants", default="")
    ap.add_argument("--min-rep", type=int, default=1)
    a = ap.parse_args()
    rows = scored(load(pathlib.Path(a.path), a.min_rep, set(filter(None, a.variants.split(",")))))
    by_v = collections.defaultdict(list)
    for r in rows:
        by_v[r["variant"]].append(r)
    order = sorted(by_v, key=lambda v: -statistics.mean(r["score"] for r in by_v[v]))
    print("| Variant | Runs | Score (90% CI) | Quality | Landed | Median cost $ | Median wall min | Mean tokens M | Replies |")
    print("|---|---|---|---|---|---|---|---|---|")
    for v in order:
        rs = by_v[v]
        lo, hi = boot(rs, "score")
        print(f"| {v} | {len(rs)} | {statistics.mean(r['score'] for r in rs):.3f} ({lo:.3f}–{hi:.3f}) | "
              f"{statistics.mean(r['quality'] for r in rs):.3f} | {sum(r['landed'] for r in rs)}/{len(rs)} | "
              f"{statistics.median(r['cost_total'] for r in rs):.2f} | {statistics.median(r['wall_s'] for r in rs) / 60:.1f} | "
              f"{statistics.mean(r['tokens_total'] for r in rs) / 1e6:.2f} | {statistics.mean(r['replies'] for r in rs):.1f} |")
    tasks = sorted({r["task"] for r in rows})
    if any("hidden_weighted" in r for r in rows):
        print("\nQuality parts (means): requirement-weighted hidden tests, original tests kept, blind review, "
              "conflict or open points flagged (tasks with flags):\n")
        print("| Variant | Hidden (weighted) | Original tests | Review | Flagged | Unreviewed |")
        print("|---|---|---|---|---|---|")
        for v in order:
            rs = [r for r in by_v[v] if "hidden_weighted" in r]
            rv = [r["review"] for r in rs if r.get("review") is not None]
            fl = [r["flag"] for r in rs if r.get("flag") is not None]
            print(f"| {v} | {statistics.mean(r['hidden_weighted'] for r in rs):.3f} | "
                  f"{statistics.mean(r['regress'] for r in rs):.3f} | "
                  f"{statistics.mean(rv) if rv else float('nan'):.3f} | "
                  f"{statistics.mean(fl) if fl else float('nan'):.2f} | {len(rs) - len(rv)} |")
    print("\nQuality by task (mean; for the hard tasks the quality formula above, halved when not landed):\n")
    print("| Variant | " + " | ".join(tasks) + " |")
    print("|---|" + "---|" * len(tasks))
    for v in order:
        cells = []
        for t in tasks:
            qs = [r["quality"] for r in by_v[v] if r["task"] == t]
            cells.append(f"{statistics.mean(qs):.2f}" if qs else "–")
        print(f"| {v} | " + " | ".join(cells) + " |")
    print("\nCost by task (median API-price $):\n")
    print("| Variant | " + " | ".join(tasks) + " |")
    print("|---|" + "---|" * len(tasks))
    for v in order:
        cells = []
        for t in tasks:
            cs = [r["cost_total"] for r in by_v[v] if r["task"] == t]
            cells.append(f"{statistics.median(cs):.2f}" if cs else "–")
        print(f"| {v} | " + " | ".join(cells) + " |")
    if "base" in by_v:
        print("\nPaired difference against base (score; mean over tasks, 90% bootstrap CI):\n")
        print("| Variant | Δ score | 90% CI | Δ quality | 90% CI | Tasks |")
        print("|---|---|---|---|---|---|")
        for v in order:
            if v == "base":
                continue
            s = paired(rows, v, "base")
            q = paired(rows, v, "base", "quality")
            if s:
                print(f"| {v} | {s[0]:+.3f} | {s[1]:+.3f} – {s[2]:+.3f} | {q[0]:+.3f} | {q[1]:+.3f} – {q[2]:+.3f} | {s[3]} |")
    print(f"\nTotal API-price spend: ${sum(r['cost_total'] for r in rows):.2f} over {len(rows)} runs.")


if __name__ == "__main__":
    main()
