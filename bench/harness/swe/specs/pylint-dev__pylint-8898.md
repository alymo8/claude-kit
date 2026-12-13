# config: regular expression options accept commas

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

Options that take a comma-separated list of regular expressions, such as
`bad-names-rgxs`, split on every comma, so a regex with a comma is mangled.

```ini
[tool.pylint.basic]
bad-name-rgxs = "(foo{1,3})"
```

makes pylint crash at start-up with `re.error: missing ), unterminated
subpattern at position 0`. Any valid regular expression should be
expressible in these options.

## Scope

- The transformer pylint uses for regular-expression list options, and the
  options that use it.
- Tests.

**Out:**
- Options that take a single regular expression.

## Design

- Commas inside a quantifier such as `{1,3}` do not split the value, so
  `"(foo{1,3})"` is one pattern; commas elsewhere still separate patterns.

## Decisions

- No new escape syntax is needed for the case above.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | bad-names-rgxs accepts the reported value as one pattern, with tests | test | `swe-test pytest <test files>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test pytest <test files>` | exit 0 | before merge |
