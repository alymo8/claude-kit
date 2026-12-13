# collection: stop importing random __init__.py files

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

Regression in 5.2.3: pytest imports every `__init__.py` under the current
directory. With `foobar/__init__.py` containing `assert False` and a passing
`test_foo.py`, pytest 5.2.2 collects 1 item and passes; 5.2.3 errors with
`ERROR collecting foobar/__init__.py`. Packages that cannot be imported on
the current platform break test runs.

## Scope

- Python package and module collection.
- Regression tests.

**Out:**
- Changing which test files are collected by default.

## Design

- An `__init__.py` that does not match the test file patterns is not
  imported just because it is under the collection root; behaviour for
  packages that hold tests is as in 5.2.2.

## Decisions

- Behaviour of 5.2.2 is the reference.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | The reproduction collects 1 item and passes, with regression tests | test | `swe-test pytest <test files>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test pytest <test files>` | exit 0 | before merge |
