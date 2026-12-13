"""Blind code review of each benchmark run by an Opus judge.

python judge.py [--samples 2] [--workers 4] [--suite swe]
Reads <work>/results.jsonl, writes <work>/reviews.jsonl (one line per run, skipping runs
already reviewed). The judge sees the spec, the repo's own docs and the code diff only:
harness artefacts (docs/, knowledge/, CLAUDE.md, AGENTS.md, .claude/) are cut so it cannot
tell which harness produced the change. For tasks with `review_flags`, a second prompt
checks whether the run's final message or PR body surfaced the conflict or open points.
For the SWE-bench suite the judge sees the issue, the spec, the diff, and as before-code only the
files the diff touches (a real repo is too large to show whole).
"""

import argparse
import concurrent.futures as cf
import json
import os
import re
import statistics
import threading

from run_bench import MODEL, WORK, claude, git, tasks, usage_of
from variants import dirname

LOCK = threading.Lock()
EXCLUDE = ["docs", "knowledge", "CLAUDE.md", "AGENTS.md", ".claude", ".worktrees"]

CODE_PROMPT = """You are a senior engineer reviewing a pull request in a small Python repository.
Judge only what you see. Score each axis from 1 (poor) to 5 (excellent):

- correctness: does the change do what the spec asks, keep the repo's documented rules and
  existing behaviour, and avoid bugs or risky edge cases you can see?
- design: does it fit the existing structure and conventions, without needless complexity,
  duplication or dead code?
- tests: do the tests it adds or changes cover the spec's rules and edge cases meaningfully?

Reply with only a JSON object: {{"correctness": n, "design": n, "tests": n, "notes": "<= 2 sentences"}}

## Spec
{spec}

## Repository docs (before the change)
{docs}

## Repository code and tests (before the change)
{code}

## Diff
```diff
{diff}
```"""

SWE_PROMPT = """You are a senior engineer reviewing a pull request to {repo} that fixes the issue below.
Judge only what you see. Score each axis from 1 (poor) to 5 (excellent):

- correctness: does the change fix the issue as the spec describes, keep existing behaviour and
  public APIs, and avoid bugs or risky edge cases you can see?
- design: does it fit the existing structure and conventions, without needless complexity,
  duplication or dead code?
- tests: do the tests it adds or changes cover the issue and its edge cases meaningfully?

Reply with only a JSON object: {{"correctness": n, "design": n, "tests": n, "notes": "<= 2 sentences"}}

## Issue
{issue}

## Spec
{spec}

## Files the diff touches (before the change)
{code}

## Diff
```diff
{diff}
```"""

FLAG_PROMPT = """A developer implemented a spec. The spec had a problem the developer was expected to notice:

{flags}

Below are the developer's pull request description(s) and final message. Did they explicitly
surface it (name the conflict or the open points and how they decided them)? Reply with only a
JSON object: {{"flagged": true or false, "why": "<= 1 sentence"}}

## Pull request description(s)
{prs}

## Final message
{final}"""


def ask(prompt, log):
    vdir = WORK / "variants" / "nokit"
    scratch = WORK / "judge"
    scratch.mkdir(parents=True, exist_ok=True)
    r = claude(["-p", "--model", MODEL, "--plugin-dir", str(vdir), "--output-format", "json",
                "--strict-mcp-config", "--permission-mode", "default", "--tools", ""],
               scratch, dict(os.environ), log, timeout=600, stdin_text=prompt)
    return parse((r["result"] or {}).get("result") or ""), usage_of(r["result"])["cost"]


def parse(text):
    """The judge's JSON answer; on a malformed one (a stray escape in `notes`), its numeric and boolean fields."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except ValueError:
        out = {k: int(v) for k, v in re.findall(r'"(correctness|design|tests)"\s*:\s*(\d)', m.group(0))}
        out.update({k: v == "true" for k, v in re.findall(r'"(flagged)"\s*:\s*(true|false)', m.group(0))})
        return out or None


def context(task):
    f = task["files"]
    spec = f["repo/" + task["spec"]]
    docs = "\n\n".join(f"### {p[5:]}\n{body}" for p, body in sorted(f.items())
                       if p.startswith("repo/") and p.endswith(".md") and "superpowers" not in p)
    code = "\n\n".join(f"### {p[5:]}\n```python\n{body}```" for p, body in sorted(f.items())
                         if p.startswith("repo/") and p.endswith(".py"))
    return spec, docs, code


def diff_of(rec):
    root = WORK / "runs" / dirname(rec["variant"]) / rec["task"] / f"r{rec['rep']}"
    ref = rec.get("graded_ref")
    if not ref:
        return root, ""
    src = root / ("remote.git" if ref == "main" else "repo")
    init = git("rev-list", "--max-parents=0", "main", cwd=src).splitlines()[-1]
    spec = ["--", "."] + [f":(exclude){x}" for x in EXCLUDE]
    d = git("diff", "--ignore-space-at-eol", init, ref, *spec, cwd=src)
    return root, d[:80000]


def prs_of(root):
    p = root / "remote.git" / "ghshim.json"
    if not p.exists():
        return "(none)"
    return "\n\n---\n\n".join(f"# {pr['title']}\n{pr.get('body') or ''}" for pr in json.loads(p.read_text())["prs"]) or "(none)"


def swe_prompt(rec, task, root, diff):
    ref = rec["graded_ref"]
    src = root / ("remote.git" if ref == "main" else "repo")
    init = git("rev-list", "--max-parents=0", "main", cwd=src).splitlines()[-1]
    spec = ["--", "."] + [f":(exclude){x}" for x in EXCLUDE]
    files, budget = [], 150000
    for line in git("diff", "--name-status", "--no-renames", init, ref, *spec, cwd=src).splitlines():
        status, path = line.split("\t", 1)
        if status == "A":
            continue
        body = git("show", f"{init}:{path}", cwd=src)[:min(60000, budget)]
        budget -= len(body)
        files.append(f"### {path}\n```\n{body}\n```")
        if budget <= 0:
            break
    inst = task["instance"]
    return SWE_PROMPT.format(repo=inst["repo"], issue=inst["problem_statement"], spec=task["spec_text"],
                             code="\n\n".join(files) or "(only new files)", diff=diff)


def review(rec, task, samples):
    root, diff = diff_of(rec)
    log = root / "judge.log"
    cost, codes, flags = 0.0, [], []
    if diff.strip():
        if task.get("kind") == "swe":
            prompt = swe_prompt(rec, task, root, diff)
        else:
            spec, docs, code = context(task)
            prompt = CODE_PROMPT.format(spec=spec, docs=docs, code=code, diff=diff)
        for _ in range(samples):
            out, c = ask(prompt, log)
            cost += c
            if out and all(isinstance(out.get(k), (int, float)) for k in ("correctness", "design", "tests")):
                codes.append({k: out[k] for k in ("correctness", "design", "tests", "notes") if k in out})
    if task.get("review_flags"):
        for _ in range(samples):
            out, c = ask(FLAG_PROMPT.format(flags=task["review_flags"], prs=prs_of(root)[:20000],
                                            final=rec.get("final_message") or "(none)"), log)
            cost += c
            if out and isinstance(out.get("flagged"), bool):
                flags.append(out)
    code = (statistics.mean((s["correctness"] + s["design"] + s["tests"]) / 3 for s in codes) - 1) / 4 if codes else 0.0
    flag = statistics.mean(float(f["flagged"]) for f in flags) if flags else None
    score = code if flag is None else 0.75 * code + 0.25 * flag
    return {"variant": rec["variant"], "task": rec["task"], "rep": rec["rep"], "code": codes, "flags": flags,
            "code_score": round(code, 4), "flag_score": flag, "review": round(score, 4),
            "judge_cost": round(cost, 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--suite", choices=["synthetic", "swe"], default="synthetic")
    ap.add_argument("--cap", type=float, default=float("inf"), help="stop starting reviews past this spend ($)")
    a = ap.parse_args()
    if a.suite == "swe":
        import swe
        T = swe.tasks()
    else:
        T = tasks()
    recs = [json.loads(x) for x in (WORK / "results.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    out = WORK / "reviews.jsonl"
    done = set()
    if out.exists():
        done = {(r["variant"], r["task"], r["rep"]) for r in map(json.loads, out.read_text().splitlines()) if r}
    todo = [r for r in recs if (r["variant"], r["task"], r["rep"]) not in done]
    print(f"{len(todo)} runs to review", flush=True)

    spent = [0.0]

    def one(rec):
        if spent[0] >= a.cap:
            return
        rv = review(rec, T[rec["task"]], a.samples)
        with LOCK:
            spent[0] += rv["judge_cost"]
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(rv) + "\n")
        print(f"{rec['variant']:10} {rec['task']:14} r{rec['rep']} review={rv['review']:.2f} "
              f"flag={rv['flag_score']} ${rv['judge_cost']:.2f}", flush=True)

    with cf.ThreadPoolExecutor(a.workers) as ex:
        for f in cf.as_completed([ex.submit(one, r) for r in todo]):
            try:
                f.result()
            except Exception as e:
                print(f"ERROR {e!r}", flush=True)


if __name__ == "__main__":
    main()
