# Vercel and Supabase deployment

Campus Meet keeps its Python solver, bundled network and existing HTML/CSS/JavaScript. Vercel uses a minimal Flask framework entrypoint in `app.py` that delegates every request to the existing WSGI handler; Supabase is private Postgres storage only. Guest cookies, invitations, membership and CSRF checks remain server-side. No Supabase Auth or browser database client is used.

## Configuration

The default local backend is SQLite and needs no `.env` file. `.env.example` is a placeholder-only template; Python does not load it automatically.

```powershell
py -3 -m pip install -r requirements.txt
py -3 -B server.py
```

For the hosted backend configure these server-side environment variables in the Vercel **Preview** environment:

| Name | Value |
| --- | --- |
| `CAMPUS_MEET_STORAGE` | `postgres` |
| `DATABASE_URL` | Supabase **Transaction pooler** URI copied from Project → Connect, port `6543`, with the password percent-encoded if needed |

The backend enforces TLS, an 8-second connect/pool wait, at most four pooled connections per Python instance, and disables prepared statements for Supavisor transaction pooling. Do not expose `DATABASE_URL` using a `NEXT_PUBLIC_`/browser variable or put it in source control. The Vercel runtime supplies `VERCEL`; the application requires HTTPS cookies and validates writes against the incoming public Host/Origin. Invitation links already use `location.origin`, so no localhost origin is configured in the deployed client.

The function is capped at 120 seconds. On 30 November 2026, a representative two-person saved calculation took 11.974 seconds locally and reproduced its stored destination, gathering time, objective and route times. A three-participant Preview calculation returned HTTP 201 and three routes in 24.01 seconds client-observed through Vercel CLI, including CLI/protection overhead; this is not an isolated function duration. Vercel's current Hobby maximum is 300 seconds. `.vercelignore` excludes local credentials, SQLite databases/backups, tests and review output from CLI uploads; `vercel.json` still bundles the required static files, docs and mobility JSON.

Official references: [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python), [Vercel CLI preview deployment](https://vercel.com/docs/projects/deploy-from-cli), [Supabase Postgres connections](https://supabase.com/docs/guides/database/connecting-to-postgres).

## Create and import the database

Use the intended isolated Supabase project for preview data, not a production database. Inspect its existing schema before writing. The Vercel application must use the **Transaction pooler** URI on port `6543`. For one-off migration/import commands, Supabase recommends a direct connection or the **Session pooler** on port `5432`; copy the matching URI from the project's Connect dialog. Direct connections may require IPv6 reachability. These tools use the same bounded Psycopg pool, TLS and disabled prepared statements, but execute as one-off database transactions. Do not put the migration connection URI in Vercel's Preview settings.

This checkout is under OneDrive, so do not put a database URI in a workspace `.env` that could sync. Keep the migration configuration outside the repository, for example at `%LOCALAPPDATA%\CampusMeet\.env`; Python does not load it automatically. If that file does not exist, create it from `.env.example`, then set `CAMPUS_MEET_STORAGE=postgres` and enter the Direct/Session pooler URI on port `5432` locally. Do not overwrite an existing local config. Load it into the current PowerShell process without printing it:

```powershell
$localConfig = Join-Path $env:LOCALAPPDATA 'CampusMeet\.env'
if (-not (Test-Path -LiteralPath $localConfig)) {
    New-Item -ItemType Directory -Force (Split-Path $localConfig) | Out-Null
    Copy-Item .env.example $localConfig
}
$config = @{}
Get-Content $localConfig | ForEach-Object {
    if ($_ -match '^\s*([A-Z_]+)=(.*)$') { $config[$matches[1]] = $matches[2] }
}
$env:CAMPUS_MEET_STORAGE = $config['CAMPUS_MEET_STORAGE']
$env:DATABASE_URL = $config['DATABASE_URL']

py -3 -B tools/postgres_migrate.py
py -3 -B tools/import_sqlite_to_postgres.py --backup database\backups\<verified-backup-name>.sqlite --dry-run
py -3 -B tools/import_sqlite_to_postgres.py --backup database\backups\<verified-backup-name>.sqlite
```

The importer accepts only a named backup inside `database/backups/`; it refuses the active SQLite database. It verifies source integrity, schema version, all target table contents, keys and complete stored rows. It imports only into empty tables; an exact prior import is a no-op, while partial or incompatible target data stops without overwrite or deletion. The import is one transaction. Ownerless historical sessions remain ownerless. The importer prints row counts and a concise verification summary without printing guest credentials or names.

The migration creates the private `campus_meet` schema, enables RLS with no public policies, and revokes access from `PUBLIC`, `anon`, `authenticated`, and `service_role`. Keep `campus_meet` out of Supabase's exposed Data API schemas. The server connects as the database owner through its private environment variable; do not grant the browser roles access.

Guest and saved-session rows are preserved, but browser cookies are hostname-scoped and are not migrated to Vercel. Existing local guest histories remain stored with their original owners; a visitor arriving on the deployed hostname will need a new guest session. Do not recover ownership by matching display names. Ownerless legacy records remain ownerless and private.

## Vercel Preview

The linked Vercel CLI `68.0.0` is authenticated as `babiona1`; when it is not globally installed, `npx --yes vercel` runs it without adding a repository dependency. Confirm the linked project is `campus-meet`. The dashboard has `CAMPUS_MEET_STORAGE` and the Supabase **Transaction pooler** `DATABASE_URL` in **Preview only**; do not reveal or copy the value into source control or chat. Deploy explicitly with `npx --yes vercel deploy --environment preview` (never `--prod`) from `deployment/vercel-supabase`. The root WSGI `app` routes API and existing static paths through the function; static files, docs and the network JSON are bundled. Do not set production variables or promote this deployment.

After deployment, verify `/api/health`, guest creation and cookie flags, assets, invitation URL host, shared membership/reporting, Resume/progress persistence and permissions using isolated preview records. A successful CLI upload is not a substitute for checking the preview URL in a browser.

## Backup, rollback and local development

Before any import, make a consistent private SQLite copy with SQLite's backup API and keep it under ignored `database/backups/`:

```powershell
py -3 -B tools/backup_sqlite.py
```

Never copy a live DB file blindly or commit database files, backups, `.env`, or credentials. The migration/import never edits the SQLite source. A failed import rolls back as a transaction; a repeated identical import verifies and does nothing. Do not use database resets or destructive rollback scripts. For an incompatible target, stop and inspect it; preserve it and use a separate empty preview project. For a deployed regression, disable the preview deployment or point the preview environment back to its last verified database/configuration. Production promotion and production data migration require a separate authorization.

Local startup remains `py -3 -B server.py` with SQLite. To run locally against a pre-migrated Postgres test database, set `CAMPUS_MEET_STORAGE=postgres` and `DATABASE_URL`; startup does not create schema or import data automatically.

## Remaining manual steps

- Project discovery is complete: Supabase `campus-meet` was inspected read-only, and Vercel `campus-meet` is linked to `bAbiona1/campus-meet` with `main` as its production branch. The Supabase database is intended for Preview data only.
- The saved local Session-pooler configuration connected over TLS. Migration `001_initial` is verified (15 tables, RLS on all, Data API roles denied), and the verified backup imported transactionally. All 1,043 rows across 14 tables, including snapshots/progress and 14 ownerless sessions, passed exact comparison. A dry-run rerun reports `already_identical`. The active SQLite database and backup hashes are unchanged.
- The Vercel dashboard confirms `CAMPUS_MEET_STORAGE` and `DATABASE_URL` are configured **Preview only**; secret values were not opened. CLI `68.0.0` is authenticated as `babiona1`. The Preview URL above is `READY`; landing, health, JavaScript, map-data, Secure/HttpOnly guest-cookie persistence and one hosted calculation passed via authenticated `vercel curl`. The deployment is protected by Vercel Authentication. That CLI request added an Automation protection-bypass entry to the project; review and revoke it in **Project Settings → Deployment Protection** when no longer needed. Disposable Preview data from two test guests and one saved calculation remains.
- Remaining browser checks: create separate organiser and invitee guests; verify invitation URL uses the deployed host, acceptance, participant permissions, shared calculation and stage reporting; resume the saved meeting and check tracking/progress; confirm cross-guest access is denied. Keep the Supabase project isolated to Preview data. Do not push, merge or promote to Production as part of this deployment task. `.env.local` and `.vercel` remain ignored by Git.
