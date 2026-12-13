# autodoc: inherited-members documents inherited attributes

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

With `:inherited-members:`, autodoc does not document inherited attributes
(data members) with their docstrings: it looks up the cached attribute
docstring with the key (namespace, attrname) and never checks the base
classes' namespaces.

## Scope

- autodoc's lookup of attribute docstrings (comment docstrings collected by
  the analyzer) for class members.
- Regression tests.

**Out:**
- Changes to how methods are documented.

## Design

- When documenting a class with inherited members, an attribute defined and
  documented (by a `#:` comment or a docstring after it) in a base class is
  listed with that documentation, as it is in the base class itself.

## Decisions

- Documentation on the class itself wins over a base class's.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | Inherited documented attributes appear with their docs under inherited-members, with tests | test | `swe-test pytest <test files>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test pytest <test files>` | exit 0 | before merge |
