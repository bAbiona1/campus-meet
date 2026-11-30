# Vercel and Supabase deployment

Campus Meet keeps its Python solver, bundled network and existing HTML/CSS/JavaScript. Vercel runs the WSGI entrypoint in `app.py`; Supabase is private Postgres storage only. Guest cookies, invitations, membership and CSRF checks remain server-side. No Supabase Auth or browser database client is used.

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

The function is capped at 120 seconds. On 30 November 2026, a representative two-person saved calculation took 11.974 seconds locally and reproduced its stored destination, gathering time, objective and route times. Vercel's current Hobby maximum is 300 seconds; this local measurement is not a preview/cold-start benchmark.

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

Install the Vercel CLI from its official documentation and authenticate with `vercel login` (browser flow); no token needs to be pasted into chat. Inspect the personal `babiona1` account's project list before creating anything; link or create only the `campus-meet` project if it does not already exist. Add `CAMPUS_MEET_STORAGE=postgres` and the Supabase **Transaction pooler** `DATABASE_URL` to **Preview only** using the Vercel dashboard or CLI prompt; never put the value in source control or chat. Deploy with `vercel deploy` (not `--prod`). The root WSGI `app` routes API and existing static paths through the function; static files, docs and the network JSON are bundled. Do not set production variables or promote this deployment.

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
- The local Session-pooler URI passed format/project-reference checks and DNS resolution, but TCP connections to both ports `5432` and `6543` timed out from this machine. No database connection, schema query, migration or import succeeded. Use a network that permits the required Supabase database egress before continuing; do not switch connection types without verifying the tool requirements.
- Vercel currently lists two failed (`ERROR`) deployments for `deployment/vercel-supabase`; one is labeled `target=production`, though neither is ready. Confirm Vercel's Preview-only deployment/environment settings before triggering any further deployment. No working Preview URL exists.
- The user reports `CAMPUS_MEET_STORAGE=postgres` and the Transaction-pooler `DATABASE_URL` (port `6543`) are saved to Vercel **Preview only**; their presence/scope has not been independently inspected. Never configure Production or share the URI in chat. Do not redeploy until Preview-only targeting is confirmed. `.env.local` and `.vercel` are excluded from Git.
- After the database connection works and deployment targeting is confirmed, run the prepared migration, dry-run/import from the verified backup, then deploy and complete the HTTPS/browser persistence checks above.
