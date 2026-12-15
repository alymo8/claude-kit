#!/usr/bin/env python3
"""Run one child ``ship`` for the ``parallel`` skill, with a time limit,
keep-awake and one resume.

Usage::

    python run-child.py --spec <rel> --main <main checkout> --log <log dir>
        --name <log-name> [--agent claude|codex|pi|vibe] [--exe <command>]
        [--timeout <seconds>] [--resume-wait 60] [--gh gh]

``--spec`` is the brief's path relative to the main checkout. ``--exe`` is
the agent's command (default: the agent's name). Without ``--timeout``, the
limit is ``timeout_minutes`` from ``<main>/.agent-kit/parallel.json`` when
that file sets a positive number, else 7200 seconds.

1. Keep-awake for the runner's lifetime: ``SetThreadExecutionState`` on
   Windows, ``caffeinate -w`` on macOS, ``systemd-inhibit`` around
   ``tail --pid`` elsewhere when found; when none applies, carry on and
   record ``"keep_awake": false``.
2. Attempt: the agent's headless command (``agent_command``) with a prompt
   to ship the brief and the time limit, in its own process group, stdout to
   ``<log>/<name>.json`` and stderr to ``<log>/<name>.err``. After
   ``--timeout`` seconds the whole process tree is killed, as it is when the
   runner itself is interrupted. A child that cannot start counts as exit 127.
3. Decide once on a resume, in order: ``merged`` (a PR from ``feat/<slug>``
   merged after the attempt started, by ``gh``), ``stop rule`` (``ship``
   wrote ``<main>/.agent-kit/ship-stop/<slug>.md`` during an attempt that
   ended on its own), ``gh failed``, ``timed out`` (resumed), else
   ``resumed``.
4. Resume: wait ``--resume-wait`` seconds, then run one more attempt; ``ship``
   continues its existing ``feat/<slug>`` worktree (logs ``<name>.resume.json``
   and ``<name>.resume.err``).
5. Status: write ``<log>/<name>.status.json``. For Claude each attempt keeps
   its cost and a ``result`` from the child's JSON; other agents leave them
   empty. The exit code is the last attempt's (124 when it timed out); 2 on
   bad usage.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def branch_slug(spec: str) -> str:
    """Return the branch slug of a spec path: file name without date or -design."""
    stem = spec.replace("\\", "/").rsplit("/", 1)[-1]
    if stem.endswith(".md"):
        stem = stem[: -len(".md")]
    stem = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", stem)
    if stem.endswith("-design"):
        stem = stem[: -len("-design")]
    return stem


def stop_marker(main: Path, slug: str, since: float) -> bool:
    """True when ship wrote its stop marker at or after ``since``."""
    path = main / ".agent-kit" / "ship-stop" / f"{slug}.md"
    try:
        return path.stat().st_mtime >= since - 1
    except OSError:
        return False


def limit_prompt(timeout: float) -> str:
    """The system-prompt text that tells a child its time limit."""
    minutes = max(1, round(timeout / 60))
    return (
        "Coordinator: headless runner. "
        f"This ship run is killed after {minutes} minutes. If it is killed, "
        "the runner starts ship once more and it continues your branch, so "
        "keep working: never write a stop marker in .agent-kit/ship-stop/ to "
        "record progress or the time limit, only when a ship stop rule fires."
    )


def repo_timeout(main: Path) -> float | None:
    """Seconds from ``timeout_minutes`` in ``<main>/.agent-kit/parallel.json``."""
    try:
        data = json.loads(
            (main / ".agent-kit" / "parallel.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return None
    minutes = data.get("timeout_minutes") if isinstance(data, dict) else None
    if isinstance(minutes, bool) or not isinstance(minutes, (int, float)):
        return None
    return minutes * 60 if minutes > 0 else None


def read_cost(path: Path) -> float | None:
    """Return ``total_cost_usd`` from a child's JSON output, else None."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    cost = data.get("total_cost_usd")
    if isinstance(cost, bool) or not isinstance(cost, (int, float)):
        return None
    return float(cost)


RESULT_KEYS = (
    "subtype",
    "is_error",
    "stop_reason",
    "terminal_reason",
    "errors",
    "num_turns",
    "duration_ms",
    "session_id",
)
# modelUsage, not usage: usage leaves out subagents, and ship reviews in one.
MODEL_USAGE_KEYS = (
    "inputTokens",
    "cacheCreationInputTokens",
    "cacheReadInputTokens",
    "outputTokens",
    "costUSD",
)


def _number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def read_result(path: Path) -> dict:
    """Return the child's end reason, turns, duration and per-model usage, else {}."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    out = {k: data[k] for k in RESULT_KEYS if k in data}
    models = data.get("modelUsage")
    if isinstance(models, dict):
        out["model_usage"] = {
            name: {k: u[k] for k in MODEL_USAGE_KEYS if _number(u.get(k))}
            for name, u in models.items()
            if isinstance(u, dict)
        }
    return out


class KeepAwake:
    """A keep-awake request; ``release()`` ends it and may be called twice."""

    def __init__(
        self,
        active: bool = False,
        proc: subprocess.Popen | None = None,
        group: bool = False,
        windows: bool = False,
    ) -> None:
        self.active = active
        self._proc = proc
        self._group = group
        self._windows = windows

    def release(self) -> None:
        if self._windows:
            self._windows = False
            try:
                _set_execution_state(ES_CONTINUOUS)
            except (OSError, AttributeError):
                pass
        proc, self._proc = self._proc, None
        if proc is None:
            return
        try:
            if self._group:
                os.killpg(proc.pid, signal.SIGTERM)
            else:
                proc.terminate()
        except (OSError, ProcessLookupError):
            pass
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            try:
                proc.kill()
            except (OSError, ProcessLookupError):
                pass
        except OSError:
            pass


def _set_execution_state(flags: int) -> int:
    import ctypes

    func = ctypes.windll.kernel32.SetThreadExecutionState
    func.restype = ctypes.c_uint32
    return func(flags)


def _start_holder(cmd: list[str], group: bool) -> KeepAwake:
    kwargs = {"start_new_session": True} if group else {}
    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            **kwargs,
        )
    except OSError:
        return KeepAwake()
    try:
        proc.wait(timeout=1)
    except subprocess.TimeoutExpired:
        return KeepAwake(active=True, proc=proc, group=group)
    except OSError:
        pass
    return KeepAwake()


def keep_awake(platform: str) -> KeepAwake:
    """Ask the OS not to sleep; the result's ``active`` says whether it holds."""
    if platform == "win32":
        try:
            ok = _set_execution_state(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
        except (OSError, AttributeError):
            return KeepAwake()
        return KeepAwake(active=True, windows=True) if ok else KeepAwake()
    if platform == "darwin":
        return _start_holder(["caffeinate", "-i", "-w", str(os.getpid())], False)
    if platform.startswith("linux") and shutil.which("systemd-inhibit"):
        # The holder ends with the runner, even if the runner is killed.
        cmd = ["systemd-inhibit", "--what=sleep", "--mode=block"]
        cmd += ["tail", f"--pid={os.getpid()}", "-f", "/dev/null"]
        return _start_holder(cmd, True)
    return KeepAwake()


def _now() -> datetime:
    return datetime.now(UTC)


def _kill_tree(proc: subprocess.Popen) -> None:
    """Kill the child and everything it started."""
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        pass
    # Give the whole group up to 10 seconds, then SIGKILL whatever is left
    # (a process in the group may ignore SIGTERM).
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        proc.poll()  # reap the leader so its zombie does not keep the group
        try:
            os.killpg(proc.pid, 0)
        except (ProcessLookupError, PermissionError):
            return
        time.sleep(0.1)
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def _reap(proc: subprocess.Popen) -> None:
    """Wait for a killed child, forcing it if it lingers."""
    try:
        proc.wait(30)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(30)


AGENTS = ("claude", "codex", "pi", "vibe")


def agent_command(agent: str, exe: str, rel: str, timeout: float) -> list[str]:
    """The headless command that runs one ship of ``rel`` in ``agent``."""
    limit = limit_prompt(timeout)
    if agent == "claude":
        cmd = [exe, "-p", f"/agent-kit:ship {rel}"]
        cmd += ["--permission-mode", "auto", "--permission-prompts", "none"]
        cmd += ["--output-format", "json", "--append-system-prompt", limit]
        return cmd
    # One line: cmd.exe cuts a .cmd launcher's arguments at the first newline.
    prompt = f"{limit} Use the ship skill to ship {rel}."
    if agent == "codex":
        return [
            exe,
            "exec",
            "--full-auto",
            "-c",
            "sandbox_workspace_write.network_access=true",
            prompt,
        ]
    if agent == "vibe":
        return [exe, "--prompt", prompt, "--auto-approve"]
    return [exe, "-p", prompt]


def run_attempt(
    agent: str, exe: str, rel: str, cwd: Path, out: Path, err: Path, timeout: float
) -> dict:
    """Run one child; return its status entry."""
    cmd = agent_command(agent, exe, rel, timeout)
    env = {**os.environ, "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "0"}
    if sys.platform == "win32":
        group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    else:
        group = {"start_new_session": True}
    start = _now()
    start_ts = time.time()
    timed_out = False
    with out.open("wb") as fout, err.open("wb") as ferr:
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=fout,
                stderr=ferr,
                **group,
            )
        except OSError as exc:
            ferr.write(f"run-child.py: cannot start the child: {exc}\n".encode())
            proc, code = None, 127
        if proc is not None:
            try:
                code = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                _kill_tree(proc)
                _reap(proc)
                code, timed_out = 124, True
            except BaseException:
                # Ctrl+C or a signal on the runner: take the child tree with it.
                _kill_tree(proc)
                _reap(proc)
                raise
    return {
        "cwd": str(cwd),
        "start": start.isoformat(timespec="seconds"),
        "end": _now().isoformat(timespec="seconds"),
        "exit": code,
        "timed_out": timed_out,
        "cost": read_cost(out),
        "result": read_result(out),
        "_start": start,
        "_start_ts": start_ts,
    }


def merged_since(gh: str, main: Path, branch: str, since: datetime) -> bool | None:
    """True if a PR from branch merged after since; None when gh fails.

    A PR's ``mergedAt`` is compared, else its ``createdAt`` (a PR opened by an
    earlier run and merged by this attempt counts)."""
    cmd = [gh, "pr", "list", "--head", branch, "--state", "merged"]
    cmd += ["--json", "number,createdAt,mergedAt"]
    try:
        res = subprocess.run(
            cmd,
            cwd=main,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except OSError:
        return None
    if res.returncode != 0:
        return None
    try:
        prs = json.loads(res.stdout)
    except ValueError:
        return None
    if not isinstance(prs, list) or not all(isinstance(p, dict) for p in prs):
        return None
    for pr in prs:
        created = pr.get("mergedAt") or pr.get("createdAt")
        if not isinstance(created, str):
            continue
        try:
            when = datetime.fromisoformat(created.replace("Z", "+00:00"))
        except ValueError:
            continue
        if when.tzinfo is None:
            continue
        if when > since:
            return True
    return False


def decide_resume(
    first: dict, merged: bool | None, args, slug: str
) -> tuple[str, Path | None]:
    """Return (resume reason, directory to resume in or None)."""
    if merged:
        return "merged", None
    if not first["timed_out"] and stop_marker(args.main, slug, first["_start_ts"]):
        return "stop rule", None
    if merged is None:
        return "gh failed", None
    if first["timed_out"]:
        return "timed out", args.main
    return "resumed", args.main


def _parse(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run one child ship.")
    p.add_argument("--spec", required=True)
    p.add_argument("--main", required=True, type=Path)
    p.add_argument("--log", required=True, type=Path)
    p.add_argument("--name", required=True)
    p.add_argument("--timeout", type=float, default=None)
    p.add_argument("--resume-wait", type=float, default=60)
    p.add_argument("--agent", choices=AGENTS, default="claude")
    p.add_argument("--exe", default=None)
    p.add_argument("--gh", default="gh")
    return p.parse_args(argv)


def _exit_on_signal(signum, frame) -> None:
    raise SystemExit(128 + signum)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        args = _parse(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    exes = {}
    for key, name in (("agent", args.exe or args.agent), ("gh", args.gh)):
        found = shutil.which(name)
        if found is None:
            print(f"run-child.py: executable not found: {name}", file=sys.stderr)
            return 2
        exes[key] = found
    if not args.main.is_dir():
        print(f"run-child.py: --main is not a directory: {args.main}", file=sys.stderr)
        return 2
    if args.timeout is None:
        args.timeout = repo_timeout(args.main) or 7200
    args.log.mkdir(parents=True, exist_ok=True)
    slug = branch_slug(args.spec)
    previous = {}
    if sys.platform != "win32":
        # Turn SIGTERM/SIGHUP into SystemExit so the clean-up below runs.
        for sig in (signal.SIGTERM, signal.SIGHUP):
            previous[sig] = signal.signal(sig, _exit_on_signal)
    awake = keep_awake(sys.platform)
    try:
        first = run_attempt(
            args.agent,
            exes["agent"],
            args.spec,
            args.main,
            args.log / f"{args.name}.json",
            args.log / f"{args.name}.err",
            args.timeout,
        )
        attempts = [first]
        merged = merged_since(exes["gh"], args.main, f"feat/{slug}", first["_start"])
        resume, where = decide_resume(first, merged, args, slug)
        if where is not None:
            time.sleep(args.resume_wait)
            attempts.append(
                run_attempt(
                    args.agent,
                    exes["agent"],
                    args.spec,
                    where,
                    args.log / f"{args.name}.resume.json",
                    args.log / f"{args.name}.resume.err",
                    args.timeout,
                )
            )
        for a in attempts:
            a.pop("_start", None)
            a.pop("_start_ts", None)
        costs = [a["cost"] for a in attempts if a["cost"] is not None]
        last = attempts[-1]
        status = {
            "spec": args.spec,
            "agent": args.agent,
            "branch": f"feat/{slug}",
            "keep_awake": bool(awake.active),
            "attempts": attempts,
            "resume": resume,
            "timed_out": last["timed_out"],
            "exit": last["exit"],
            "cost": round(sum(costs), 6) if costs else None,
        }
        path = args.log / f"{args.name}.status.json"
        path.write_text(json.dumps(status, indent=2), encoding="utf-8")
        return last["exit"]
    finally:
        awake.release()
        for sig, handler in previous.items():
            signal.signal(sig, handler)


if __name__ == "__main__":
    sys.exit(main())
