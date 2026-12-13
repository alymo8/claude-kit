# reports: serialize chained exceptions

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

When a test fails with a chained exception (`raise ... from e`, or raising
while handling another exception), pytest shows every exception in the chain
with "The above exception was the direct cause of the following exception:"
or "During handling of the above exception, another exception occurred:".
When reports are serialized (as with pytest-xdist, `-n auto`), only the last
exception survives.

## Scope

- The serialization and deserialization of test and collect reports (the
  report-to-dict and dict-to-report path that plugins such as xdist use).
- Tests.

**Out:**
- The terminal format of non-serialized reports.

## Design

- A report's long representation keeps the whole chain through a
  serialize/deserialize round trip, including each exception's traceback
  entries and the separating description, so it prints as it does without
  serialization, for both chain kinds.

## Decisions

- Reports without a chain serialize as before.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | Chained exceptions survive report serialization round trips, with tests | test | `swe-test pytest <test files>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test pytest <test files>` | exit 0 | before merge |
