# C++ domain: support user-defined literals

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

The C++ domain cannot parse user-defined literals:

```cpp
namespace units::si {
inline constexpr auto planck_constant = 6.62607015e-34q_J * 1q_s;
}
```

fails with `WARNING: Invalid definition: Expected end of definition. [error
at 58]`.

## Scope

- Sphinx's C++ domain parser, its AST for literals, and rendering and ID
  generation for the new literal kind.
- Tests.

**Out:**
- The C domain.

## Design

- Number, string and character literals followed by a ud-suffix (an
  identifier, as in `1q_s`, `6.62607015e-34q_J`, `"abc"_s`, `'c'_c`) parse as
  user-defined literals in expressions, render back as written, and get
  stable IDs.

## Decisions

- Parsing of literals without a suffix is unchanged.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | Declarations with user-defined literals parse and render, with tests | test | `swe-test pytest <test files>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test pytest <test files>` | exit 0 | before merge |
