# test: LiveServerTestCase closes database connections of its server threads

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

With `LiveServerTestCase`, `destroy_test_db()` sometimes fails at the end of
a run with `OperationalError: database "test_myapp" is being accessed by
other users`, because not all database connections were closed. It is a race
condition (about half of runs). `LiveServerThread` uses `ThreadedWSGIServer`;
with the non-threaded `WSGIServer` the error does not occur. Request threads
open connections that are not closed when the server shuts down, and the
server does not wait for its request threads to finish.

## Scope

- The live server used by `LiveServerTestCase` (its server thread and the
  threaded WSGI server it creates).
- Tests.

**Out:**
- Switching the live server back to a single-threaded server.

## Design

- Each request thread closes the database connections it opened when it
  finishes.
- When the live server shuts down, no connection opened by its request
  threads remains open, so the test database can be destroyed.

## Decisions

- Keep the threaded server, so tests that rely on concurrent requests keep
  working.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | The live server leaves no open database connections after shutdown, with tests | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
