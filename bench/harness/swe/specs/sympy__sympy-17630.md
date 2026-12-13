# matrices: BlockMatrix with ZeroMatrix blocks can be multiplied more than once

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

With `a = MatrixSymbol("a", 2, 2)`, `z = ZeroMatrix(2, 2)` and
`b = BlockMatrix([[a, z], [z, z]])`, `block_collapse(b * b)` works but
`block_collapse(b * b * b)` and `b._blockmul(b)._blockmul(b)` raise
`AttributeError: 'Zero' object has no attribute 'cols'`, because the zero
blocks of `b._blockmul(b)` are the scalar `Zero`, not `ZeroMatrix`.

## Scope

- Block matrix multiplication and the block results it builds.
- Regression tests.

**Out:**
- Other block matrix operations, unless they share the same cause.

## Design

- Blocks of a block product are matrices: zero blocks are `ZeroMatrix` of
  the right shape, so repeated multiplication and `block_collapse` of longer
  products work and give the expected result.

## Decisions

- Fix the cause (scalar zero blocks), not only the attribute access.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | block_collapse(b * b * b) and repeated _blockmul return the right block matrix, with tests | test | `swe-test bin/test <test files>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test bin/test <test files>` | exit 0 | before merge |
