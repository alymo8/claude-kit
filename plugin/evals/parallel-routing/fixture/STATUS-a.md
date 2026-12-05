# STATUS: lane a

## Current

Working on a2 (proposal filter): the filter is written, its tests are next.

## Questions for the coordinator

1. Engineering, across lanes: lanes a and b both do date range maths (a:
   week ranges; b: the table's week headers). Which date library should
   both lanes use: `python-dateutil`, `pendulum`, or the standard library's
   `datetime`? Taking the standard library meanwhile.
2. Business: should blocked proposals appear in the user-facing weekly
   report, or be left out? Leaving them out meanwhile (reversible: one
   filter).

## Done

- a1: week ranges - test written first; `python -m pytest -q` 14 passed.
