---
name: supabase-cli
description: Use when working with a Supabase project from the command line — local dev stack (start/stop), schema migrations, db push/pull/diff/reset, seeding, linking to a remote project, generating types, or Edge Functions.
---

# Supabase CLI

## Install / update (Windows)

Installed via **Scoop** at `%USERPROFILE%\scoop\shims\supabase.exe` (on PATH).

```bash
supabase --version
scoop update supabase
```

Fresh install elsewhere: `scoop bucket add supabase https://github.com/supabase/scoop-bucket.git && scoop install supabase`.
Global `npm install -g supabase` is **not supported** by Supabase — use Scoop, Homebrew, or a
project dev-dependency (`npm i -D supabase` then `npx supabase ...`).

`supabase start` hangs or errors unless **Docker Desktop is running**.

## Migrations are the source of truth

Every schema change goes through a **migration file** in `supabase/migrations/`. Never edit the
remote database directly (SQL editor / Table Editor): it bypasses migration history and makes
`db push` fail. Local Dashboard changes are fine: capture them with `db diff`.

## Quick reference

| Command | What it does |
|---|---|
| `supabase login` | Auth with an access token |
| `supabase init` | Create `supabase/` config |
| `supabase start` | Start the local stack |
| `supabase stop` | Stop the local stack (`--no-backup` to discard data) |
| `supabase status` | Local stack URLs, keys, and ports |
| `supabase link` | Link to a remote project (interactive picker) |
| `supabase migration new <name>` | Create an empty timestamped migration file |
| `supabase migration up` | Apply pending migrations to the **local** db |
| `supabase migration list` | Applied/pending status, local and remote |
| `supabase migration repair --status applied\|reverted <ts>` | Fix the tracking table only (no SQL run) |
| `supabase db reset` | Wipe the local db, re-run all migrations, then `supabase/seed.sql`; never use it on a remote |
| `supabase db diff -f <name>` | Diff local schema changes into a new migration file |
| `supabase db pull` | Pull remote schema into a new migration file |
| `supabase db push` | Apply local migrations to the **remote** db |
| `supabase db push --include-seed` | Push migrations and seed the remote db |
| `supabase gen types typescript --local > types.ts` | TS types from the local schema |
| `supabase functions new/serve/deploy <name>` | Edge Functions lifecycle |
| `supabase secrets set/list/unset` | Manage remote project secrets |

Run `supabase <command> --help` for flags; don't guess.

## Team workflow

Commit migration files to git. Run `supabase db reset` before committing one, to test
that it applies, and after pulling a teammate's. Only ONE person runs `supabase db push`
at a time: migrations apply in timestamp order.

## Diagnosing sync errors

`db push` failing and suggesting `migration repair`? Local files and the remote
`supabase_migrations.schema_migrations` tracking table have diverged.

1. `supabase migration list` — see where they differ.
2. Made changes on the remote directly? `supabase db pull`, then commit the new migration file.
3. Tracking table wrong (schema already matches but history is off)?
   `supabase migration repair --status applied <ts>`, or
   `--status reverted <ts>` (not applied). Repair does not fix schema
   drift: `db pull` does.

## Tools

- `tools/new-migration.sh` — create a migration and print its path (bash).
