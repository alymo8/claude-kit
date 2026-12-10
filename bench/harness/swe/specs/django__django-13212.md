# validators: include the provided value in ValidationError

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

A custom error message for a built-in validator cannot mention the rejected
value, for example "“blah” is not a valid email.". Built-in validators
should pass the value to the `ValidationError` they raise, so a custom
message can use a `%(value)s` placeholder, matching the "Writing validators"
example in the docs.

## Scope

- The built-in validators in Django's validators module, and the validation
  performed by form fields that wrap them where the same message is raised.
- Tests.

**Out:**
- Changing default messages or error codes.

## Design

- Every built-in validator that raises `ValidationError` passes
  `params` containing `value` (the value as provided), alongside any params
  it already passes.
- A validator built with `message='%(value)s is bad'` produces that message
  with the value substituted.

## Decisions

- Existing params keep their names; `value` is added.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | Built-in validators expose the provided value as the value param, with tests | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
