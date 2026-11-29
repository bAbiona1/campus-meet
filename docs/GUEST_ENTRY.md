> Shared membership now authorises reads/own tracking for explicitly joined meetings; ordinary records remain owner-only. See [COLLABORATION.md](COLLABORATION.md).

# Guest entry — 29 November 2026

The approved landing and name form wrap the existing Plan/Meet/Track app. Five locally bundled Commons photographs retain their source/licence credits in the landing disclosure and `static/assets/entry/photo-credits.json`. The decorative SVG uses retained OSM context only, with partial coverage and attribution. It makes no route claim and requests no tiles. The working planner map/provider is unchanged.

Guest creation sets a random 256-bit opaque `campus_guest` cookie: HttpOnly, SameSite=Lax, Path=/, fixed 30-day lifetime. SQLite stores only its SHA-256 hash, random guest ID and display name. Expiry is checked server-side and never deletes meetings. Names are editable labels, not identities. Separate browser profiles/private contexts have separate histories, including identical names. There is no account recovery, cross-device access or authenticated participant identity.

`GET /api/guest` resolves the current guest and supplies its in-memory CSRF value. `POST /api/guest` creates a guest from `{name}`; creation requires the same Origin. Every subsequent write requires same Origin plus `X-CSRF-Token`. Meeting list/read/progress/delete and any session subresource are scoped to the server-resolved cookie owner. Body-supplied identity is ignored. Export/recalculate subresource endpoints do not exist and cannot bypass ownership; the UI recalculates by creating another owned meeting, preserving the prior snapshot. Old private handover notes are no longer HTTP-served.

Fresh guest setup/new meeting starts one editable named participant, blank start and existing current-time defaults. Guest-scoped localStorage retains participant count/names/settings and unapplied availability edits on refresh/navigation. No auth token is stored there. Resume is explicit and preserves saved participant names. A session expiry starts a separate guest without claiming prior history.

The additive migration creates `guest_sessions`, adds nullable `sessions.owner_guest_id` and its index, using SQLite's backup API first. It does not import/reset inventory. Fourteen existing meetings and nine progress records were preserved byte-for-byte in their original fields; all remain ownerless and unavailable to new guests. They must never be automatically assigned to the first visitor. Backups and the working DB contain private data and must stay outside public static hosting. The exact backup is recorded in `output/review/guest-entry-20261129/migration.json`.

## Verification

11 focused backend guest/security tests passed on disposable databases (55.585 s), including same-name isolation, foreign read/write/delete/tracking/export denial, spoofed body identity, CSRF/Origin, expiry, server restart, Secure cookie mode, legacy isolation and idempotent backed-up migration. Python 3.15 reported SQLite connection ResourceWarnings inherited from existing connection usage; assertions passed. Desktop (1440×1000) and mobile (390×844) checks passed for local entry assets, hover/reduced motion, validation/Enter, draft refresh/navigation, explicit Resume names, new plans, separate guests, expiry re-entry and safe text. Visual follow-up verified final header/map rendering. Two existing HTTP smoke checks also passed with authenticated fixtures (static/API rejection and unchanged saved transit snapshot). An initial module-style invocation had an import-path error; direct-file invocation passed. Python AST and JavaScript syntax checks passed. No unrelated solver/routing suite or production calculation was run. Solver, network JSON, source context and all inventory DB tables match the pre-entry versions.

Focused checks:

```powershell
py -3 -B tests/test_guest_sessions.py
py -3 -B tests/guest_entry_check.py
```

Browser checks need existing Playwright/Chrome test tooling (no new app dependency); `NODE_PATH`/Chrome defaults in the runner reflect this Windows workspace. HTTP test fixtures now establish a guest and send its cookie/CSRF value; routing assertions are unchanged.

## Restart and deployment

Stop the old process with Ctrl+C, run `py -3 -B server.py` in this **Copilot Miniproject/campus-meet** folder, then hard-refresh. Do not import, reseed or delete the DB. Until restarted, an already-running old process still runs its old code.

For a later deployment, use HTTPS and `--secure-cookies` behind the HTTPS reverse proxy, preserving the public Host/Origin; direct localhost HTTP intentionally omits Secure. Keep a persistent writable private SQLite location and backups across restarts, restrict direct backend access, and keep DB/backup files out of public hosting. Use a consistent hostname: localhost and 127.0.0.1 have separate browser cookies. Deployment was not performed.
