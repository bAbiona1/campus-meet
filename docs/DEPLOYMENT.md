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

Use an isolated Supabase project for preview data, not a production database. After setting the two variables in a local PowerShell session to that isolated database:

```powershell
$env:CAMPUS_MEET_STORAGE = 'postgres'
$env:DATABASE_URL = '<server-side Supabase transaction-pooler URI>'

py -3 -B tools/postgres_migrate.py
py -3 -B tools/import_sqlite_to_postgres.py --backup database\backups\<verified-backup-name>.sqlite --dry-run
py -3 -B tools/import_sqlite_to_postgres.py --backup database\backups\<verified-backup-name>.sqlite
```

The importer accepts only a named backup inside `database/backups/`; it refuses the active SQLite database. It verifies source integrity, schema version, all target table contents, keys and complete stored rows. It imports only into empty tables; an exact prior import is a no-op, while partial or incompatible target data stops without overwrite or deletion. The import is one transaction. Ownerless historical sessions remain ownerless. The importer prints row counts and a concise verification summary without printing guest credentials or names.

The migration creates the private `campus_meet` schema, enables RLS with no public policies, and revokes access from `PUBLIC`, `anon`, `authenticated`, and `service_role`. Keep `campus_meet` out of Supabase's exposed Data API schemas. The server connects as the database owner through its private environment variable; do not grant the browser roles access.

Guest and saved-session rows are preserved, but browser cookies are hostname-scoped and are not migrated to Vercel. Existing local guest histories remain stored with their original owners; a visitor arriving on the deployed hostname will need a new guest session. Do not recover ownership by matching display names. Ownerless legacy records remain ownerless and private.

## Vercel Preview

Install the Vercel CLI from its official documentation and authenticate with `vercel login` (browser flow); no token needs to be pasted into chat. Link this checkout with `vercel link`, then add the two variables to **Preview only** with `vercel env add CAMPUS_MEET_STORAGE preview` and `vercel env add DATABASE_URL preview`; enter values only in the local CLI prompt. Deploy with `vercel deploy` (not `--prod`). The root WSGI `app` routes API and existing static paths through the function; static files, docs and the network JSON are bundled. Do not set production variables or promote this deployment.

After deployment, verify `/api/health`, guest creation and cookie flags, assets, invitation URL host, shared membership/reporting, Resume/progress persistence and permissions using isolated preview records. A successful CLI upload is not a substitute for checking the preview URL in a browser.

## Backup, rollback and local development

Before any import, make a consistent private SQLite copy with SQLite's backup API and keep it under ignored `database/backups/`:

```powershell
py -3 -B tools/backup_sqlite.py
```

Never copy a live DB file blindly or commit database files, backups, `.env`, or credentials. The migration/import never edits the SQLite source. A failed import rolls back as a transaction; a repeated identical import verifies and does nothing. Do not use database resets or destructive rollback scripts. For an incompatible target, stop and inspect it; preserve it and use a separate empty preview project. For a deployed regression, disable the preview deployment or point the preview environment back to its last verified database/configuration. Production promotion and production data migration require a separate authorization.

Local startup remains `py -3 -B server.py` with SQLite. To run locally against a pre-migrated Postgres test database, set `CAMPUS_MEET_STORAGE=postgres` and `DATABASE_URL`; startup does not create schema or import data automatically.

## Remaining manual steps

- Authenticate to Supabase and Vercel in their official browser/CLI flows.
- Create/select an isolated Supabase preview project and Vercel project; configure Preview-only server variables.
- Run schema migration and backup import against that isolated database.
- Deploy the Vercel preview and complete the HTTPS/browser persistence checks above.
