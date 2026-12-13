# QuerySet.count(): strip unused annotations

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

`Book.objects.annotate(Count('chapters')).count()` produces SQL that still
computes `Count('chapters')`, though the result equals
`Book.objects.count()`. `count()` should leave out annotations that are not
referenced by filters, other annotations or ordering, to speed up counts of
querysets with complex annotations (as `select_related` is already ignored
by `count()`).

## Scope

- The query compilation used by `QuerySet.count()` (and aggregation over a
  query with annotations).
- Tests.

**Out:**
- Changing which rows `count()` counts.

## Design

- Annotations not referenced by a filter, another kept annotation or the
  ordering are removed from the count query.
- Annotations that affect the number of rows (for example ones that need a
  join or grouping that changes the count, or that are referenced) are kept,
  so the count stays correct.

## Decisions

- Pure optimisation: results of `count()` never change.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | count() SQL omits unused annotations and counts stay correct, with tests | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
