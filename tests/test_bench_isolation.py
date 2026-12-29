"""An agent run by bench/harness must not see or reach anything outside its sandbox."""

import ast
import json
import os
import re
import shutil
import subprocess
import sys

import pytest
from helpers import REPO

HARNESS = REPO / "bench" / "harness"
sys.path.insert(0, str(HARNESS))

import judge  # noqa: E402
import run_bench  # noqa: E402
import swe  # noqa: E402

# Tools that see or reach other sessions, or the user's account and devices.
OUTSIDE_TOOLS = {
    "mcp__*",
    "SendMessage",
    "ListAgents",
    "ReadNotifications",
    "FetchInboxMessage",
    "SendToProject",
    "SendToProjectContext",
    "SendUserFile",
    "SendFile",
    "ReadCloudSession",
    "PushNotification",
    "RemoteTrigger",
    "CronCreate",
    "Artifact",
    "ArtifactComments",
    "ArtifactData",
    "DesignSync",
    "ClaudeDesign",
    "Projects",
    "ShareOnboardingGuide",
    "Read(~/.claude/sessions/**)",
    "Agent(isolation:remote)",
    "Bash(claude *)",
    "PowerShell(claude *)",
}
PARENT_SESSION = {
    "CLAUDE_CODE_MESSAGING_SOCKET": "parent-socket",
    "CLAUDE_CODE_MESSAGING_TOKEN": "parent-token",
    "CLAUDE_CODE_SESSION_ID": "parent-session",
    "CLAUDE_CODE_HOST_SESSION_ID": "parent-host-session",
    "CLAUDE_CODE_CHILD_NOTES_DIR": "parent-notes",
    "CLAUDE_CODE_CHILD_SESSION": "1",
    "CLAUDE_CODE_BRIDGE_SESSION_ID": "parent-bridge",
    "CLAUDE_CODE_LAUNCHED_BY_SESSION_IDS": "parent-launcher",
    "CLAUDE_PID": "1",
    "CLAUDE_PROJECT_UUID": "parent-project",
}


@pytest.fixture
def launches(tmp_path, monkeypatch):
    """Every process `claude()` starts, recorded instead of run."""
    seen = []

    class Popen:
        returncode, pid = 0, 0

        def __init__(self, cmd, env=None, **kw):
            seen.append((cmd, env))

        def communicate(self, input=None, timeout=None):
            res = {"session_id": "s1", "result": "not done", "total_cost_usd": 0}
            return json.dumps(res), None

    monkeypatch.setattr(run_bench.subprocess, "Popen", Popen)
    monkeypatch.setattr(run_bench, "WORK", tmp_path)
    monkeypatch.setattr(judge, "WORK", tmp_path)
    for k, v in PARENT_SESSION.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("BENCH_TEST_SIGN_IN", "kept")
    return seen


def _assert_isolated(cmd, env):
    assert "--strict-mcp-config" in cmd and "--mcp-config" not in cmd
    assert cmd.count("--settings") == 1
    settings = json.loads(cmd[cmd.index("--settings") + 1])
    assert set(settings["permissions"]["deny"]) >= OUTSIDE_TOOLS
    assert settings["disableClaudeAiConnectors"] is True
    assert settings["disableRemoteControl"] is True
    assert settings["disableAgentView"] is True
    assert settings["crossSessionInbound"] == "refuse"
    assert not set(PARENT_SESSION) & set(env)
    assert env["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false"
    assert env["CLAUDE_CODE_DISABLE_AGENT_VIEW"] == "1"
    assert env["CLAUDE_CODE_DISABLE_CRON"] == "1"
    assert env["CLAUDE_CODE_DISABLE_ARTIFACT"] == "1"
    assert env["PATH"].split(os.pathsep)[0] == str(HARNESS / "shim")
    # Sign-in and the rest of the environment stay as they were.
    assert env["BENCH_TEST_SIGN_IN"] == "kept"


@pytest.mark.parametrize("suite", ["synthetic", "swe"])
def test_first_attempt_resumes_and_simulated_user_are_isolated(
    launches, monkeypatch, suite
):
    def sandbox(task, root):
        (root / "repo").mkdir(parents=True)
        return root / "repo", root / "remote.git", "init"

    module = {"synthetic": run_bench, "swe": swe}[suite]
    monkeypatch.setitem(run_bench.SUITE, "name", suite)
    monkeypatch.setattr(module, "setup_sandbox", sandbox)
    monkeypatch.setattr(run_bench, "landed", lambda bare, init: False)
    monkeypatch.setattr(module, "grade", lambda *a: {"quality": 0, "landed": False})
    task = {"id": "t", "size": "s", "spec": "spec.md", "intent": "x"}
    task |= {"note": "", "image": "none"}
    run_bench.run_one("cand@HEAD", task, 1, 10)

    resumes = [c for c, _ in launches if "--resume" in c]
    sims = [c for c, _ in launches if run_bench.SIM_MODEL in c]
    assert len(resumes) == len(sims) == run_bench.MAX_REPLIES
    assert len(launches) == 1 + 2 * run_bench.MAX_REPLIES
    for cmd, env in launches:
        _assert_isolated(cmd, env)


def test_judge_is_isolated(launches, tmp_path):
    judge.ask("score this", tmp_path / "judge.log")
    assert len(launches) == 1
    _assert_isolated(*launches[0])


def test_agent_keeps_its_in_sandbox_tools(launches, tmp_path):
    run_bench.claude(["-p", "x"], tmp_path, {}, tmp_path / "log")
    cmd, _ = launches[0]
    deny = json.loads(cmd[cmd.index("--settings") + 1])["permissions"]["deny"]
    for tool in ("Agent", "Task", "Bash", "PowerShell", "Skill", "Edit", "Write"):
        assert tool not in deny


def test_claude_is_started_in_one_place_only():
    """A second launch path would skip the isolation that `claude()` adds."""
    names_claude = re.compile(r"claude(\.exe|\.cmd)?(\s|$)")
    found = []
    for p in sorted(HARNESS.rglob("*.py")):
        for top in ast.parse(p.read_text(encoding="utf-8")).body:
            for node in ast.walk(top):
                text = node.value if isinstance(node, ast.Constant) else None
                if isinstance(text, str) and names_claude.match(text):
                    found.append((p.name, getattr(top, "name", "")))
    assert set(found) == {("run_bench.py", "claude")}
    for folder in ("shim", "shim-swe"):
        for p in (HARNESS / folder).iterdir():
            if p.is_file() and p.suffix != ".py" and p.stem != "claude":
                assert "claude" not in p.read_text(encoding="utf-8"), p


def test_a_nested_claude_is_refused():
    """A script in the sandbox (the kit's run-child.py, say) finds the shim, which
    is first on the agent's PATH, and not the real CLI."""
    exe = shutil.which("claude", path=str(HARNESS / "shim"))
    assert exe, "shim/claude is missing or not executable"
    r = subprocess.run([exe, "-p", "hi"], capture_output=True, text=True)
    assert r.returncode == 1
    assert "not available in the benchmark sandbox" in r.stderr


def test_the_bench_itself_starts_the_real_cli(launches, tmp_path, monkeypatch):
    real = str(tmp_path / "real-claude")
    monkeypatch.setattr(run_bench.shutil, "which", lambda name: real)
    run_bench.claude(["-p", "x"], tmp_path, {}, tmp_path / "log")
    assert launches[0][0][0] == real
