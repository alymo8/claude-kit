---
name: token-report
description: Use when the user asks where a Claude Code session's or project's tokens went, or what a ship run cost. Measures Claude Code transcripts and simulates restarts with token-report.py.
---

# token-report

Run `python "<skill>/scripts/token-report.py" --help` for the options
(`<skill>` is the folder that holds this file), then run the report the user
asked for: one project (`--project DIR`, default the current one), every
project (`--all`), or the cost of `ship` runs (`--ship`). Show its output and
summarise in two or three lines where the tokens went. It reads Claude Code
transcripts under `~/.claude/projects/` only.
