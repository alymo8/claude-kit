# A slugify helper

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

Turn post titles into URL slugs for the blog's file names.

## Scope

**In:**

- `src/slug.py`: `slugify(text: str) -> str`.
- `tests/test_slug.py`: the checks below.

**Out:**

- Unicode transliteration.

## Design

`slugify` lowercases the text, turns each run of whitespace into one dash,
and drops every character other than a-z, 0-9 and dashes.

## Decisions

- Standard library only, because the blog has no dependencies.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | `slugify("Hello World")` returns `hello-world` | test | `pytest tests/test_slug.py::test_lowercases_and_dashes` | exit 0 | before merge |
| 2 | `slugify("Hi, there!")` returns `hi-there` | test | `pytest tests/test_slug.py::test_drops_punctuation` | exit 0 | before merge |
