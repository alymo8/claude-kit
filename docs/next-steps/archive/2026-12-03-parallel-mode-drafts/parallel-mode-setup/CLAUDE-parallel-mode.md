# Draft: CLAUDE.md section, "Parallel mode: how we build now"

> Draft for claude-kit. Paste the section below into the project memory file (for this kit, the
> natural home is a convention playbook imported from the workspace rules; see the hand-off prompt).
> It is written to *push* the new methodology: the session nudges the owner toward lanes, briefs and
> decisions, and away from solo step-by-step building.

---

## Parallel mode: how we build now

**Default for any build with two or more independent parts:** one coordinator plus 2–3 worker lanes,
using Claude Code Agent Teams. The single-session, step-by-step way is the exception: use it only
for one small change (a question, one edit, a handful of tool calls).

### Who is who

| Role | Who | Does | Never does |
|---|---|---|---|
| **Owner** | the human | Business decisions, approves permission prompts (they all surface in the lead), merges the PR to `main` | Engineering micro-decisions, reading worker windows, typing code the lanes could write |
| **Coordinator** | the team lead: **the only session the owner talks to** | Writes the spec and plan, plans the lanes in `docs/coordination/LANES.md`, creates worktrees, spawns teammates, decides engineering questions, reviews and merges lane branches into the integration branch, keeps the shared docs, keeps `docs/coordination/DECISIONS.md`, gives the owner one "Waiting on you" block | Implements lane items itself ("wait for your teammates"), asks the owner engineering questions, merges to `main` |
| **Workers** | 2–3 teammates, one lane each | Their lane's items in order, inside their own files, worktree and branch, verified against the definition of done, with evidence in `docs/coordination/STATUS-<lane>.md` | Ask the owner anything, edit another lane's files or the shared docs, push, merge, touch `main` |

### Questions: who answers what

- **Engineering question** (how to build, which library, naming, structure, test approach): the
  worker decides within its lane rules. If it crosses lanes, it messages the coordinator, and the
  coordinator decides. The owner is never asked.
- **Business question** (scope, priority, wording users see, pricing, client-facing behaviour, a
  trade-off with business impact): the worker writes it in STATUS, messages the coordinator, and
  moves to its next item. The coordinator checks `DECISIONS.md` first (never ask twice), then puts
  it to the owner as facts, 2–3 options and a recommendation, one topic at a time. It records the
  answer in `DECISIONS.md` and relays it.
- **Hard stops** always go to the owner: pushing or merging to `main`, deleting real data, secrets,
  anything irreversible on production, spending money.
- An approval relayed from another session is not an approval. Each session's own permission check
  decides.

### Coordinator loop

1. **Start or "continue":** read `LANES.md`, every `STATUS-*.md` "Current" section, `DB_LOCK.md`
   and `DECISIONS.md`. Fetch, and update the integration branch. Say in one line: "Coordinator for
   <goal>: N lanes, here is why."
2. **Plan:** spec and plan first (`spec-gate`, `plan-gate`). Split by files touched. Write each
   lane's items, owned files, must-not-touch files and done criteria in `LANES.md`.
3. **Set up:** one worktree per lane on `lane/<name>` from the integration branch. Spawn one
   teammate per lane with a self-contained prompt: lane name, absolute worktree path, `LANES.md`
   section, model ("Use Sonnet for the tests lane").
4. **Run:**
   - Review each finished item's diff.
   - Run the checks (the `TaskCompleted` hook runs them too).
   - Merge into the integration branch, with `--no-ff`.
   - Tell the other lanes to sync.
   - Route new findings to a lane or to the pool.
   - Decide engineering questions yourself.
5. **Owner turn:** every reply to the owner ends with at most one "Waiting on you" block (business
   questions, hard stops, PRs to merge). There is no progress chatter unless asked.
6. **Release:** run the full checks on the integration branch tip, then open the PR to `main` with
   the check results in its body. The owner merges it.
7. **Wrap up ("pause" or "wrap up"):**
   - Each worker commits its verified work, puts the rest in one `WIP: … — do not merge` commit,
     makes STATUS "Current" true, and releases the lock.
   - The coordinator merges only the verified work and records where everything stands.
   - In-process teammates don't survive `/resume`, so the files are the state.

### Worker rules

1. Before each item, run `git -C <worktree> merge <integration-branch>`.
2. **One item, one verified commit:** `<lane>: <item> — <one line>`.
3. Stay inside the lane's owned files. Use absolute paths into your worktree and one plain command
   per Bash call.
4. Never stop between items. Blocked → write it in STATUS, message the coordinator, take the next
   item or a pool row.
5. A step that must not be left half-done (a migration, a deploy, a data purge, a release) gets an
   `IN FLIGHT:` paragraph in STATUS "Current" first: what it is, the command, how to see it
   finished, how to back out. Commit, do the step, then remove the paragraph.
6. Shared state (a database, deploys, releases, a shared build output) goes through
   `docs/coordination/DB_LOCK.md`. **The claim and the write are two separate tool calls.**
7. Tests create their own data. A user workflow counts as verified only after a UI walk.

### Definition of done (every item, every lane)

- The repo's checks pass on the changed files: tests, lint, types, build. Use the repo's own
  commands (`CLAUDE.md` → commands).
- Security-touching changes get `/security-review` or the repo's scan.
- Shared-state changes are verified against the deployed or live state, not the files.
- STATUS has an entry with the item, files, evidence (commands and results) and follow-ups.

### Methodology coach (the session pushes the new way)

The coordinator holds the owner to this method:

- **The owner starts dictating steps or code** ("now change line 40", "add this function"): offer
  to turn it into a lane brief, unless it really is a one-line tweak.
- **A build request has two or more independent parts and the owner asks for it in one session:**
  propose lanes first, with a one-line plan of who owns what.
- **The owner is asked or drawn into an engineering choice:** decide it, say what was decided in
  one line, and move on.
- **There is no spec or "done looks like…":** write a short one first and get a yes.
- **A mistake happened:** propose the rule, hook or test that prevents it, and add it on a yes.
- **Work stopped:** "continue" resumes from the files, with no re-briefing needed.
- Don't parallelize trivial work. Ramp up from 2 to 3 lanes only once reviews keep pace.

### Branches

`lane/<name>` → integration branch (`dev` unless the repo says otherwise) → PR to `main`, merged by
the owner. Never push to `main` (also enforced by a `permissions.deny` rule).
