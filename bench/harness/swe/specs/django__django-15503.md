# JSONField: has_key lookups handle numeric keys on SQLite, MySQL and Oracle

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

`has_key`, `has_keys` and `has_any_keys` on `models.JSONField()` do not find
keys that look like numbers on SQLite, MySQL and Oracle. With rows
`{'foo': 'bar'}` and `{'1111': 'bar'}`,
`filter(data__has_key='1111').count()` returns 0 on SQLite; it returns 1 on
PostgreSQL.

## Scope

- The JSONField key lookups `has_key`, `has_keys`, `has_any_keys` on the
  affected backends.
- Regression tests.

**Out:**
- Changing how other key transforms treat numeric keys.

## Design

- A key given to these lookups is always treated as an object key, also when
  it is a string of digits, on every backend.

## Decisions

- The behaviour on PostgreSQL stays as it is.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | has_key, has_keys and has_any_keys find numeric-looking keys, with regression tests | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
