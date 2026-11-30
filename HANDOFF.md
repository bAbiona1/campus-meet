# Campus Meet — continuation handoff

> **Supabase import — 30 November 2026:** the saved private Session-pooler configuration connected over TLS to the intended `campus-meet` Supabase project on port `5432`. Migration `001_initial` is applied and verified: 15 tables, RLS enabled on all 15, and `anon`, `authenticated`, and `service_role` have no `USAGE` on the private schema. The named preservation backup `database/backups/campus-before-vercel-supabase-20261130T141328383Z.sqlite` imported transactionally: all 14 data tables and 1,043 rows were compared exactly, including 22 saved sessions (14 ownerless), 27 progress events, collaboration records, route snapshots and saved progress. A dry-run rerun reports `already_identical`. The active SQLite database and backup still match their original SHA-256 hashes; `.env.local` remains ignored. Twelve focused Postgres/import/WSGI tests passed; existing SQLite `ResourceWarning`s were emitted. The one-off scripts still emit a Psycopg pool-finalizer `PythonFinalizationError` at interpreter shutdown despite exit code 0.
>
> **Vercel Preview — 30 November 2026:** `vercel.json` selects the Flask preset; `app.py` exposes a thin Flask WSGI bridge to the existing request handler. The Preview deployment `https://campus-meet-8ddravfoo-babiona1s-projects.vercel.app` is `READY`, with Vercel Authentication protection enabled. The remote build installed dependencies from `requirements.txt`. Live checks passed for `/`, `/api/health`, `/app.js`, and `/assets/buildings.geojson`. Guest creation returned HTTP 201 with a Secure/HttpOnly cookie, and a later request resolved the same guest. A three-participant route calculation returned HTTP 201, feasible, with three routes to `c_path`; client-observed round trip was 24.01 seconds including Vercel CLI/protection overhead, not an isolated solver duration. Two disposable guests and one saved calculation remain in the Preview database. `vercel curl` added an Automation protection-bypass entry to the project; review/revoke it in Vercel after testing. Invitation acceptance, participant permissions, shared calculation/reporting, Resume/progress and cross-guest denial remain unverified. No push, merge or Production promotion occurred.

> **Prior Preview project and failed-connection snapshot — superseded by status above (30 November 2026):** the Supabase dashboard opens the intended `campus-meet` project (`manopxusqrsozgyufixr`); the earlier read-only inspection found no `public` tables/views or `campus_meet` schema. The user intends this database for Preview only. Vercel CLI was authenticated as `babiona1`; the `campus-meet` project is linked to `bAbiona1/campus-meet`, with configured production branch `main`. At that time the local Session-pooler URI passed format/project-reference checks, but TCP timed out on both pooler ports, so no Postgres session or migration/import ran. The earlier Vercel list showed two `ERROR` deployments for `deployment/vercel-supabase`, one labelled `target=production`. `.env.local` and `.vercel` remain ignored; `.env.example` remains trackable.

> **Deployment preparation — 30 November 2026:** work is now on `deployment/vercel-supabase`. Vercel WSGI and private Supabase Postgres support, a versioned schema, a safe backup importer, and deployment instructions are implemented on this branch. Before changes, a consistent ignored SQLite backup passed `integrity_check=ok`; it contains 22 saved sessions (14 ownerless), 27 progress events, three guest sessions and three shared meetings. Its 14 tables/1,043 rows and foreign keys were verified for import. Focused collaboration (18), guest/security (11), meeting metadata (4), transit tracking (3), and new storage/WSGI (5) tests passed; the representative two-person calculation matched its saved snapshot in 11.974 s. Existing SQLite ResourceWarnings remain. At that preparation snapshot, no Postgres target import or preview deployment had occurred because projects/credentials and their CLIs were unavailable; the later account/project state is recorded above. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). This dated addendum supersedes the older statements below that deployment preparation remains unstarted; all other historical counts remain time-specific.

> **Earlier deployment account-access snapshot — 30 November 2026, 15:49 Europe/Paris (superseded by the Preview project setup above):** the deployment branch was at `83e7591`. The verified backup `database/backups/campus-before-vercel-supabase-20261130T141328383Z.sqlite` was present and untouched. At that initial check, the integrated dashboard pages required sign-in; Supabase access was verified later, while Vercel CLI/project access was still unavailable. No database or Vercel project had been modified, and no migration/import or preview deployment had been attempted. Current Supabase guidance distinguishes serverless Transaction pooler (`6543`) from one-off migration connections (Direct or Session pooler, `5432`); see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). Do not send passwords, tokens or full connection strings in chat.

> **Supabase target inspection — 30 November 2026:** user confirmed the Europe project is `campus-meet` (`manopxusqrsozgyufixr`) and intends it for this deployment. The authenticated Supabase dashboard opened that project under the `bAbiona1` account; its Table Editor showed no tables or views in `public`, and the schema selector showed no `campus_meet` schema. The dashboard labels the project's default branch `main PRODUCTION`; for this task it is to be used only as the isolated Vercel **Preview** database, with no production Vercel environment configured. Region was user-reported, not independently read from settings. No schema or data was changed. The user reports being signed into the `babiona1` personal Hobby Vercel account, but the Vercel CLI/project list is not yet available in this shell.

Prepared **29 November 2026, Europe/Paris**, for continuation on **30 November 2026** from another Codex/ChatGPT account.

**Tonight was documentation only.** No application changes, test runs, database initialisation/migration, repository creation/push or deployment were performed for this handoff. Tomorrow's invitation/participant UI refinements below remain **PENDING**.

## GitHub sharing update — 29 November 2026

This later, explicitly authorised preparation supersedes the earlier "no repository tonight" restriction **only for private GitHub sharing**. Pending UI work remains pending; no application behaviour, mobility inventory, saved records, migration, Supabase or deployment is part of this pass. The folder previously had no Git history. Existing Git author identity is retained; the authenticated GitHub account is `bAbiona1`.

Fresh-clone commands (Git and Python 3.10+ required; private repository access must first be granted):

```powershell
git clone https://github.com/bAbiona1/campus-meet.git
cd campus-meet
py -3 -m pip install -r requirements.txt
py -3 -B server.py
```

Open **http://localhost:8000**; stop with Ctrl+C. Linux/macOS: use `python3` instead of `py -3`, with a virtual environment if required. First startup automatically creates a **new local** `database/campus.db` from the two tracked SQL schemas and `data/network.json`, including collaboration tables. No `--import-data` or working database copy is needed. There is no frontend build. Clone/startup is not deployment or shared hosting.

The working database/backups remain private local files, excluded with sidecars, credentials and generated output. Public source evidence and the explicitly reviewed fixed test fixtures remain tracked because existing builders/tests need them. Other review artifacts and old UI exports remain local, so some historical evidence links below are intentionally unavailable in the clone. See [docs/SHARING.md](docs/SHARING.md) for the tracked fixture policy, offline/runtime limits and setup check. Figtree is embedded in CSS; runtime photographs, map context, Leaflet and attribution are included. Full upstream GTFS archives are unnecessary for fresh startup; rebuilding from raw upstream feeds remains a separate task.

Sharing-pass verification on **29 November 2026**: staged fresh export installed `requirements.txt` into isolated temporary Python dependencies; normal server startup automatically created a disposable database; HTTP health, anonymous guest state and all 15 static files passed. SQL integrity was `ok`; all 53 nodes, 132 edges, 727 trips, services, sources and metadata matched bundled JSON; all eight guest/session/progress/collaboration tables were empty. No full routing/browser suites were rerun. First export hit Windows' long-path limit and was retried under the short OS temporary path. A check-helper SQLite inspection handle delayed scratch cleanup after successful checks; the helper process exited and that disposable directory was removed separately. Application runtime/data files and working DB/backups were verified unchanged by hashes (database size/mtime also unchanged).

Clone into a short parent folder on Windows (for example `C:\Projects`) to avoid Git's default path-length limit. Historical test-tool paths still need local Playwright/Chrome configuration; this is distinct from runtime setup. No partner has been added; their GitHub username is still needed. Private repository creation/push is the final step after content review. The branch/commit/push result is recorded in Git and reported to the user. Treat dated pre-Git statements below as historical evidence, not the current repository status.

## 1. Correct project and authority

Current working project:

`C:\Users\bolua\OneDrive\Desktop\ABIONA Master 2 IOT\Mobilities in smart cities\Canalda\Copilot Miniproject\campus-meet`

Work in this **Copilot** copy, not the earlier project under `MiniProjects TP/New Miniproject refinement or final/campus-meet`. After locating this folder, use repository-relative paths throughout.

Read this file, `.github/copilot-instructions.md`, and the current environment's AGENTS/RTK instructions before editing. In the present environment, agent shell commands must be prefixed with `rtk`; RTK is not an application dependency. Current user instructions override older scope restrictions: collaboration/invitations were subsequently authorised and implemented, while hosting/accounts/deployment remain future work.

Current code and dated verification are authoritative. Useful references:

- `docs/COLLABORATION.md`: current shared planning, permissions, reporting and API.
- `output/review/collaboration-20261129/verification.json`: latest consolidated results and migration evidence.
- `docs/TESTS.md`: dated verification history; older results do not automatically cover later edits.
- `docs/HANDOVER.md`: architecture, coursework evidence and mobility details, with successive update notes.
- `docs/DATA.md`, `docs/LOCATIONS.md`, `docs/ATTRIBUTION.md`, `docs/REPORT.md`: data policy, physical identities, licences and coursework interpretation.

**Documentation inconsistencies to recognise, not app fixes performed tonight:** older HANDOVER sections describe invitations as future work or say grouped completion is unavailable; these are superseded. Genuine stage reporting now exists. `docs/COLLABORATION.md` still says three final state checks, whereas the latest verification JSON and state log contain **four**. Use the later evidence.

## 2. Purpose and architecture

Campus Meet is a coursework application for finding a feasible common meeting place for people travelling by walking, bus and train around **Building C, Montbéliard campus, Montbéliard and Belfort together**. It provides individual routes, coordinated departure choices and manual progress reporting. It is not GPS tracking, live vehicle tracking, a booking system or a live disruption feed.

Runtime stack: Python 3.10+ standard library, SQLite, plain JavaScript/HTML/CSS, bundled Leaflet and Figtree typography. Windows commonly needs the `tzdata` package. No frontend build/framework or Node dependency is required to run the application. Playwright/Chrome are optional test tooling.

| Path | Responsibility |
| --- | --- |
| `server.py` | Threaded HTTP server, guest cookie/CSRF/Origin checks, API routing, saved result reads/writes, stage-report transaction, static/docs serving and map tile cache. Defaults to `127.0.0.1:8000`. |
| `store.py` | SQLite connection, inventory validation/load/import, initialisation and backed-up additive migrations. |
| `database/schema.sql` | Base inventory, guest, saved-session and original progress-event tables. |
| `database/collaboration.sql` | Additive shared-draft/member/invitation/publication tables and stage coverage/idempotency receipts. |
| `collaboration.py` | Membership and organiser checks, personal/options validation, draft versions/revisions, invitations, explicit publication, authoritative stage grouping and compact state. |
| `solver.py` | Required repeated matrix closure, calendar-aware multimodal routes, objectives/feasibility, departure suggestions and report-based forecasts. |
| `data/network.json` | Retained mobility inventory, calendars, instructions, costs, source records and evidence. Current documented inventory: 53 nodes, 132 directed walking/access edges, 19 public origins, 11 default meeting candidates plus optional Room 212. |
| `static/index.html` | Landing/name/join screens; shared controls; existing Plan/Meet/Track, sidebar, popovers and footer. |
| `static/app.js` | Existing frontend state/rendering, participant editors, map, saved plans and schedules; collaboration functions near the end. No separate role dashboards. |
| `static/style.css` | Existing design and responsive components, including participant/itinerary cards, sidebar, popovers and scrolling. |
| `static/vendor/`, `static/assets/` | Leaflet, local vector context/buildings and locally bundled entry photographs/map with credits. |
| `tools/` | Existing reproducible inventory builder/correction pipeline; not needed for UI work. |
| `tests/`, `output/review/` | Focused checks, retained fixtures, source responses, screenshots, logs and verification records. Some tests/builders require files in `output/review`; do not discard it wholesale. |
| `database/campus.db`, `database/backups/` | Private working inventory **and** saved meetings/guest/progress state, plus preservation backups. Never disposable fixtures. |

The planner map uses stored geometry/context and optional on-demand OSM raster tiles through `/tiles/{z}/{x}/{y}.png`. Wheel zoom, dragging, buttons and supported touch zoom are enabled. Do not change providers or invent geometry for UI refinements. Decorative guest-entry mapping is local and separate from the interactive planner.

## 3. Planning rules and invariants to preserve

- **Earliest gathering is the default** for new plans/omitted objectives: minimise the latest individual arrival at an eligible destination. Explicit **minimax** instead minimises the longest individual journey duration; unequal departure times can produce a later gathering. Current score ties use destination ID. Do not replace either with a sum objective.
- Each journey must finish by the earlier of **earliest departure + horizon** and **availability end**. Walking, access, waiting, boarding preparation and rides all count. Exact-boundary arrival is accepted. Required meeting duration is checked separately: gathering time + duration must fit everyone's availability.
- Preserve full repeated **X→Y→Z matrix passes until a complete pass makes no improvement**, ordered route reconstruction, distances and concatenated instructions. Do not substitute another solver, a library route search or a single pass. Dated transit event graphs use the same closure; the walking inspector is not the entire multimodal calculation.
- External pedestrian services supplied/validated direct connections during earlier data work; they do not replace meeting optimisation. No source/graph reinvestigation is needed for the pending UI work.
- Outdoor walking follows retained geometry with the documented **1.3 m/s** model. Keep unknown distance/geometry unknown, directions and alternatives intact, and source identities/instructions attached.
- Minor unmapped access uses one disclosed **60-second allowance per complete walking transfer**, not per intermediate node. Fully mapped walks need none. Boarding preparation subtracts an already-paid shared allowance; larger selected margins replace the relevant default preparation rather than stacking it. Keep real walking/access, boarding and idle waiting distinct.
- Complete outbound indoor estimates: **Room 212 → Building C outside: 90 s**; **Amphi B (building 15) → outside: 60 s**; **Grand Amphithéâtre François Vion-Delphin (building 13 beside MéMO), upper → outside: 60 s, ground → outside: 30 s**. These are user estimates/observations, not surveyed geometry. Do not infer reverse durations or add stairs/exit costs again. The Grand amphitheatre is separate from Building C, not “Amphi C”.
- Room 212 is optional, initially unchecked, and selecting it confirms the classroom is free. No automatic availability/booking claim. Preserve permitted transport, dates/service exceptions, access controls and candidate flags.
- Original and Leave later journeys stay separate. Suggestions include walking and scheduled transit, including leaving later for the **same original service**. Meeting place/time and original result stay fixed; never shift a transit itinerary by arbitrary subtraction or invent a service.
- Retain source-backed physical identities. In particular, CROUS building, courtyard approach and old bus-road reference are distinct; public entrances, passenger platforms and timetable boarding references are not interchangeable.

During targeted UI work, leave `solver.py`, inventory/builder/source files, calendars, coordinates, costs, candidate flags and stored route snapshots unchanged. Preserve all existing permissions, versions, stage boundaries and reporting semantics.

## 4. Implemented functionality — current, not proposals

### Entry, guests and ordinary plans

The approved landing has five credited local photographs, CSS animation/reduced-motion behaviour and guest-name entry. Fresh plans start one editable participant with the guest display name, a blank start and current-time defaults. Names are required display labels; duplicates are supported. Apply validates name/start/availability and closes a valid participant editor without calculating a meeting. Overnight dates and Cancel behaviour are retained.

A random opaque HttpOnly cookie identifies a server-side guest; its hash is stored, with a fixed 30-day lifetime. SameSite and local/HTTPS Secure handling, Origin checks and CSRF protection are implemented. Histories are owner-scoped; ownerless historical rows remain private. Guest identity is **not** a display name, avatar or participant index.

Ordinary non-invited planning still works. Feasible results save automatically. Optional meeting names are request metadata and title Saved/Meet/Track, with destination fallback for unnamed/legacy meetings. Explicit Resume retains original snapshots/progress. Recalculation creates a new result; New meeting does not erase an earlier meeting or require finishing its tracking. Failure/retry states and view-aware map inspection were previously stabilised.

### Collaborative planning and permissions

Current flow: **create/save shared draft → copy invitation → explicit acceptance → each person saves personal details → organiser calculates → everyone reviews → each person tracks their own journey**.

- The creator occupies organiser slot 0; other slots remain unassigned until accepted. Sharing a loaded result creates a separate draft after explicit confirmation; it does not attach guessed historical memberships.
- The organiser controls meeting options, roster/invitations, explicit calculation/recalculation and shared deletion; they edit/report only their own personal slot in a collaborative meeting.
- Invitees edit only their assigned name/start/availability/modes; they can view joined meeting journeys/shared progress. Server checks deny editing/reporting another slot, changing shared options or accessing unrelated organiser history.
- Invitations are cryptographically random, participant-specific, hashed in storage and valid for seven days. Replace revokes the previous link; unclaimed links can be revoked. GET previews never consume an invitation. Explicit POST acceptance binds the existing/new guest. One guest occupies at most one slot per meeting; claimed slots cannot be silently reassigned.
- States are **Invited / Details needed / Ready**. Ready means valid personal details were saved, not that a transport journey is feasible or the person is online. Saving a shared draft does not calculate routes. Invitee start/availability are not required from the organiser to issue an invitation.
- Pre-start changes retain the published result but make it stale; starting that result is blocked until the organiser explicitly recalculates. The first actual tracking start locks planning for everyone. Different requirements then need a separate new plan.
- Shared version/revision checks protect edits, calculations and starts from races. Unsaved fields are retained on conflict for review/retry.

### Stages, legacy tracking and updates

**Genuine stage confirmation is implemented**; the earlier UI-only limitation is resolved. Consecutive walking/access edges form a visible walking stage; departure waiting belongs with its transit stage. Backend-derived stage IDs/ranges govern reports. Each completion creates one genuine endpoint event plus its coverage/idempotency receipt, with an actual server report time. It does not fabricate intermediate checkpoint reports/timestamps. Duplicate stage delivery cannot advance twice.

Original/Leave later choices remain available and lock for that person after start. Forecasts reuse the existing projection rules from the reported endpoint; no missed vehicle is confirmed merely from absent reports, and no replacement service is invented. Final reported actual arrival stays frozen. Old checkpoint events/timestamps remain real history; partially completed legacy stages are not prematurely marked complete. Technical details retain steps, IDs, exact times, assumptions and genuine event history.

Shared status refresh is read-only, approximately every 15 seconds on visible Plan/Meet/Track, paused on hidden/unrelated screens. Compact status does not solve routes, write state or repeatedly send full selected snapshots/histories. Timing snapshots are retained/fetched when the selected timing changes; history inspection is explicit. Changed cards are patched while preserving focus, disclosures, scroll and unsaved inputs.

## 5. Setup and safe continuation commands

Commands below are checked against the current CLI, README and recorded runners. **They were not executed tonight.** Start in the current project root; Python commands can use `python3` instead of `py -3` on Linux/macOS. In this Codex environment, prefix actual tool commands with `rtk`/`rtk proxy` as required locally.

```powershell
# Required runtime package on many Windows Python installations:
py -3 -m pip install tzdata

# Normal working DB; do not add --import-data:
py -3 -B server.py
# Open http://localhost:8000
```

After application changes: stop the old process with **Ctrl+C**, restart from this folder, then **Ctrl+F5**. Do not open `static/index.html` directly. Do not reset/reseed to restart. The currently running process/restart status was not checked tonight.

Only when an isolated clean development database is actually needed, use a **new unused** path:

```powershell
$devDb = Join-Path (Get-Location).Path 'database\dev-clean-20261130.sqlite'
if (Test-Path -LiteralPath $devDb) { throw 'Choose a new development database filename.' }
py -3 -B server.py --db $devDb --port 8001
```

Initialisation creates the base/additive schema and imports the bundled inventory only for a new unseeded DB. This command is not a method for cleaning the working DB. Use a separate private/browser profile for development: cookies are hostname-scoped, **not isolated by port**. Do not replace the working browser's guest cookie while testing another database.

Focused checks for future relevant edits, using their disposable DBs:

```powershell
py -3 -B tests/test_collaboration.py
py -3 -B -m unittest discover -s tests -p test_guest_sessions.py -v
py -3 -B -m unittest discover -s tests -p test_meeting_metadata.py -v
py -3 -B tests/test_transit_departures.py TransitTrackingApiTests
py -3 -B tests/collaboration_check.py
py -3 -B tests/collaboration_check.py state
py -3 -B tests/usability_check.py
node --check static/app.js
```

Run only checks affected by the next change; no automatic broad routing rerun. Browser checks need Node, Playwright and Chrome. Current Python runners hard-code `NODE_PATH` to this user's Codex runtime `...dependencies/node/node_modules` and `CHROMIUM_PATH` to `C:\Program Files\Google\Chrome\Application\chrome.exe`. Those paths are **not portable** to another machine/account; environment overrides alone do not replace the assignments. Inspect the runner before executing. If Playwright is absent, an optional isolated tooling install is `npm install --prefix "$env:LOCALAPPDATA\CampusMeetBrowserChecks" playwright`, followed by configuring the runner's tool paths. This is test tooling, not a new application dependency or something installed tonight.

The writable temporary directory helper uses `CAMPUS_MEET_TEST_TMP` where applicable; browser launch/private-temporary-folder restrictions occurred in prior sandbox runs. Distinguish environment failure from an assertion failure. Do not skip checks or weaken assertions to obtain a green report. Never point write/browser checks at the working server/database.

## 6. Database, backups and transfer to another account

The guest migration added `guest_sessions` and nullable `sessions.owner_guest_id`. The collaboration migration added `shared_meetings`, `shared_members`, `shared_invitations`, `shared_publications` and `stage_reports`. `store.initialize` checks migrations, backs up an existing database **before** additive schema work, and does not rerun completed migrations. No SQLite→Postgres migration has occurred.

Collaboration migration evidence records **19 sessions, 27 progress events, one guest and all original tables preserved**, with integrity `ok` and no inferred legacy assignment. These are counts **at that migration**, not a fresh count of today's database. Exact backup:

`database/backups/campus-before-collaboration-20261129T192838812743Z.sqlite`

See `output/review/collaboration-20261129/migration.json`. Older backup files remain in `database/backups/`. Check existing evidence before ever repeating a migration/import. Keep `database/campus.db`, backups and any present SQLite journal/WAL/SHM files private. Stop the application before an ordinary filesystem copy, or use SQLite's backup API under an authorised backup task. Do not blindly copy an actively changing DB, delete sidecars, reseed or import over it.

For a complete private workspace transfer, preserve:

- Application `.py` files, `database/*.sql`, `static/` including assets/vendor/credits, `data/`, `tools/`, `tests/`, `docs/`, README, this file and `.github/copilot-instructions.md`.
- `output/review/` fixtures/source responses and verification records: several checks/builders depend on them. Review private screenshots/logs before any future public repository, rather than deleting the directory wholesale.
- Working database and backups **separately as private runtime data**; never include them in a public GitHub repository. No DB contents, real cookie/token values, invitation secrets or credentials are included in this handoff.

Historical mutation scripts in `output/review/` are evidence, not a queue of unfinished work. Some contain old absolute paths or perform imports/patches. Do not rerun them blindly; use the current focused test entry points above when relevant.

Changing Codex/ChatGPT account does not transfer the web app's browser cookie. The same browser profile/hostname may retain its guest; a new profile creates a different guest even with the same name. Do not export authentication cookies for handoff. Records can remain preserved in SQLite while being inaccessible to a new guest; there is no account recovery or automatic name-based reassignment.

**Git status established tonight:** this current Copilot folder is not a recognised Git repository. `git status --short --branch` and `git rev-parse HEAD` failed accordingly. Branch, commit and tracked/untracked/dirty classification are unavailable. Treat the current working tree as the version to preserve, including the new collaboration module/schema/tests; do not infer a baseline from the older project. No repository was created, committed or pushed tonight.

## 7. Validation already recorded, observations and limitations

### Automated evidence already passed — not rerun tonight

Latest record: `output/review/collaboration-20261129/verification.json`, dated 29 November 2026:

| Recorded checks | Result and scope |
| --- | --- |
| 18 new collaboration + 11 existing guest + 4 metadata + 3 transit-tracking tests | **36 backend cases passed**, in focused incremental batches; not a full routing regression. |
| Four paired organiser-desktop/invitee-mobile browser groups | Invitation copy/accept, personal Ready, role restrictions, same publication, stale/recalculate flow, conflicts, locking, own stage reports, duplicate safety and refresh/polling behaviour passed. |
| Six affected existing usability groups | Desktop/mobile Apply/Cancel/validation, profile/sidebar/footer, wheel/scroll/attribution and genuine stage reporting passed. |
| Four final state follow-ups | Pending input survives reload/remote updates; map edits are slot-restricted; ordinary Resume clears shared permissions; an older in-flight report does not overwrite New meeting; compact selected-snapshot preservation checked. |
| Syntax/preservation checks | Python AST/JS syntax passed; solver/network protected hashes unchanged; backed-up migration preserved original rows. |

The last row's state topics are bundled into four log entries; do not recount every assertion as a separate test. `browser.log`, `browser-results.json`, `state.log`, screenshots and migration/verification JSON are in that review directory. Older verification lives under guest-entry/usability/stabilize review directories and `docs/TESTS.md`. Do not claim earlier passes cover tomorrow's edits, or that these targeted runs are a fresh full-suite result. Local basemap requests were isolated/blocked in browser tests; screenshots prove neither live service operation nor real-world access.

### Manual/visual evidence and unverified observations

Earlier work reproduced a Meet map popup incorrectly mutating inputs and visually reviewed generated desktop/mobile screens; those were addressed in the stabilisation/usability stages. They do not independently validate tomorrow's reported issues.

The user now reports other participants' cards displaying **Edit**, an invitation popover needing rearrangement/anchoring, and an invited Ronke view apparently showing a **B** sidebar avatar. These are **user-reported observations**, not newly reproduced or diagnosed tonight. No two-session identity investigation or manual end-to-end run was performed for this handoff. Current code disables non-own personal controls and enforces permissions server-side, but the precise session/membership behind the reported avatar and the complete screenshot interaction remain unverified.

### SQLite warning — unresolved, not declared harmless

Recorded Python 3.15 runs emitted this warning form (memory address varies):

```text
ResourceWarning: unclosed database in <sqlite3.Connection object at 0x...>
ResourceWarning: Enable tracemalloc to get the object allocation traceback
```

Some older runs also reported `ResourceWarning: Implicitly cleaning up <HTTPError ...>`; keep this distinct from the SQLite warning. The latest verification explicitly records SQLite ResourceWarnings with passing assertions.

Known code mechanism: `store.connect` returns a raw `sqlite3.Connection`; existing `with connect(...) as db` blocks in `store.py` and `server.py` manage transactions but do not explicitly close every connection. Existing test cleanup invokes `gc.collect()`. Some newer paths use `contextlib.closing`. Warning trace locations such as JSON decoding/solver code may be collection sites, not allocation sites. A complete allocation trace/root-cause inventory was not established; no connection-lifetime fix was implemented tonight. Passing assertions are not proof that the warning is harmless. Investigate separately if authorised or if it blocks focused verification; do not silently suppress it or expand tomorrow's UI task into a general refactor.

### Operational limits

- Invitations must reach the same running server. Current loopback/localhost links are local-only; separate browser contexts on this machine were tested, not remote hosting.
- Browser-bound 30-day guest access has no registration/recovery/cross-device account. Claimed slots cannot be silently transferred to a new guest.
- Timetables are retained dated snapshots, not live disruption/cancellation data. Entrances, minor platform access, opening/meeting suitability and indoor geometry retain documented uncertainty.
- The exact running-process/restart state, current DB row counts, user's reported Ronke identity and any external machine's tooling were not established tonight.

## 8. Tomorrow's priority — PENDING invitation and participant UI work

**Do not implement these tonight. Preserve the existing Plan/Meet/Track style, layout, Figtree, colours, map, footer and sidebar. No rebuild or new framework.**

| Pending refinement | Current evidence and next-session requirement |
| --- | --- |
| **A. Add a person: name first, then Invite** | `addPerson()` still constructs the full personal editor with provisional dates/times. The backend already accepts name-only unassigned invite slots; the organiser need not provide invitee start/availability. Change the collaborative presentation to initially request only name + Invite, then a compact pending summary. Only the accepted invitee saves personal details. Never display generated dates as confirmed availability before personal save/Ready. Retain the ordinary non-invited flow. |
| **B. Compact invitation popover near its card** | Current `#invitation-popover` is fixed/centred and can cover the map. Pending: anchor near the relevant card in the left panel; link with Copy on the right; secondary Replace; restrained Revoke at bottom right; explicit close and concise expiry/status. Keep it inside the mobile viewport and preserve clipboard fallback, expiry, replacement/revocation and acceptance security. |
| **C. Own Edit versus other View details** | `addPerson`/`setPersonExpanded` still supply generic Edit/Close cues; `updateSharedControls` disables non-own inputs. Code evidence suggests a presentation issue can exist, but this is **not** proof of the exact reported permission state. Reproduce before classifying. Only the current person should offer personal editing; other cards should open a compact read-only view, not a long disabled form. Keep server denial checks and role-aware map actions. |
| **D. Guest/profile versus participant identity** | `updateGuestProfile()` derives the sidebar name/initial from the current guest's display name; “You” comes from membership/my_slot. These may legitimately differ, but the reported Ronke/B case is not diagnosed. Verify with two isolated browser contexts, distinct guest identities and explicit invitation acceptance. Assert identity/membership relationships without logging raw cookies, CSRF values or invitation secrets. Never derive authorisation from a name/initial. |
| **E. Compact consistent cards** | Keep summaries short, spacing consistent and current-person identification clear. Avoid multiple expanded forms, excess height, repeated role paragraphs and unnecessary nested scrolling. Preserve Apply/Cancel/date validation, scroll/focus, unsaved fields, active-plan locks and the existing shared design for both roles. |

Relevant code to inspect first: `static/app.js` — `addPerson`, `setPersonExpanded`, `createAvailability`, `updateSharedControls`, `ensureShared`, `invitePerson`, `openShared`, `updateGuestProfile`, `showInvitation`; `static/index.html` — planner, guest/invitation popovers; `static/style.css` — participant/editor/sidebar/popover rules. Consult `collaboration.py` and `server.py` only to verify the existing membership/permission contract. UI-only refinements must not weaken or unnecessarily rewrite it.

Acceptance checks after tomorrow's actual edits: name-only invitation setup, clear pending versus saved availability, correct guest/You identity in separate sessions, only-own editing with compact read-only others, anchored/mobile-fit popover, clipboard/replace/revoke/close, retained keyboard focus/scroll/unsaved fields, and unchanged server denial of foreign personal/shared/report writes. Use disposable state and only relevant focused regressions; do not tune routing data or weaken assertions.

## 9. Later sequence — not authorised tonight

1. Finish the targeted invitation/participant UI and permission-presentation refinements.
2. Preserve a working project and a private database backup.
3. Prepare a clean GitHub repository and partner handoff, reviewing private/runtime artefacts and required fixtures first.
4. Create a separate deployment branch/copy.
5. Inspect and plan SQLite → Supabase Postgres migration.
6. Adapt the Python entry point for Vercel.
7. Verify a preview before any public deployment.
8. Write the student report around the actual implementation, evidence, results and limitations.

**No Supabase migration, Vercel configuration or deployment has been completed.** The backed-up additive SQLite migrations above are different from a database-platform migration. Do not create/push a repository or begin deployment just because it appears on this later-work list.

## 10. Recommended next-session start

Read this handoff and project instructions, confirm the **Copilot** folder/current files, then reproduce the invitation/other-person Edit and Ronke/avatar presentation using **two separate guest browser contexts on a disposable development database**. Inspect `static/app.js`, `static/index.html` and `static/style.css`, checking `collaboration.py`/`server.py` only for the permission contract. Start with the **name-only Add a person + compact read-only participant view** refinement and its focused desktop/mobile checks. Preserve the completed collaboration/stage-reporting implementation. Do not rebuild it, re-audit the mobility graph or start deployment.
