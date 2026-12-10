# autodoc: document methods decorated with classmethod and property

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

Since Python 3.9 a class method can wrap a property:

```python
class A:
    @classmethod
    @property
    def f(cls):
        """Some class property."""
        return "property"
```

autodoc does not document such members (plain `@property` members are fine):
`A.f` evaluates to the returned value, so autodoc cannot see the property or
its docstring.

## Scope

- autodoc's detection and documentation of properties, and the inspection
  helpers it uses.
- Tests.

**Out:**
- Python versions before 3.9 gaining the feature.

## Design

- A class property (`@classmethod` over `@property`) is documented like a
  property, with its docstring and type annotation, both via automatic
  member discovery and via an explicit `autoproperty`, and marked as a class
  method in the output.

## Decisions

- Documentation of plain `@property` members is unchanged.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | Class properties are documented with their docstrings, with tests | test | `swe-test pytest <test files>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test pytest <test files>` | exit 0 | before merge |
