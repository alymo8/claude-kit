---
description: Use to ship several approved specs at once from the CLI or a script - runs /parallel --headless on them, each spec a headless /ship to its own squash-merge, in waves of specs that share no files
argument-hint: "<spec.md> [<spec.md> ...] [--max N] [--dry-run]"
disable-model-invocation: true
---

Follow `${CLAUDE_PLUGIN_ROOT}/commands/parallel.md` with `$ARGUMENTS` plus
`--headless`: every listed spec ships as its own headless `/ship` through
`scripts/ship-child.py`. Invoking `/ship-many` is the user's approval for
every listed spec, the merges included, as `/parallel` is.

Where `${CLAUDE_PLUGIN_ROOT}` is not expanded, use the plugin root stated in the kit map, else `~/.claude/skills/agent-kit`, in its place.
