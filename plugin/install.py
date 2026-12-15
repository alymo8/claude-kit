#!/usr/bin/env python3
"""Install agent-kit for a coding agent, on any OS.

Usage: install.py [--agent {claude,codex,cursor,pi,vibe}] [--home DIR]
                  [--skills-dir DIR] [--extra NAME ...] [--python CMD]

Checks that the command the hooks run (default "python") is Python 3.11+ and
exits 1 with nothing changed if not; warns when git or gh is missing. Then:

- claude: links <skills-dir>/agent-kit to this plugin folder (a junction on
  Windows, a symlink elsewhere; default <home>/.claude/skills) so Claude Code
  loads the kit from the git checkout, unless a marketplace copy is installed
  (then it links nothing). Removes the old claude-kit link. Writes a managed
  block importing the kit's rules.md into <config>/CLAUDE.md (<config> being
  $CLAUDE_CONFIG_DIR or <home>/.claude).
- codex, cursor, pi, vibe: links each core skill folder (plugin/skills/*)
  into the agent's skills folder (<home>/.agents/skills; for pi
  <home>/.pi/agent/skills) and writes the rules into a managed block of the
  agent's global AGENTS.md (cursor has none: the rules are printed to paste
  into its user rules). Codex and Cursor get plugin/hooks/run.py merged into
  <home>/.<agent>/hooks.json, Vibe into <home>/.vibe/hooks.toml; Pi gets no
  hooks. For vibe it also removes the Vibe plugin copies an older kit built
  under <home>/.vibe/plugins (only folders holding the kit's build marker).

--extra NAME (repeatable) also links plugin/extras/NAME into the skills
folder (for claude, <home>/.claude/skills); `--extra list` prints the names.
audit-deep brings audit with it.

Idempotent; never overwrites what it did not write. Keep this file parseable
by Python 3.8, so an old interpreter still reaches the version error.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent
CORE = PLUGIN / "skills"
EXTRAS = PLUGIN / "extras"
RULES = PLUGIN / "rules.md"
RUNNER = PLUGIN / "hooks" / "run.py"
AGENTS = ("claude", "codex", "cursor", "pi", "vibe")
HOOKED = ("codex", "cursor", "vibe")
LINK_NAME = "agent-kit"
LEGACY_LINK = "claude-kit"
PLUGIN_ID = "agent-kit@agent-kit"
TOML_BEGIN = "# >>> agent-kit hooks (managed by plugin/install.py) >>>"
TOML_END = "# <<< agent-kit hooks <<<"
MD_BEGIN = "<!-- agent-kit:begin (managed by plugin/install.py) -->"
MD_END = "<!-- agent-kit:end -->"
VIBE_MARKER = ".agent-kit-build"
EXTRA_NEEDS = {"audit-deep": ["audit"]}
NEXT_STEP = {
    "claude": "Next: start a new Claude Code session (or run /reload-plugins).",
    "codex": "Next: in Codex, run /hooks and trust the agent-kit hooks.",
    "cursor": "Next: paste the rules above into Cursor's user rules.",
    "pi": "Next: start a new Pi session.",
    "vibe": "Next: start a new Vibe session.",
}


MIN_VERSION = (3, 11)
OS_NAMES = {"win32": "Windows", "darwin": "macOS", "linux": "Linux"}
# Where Homebrew keeps the unversioned python -> python3 links (Apple silicon,
# then Intel).
BREW_LIBEXEC = [
    Path("/opt/homebrew/opt/python@3/libexec/bin"),
    Path("/usr/local/opt/python@3/libexec/bin"),
]


def os_name(platform: str) -> str:
    """Readable OS name for a sys.platform value ('linux' covers 'linux2')."""
    key = "linux" if platform.startswith("linux") else platform
    return OS_NAMES.get(key, platform)


def fix_for(platform: str, command: str, libexec_dirs: list[Path] | None = None) -> str:
    """How to make `command` a Python 3.11+ on this OS. Shell aliases are never
    suggested: hooks run in a non-interactive shell, which ignores them."""
    name = os_name(platform)
    if name == "Windows":
        return (
            'install Python 3.11+ from python.org with "Add python.exe to PATH" ticked.'
        )
    if name == "macOS":
        dirs = BREW_LIBEXEC if libexec_dirs is None else libexec_dirs
        found = next((d for d in dirs if (d / command).exists()), None)
        if found is not None:
            return (
                f"Homebrew's {command} is in {found}. Put it on PATH, then open a "
                "new terminal and restart the Claude app:\n"
                f"  echo 'export PATH=\"{found}:$PATH\"' >> ~/.zprofile"
            )
        return (
            "run `brew install python@3`, then add "
            '"$(brew --prefix)/opt/python@3/libexec/bin" to PATH in ~/.zprofile '
            "and restart the Claude app."
        )
    return (
        "install the python-is-python3 package, or link python to python3 on your PATH."
    )


def python_version(command: str) -> tuple[int, int] | None:
    """(major, minor) of the given python command, or None if it cannot run."""
    if shutil.which(command) is None:
        return None
    try:
        done = subprocess.run(
            [command, "-c", "import sys; print(*sys.version_info[:2])"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    parts = done.stdout.split()
    if done.returncode != 0 or len(parts) < 2:
        return None
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return None


def check_python(command: str) -> bool:
    version = python_version(command)
    if version is not None and version >= MIN_VERSION:
        return True
    if version is None:
        problem = "is not on PATH"
    else:
        problem = f"is {version[0]}.{version[1]}"
    print(f'ERROR: hooks run "{command}", which {problem}.')
    print(f"Fix: {fix_for(sys.platform, command)}")
    return False


def warn_missing_tools() -> None:
    for tool in ("git", "gh"):
        if shutil.which(tool) is None:
            print(
                f"WARNING: {tool} not found on PATH; "
                "/ship and the worktree flow need it."
            )


def is_link(path: Path) -> bool:
    """True for a symlink or a Windows junction, dangling or not."""
    try:
        os.readlink(path)
    except (OSError, ValueError):
        return False
    return True


def points_at_plugin(link: Path) -> bool:
    try:
        return os.path.samefile(link, PLUGIN)
    except OSError:
        return False


def make_link(link: Path, target: Path = PLUGIN) -> None:
    if sys.platform == "win32":
        shell = os.environ.get("COMSPEC", "cmd")
        done = subprocess.run(
            [shell, "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            text=True,
        )
        if done.returncode != 0:
            raise OSError((done.stdout + done.stderr).strip())
    else:
        os.symlink(target, link, target_is_directory=True)


def remove_link(link: Path) -> None:
    """Remove the link itself, never what it points at."""
    if sys.platform == "win32":
        os.rmdir(link)
    else:
        os.unlink(link)


def config_dir(home: Path) -> Path:
    """$CLAUDE_CONFIG_DIR when set and non-empty, else <home>/.claude."""
    value = os.environ.get("CLAUDE_CONFIG_DIR", "")
    return Path(value) if value else home / ".claude"


def marketplace_copy(config: Path) -> Path | None:
    """The installed marketplace copy of the kit, or None.

    Reads <config>/plugins/installed_plugins.json, prefers the user-scope
    entry, and returns the first installPath that is an existing folder. Any
    read, parse or shape problem gives None.
    """
    record = config / "plugins" / "installed_plugins.json"
    try:
        data = json.loads(record.read_text(encoding="utf-8"))
        entries = data["plugins"][PLUGIN_ID]
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None
    if not isinstance(entries, list):
        return None
    entries = [e for e in entries if isinstance(e, dict)]
    entries.sort(key=lambda e: e.get("scope") != "user")
    for entry in entries:
        path = entry.get("installPath")
        if isinstance(path, str) and path and Path(path).is_dir():
            return Path(path)
    return None


def is_kit_plugin(folder: Path) -> bool:
    """True when folder holds this kit's plugin manifest (old or new name)."""
    manifest = folder / ".claude-plugin" / "plugin.json"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and data.get("name") in (LEGACY_LINK, LINK_NAME)


def remove_legacy_link(skills_dir: Path) -> bool:
    """Remove <skills-dir>/<LEGACY_LINK> when it is a link to a kit plugin."""
    link = skills_dir / LEGACY_LINK
    if is_link(link) and not os.path.exists(link):
        print(
            f"NOTE: the old link {link} points nowhere; "
            "left in place, remove it yourself."
        )
        return False
    if not is_link(link) or not is_kit_plugin(Path(os.path.realpath(link))):
        return False
    remove_link(link)
    print(f"Removed the old link {link}")
    return True


def install_link(skills_dir: Path) -> str | None:
    """'installed' or 'present'; None after printing an error."""
    link = skills_dir / LINK_NAME
    if os.path.lexists(link):
        if is_link(link) and points_at_plugin(link):
            print(f"{LINK_NAME} already installed: {link} -> {PLUGIN}")
            return "present"
        print(
            f"ERROR: {link} already exists and is not a link to {PLUGIN}. "
            "Remove it first."
        )
        return None
    skills_dir.mkdir(parents=True, exist_ok=True)
    make_link(link)
    print(f"Installed: {link} -> {PLUGIN}")
    return "installed"


SAFE = "_./:\\-"
REFUSED = ('"', "$", "`", "%")


def quote_python(python: str) -> str:
    """The python path, double-quoted unless every character is safe bare."""
    if all(c.isalnum() or c in SAFE for c in python):
        return python
    return f'"{python}"'


def unquotable(python: str) -> str | None:
    """The first character of python that no hook quoting protects, or None."""
    return next((c for c in python if c in REFUSED), None)


def refusal(python: str, char: str) -> str:
    return (
        f"--python {python} contains {char}, which a hook command cannot quote safely"
    )


def hook_command(python: str, agent: str, event: str, runner: Path = RUNNER) -> str:
    exe = quote_python(python)
    return f'{exe} "{Path(runner).as_posix()}" --agent {agent} --event {event}'


def link_target(link: Path) -> str | None:
    """The link's target ('\\\\?\\' stripped), or None if it is not a link."""
    try:
        target = os.readlink(link)
    except (OSError, ValueError):
        return None
    if target.startswith("\\\\?\\"):
        target = target[4:]
    return target


def same_dir(link: Path, folder: Path) -> bool:
    try:
        return os.path.samefile(link, folder)
    except OSError:
        return False


def strip_block(text: str, begin: str, end: str) -> str:
    """text without its managed block between begin and end.

    Raises ValueError when the markers are damaged (a marker missing its pair,
    or more than one block): cutting there could delete the user's own text.
    """
    if text.count(begin) != text.count(end) or text.count(begin) > 1:
        raise ValueError(f"the block markers are damaged ({begin!r})")
    start = text.find(begin)
    stop = text.find(end, start) if start >= 0 else -1
    if start >= 0 and stop < 0:
        raise ValueError(f"the block markers are damaged ({begin!r})")
    if stop >= 0:
        stop += len(end)
        if text[stop : stop + 1] == "\n":
            stop += 1
        text = text[:start] + text[stop:]
    return text


def replace_block(text: str, begin: str, end: str, lines: list[str]) -> str:
    """text without its managed block, then a fresh block at the end."""
    rest = strip_block(text, begin, end).rstrip("\n")
    block = "\n".join([begin, *lines, end]) + "\n"
    return f"{rest}\n\n{block}" if rest else block


def is_kit_command(command: object) -> bool:
    return (
        isinstance(command, str)
        and '/plugin/hooks/run.py"' in command
        and "--agent " in command
    )


def is_kit_group(group: object) -> bool:
    inner = group.get("hooks") if isinstance(group, dict) else None
    return isinstance(inner, list) and any(
        isinstance(h, dict) and is_kit_command(h.get("command")) for h in inner
    )


def json_hooks(text: str, agent: str, python: str) -> str:
    """The agent's hooks.json text with the kit entries (re)added at the end."""
    data = json.loads(text) if text.strip() else {}
    if not isinstance(data, dict):
        raise ValueError("the top level is not an object")
    if agent == "cursor":
        if "version" in data:
            data["version"] = 1
        else:
            data = {"version": 1, **data}
    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError('"hooks" is not an object')
    if agent == "codex":
        events = {"SessionStart": "SessionStart", "Stop": "Stop"}
    else:
        events = {"sessionStart": "SessionStart", "stop": "Stop"}
    for key, event in events.items():
        entries = hooks.get(key, [])
        if not isinstance(entries, list):
            raise ValueError(f'"hooks.{key}" is not a list')
        command = hook_command(python, agent, event)
        if agent == "codex":
            kept = [g for g in entries if not is_kit_group(g)]
            kept.append({"hooks": [{"type": "command", "command": command}]})
        else:
            kept = [
                e
                for e in entries
                if not (isinstance(e, dict) and is_kit_command(e.get("command")))
            ]
            kept.append({"command": command})
        hooks[key] = kept
    return json.dumps(data, indent=2) + "\n"


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def rules_text() -> str:
    return RULES.read_text(encoding="utf-8").strip()


def claude_rules_block(text: str, rules: Path) -> str:
    """CLAUDE.md text with the managed block importing rules (an @ import)."""
    return replace_block(text, MD_BEGIN, MD_END, [f"@{rules.as_posix()}"])


def agents_rules_block(text: str) -> str:
    """AGENTS.md text with the managed block holding the rules verbatim."""
    return replace_block(text, MD_BEGIN, MD_END, rules_text().splitlines())


def toml_hooks(text: str, python: str) -> str:
    start = hook_command(python, "vibe", "SessionStart")
    stop = hook_command(python, "vibe", "Stop")
    lines = [
        "[[hooks]]",
        'name = "agent-kit-session-start"',
        'type = "session_start"',
        f"command = {json.dumps(start)}",
        "",
        "[[hooks]]",
        'name = "agent-kit-stop"',
        'type = "post_agent"',
        'match = "main"',
        f"command = {json.dumps(stop)}",
    ]
    return replace_block(text, TOML_BEGIN, TOML_END, lines)


def write_if_changed(path: Path, old: str, new: str) -> None:
    if new == old:
        print(f"Unchanged {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(new)
    print(f"Wrote {path}")


def extra_names() -> list[str]:
    return sorted(d.name for d in EXTRAS.iterdir() if (d / "SKILL.md").is_file())


def resolve_extras(names: list[str]) -> list[Path]:
    """The extra skill folders for names (with what they need), in order."""
    known = extra_names()
    out: list[str] = []
    for name in names:
        if name not in known:
            raise ValueError(f"unknown extra {name!r} (known: {', '.join(known)})")
        for need in [*EXTRA_NEEDS.get(name, []), name]:
            if need not in out:
                out.append(need)
    return [EXTRAS / name for name in out]


def under_kit(target: str, link: Path) -> bool:
    if not os.path.isabs(target):
        target = os.path.join(str(link.parent), target)
    norm = os.path.normcase(os.path.abspath(target))
    return norm.startswith(os.path.normcase(str(PLUGIN.parent)) + os.sep)


def link_skills(skills_dir: Path, sources: list[Path]) -> bool:
    """Link each source folder into skills_dir; True when all are in place."""
    skills_dir.mkdir(parents=True, exist_ok=True)
    ok = True
    for folder in sources:
        link = skills_dir / folder.name
        if not os.path.lexists(link):
            make_link(link, folder)
            print(f"Linked {folder.name}")
            continue
        target = link_target(link)
        if target is not None and same_dir(link, folder):
            continue
        if target is not None and under_kit(target, link):
            remove_link(link)
            make_link(link, folder)
            print(f"Relinked {folder.name}")
            continue
        print(f"Skipped {folder.name}: {link} exists and is not a kit link")
        ok = False
    for link in sorted(skills_dir.iterdir()):
        target = link_target(link)
        if target is not None and not os.path.exists(link) and under_kit(target, link):
            remove_link(link)
            print(f"Removed {link.name} (dangling)")
    return ok


def remove_vibe_copies(home: Path) -> None:
    """Remove the Vibe plugin folders an older kit built (marker only)."""
    plugins = home / ".vibe" / "plugins"
    for name in ("agent-kit", "superpowers"):
        folder = plugins / name
        if (folder / VIBE_MARKER).is_file() and not is_link(folder):
            shutil.rmtree(folder)
            print(f"Removed the old Vibe plugin copy {folder}")


def install_claude(home: Path, skills_dir: Path) -> int:
    config = config_dir(home)
    copy = marketplace_copy(config)
    new_link = skills_dir / LINK_NAME
    try:
        remove_legacy_link(skills_dir)
        if copy is not None and is_link(new_link) and points_at_plugin(new_link):
            remove_link(new_link)
            print(f"Removed {new_link} (the marketplace copy loads instead)")
    except OSError as exc:
        print(f"ERROR: could not remove the old link: {exc}")
        return 1
    if copy is not None:
        print(f"{LINK_NAME} is installed from the marketplace ({copy}); not linking.")
        # The marketplace clone keeps its path across plugin updates; the
        # versioned cache copy does not.
        clone = config / "plugins" / "marketplaces" / LINK_NAME / "plugin" / "rules.md"
        rules = clone if clone.exists() else copy / "rules.md"
    else:
        try:
            if install_link(skills_dir) is None:
                return 1
        except OSError as exc:
            print(f"ERROR: could not create the link: {exc}")
            return 1
        rules = RULES
    memory = config / "CLAUDE.md"
    try:
        old = read_text(memory)
        write_if_changed(memory, old, claude_rules_block(old, rules))
    except ValueError as exc:
        print(f"ERROR: {memory} cannot be updated ({exc}).")
        return 1
    return 0


def install_other(agent: str, home: Path, skills_dir: Path, python: str) -> int:
    files = []
    try:
        if agent in ("codex", "cursor"):
            path = home / f".{agent}" / "hooks.json"
            old = read_text(path)
            files.append((path, old, json_hooks(old, agent, python)))
        elif agent == "vibe":
            path = home / ".vibe" / "hooks.toml"
            old = read_text(path)
            files.append((path, old, toml_hooks(old, python)))
        if agent != "cursor":
            base = home / ".pi" / "agent" if agent == "pi" else home / f".{agent}"
            path = base / "AGENTS.md"
            old = read_text(path)
            files.append((path, old, agents_rules_block(old)))
    except ValueError as exc:
        print(f"ERROR: {path} cannot be updated ({exc}); nothing changed.")
        return 1
    if agent == "vibe":
        remove_vibe_copies(home)
    ok = link_skills(skills_dir, sorted(d for d in CORE.iterdir() if d.is_dir()))
    for path, old, new in files:
        write_if_changed(path, old, new)
    if agent == "cursor":
        print(rules_text())
    return 0 if ok else 1


def default_skills_dir(agent: str, home: Path) -> Path:
    if agent == "claude":
        return home / ".claude" / "skills"
    if agent == "pi":
        return home / ".pi" / "agent" / "skills"
    return home / ".agents" / "skills"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--agent", choices=AGENTS, default="claude")
    parser.add_argument("--home", default=str(Path.home()))
    parser.add_argument("--skills-dir", default=None)
    parser.add_argument("--extra", action="append", default=[])
    parser.add_argument("--python", default="python", help="the command the hooks run")
    args = parser.parse_args(argv)
    if "list" in args.extra:
        print("\n".join(extra_names()))
        return 0
    try:
        extras = resolve_extras(args.extra)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1
    home = Path(args.home)
    skills_dir = Path(args.skills_dir or default_skills_dir(args.agent, home))
    print(f"Detected: {os_name(sys.platform)}")
    char = unquotable(args.python)
    if args.agent in HOOKED and char:
        print(f"ERROR: {refusal(args.python, char)}; nothing changed.")
        return 1
    if not check_python(args.python):
        return 1
    warn_missing_tools()
    if args.agent == "claude":
        code = install_claude(home, skills_dir)
    else:
        code = install_other(args.agent, home, skills_dir, args.python)
    if code == 0 and extras:
        code = 0 if link_skills(skills_dir, extras) else 1
    if code == 0:
        print(NEXT_STEP[args.agent])
    return code


if __name__ == "__main__":
    raise SystemExit(main())
