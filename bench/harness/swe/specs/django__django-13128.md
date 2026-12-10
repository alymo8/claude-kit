# expressions: temporal subtraction without ExpressionWrapper

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

Subtracting two `DateTimeField` expressions and adding a duration should work
without wrapping it in `ExpressionWrapper`. Today this query:

```python
class Experiment(models.Model):
    start = models.DateTimeField()
    end = models.DateTimeField()

Experiment.objects.annotate(
    delta=F('end') - F('start') + Value(datetime.timedelta(), output_field=DurationField())
)
```

raises `FieldError: Expression contains mixed types: DateTimeField,
DurationField. You must set output_field.`

## Scope

- Output-field resolution of combined expressions for temporal arithmetic.
- Regression tests.

**Out:**
- New expression classes in the public API, changes to non-temporal
  arithmetic.

## Design

- The difference of two values of the same temporal type (date, datetime,
  time) is a `DurationField`; combining that result with a duration then
  resolves without an explicit `output_field`.
- The resulting annotation returns correct `timedelta` values on the
  supported databases.

## Decisions

- Mixing types that have no defined result keeps raising the same
  `FieldError`.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | The query above works and returns correct durations, with regression tests | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
