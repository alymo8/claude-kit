# ADR 0069: Coordinators brief on time, archive done children and integrate them into one branch

- **Status:** accepted; amended by [ADR 0073](0073-parallel-on-lean-ship.md) (integration-branch part)
- **Date:** 2026-12-06

## Context

ADR 0066 made the session that starts others their coordinator and the only one that talks to the user, in two rule bullets. They said nothing about how or when it keeps the user informed, or what happens to a child once its work is done. Two live batches on 2026-12-05 showed the gaps: a coordinator with seven idle children, open PRs and none archived, merging by hand, and another with no written procedure for archiving a child or checking clean-up. The design is in [the coordinator playbook spec](../../docs/superpowers/specs/2026-12-05-coordinator-playbook-design.md).

## Decision

- **A playbook reference plus a merge script.** `plugin/references/coordinating.md` holds the procedure; `plugin/scripts/integrate.py` does the git work (`start`, `merge`, `status`, `verify-clean`); one bullet in `plugin/rules.md` points to the playbook. Rejected: rules-only text (does not fit the 9,500-character rules inject) and stretching `/parallel`'s goal branch (built around Agent Teams).
- **Every child prompt ends with a fixed footer:** reports go to the coordinator with a `Status: <state> - <summary>` first line; a question with no reversible answer gets a `needs-user` report and ends the turn at once, so the app wakes the coordinator.
- **No polling:** the coordinator stays idle and checks its linked sessions on every wake, which is how a child stuck on a permission prompt is caught.
- **Children open no PR and are never started with `/ship`, `/ship-fast` or `/ship-many`:** the integration branch's single PR replaces theirs.
- **Archiving done children and merging them into the integration branch are standing instructions**, overriding the app's default ask; nothing with uncommitted or unmerged work is archived or deleted.
- **The coordinator stops at the integration PR;** the user merges it to `main` and deploys.
- **A failed merge is reset**, so every pushed integration commit is green.

## Consequences

- Amends [ADR 0066](0066-coordinating-sessions.md), which stays accepted.
- The playbook ships in `lite/` with plain git commands in place of the script; `scripts/build-lite.py` now ships references the rules name.
- Checked by structure tests, `tests/test_integrate.py` and one behaviour eval (`coordinator-brief`); the first real batch after the merge is checked through the follow-up ledger.
