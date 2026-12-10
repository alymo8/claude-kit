# printing: differences of MatrixSymbols print as subtraction

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

Differences like `a - b` are stored as `a + (-1)*b` but print as `a - b`;
with `MatrixSymbol`s they do not:

```python
A = MatrixSymbol('A', 2, 2)
B = MatrixSymbol('B', 2, 2)
print(A - A*B - B)    # (-1)*B + (-1)*A*B + A
pprint(A - A*B - B)   # -B + -A⋅B + A
latex(A - A*B - B)    # '-1 B + -1 A B + A'
```

## Scope

- The str, pretty and LaTeX printers' handling of matrix additions with
  negative terms.
- Tests.

**Out:**
- Changing how matrix expressions are stored.

## Design

- In all three printers, a matrix sum term with a negative coefficient
  prints as a subtraction: `A - A*B - B` prints as a difference
  (for example `-B - A*B + A` in str), never with `(-1)*` or `+ -`.

## Decisions

- Term order follows the printers' existing ordering.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | str, pretty and latex print matrix differences with minus signs, with tests | test | `swe-test bin/test <test files>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test bin/test <test files>` | exit 0 | before merge |
