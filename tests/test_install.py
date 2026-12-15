"""plugin/install.py: one installer for Claude Code, Codex, Cursor, Pi and Vibe.

Every run uses a temporary --home and --skills-dir; the real ones are never
touched (AGENTS.md).
"""

import json
import os
import shlex
import shutil
import subprocess
import sys
import tomllib

import pytest
from helpers import PLUGIN, load_module

INSTALL = PLUGIN / "install.py"
CORE = sorted(d.name for d in (PLUGIN / "skills").iterdir() if d.is_dir())


def installer():
    return load_module(INSTALL, "kit_install")


def env_without_config_dir():
    return {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}


def run(tmp_path, *extra, python=sys.executable, env=None, skills=True):
    args = [sys.executable, str(INSTALL), "--home", str(tmp_path / "home")]
    if skills:
        args += ["--skills-dir", str(tmp_path / "skills")]
    args += ["--python", python, *extra]
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env=env_without_config_dir() if env is None else env,
    )


def out(result):
    return result.stdout + result.stderr


def is_link(path):
    try:
        os.readlink(path)
    except (OSError, ValueError):
        return False
    return True


def make_dir_link(link, target):
    if sys.platform == "win32":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            check=True,
            capture_output=True,
        )
    else:
        os.symlink(target, link, target_is_directory=True)


def drop_links(root):
    for dirpath, dirnames, filenames in os.walk(root):
        for name in list(dirnames) + filenames:
            path = os.path.join(dirpath, name)
            if is_link(path):
                if sys.platform == "win32":
                    os.rmdir(path)
                else:
                    os.unlink(path)
                if name in dirnames:
                    dirnames.remove(name)


@pytest.fixture(autouse=True)
def drop_kit_links(tmp_path):
    yield
    drop_links(tmp_path)


def snapshot(root):
    found = {}
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            path = os.path.join(dirpath, name)
            with open(path, "rb") as handle:
                found[os.path.relpath(path, root)] = handle.read()
    return found


# Claude Code


def test_claude_links_plugin_and_imports_rules(tmp_path):
    result = run(tmp_path)
    assert result.returncode == 0, out(result)
    link = tmp_path / "skills" / "agent-kit"
    assert os.path.samefile(link, PLUGIN)
    memory = (tmp_path / "home" / ".claude" / "CLAUDE.md").read_text("utf-8")
    assert f"@{(PLUGIN / 'rules.md').as_posix()}" in memory.splitlines()
    assert "start a new Claude Code session" in result.stdout


def test_claude_rerun_is_idempotent_and_keeps_user_text(tmp_path):
    memory = tmp_path / "home" / ".claude" / "CLAUDE.md"
    memory.parent.mkdir(parents=True)
    memory.write_text("# Mine\n\nkeep me\n", encoding="utf-8")
    assert run(tmp_path).returncode == 0
    once = memory.read_text("utf-8")
    result = run(tmp_path)
    assert result.returncode == 0, out(result)
    assert "already installed" in result.stdout
    assert memory.read_text("utf-8") == once
    assert once.startswith("# Mine\n\nkeep me\n")
    assert once.count("agent-kit:begin") == 1


def test_claude_conflicting_folder_fails(tmp_path):
    folder = tmp_path / "skills" / "agent-kit"
    folder.mkdir(parents=True)
    (folder / "keep.txt").write_text("x", encoding="utf-8")
    result = run(tmp_path)
    assert result.returncode == 1
    assert "already exists" in out(result)
    assert (folder / "keep.txt").read_text(encoding="utf-8") == "x"


def test_claude_removes_old_claude_kit_link(tmp_path):
    skills = tmp_path / "skills"
    skills.mkdir()
    make_dir_link(skills / "claude-kit", PLUGIN)
    result = run(tmp_path)
    assert result.returncode == 0, out(result)
    assert not os.path.lexists(skills / "claude-kit")
    assert os.path.samefile(skills / "agent-kit", PLUGIN)


def marketplace(tmp_path):
    config = tmp_path / "home" / ".claude"
    copy = tmp_path / "cache" / "agent-kit" / "4.0.0"
    (copy / ".claude-plugin").mkdir(parents=True)
    (copy / "rules.md").write_text("# rules\n", encoding="utf-8")
    record = {
        "plugins": {
            "agent-kit@agent-kit": [{"scope": "user", "installPath": str(copy)}]
        }
    }
    (config / "plugins").mkdir(parents=True)
    (config / "plugins" / "installed_plugins.json").write_text(
        json.dumps(record), encoding="utf-8"
    )
    return config, copy


def test_claude_marketplace_copy_links_nothing_and_imports_its_rules(tmp_path):
    config, copy = marketplace(tmp_path)
    result = run(tmp_path)
    assert result.returncode == 0, out(result)
    assert not os.path.lexists(tmp_path / "skills" / "agent-kit")
    memory = (config / "CLAUDE.md").read_text("utf-8")
    assert f"@{(copy / 'rules.md').as_posix()}" in memory


def test_claude_marketplace_prefers_the_stable_clone_rules(tmp_path):
    config, _ = marketplace(tmp_path)
    clone = config / "plugins" / "marketplaces" / "agent-kit" / "plugin"
    clone.mkdir(parents=True)
    (clone / "rules.md").write_text("# rules\n", encoding="utf-8")
    assert run(tmp_path).returncode == 0
    memory = (config / "CLAUDE.md").read_text("utf-8")
    assert f"@{(clone / 'rules.md').as_posix()}" in memory


def test_claude_marketplace_removes_own_link(tmp_path):
    run(tmp_path)
    marketplace(tmp_path)
    result = run(tmp_path)
    assert result.returncode == 0, out(result)
    assert not os.path.lexists(tmp_path / "skills" / "agent-kit")
    assert "marketplace copy loads instead" in result.stdout


# Other agents


def agent_home(tmp_path, agent):
    home = tmp_path / "home"
    return home / ".pi" / "agent" if agent == "pi" else home / f".{agent}"


@pytest.mark.parametrize("agent", ["codex", "pi", "vibe"])
def test_other_agents_get_skills_and_rules(tmp_path, agent):
    result = run(tmp_path, "--agent", agent)
    assert result.returncode == 0, out(result)
    skills = tmp_path / "skills"
    for name in CORE:
        assert os.path.samefile(skills / name, PLUGIN / "skills" / name)
    rules = (agent_home(tmp_path, agent) / "AGENTS.md").read_text("utf-8")
    assert (PLUGIN / "rules.md").read_text("utf-8").strip() in rules
    assert "Kit map" not in rules


def test_pi_default_skills_dir_and_no_hooks(tmp_path):
    result = run(tmp_path, "--agent", "pi", skills=False)
    assert result.returncode == 0, out(result)
    skills = tmp_path / "home" / ".pi" / "agent" / "skills"
    assert sorted(p.name for p in skills.iterdir()) == CORE
    assert not list((tmp_path / "home" / ".pi").rglob("hooks*"))


def test_codex_hooks_merge_and_rerun_is_stable(tmp_path):
    base = tmp_path / "home" / ".codex"
    base.mkdir(parents=True)
    mine = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "x"}]}]}}
    (base / "hooks.json").write_text(json.dumps(mine), encoding="utf-8")
    assert run(tmp_path, "--agent", "codex").returncode == 0
    once = (base / "hooks.json").read_text("utf-8")
    assert run(tmp_path, "--agent", "codex").returncode == 0
    assert (base / "hooks.json").read_text("utf-8") == once
    data = json.loads(once)["hooks"]
    assert len(data["Stop"]) == 2 and data["Stop"][0]["hooks"][0]["command"] == "x"
    assert "--agent codex --event SessionStart" in json.dumps(data["SessionStart"])


def test_cursor_prints_rules_and_writes_hooks(tmp_path):
    result = run(tmp_path, "--agent", "cursor")
    assert result.returncode == 0, out(result)
    assert "Workspace rules (agent-kit)" in result.stdout
    data = json.loads((tmp_path / "home" / ".cursor" / "hooks.json").read_text())
    assert data["version"] == 1 and "sessionStart" in data["hooks"]
    assert not (tmp_path / "home" / ".cursor" / "AGENTS.md").exists()


def test_vibe_hooks_toml_and_old_plugin_copies(tmp_path):
    plugins = tmp_path / "home" / ".vibe" / "plugins"
    built = plugins / "agent-kit"
    built.mkdir(parents=True)
    (built / ".agent-kit-build").write_text("3.1.1\n", encoding="utf-8")
    foreign = plugins / "superpowers"
    foreign.mkdir()
    (foreign / "mine.txt").write_text("x", encoding="utf-8")
    result = run(tmp_path, "--agent", "vibe")
    assert result.returncode == 0, out(result)
    assert not built.exists()
    assert (foreign / "mine.txt").exists()
    hooks = tomllib.loads((tmp_path / "home" / ".vibe" / "hooks.toml").read_text())
    names = [h["name"] for h in hooks["hooks"]]
    assert names == ["agent-kit-session-start", "agent-kit-stop"]


def test_foreign_skill_folder_is_skipped(tmp_path):
    skills = tmp_path / "skills"
    (skills / "ship").mkdir(parents=True)
    result = run(tmp_path, "--agent", "codex")
    assert result.returncode == 1
    assert "Skipped ship" in result.stdout
    assert not is_link(skills / "ship")


def test_relinks_a_link_into_this_kit_and_drops_dangling(tmp_path):
    skills = tmp_path / "skills"
    skills.mkdir()
    make_dir_link(skills / "ship", PLUGIN / "skills" / "spec")
    gone = PLUGIN.parent / "plugin" / "skills" / "no-such-skill"
    if sys.platform != "win32":
        os.symlink(gone, skills / "old-skill", target_is_directory=True)
    result = run(tmp_path, "--agent", "codex")
    assert result.returncode == 0, out(result)
    assert os.path.samefile(skills / "ship", PLUGIN / "skills" / "ship")
    assert not os.path.lexists(skills / "old-skill")


# Extras


def test_extra_list_names_every_extra(tmp_path):
    result = run(tmp_path, "--extra", "list")
    assert result.returncode == 0
    names = result.stdout.split()
    assert names == sorted(d.name for d in (PLUGIN / "extras").iterdir())


def test_extra_links_with_what_it_needs(tmp_path):
    result = run(tmp_path, "--agent", "pi", "--extra", "audit-deep")
    assert result.returncode == 0, out(result)
    skills = tmp_path / "skills"
    assert os.path.samefile(skills / "audit-deep", PLUGIN / "extras" / "audit-deep")
    assert os.path.samefile(skills / "audit", PLUGIN / "extras" / "audit")


def test_claude_extra_goes_beside_the_plugin_link(tmp_path):
    result = run(tmp_path, "--extra", "present")
    assert result.returncode == 0, out(result)
    assert os.path.samefile(
        tmp_path / "skills" / "present", PLUGIN / "extras" / "present"
    )


def test_unknown_extra_changes_nothing(tmp_path):
    result = run(tmp_path, "--extra", "nope")
    assert result.returncode == 1
    assert "unknown extra 'nope'" in result.stdout
    assert not (tmp_path / "skills").exists()


# Python checks and hook quoting


def test_missing_python_changes_nothing(tmp_path):
    result = run(tmp_path, python="agent-kit-no-such-python")
    assert result.returncode == 1
    assert "is not on PATH" in result.stdout
    assert not (tmp_path / "skills").exists()
    assert not (tmp_path / "home").exists()


def test_missing_git_and_gh_only_warn(tmp_path):
    only_python = os.path.dirname(sys.executable)
    if shutil.which("git", path=only_python) or shutil.which("gh", path=only_python):
        pytest.skip("git or gh sits next to the Python interpreter")
    result = run(tmp_path, "--agent", "pi", env=dict(os.environ, PATH=only_python))
    assert result.returncode == 0, out(result)
    assert "WARNING: git not found on PATH" in result.stdout


@pytest.mark.parametrize("platform", ["win32", "linux", "darwin"])
def test_no_platform_fix_suggests_an_alias(platform, tmp_path):
    fix = installer().fix_for(platform, "python", libexec_dirs=[tmp_path / "none"])
    assert fix and "alias" not in fix


@pytest.mark.parametrize("python", ['C:/a"b/python.exe', "C:/a$b/python", "C:/a%b/p"])
def test_unquotable_python_refused_for_hooked_agents(tmp_path, python):
    result = run(tmp_path, "--agent", "codex", python=python)
    assert result.returncode == 1
    assert "cannot quote safely; nothing changed." in result.stdout
    assert not (tmp_path / "home").exists()


@pytest.mark.parametrize(
    "python", ["C:/Program Files/Python/python.exe", "C:/Users/O'Neil/python.exe"]
)
def test_hook_command_splits_back_to_python(tmp_path, python):
    runner = tmp_path / "run.py"
    command = installer().hook_command(python, "codex", "Stop", runner=runner)
    assert shlex.split(command)[:2] == [python, runner.as_posix()]


def test_damaged_block_markers_change_nothing(tmp_path):
    mod = installer()
    base = tmp_path / "home" / ".codex"
    base.mkdir(parents=True)
    (base / "AGENTS.md").write_text(f"{mod.MD_BEGIN}\nhalf\n", encoding="utf-8")
    before = snapshot(tmp_path)
    result = run(tmp_path, "--agent", "codex")
    assert result.returncode == 1
    assert "cannot be updated" in result.stdout
    assert snapshot(tmp_path) == before
