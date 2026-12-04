---
name: follow-ups
description: "Review the follow-up ledger entries that are due - gather each one's evidence, record a met or missed verdict, and ask keep, fix forward or simplify"
disable-model-invocation: true
---

# /follow-ups (agent-kit command)

Follow `<plugin>/commands/follow-ups.md`, where `<plugin>` is the absolute
`plugin/` path stated in the injected agent-kit tool mapping. Pass the
user's text after the skill name as the command's `$ARGUMENTS`, read the
command through the tool mapping, and report each step that needs a
Claude-only feature as skipped.
