# migrations: propagate db_collation of a primary key to foreign keys on MySQL

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

When a primary key has `db_collation` and other models reference it with a
`ForeignKey` or `OneToOneField`, the migration that alters the primary key on
MySQL modifies the referencing columns without the collation:

```sql
ALTER TABLE `b_manage_account` MODIFY `id` varchar(22) COLLATE `utf8_bin`;
ALTER TABLE `b_manage_address` MODIFY `account_id` varchar(22) NOT NULL;
ALTER TABLE `b_manage_address` ADD CONSTRAINT ... FOREIGN KEY (`account_id`) REFERENCES `b_manage_account` (`id`);
```

The `ADD CONSTRAINT` then fails because the foreign key column's collation
does not match the primary key's. The referencing columns must get the same
`COLLATE` clause.

## Scope

- The schema editor's handling of related columns when a primary key (or
  other referenced field) with a collation is altered, and the column
  definition of foreign key fields.
- Tests.

**Out:**
- Collation support on backends that do not have it.

## Design

- Foreign key columns take the collation of the field they reference,
  including when the referenced field is altered, so the constraint can be
  added.

## Decisions

- Explicit collation on the foreign key field itself is not introduced.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | Foreign key columns get the referenced field's collation in generated SQL, with tests | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test ./tests/runtests.py --settings=test_sqlite --parallel 1 <test apps>` | exit 0 | before merge |
