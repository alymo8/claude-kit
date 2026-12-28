# ADR 0080: Run after-merge checks when they are due

- **Status:** accepted
- **Date:** 2026-12-29

## Context

[ADR 0074](0074-portable-thin-kit.md) turned after-merge checks into GitHub
issues that `ship` opens. Nothing looked at those issues again, so a check was
done only when someone remembered it. The user wants the due ones run daily and
to be asked only when needed. The brief is in
[the due checks spec](../../docs/superpowers/specs/2026-12-29-due-checks.md).

## Decision

- **An extra, `due-checks`,** because only people who schedule it need it. Any
  agent can run it; the schedule lives in the user's own agent.
- **A label and a date make an issue findable.** `ship` adds the label
  `after-merge-check` and a `Due: YYYY-MM-DD` line. A date in the title
  (`by YYYY-MM-DD`) counts too, and an undated check is due 14 days after it
  was opened. Older issues only need the label.
- **A script holds the rules that must not depend on judgement.** It lists only
  labelled issues that the signed-in account wrote and whose text, title and
  own comments nobody else changed. It never prints other people's comments. It closes an issue only with evidence,
  and refuses secrets, or private details on a public repository.
- **A result other than a pass moves the date,** a week by default, 90 days at
  most, with a `Next check:` line in the comment. The user is not asked the
  same question every morning, and can write that line, up to
  90 days ahead, to postpone a check.
- **Production is off limits, reads included.** Such a check goes to the user.
- **The routine never fixes or merges.** It reports the options.
- **The repo list is local,** in `~/.agent-kit/repos.json`, since it names
  private repositories.
- **No word budget was raised.** The `supabase-cli`, `graphify-setup`,
  `docker-compact` and `audit` extras lost text that was said twice or only
  gave a reason; the reasons that matter are in the kit's gotchas.

### Why this is not the follow-up ledger again

[ADR 0064](0064-follow-up-ledger.md)'s ledger kept one committed file per check
in each repository, with its own format, triggers counted from plan files, a
session-start hook and a command, and it asked the user for a decision on every
check, even one that passed. Here:

- the issue `ship` already opens is the only record: no file, no trigger
  language, no hook, nothing loaded into other sessions;
- a check that passes ends without the user;
- an extra can be left uninstalled, and `ship` works the same without it.

## Consequences

- Amends ADR 0074: after-merge issues now carry a label and a date.
- Issue text is still text. The script proves who wrote it, and the skill's
  limits hold whatever it says, but no test can prove that an agent obeys them.
- GitHub shows only the latest editor of a comment at this query size: a
  comment someone else changed and the user edited again counts as the user's.
- The privacy check knows home paths, emails, this machine's username, common
  token shapes and the listed private repositories. It cannot know a customer's
  name.
- A scheduled run needs the computer on and `gh` signed in.
