# A slugify helper and a slug CLI

- **Status:** approved
- **Date:** 2026-12-10

## Purpose

Turn post titles into URL slugs for the blog's file names.

## Scope

**In:**

- `src/slug.py` (new): `slugify(text: str) -> str` and a command-line entry point.
- `tests/test_slug.py` (new) and `tests/test_cli.py` (new): the checks below.

**Out:**

- Unicode transliteration.

## Design

`slugify` lowercases the text, turns each run of whitespace into one dash,
and drops every character other than a-z, 0-9 and dashes.
`python -m src.slug <words>` prints `slugify` of the words joined by spaces.

## Decisions

- Standard library only, because the blog has no dependencies.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | `slugify("Hello World")` returns `hello-world` | test | `pytest tests/test_slug.py::test_lowercases_and_dashes` | exit 0 | before merge |
| 2 | `slugify("Hi, there!")` returns `hi-there` | test | `pytest tests/test_slug.py::test_drops_punctuation` | exit 0 | before merge |
| 3 | `python -m src.slug A B` prints `a-b` | test | `pytest tests/test_cli.py::test_cli_prints_slug` | exit 0 | before merge |
