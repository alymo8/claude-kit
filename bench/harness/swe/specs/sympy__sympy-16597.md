# assumptions: an even number is finite

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

`Symbol('m', even=True).is_finite` returns `None`. A number has to be
finite before it can be even, so it should be `True`.

## Scope

- SymPy's old-style assumption rules (the facts that relate even, odd,
  integer and the other number properties to finiteness).
- Tests.

**Out:**
- The new assumptions system (`ask`).

## Design

- A symbol known to be even is known to be finite. Apply the same reasoning
  to related number properties where it holds, keeping the rule set
  consistent (no contradiction for infinities such as `oo`).

## Decisions

- Infinite values keep their current assumptions.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | Symbol('m', even=True).is_finite is True and the assumption rules stay consistent, with tests | test | `swe-test bin/test <test files>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test bin/test <test files>` | exit 0 | before merge |
