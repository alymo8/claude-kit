"""swe-test <command>: run <command> in the task's SWE-bench image against this working tree.

The image (SWE_IMAGE) holds the project at its base commit with its environment installed. The
working tree's changes since the repository's first commit (committed, staged, unstaged and
untracked, without touching the real index) are applied to /testbed, then <command> runs from the
same relative directory with the `testbed` conda environment active.
"""

import os
import shlex
import subprocess
import sys
import tempfile
import uuid

TIMEOUT = 30 * 60
EXCLUDE = [":(exclude).worktrees", ":(exclude).claude"]
SCRIPT = r"""
cat > /tmp/p.diff
cd /testbed
if [ -s /tmp/p.diff ] && ! git apply --whitespace=nowarn /tmp/p.diff; then
  echo "swe-test: could not apply your working tree to the test environment" >&2; exit 97
fi
source /opt/miniconda3/bin/activate testbed 2>/dev/null || true
export LANG=C.UTF-8 LC_ALL=C.UTF-8
cd "/testbed/$SWE_REL" && eval "$SWE_CMD"
"""


def git(*a, env=None):
    return subprocess.run(["git", *a], capture_output=True, check=True, env=env).stdout


def main():
    image = os.environ.get("SWE_IMAGE")
    if not image or len(sys.argv) < 2:
        sys.exit("usage: swe-test <command>  (SWE_IMAGE must be set)")
    top = git("rev-parse", "--show-toplevel").decode().strip()
    rel = git("rev-parse", "--show-prefix").decode().strip()
    os.chdir(top)
    init = git("rev-list", "--max-parents=0", "HEAD").decode().split()[-1]
    fd, index = tempfile.mkstemp(prefix="swe-test-index-")
    os.close(fd)
    try:
        env = dict(os.environ, GIT_INDEX_FILE=index)
        git("read-tree", "HEAD", env=env)
        git("add", "-A", "--", ".", *EXCLUDE, env=env)
        patch = git("diff", "--cached", "--binary", init, env=env)
    finally:
        os.unlink(index)
    cmd = shlex.join(sys.argv[1:]) if len(sys.argv) > 2 else sys.argv[1]
    name = f"swe-test-{uuid.uuid4().hex[:10]}"
    p = subprocess.Popen(["docker", "run", "--rm", "-i", "--name", name, "--label", "claude-kit.task=swe-bench",
                          "-e", f"SWE_REL={rel}", "-e", f"SWE_CMD={cmd}", "--entrypoint", "", image,
                          "bash", "-c", SCRIPT], stdin=subprocess.PIPE)
    try:
        p.communicate(patch, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        print(f"swe-test: timed out after {TIMEOUT // 60} min", file=sys.stderr)
        sys.exit(124)
    sys.exit(p.returncode)


if __name__ == "__main__":
    main()
