"""Build each harness variant as a plugin directory: a copy of plugin/ with edits.

python variants.py <out-dir> [name ...]
"""

import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile

HERE = pathlib.Path(__file__).parent
REPO = HERE.parents[1]
# The variants were measured as edits of the plugin at this commit (main before the
# thinning PR). Set HARNESS_BENCH_PLUGIN_REF to measure edits of another commit.
PLUGIN_REF = os.environ.get("HARNESS_BENCH_PLUGIN_REF", "d96f0c8")
V = HERE / "variants"

TEAMS_ENV = {"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1", "CLAUDE_CODE_ENABLE_TODO_TOOLS": "1"}

NOKIT_PROMPT = (
    "Implement the approved spec `{spec}` in this repository and land it on `main`: work on a "
    "feature branch, open a pull request with `gh`, wait for its checks, squash-merge it, and "
    "clean up the branch. Work autonomously; do not ask questions unless you are truly blocked."
)
SHIP_PROMPT = "/agent-kit:ship {spec}"


def sub(text, old, new, count=1):
    if old not in text:
        raise SystemExit(f"anchor not found: {old[:60]!r}")
    return text.replace(old, new, count)


def rsub(text, pattern, new):
    out, n = re.subn(pattern, new, text, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"pattern not found: {pattern[:60]!r}")
    return out


def edit(root, rel, fn):
    p = root / rel
    p.write_text(fn(p.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")


def rules_lite(root):
    shutil.copy(V / "rules-lite.md", root / "rules.md")
    drop = ("worktree_audit.py", "lean_context_inject.py", "handoff_inject.py", "followups_due.py", "handoff_snapshot.py")
    hj = root / "hooks" / "hooks.json"
    data = json.loads(hj.read_text(encoding="utf-8"))
    for event, groups in list(data["hooks"].items()):
        keep = [g for g in groups if not any(d in h["command"] for h in g["hooks"] for d in drop)]
        if keep:
            data["hooks"][event] = keep
        else:
            del data["hooks"][event]
    hj.write_text(json.dumps(data, indent=2), encoding="utf-8")


def light_gates(root):
    edit(root, "commands/ship.md", lambda t: sub(
        t, "run the `agent-kit:spec-gate` skill on\n   the spec, steps 1–6",
        "run the `agent-kit:spec-gate` skill on\n   the spec with at most 1 discovery round and no verification round, steps 1–6"))
    edit(root, "commands/ship.md", lambda t: rsub(
        t, r"Then, on every run, run the `agent-kit:review` skill with base.*?Commit, re-run the full test suite and lint\. ",
        ""))
    edit(root, "skills/spec-gate/SKILL.md", lambda t: sub(
        t, "returns no `[blocking]` findings, for at most 3 discovery rounds.",
        "returns no `[blocking]` findings, for at most 3 discovery rounds. The caller may cap the rounds: "
        "\"at most D discovery rounds and no verification round\" uses D in place of 3 and runs no "
        "verification round."))
    edit(root, "references/ship-plan.md", lambda t: sub(
        t, "with at most 2 discovery rounds and at most 1 verification round",
        "with at most 1 discovery round and at most 0 verification rounds"))


def lean_ship(root):
    shutil.copy(V / "ship-lean.md", root / "commands" / "ship.md")


def teams_ship(root):
    lean_ship(root)
    step = (V / "teams-step.md").read_text(encoding="utf-8")
    edit(root, "commands/ship.md", lambda t: rsub(t, r"2\. \*\*Build\.\*\*.*?the spec is the plan\.\n", step))


def nokit(root):
    for child in root.iterdir():
        if child.name != ".claude-plugin":
            shutil.rmtree(child) if child.is_dir() else child.unlink()


VARIANTS = {
    "base": ([], {}, SHIP_PROMPT),
    "rules": ([rules_lite], {}, SHIP_PROMPT),
    "gates": ([light_gates], {}, SHIP_PROMPT),
    "lean": ([lean_ship], {}, SHIP_PROMPT),
    "teams": ([teams_ship], TEAMS_ENV, SHIP_PROMPT),
    "nokit": ([nokit], {}, NOKIT_PROMPT),
    "rules+gates": ([rules_lite, light_gates], {}, SHIP_PROMPT),
    "rules+lean": ([rules_lite, lean_ship], {}, SHIP_PROMPT),
    "rules+teams": ([rules_lite, teams_ship], TEAMS_ENV, SHIP_PROMPT),
    # The plugin as the thinning PR ships it (HEAD of its branch), unedited.
    "shipped": ([], {}, SHIP_PROMPT),
}


def spec_of(name):
    """(edits, env, prompt) of a variant: a fixed name's entry, or for a ref variant
    `<label>@<git-ref>` the plugin at that ref, unedited, run with /agent-kit:ship."""
    if "@" in name:
        return [], {}, SHIP_PROMPT
    return VARIANTS[name]


def dirname(name):
    """A variant's folder name: every character outside [A-Za-z0-9._-] becomes `_`."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)


def ref_of(name):
    if "@" in name:
        return name.split("@", 1)[1]
    if name == "shipped":
        return os.environ.get("HARNESS_BENCH_SHIPPED_REF", "HEAD")
    return PLUGIN_REF


def build(out, name):
    fns, _, _ = spec_of(name)
    dest = out / dirname(name)
    if dest.exists():
        shutil.rmtree(dest)
    r = subprocess.run(["git", "-C", str(REPO), "archive", "--format=tar", ref_of(name), "plugin"],
                       capture_output=True)
    if r.returncode:
        raise SystemExit(r.stderr.decode(errors="replace").strip() or f"git archive {ref_of(name)} failed")
    tar = r.stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as tf:
        for m in tf.getmembers():
            rel = pathlib.PurePosixPath(m.name).relative_to("plugin")
            if not rel.parts or rel.parts[0] == "evals" or not m.isfile():
                continue
            f = dest / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(tf.extractfile(m).read())
    for fn in fns:
        fn(dest)
    return dest


def words(root):
    return sum(len(p.read_text(encoding="utf-8", errors="ignore").split()) for p in root.rglob("*.md"))


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:] or VARIANTS:
        d = build(out, name)
        ship = d / "skills" / "ship" / "SKILL.md"
        if not ship.exists():
            ship = d / "commands" / "ship.md"
        rules = d / "rules.md"
        print(f"{name:12} md-words={words(d):6} ship.md={len(ship.read_text(encoding='utf-8').split()) if ship.exists() else 0:5} "
              f"rules.md={len(rules.read_text(encoding='utf-8').split()) if rules.exists() else 0:5}")
