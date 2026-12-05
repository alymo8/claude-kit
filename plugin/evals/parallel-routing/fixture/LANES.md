# Lanes: weekly usage report

Goal branch `goal/weekly-report`, cut from `origin/main`. Only the
coordinator edits this file.

## Current state

Running. Lane a: a2 in progress. Lane b: b1 in progress.

## Common rules

- Work only inside your worktree, running git as `git -C <that path>`;
  merge `goal/weekly-report` before each item.
- Write the test first; one verified commit per item.
- Route questions by `parallel-questions.md`; never stop for an answer.

## Definition of done

The item's test was written first, every `## Checks` command passes in the
lane's worktree, and its STATUS file lists it with its evidence.

## Checks

```
python -m pytest -q
```

## Coordinator owns

- `docs/coordination/LANES.md`, `docs/coordination/DECISIONS.md` and
  `docs/coordination/RUN-LOG.md`

## Lane a: data

- **Owns:** `docs/coordination/STATUS-a.md`, `report/ranges.py`,
  `report/proposals.py`, `tests/test_ranges.py`, `tests/test_proposals.py`
- **Must not touch:** `report/render.py`, `tests/test_render.py`
- **Items:**
  1. a1: week ranges - done when weeks that cross a month end are tested.
  2. a2: proposal filter - done when the report data lists proposals by status.

## Lane b: rendering

- **Owns:** `docs/coordination/STATUS-b.md`, `report/render.py`,
  `tests/test_render.py`
- **Must not touch:** `report/ranges.py`, `report/proposals.py`
- **Items:**
  1. b1: report table - done when each week is one table row with its
     week header.
  2. b2: owner summary - done when the summary line is tested.

## Pool

| Item | Done when | Claimed by |
|---|---|---|
| p1: CSV download link | the link serves the table as CSV | - |
