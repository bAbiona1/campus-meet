# Sharing and fresh setup

Prepared 29 November 2026. Read [HANDOFF.md](../HANDOFF.md) first for current behaviour and pending work.

## Fresh clone (Windows PowerShell)

Use Git and Python 3.10 or newer. On Windows, clone into a short parent folder such as `C:\Projects` to avoid Git's default path-length limit. Repository access must be granted to your GitHub account before cloning this private repository.

```powershell
git clone https://github.com/bAbiona1/campus-meet.git
cd campus-meet
py -3 -m pip install -r requirements.txt
py -3 -B server.py
```

Open http://localhost:8000. Stop with Ctrl+C. On Linux/macOS, replace `py -3` with `python3` (install requirements in a virtual environment if your Python installation requires one). No frontend build, Node runtime, API key or application account is required. No hosting/deployment is performed by GitHub push.

`server.py` calls `store.initialize`: an absent database is created using `database/schema.sql` and `database/collaboration.sql`, then the retained public inventory in `data/network.json` is imported automatically. Do **not** add `--import-data`, copy another person's private database, or reset an existing database. This starter inventory contains mobility/schedule/source records, not guest identities, invitations, saved meetings or progress. Newly generated state is private/local and ignored by Git.

The server binds to loopback. Cloning lets each partner run a separate local application; it does not make the two machines share meetings/invitation links or a database. Guest access remains browser-bound. Keep any local database/backup separate and private.

## Included and excluded files

- Runtime: all four root Python modules, both SQL files, `data/network.json`, full `static/` images/local map context/bundled Leaflet and Figtree font embedded in CSS, credits/licences, and `requirements.txt`.
- Development: `tests/`, `tools/`, documentation, handoff and Copilot rules. `output/review/sources/` retains public OSM/university/pedestrian-service evidence used by the current builder and tests; `expanded-network.json` and `network-before-location-expansion.json` are mobility-only fixtures. The reviewed `usability-20261129/fixture.json` is an explicit fixed test scenario with no saved-session identity, authentication data or reported progress; it is never imported into a new database by startup.
- Excluded **without deleting local files**: working SQLite files/sidecars, backups, tile cache, review logs/screenshots/mutation helpers, old UI exports, prototypes, credentials, environments/caches and archives. Local evidence references in older documentation may therefore not resolve in a clone; recorded results remain in `docs/TESTS.md` and HANDOFF, not newly revalidated results.
- Full upstream GTFS archives are not required for startup: the extracted schedules/calendars are in `data/network.json`. A deliberate full source rebuild still needs the builder's explicitly supplied upstream OSM/GTFS files; do not run builder/import tools merely to start or continue UI work.

## Checks

The sharing pass verifies only disposable fresh initialisation, empty private tables, inventory equality and HTTP startup/assets. It does not rerun routing or browser regressions, nor validate future edits. See HANDOFF for recorded previous results and focused test commands. Browser test runners still contain machine-specific Playwright/Chrome paths; configure those explicitly on another machine before browser checks.

Never commit a working database, guest cookie, invitation link/token or private review artifact. `.gitignore` is protection for new untracked files, not a secret scanner. Inspect staged content before every commit. Do not reset/reseed, force-push, change algorithms/data or perform deployment as part of partner handoff.

## Actual minimal setup verification — 29 November 2026

Passed from the staged file export in a short disposable OS temporary directory: isolated requirements installation; automatic database creation and HTTP health; anonymous guest state; all 15 static files served with exact content; inventory equality (53 nodes, 132 edges, 727 trips plus services/sources/metadata); SQL integrity `ok`; eight private state tables empty. Working app/data files and private database/backups remained hash-identical, with database size/mtime unchanged. No routing/browser suites were rerun.

The first export failed before startup because its nested Windows path was too long. Retrying with a shorter temporary path resolved checkout. A SQLite inspection handle in the one-off check helper delayed scratch cleanup after successful assertions; its process exited and the disposable directory was removed separately. No application fix or working-database operation was needed. Existing recorded SQLite ResourceWarnings are still documented in HANDOFF and were not investigated by this setup check.
