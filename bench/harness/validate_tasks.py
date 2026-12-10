"""Check each task: hidden tests pass on repo+reference, fail on the starting repo, and the spec lints."""

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

from bundle import expand, read

HERE = pathlib.Path(__file__).parent
LINT = HERE.parents[1] / "plugin" / "scripts" / "spec-lint.py"


def run(cmd, cwd, timeout=120):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    return r.returncode, (r.stdout + r.stderr).strip()


def main():
    base = pathlib.Path(tempfile.mkdtemp(prefix="hb-validate-"))
    for b in sorted((HERE / "tasks").glob((sys.argv[1] if len(sys.argv) > 1 else "*") + ".txt")):
        t = base / b.stem
        meta = json.loads(read(b, "task.json"))
        for name, overlay in (("start", False), ("ref", True)):
            d = t / name
            expand(b, d, "repo/")
            if overlay:
                expand(b, d, "reference/")
            expand(b, d / "tests", "hidden/")
            _, out = run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], d)
            print(f"{meta['id']:14} {name:5} {out.splitlines()[-1] if out else ''}", flush=True)
        d = t / "ref"
        run(["git", "init", "-q"], d)
        code, out = run([sys.executable, str(LINT), meta["spec"]], d, 60)
        print(f"{meta['id']:14} lint  exit={code} {out[:400]}", flush=True)
    shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    main()
