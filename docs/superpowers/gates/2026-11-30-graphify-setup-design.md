# Gate: A `graphify-setup` skill: a private, code-only Graphify graph in any repo

- **Spec:** docs/superpowers/specs/2026-11-30-graphify-setup-design.md
- **Spec SHA-256:** 9d81ddfbdd20a70ef093749eddec779058df9554a2786caf4d72f738268d659d
- **Verdict:** pass
- **Date:** 2026-11-30
- **Rounds:** 3 discovery + 2 verification

## Key decisions

- The skill lives in full agent-kit only; agent-kit-lite is out because it installs software, and `SKILLS` in `build-lite.py` is unchanged (D1, Scope Out)
- Private, code-only defaults: a build with no LLM (`--code-only`, `GRAPHIFY_BACKEND=none`), files hidden through `.git/info/exclude` and never `.gitignore`, `graphify install --project` only, and no global hooks, git hook or MCP without a yes (D2, design 4-6, 8)
- Installing `graphifyy` (uv, else pipx, and no other `graphify*` package) needs the user's yes (D3, design 3)
- The skill stops on any change to a tracked file or agent setup file, hashes files already dirty, offers undo only for paths that were clean before, and never auto-restores (D4, D9, design 2, 7)
- Only Graphify's own paths are excluded automatically; the project-scoped `.claude/skills/graphify/` folder is the one agent file accepted without a yes (D10)
- The installed CLI wins on command spellings except three pinned ones (`--code-only`, `GRAPHIFY_BACKEND=none`, `--project`), each with its own check; if the CLI lacks one, the build stops (D6, design 11)
- The skill checks at runtime that `graphify extract --help` lists `--code-only`, and stops before building if it does not (design 5)
- The hosted MCP server is never set up (design 8, Scope Out)
- Version 1.3.0 for both plugin.json files; ADR 0059 records the privacy defaults (D5)
- `tests/test_graphify_setup_skill.py` is frozen and pins only the privacy defaults and the three spellings (D7)
- The baseline runs are sandboxed with a temporary HOME and LLM keys unset; the user's `/ship` counts as approval to install `graphifyy` on the builder machine (D8, criterion 2)
- Keeping the graph current and measuring token savings are out of scope (Scope Out)

## Findings fixed

- round 1 [blocking] The version bump changes `lite/`: Scope In lists lite's version file; criterion 1 expects only that change and a clean `--check`
- round 1 [blocking] The RED baseline run can harm the real machine: criterion 2 adds a temporary HOME/USERPROFILE, a pre-installed `graphifyy`, and hash checks of global settings
- round 1 [blocking] No rule if the CLI can't guarantee a build with no LLM: design 11 and D6 say privacy wins over following the CLI
- round 1 [blocking] "Built code-only" has no objective check: criterion 2 defines it (flags in the transcript, LLM keys unset, graph.json present)
- round 1 [minor] No Frozen bullet: added, with D7
- round 1 [minor] Removal skips the tool itself: the report adds the optional `uv tool uninstall graphifyy`
- round 2 [blocking] Frozen test pins CLI spellings: the test pins the privacy defaults only
- round 2 [blocking] Porcelain baseline misses a further change to a file already modified: design 2 hashes dirty and agent setup files; design 7 compares hashes and never offers undo for a file that was already dirty (D9)
- round 2 [blocking] New agent files silently excluded: design 7 excludes only Graphify's paths and asks about anything else (D10)
- round 2 [blocking] No-LLM check timing unclear: design 5 checks at runtime; the guarantee is "no LLM call"
- round 2 [minor] PowerShell variable persists: `Remove-Item Env:GRAPHIFY_BACKEND` added
- round 2 [minor] `--strict` undefined: named as `graphify install --project --strict` with what it does
- round 3 [blocking] Frozen test vs design 11 spellings: three spellings are pinned; the build stops if the CLI lacks one
- round 3 [minor] Decisions out of order: reordered
- round 3 [minor] D10 vs auto-excluded skill folder: D10 names it under D2
- round 3 [minor] "Two more" wording: Scope In says it becomes "Three more"
- verify 1 [blocking] Design 5 allowed a renamed `--code-only`: the parenthetical is removed
- verify 1 [blocking] No check for "lacks" `GRAPHIFY_BACKEND=none`: design 11 gives each pinned spelling its own test

## Plan questions

- Which command undoes a new staged path, and how does the baseline record deleted and renamed status entries? (Design 2, 7)
- How does design 4 find and extend an existing `# graphify (local only)` block on a rerun? (Design 4)
- What does the report show when a code-only build writes no `GRAPH_REPORT.md`? (Design 9)
- When does the builder install `graphifyy`, and is it uninstalled from the builder machine afterwards (and does the PR say which)? (Design 11, criteria 2-3)
- How is the temporary HOME, and the unset keys, enforced for every command a criterion 2 subagent runs, and how is a breach detected? (Criterion 2)
- Who answers the skill's design 7 prompts in the unattended criterion 2 and 3 runs, and does a run that stops at a prompt count as a pass? (Criteria 2-3)
- What does `graphify install --project` write, and are any of its writes hooks that design 8 treats as needing a yes? (Design 4, 6)

## Open

- none
