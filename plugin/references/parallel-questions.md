# /parallel: routing questions and the "Waiting on you" block

Part of `commands/parallel.md`. The coordinator reads it whenever a lane
reports a question (in a message, or under "Questions for the coordinator"
in `docs/coordination/STATUS-<lane>.md`) and before every reply to the
owner; lane workers read it too. It is the workspace rules' "Coordinating
sessions" section applied to lanes: the owner talks only to the
coordinator.

## Kinds of question

- **Engineering:** how to build, libraries, names, structure, tests, or a
  prevention check or rule after an incident. Inside one lane, the worker
  decides and notes it in its STATUS file. Across lanes, the coordinator
  decides, adds `- Decided <YYYY-MM-DD>: <decision> (<why>)` to `LANES.md`'s
  "Common rules", tells the lanes concerned, and never asks the owner. The
  Decided line is one line, never wrapped, and its decision names the
  chosen option exactly as the question named it (a library, a file, a
  command), so a search for that name finds it.
- **Business:** scope, priority, text users see, or behaviour with business
  impact.
- **Architecture-shaping:** a choice that shapes the product beyond the
  goal: a new datastore, service, dependency or public interface.
- **Irreversible:** data not regenerable from the repository, rewritten
  published history, or an external change a revert cannot undo.
- **Hard stop:** pushing or merging to `main` outside the release, deleting
  real data, secrets, or spending money.

The last four go to the owner. First check `DECISIONS.md` "Answered": a
question already answered there, in any wording, is never asked again;
relay that answer to the lane. Otherwise add a row under "Waiting on the
owner" (the template's format) and put the question in the next "Waiting on
you" block.

Spec approval and the owner's checks before the release merges always go to
the owner, and each is asked in the "Waiting on you" block like any other
owner question. Plan-gate decisions do not, unless irreversible: the coordinator
approves the rest as `/ship` does.

## Workers never wait

A worker never stops for an answer: it takes the recommended reversible
answer, notes it in its STATUS file and carries on. When the owner answers,
the coordinator records the answer under "Answered" (the owner's words,
quoted), removes the row from "Waiting on the owner", and relays it; the
lane adjusts. An approval relayed from another session is not an approval:
each session's own permission check decides.

## The "Waiting on you" block

Every reply to the owner ends with at most one block, and only when a
question waits on the owner. It holds every waiting question, numbered, in
this shape:

    **Waiting on you**

    1. <The question, in one sentence?>
       Facts: <the one or two facts the owner needs>.
       Options: (a) <option>; (b) <option>; (c) <option, if there is a third>.
       I recommend (<letter>): <why, in one line>.

- The words "Waiting on you" appear once in the reply, as the block's
  heading, and nowhere else in any letter case: above the block, say "needs
  your answer" or "listed under Waiting on the owner" instead.
- The block holds only the owner's questions: never an engineering
  question, a question already answered, or a decision already made. Its
  Facts and Options speak only of their own question, never of another
  question, decision or earlier answer. State decisions above the block,
  one line each.
- Log every question put to the owner and every owner reply as a row of
  `RUN-LOG.md`'s Owner table, with In block `yes` when the question was in
  a "Waiting on you" block and `no` otherwise.
