# admin: related list filters respect the related model's ordering

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

`RelatedFieldListFilter` ignores the ordering in the related model's
`Meta.ordering`: its ordering is an empty tuple unless the related model's
`ModelAdmin` defines one. `RelatedOnlyFieldListFilter` does not order the
related objects at all, even when the related model's `ModelAdmin` defines an
ordering, because it calls `field.get_choices` without the `ordering` argument.

## Scope

- The admin list filters for related fields, and whatever helper they use to
  list choices.
- Regression tests for both filters.

**Out:**
- Other admin filters and changes to the admin's public API.

## Design

- `RelatedFieldListFilter`: use the related model admin's ordering when it has
  one, otherwise fall back to the related model's `Meta.ordering`.
- `RelatedOnlyFieldListFilter`: order its choices the same way (related model
  admin's ordering, else `Meta.ordering`).

## Decisions

- Behaviour when an explicit ordering is defined on the related `ModelAdmin`
  stays as it is today for `RelatedFieldListFilter`.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | Both filters list related objects in the expected order, with regression tests | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
