# constraints: customise the code of ValidationError raised by BaseConstraint.validate

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

A constraint's `violation_error_message` can be customised, but not the code
of the `ValidationError` raised by `validate()`. Today one must subclass the
constraint and re-raise. The docs recommend giving a descriptive error code
when raising `ValidationError`, so constraints should allow it.

## Scope

- `BaseConstraint` and the built-in constraints that subclass it
  (`CheckConstraint`, `UniqueConstraint`, and others in Django that subclass
  it), their `validate()`, equality, `repr` and `deconstruct()`.
- Docs and tests.

**Out:**
- Changing default messages.

## Design

- New keyword argument `violation_error_code` on `BaseConstraint` and its
  subclasses, next to `violation_error_message`; default `None`.
- `validate()` raises its `ValidationError` with that code when given.
- The code is part of the constraint's `deconstruct()`, `__eq__` and `__repr__`,
  as the message is.

## Decisions

- The name `violation_error_code` mirrors `violation_error_message`.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | Constraints raise ValidationError with the configured code, with tests | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
