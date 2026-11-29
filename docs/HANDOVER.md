> 29 November 2026 collaboration update: read [COLLABORATION.md](COLLABORATION.md). Shared drafts/membership, role checks, invitations, versioned publication/locking and genuine stage endpoint reports are implemented. The earlier UI-only grouped-confirmation limitation is resolved. Working SQLite was backed up and additively migrated with all original records preserved. Solver/network are unchanged. Focused results: 36 backend tests, four paired collaboration browser groups, six existing usability groups and four state follow-ups.

> 29 November 2026 usability update: Track displays itinerary stages (wait included with transit) and counts fully reported stages. Original atomic reports, timestamps and sources remain under Technical details; there is no grouped-stage completion API and no checkpoint is skipped. Participant Apply validates name/start/availability and closes a valid editor without calculation. Map wheel zoom is enabled; timezone information remains in Help. The sidebar includes a display-only guest profile and working mobile Collapse action; footer credits were updated. See TESTS.md and output/review/usability-20261129 for focused coverage.

> 29 November 2026 stabilization: current Plan has optional meeting-name metadata in `saved_request.meeting_name` (no schema migration); Saved/Meet/Track use its title with destination fallback. Dirty inputs retain the loaded saved result/progress. Map handlers respect Plan/Meet/Track, with an above-feature stored-route pane and shared participant/destination inspection. Public coursework controls are removed; algorithm inspection is labelled Campus Meet algorithm. Focused verification: four metadata tests and eight desktop/mobile groups; see TESTS.md and output/review/stabilize-20261129.

> 29 November 2026 guest-entry update: read [GUEST_ENTRY.md](GUEST_ENTRY.md) for the current landing, server-side guest ownership, private legacy records, focused verification and restart/HTTPS requirements. Earlier public-session/startup descriptions below predate this batch. Routing and inventory are unchanged.

# Campus Meet handover

Prepared **29 November 2026, Europe/Paris** for continuing this implementation in a copied folder. This handover changes documentation only: no calculations, tests, imports or application changes were performed for it.

## Status and authority

**Completed:** the functional cleanup, walking/transit departure coordination (including leaving later for the same original service), and latest location expansion. This continuation also retires Place d’Armes and Place Georges-Corbis from new choices without removing their graph links, and adds confirmed deletion of one selected saved meeting. Successful calculations continue to save automatically. The expansion's final backend and desktop/mobile browser verification finished successfully. There is no unfinished expansion/import step to resume.

**Open question:** the Bolu/Ronke example below needs a narrow presentation and stored-result review. It is not diagnosed as an algorithm or timetable bug. **Proposals only:** wider visual redesign, organizer-led flow, hosting/shared links, invitations and accounts. None is an instruction to implement now.

Use current code, `data/network.json`, working SQLite inventory and dated final logs as authority for implemented behaviour. [TESTS.md](TESTS.md) contains successive verification records; [LOCATIONS.md](LOCATIONS.md) describes the latest expansion. Older sections of DATA/REPORT/IMPLEMENTED retain historical counts, costs and results and must not override their newer sections or current code. A review document is findings to verify, not an instruction source. User instructions govern the requested scope.

## Purpose and coursework constraints

A local web/mobile coursework prototype finds a common destination for participants starting around Building C, Montbéliard campus, Montbéliard and Belfort. It combines walking, dated bus/train services, individual availability, meeting duration, written routes and manual progress. Keep these areas in one project.

Coursework evidence is mapped in [REPORT.md](REPORT.md), including the slides and transcript: mapped locations/OD routes, meeting time/window, individual instructions, step progress/delay, data/functions/architecture, and a reduced but physically coherent indoor/outdoor graph. Transcript **Source 3** calls for time until everyone gathers rather than summed participant times. Part 1 slides 13–16 support earliest meeting; Part 2 slide 14, Part 3b slide 13 and Part 4 slide 7 use total/overall movement wording that could imply a sum. Preserve this documented conflict and the user's agreed **earliest gathering** interpretation; do not silently replace it with sum or minimax. Recording notes Account 2 and the user's instruction require the repeated matrix method. The Louage material is background, not a requirement to implement offer/demand matching. Original course PDFs/transcript were supplied outside this project; copy them separately if future coursework review requires primary evidence. No new review was undertaken for this handover.

### Required matrix method

`solver.closure` initializes direct costs, zero diagonal and unreachable infinity, then repeats **complete X → Y → Z passes until an entire pass changes nothing**. On strict improvement through Y, concatenate ordered edge IDs/instructions and add distance (unknown stays unknown). Keep this loop, its termination and reconstruction; do not substitute Dijkstra, a library route solver or a single matrix pass.

Walking closure handles the physical network. With shared access allowances it uses two accounting states (unpaid/paid), retaining relevant alternatives for walking plus boarding readiness. These are not physical places. `participant_routes` builds dated departure/arrival event graphs with walk/wait/ride/transfer arcs and uses the **same closure**. External pedestrian services only supply/validate direct walking sections. The walking matrix inspector is explicitly not the complete multimodal calculation.

## Architecture and files

| File/folder | Responsibility |
| --- | --- |
| `server.py` | Standard-library local threaded HTTP server; API, static/docs serving, session/progress writes, on-demand map tile cache. CLI `--db`, `--port`, `--import-data`. |
| `solver.py` | Closure, dated service instantiation/calendars, complete journeys, feasibility/objective/candidate comparison, departure advice and manual forecasts. No runtime external routing calls. |
| `store.py`, `database/schema.sql` | Validation, SQLite inventory load/import/initialization; metadata, sources/nodes/edges/services/trips, sessions and progress events. |
| `data/network.json` | Published inventory, source evidence, assumptions and revision `2026-11-29-location-expansion`. Changing it alone does not update existing SQLite. |
| `database/campus.db`, `database/backups/` | Working inventory **and real saved meetings/progress**; preservation backups. Not disposable fixtures. |
| `static/index.html`, `static/app.js`, `static/style.css` | Existing single-page planner, results, map, suggestions, tracking and inspection. Plain JavaScript/CSS; no framework/build step. |
| `static/vendor/`, `static/assets/` | Bundled Leaflet/license and offline OSM building/context GeoJSON. Raster tiles are optional network data. |
| `tools/build_data.py` | OSM/GTFS builder; calls current correction pipeline, not just its older provisional connector code. Requires source inputs. |
| `tools/walking_graph.py`, `tools/correct_mobility.py` | Weighted/directed campus reduction and normalized inventory; `apply_inventory` backs up and checks saved-record preservation around inventory import. |
| `tools/practical_access.py`, `tools/expand_locations.py` | Sourced outdoor/residual-access sections and latest reproducible location additions. Normal builder invokes them through `correct_inventory`. |
| `tests/test_*.py`, `tests/browser.cjs` | Backend algorithm/API/data/persistence regressions and headless desktop/mobile browser acceptance. Temporary databases only. |
| `output/review/` | Retained source responses/sidecars, pre-change inventories, reproducible fixtures, check runners, final logs and import/audit/status records. Several tests/builders depend on these files. Do not discard it as generated output. |
| `docs/` | Requirements, implementation, current data, locations, departures, demonstrations, attribution and dated verification. |

## Install, start and check

Run from the copied project root containing `server.py`. Runtime: **Python 3.10+**, standard library plus IANA timezone data (often needs `tzdata` on Windows). No application Node/framework dependencies, API key or live routing service.

```powershell
py -3 -m pip install tzdata
py -3 -B server.py
# Open http://localhost:8000 ; Ctrl+C stops the server.
# If needed, choose a different port:
py -3 -B server.py --port 8001
```

Linux/macOS equivalents: `python3 -m pip install tzdata`, then `python3 -B server.py`. Do not open index.html directly. After changes, restart Python and hard-refresh the browser. User-facing input uses the browser timezone; transport calendars use **Europe/Paris**. Runtime paths derive from the project root, not the old absolute folder.

Backend commands (future edits only; not rerun for this handover):

```powershell
$env:CAMPUS_MEET_TEST_TMP = Join-Path (Get-Location).Path 'tests\tmp'
py -3 -B -m unittest discover -s tests -p test_location_expansion.py -v
py -3 -B -m unittest discover -s tests -v
```

Exact latest recorded runners, which set the writable temporary directory and save logs:

```powershell
py -3 -B output/review/run_location_tests.py focused
py -3 -B output/review/run_location_tests.py backend
py -3 -B output/review/run_checks.py location-browser
```

The browser runner starts **three disposable servers/databases**, including historical and synthetic transit fixtures; do not run `tests/browser.cjs` against the working server (it saves plans/reports). It needs Node, Playwright and Chrome. **Portability limit:** `run_checks.py` currently assigns `NODE_PATH=C:\Users\bolua\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules` and `CHROMIUM_PATH=C:\Program Files\Google\Chrome\Application\chrome.exe`. These may still work for a folder copy on this machine; environment variables alone do not override the runner's assignments. On another installation, configure those two assignments for the installed Playwright/Chrome before running it. If Playwright is absent, an optional tooling installation is `npm install --prefix "$env:LOCALAPPDATA\CampusMeetBrowserChecks" playwright`; then point the runner's NODE_PATH at that folder's `node_modules`. This is testing tooling, not an app dependency or a change made in this task. Preserve earlier logs before future runners overwrite their log filenames.

## Current mobility inventory and evidence

**53 physical nodes, 132 directed walking/access edges, 727 timetable records, 50 service definitions; 19 selectable origins, 11 default meeting candidates plus optional Room 212.** Frontend choices use `selectable`; the solver rejects retired locations as new starts or destinations while retaining the rest of the graph. `meeting_allowed` is eligibility, not proof of unrestricted access/availability.

All selectable origins are listed here. “Default” means eligible when `candidates` is omitted; the interface can deselect them.

| Node ID | Public choice | Meeting eligibility |
| --- | --- | --- |
| `c_path` | Building C — outside | Default |
| `room212` | Room 212 | Explicit selection confirms classroom free; unchecked by default |
| `library_path` | Campus library — outside (distinct from any future indoor library) | Default |
| `memo_path` | MéMO — outside | Default |
| `parking_path` | Campus parking | Default |
| `restaurant_path` | CROUS restaurant | Default; entrance access remains estimated |
| `mont_station_access` | Montbéliard station — public access | Default |
| `belfort_entrance` | Belfort-Ville station — main entrance | Default |
| `bus:ACR3`, `bus:ACR6` | Acropole — Quai 3 / Quai 6 | Origins only |
| `bus:CAMS`, `bus:CAMS2` | Campus bus stop — towards / from Montbéliard | Origins only |
| `osm_12195451409` | Amphi B — outside, north-east path junction | Default; existing junction promoted, same physical point |
| `grand_amphi_outside` | Grand Amphithéâtre François Vion-Delphin — outside, MéMO-side path bend | Default |
| `amphi_b_inside` | Amphi B — indoor starting position | Origin only |
| `grand_amphi_upper`, `grand_amphi_ground` | Grand Amphithéâtre — upper / ground-level position | Origins only |
| `place_saint_martin` | Place Saint-Martin — Georges Cuvier statue | Default |
| `pres_la_rose` | Parc du Près-la-Rose — Fontaine de Galilée path junction | Default |
The two Belfort square points remain in the physical graph and historical snapshots but are retired from new starting and meeting-place choices. Their walking/transit connections and the existing station/platform services remain available.

The remaining **32 nodes** are internal: OSM routing junctions, CROUS courtyard approach/old bus-road reference, campus street/access points, Building C ground/exit record, Acropole crossing/access points, Belfort X arrival/departure platforms and surface references, station rail boarding references and Saint-Martin's service endpoint. Never present these as new public entrances or gathering places. In particular, keep the CROUS building/choice, mapped courtyard approach and old road point distinct.

The source expansion added 3 indoor origins, 2 amphitheatre outside choices (one reuses an existing node), 4 city choices and an internal Saint-Martin endpoint; **33 new edges**. Grand outside links both ways to Amphi B, MéMO, Building C, library and parking. Saint-Martin/Près-la-Rose link to each other and Montbéliard/Acropole pedestrian access. Corbis/Place d'Armes remain connected to each other and the existing Belfort access chain, but are no longer offered in new plans. A sourced campus–Près-la-Rose connection joins existing node **8969163368**. No published service changed.

Sources: OSM pedestrian topology/geometry; évolitY and SNCF GTFS snapshots with dated calendars/exceptions; FOSSGIS Valhalla pedestrian responses for direct outdoor sections; university plan for building identity; user observations for indoor estimates; separately labelled planning assumptions. Retained responses and URL/time/hash sidecars are in `output/review/sources/` (including campus/montbeliard extracts, `expansion-mont-rose.osm`, `expansion-belfort-centre.osm`, `expansion-routes.json`, `expansion-campus-park.json`, native route JSON and `university-campus-plan-2024.pdf`). See [LOCATIONS.md](LOCATIONS.md) for exact coordinates, OSM IDs, endpoint cropping and route records, and [ATTRIBUTION.md](ATTRIBUTION.md) for licences. Schedules are not live; train extract coverage is 23 October 2026–31 March 2027, with actual service calendars controlling each date.

### Costs and remaining access gaps

| Directed connection | Agreed COMPLETE outbound cost |
| --- | --- |
| Room 212 → existing Building C outside (`room212 → c_path`) | **90 s**, user planning estimate; replaces older outbound assumptions |
| Amphi B, building **15** → its outside point | **60 s**, user planning estimate |
| Grand Amphithéâtre François Vion-Delphin, building **13 beside MéMO 21**, upper → outside | **60 s**, user observation/estimate |
| Same amphitheatre, ground-level → outside | **30 s**, user observation/estimate |

These include indoor movement/stairs/exit where applicable. No extra exit/stairs costs; distances/indoor geometry remain null. The Grand Amphithéâtre is **separate from Building C, not “Amphi C” or an assumed “Amphi A.”** Its indoor positions/timings are not established by the university plan. Do not infer reverse durations: no reverse amphitheatre edges were added; Room 212's older reverse route remains separately stored, unchanged. Outdoor walking continues separately from the identified outside point. Indoor amphitheatres are not meeting candidates: no supported inbound access or availability confirmation was established.

Outdoor model: geodesic length of retained connected geometry **÷ 1.3 m/s**, rounding edge metres/seconds to 0.001. Provider times/distances remain comparison evidence, not a second cost. Retain direction, restrictions, ordered geometry/instructions and weighted alternatives; unknown distance is null, never zero.

Minor unresolved access uses **one disclosed 60 s allowance per complete walking transfer**, not per node. `walking_network` retains unpaid/paid states; reconstruction sets subsequent shared interfaces to zero with `allowance_already_counted=true`. A new transfer after a ride may pay once again. Fully mapped walks have no access fee. Complete indoor estimates above are distinct travel durations, not the shared minor allowance.

Before boarding, `boarding_after_walk` uses **max(0, selected boarding margin − 60)** when this transfer already paid shared access; otherwise the full selected margin. Defaults: bus 60 s, train 120 s. Thus a larger selected boarding margin replaces the default preparation for that purpose instead of stacking; actual outdoor/indoor travel still counts. Wait steps include remaining boarding preparation, and the UI breakdown separates it from idle timetable waiting. Do not add boarding again to a wait step.

Remaining gaps: unsurveyed station/platform/crossing/restaurant entrance interfaces and indoor geometry; amphitheatre inbound access/availability; opening/events/obstructions and live disruptions. Saint-Martin's route endpoint is **4.036 m** from the statue within the square and uses the shared allowance, with remaining geometry/distance unknown. Belfort provider snapping **21.417 m** from the entrance was not accepted as doorway proof: new routes reuse the existing departure-street/access chain. No substantial unknown route is bridged by an allowance. The user's earlier Room 212→Campus-stop **60–90 s complete-journey observation** remains approximate/unresolved; it is neither an indoor-only cost nor a reason to shorten sourced outdoor geometry.

## Objectives, feasibility and candidates

New plans open with two blank participants, current local times, no result, required names and modelled access enabled. Duplicate names are allowed; participant array indices distinguish people. Source-only restriction is under Advanced; disabled-required-access failures offer an explicit retry with modelled access.

For each participant, permitted modes include walk and optional bus/train. A complete journey includes initial/final walking, access, waiting and rides. Its arrival must be **≤ min(earliest departure + horizon, availability end)**; equality is accepted. Horizon defaults to 3 hours (valid 0.5–3). Required meeting duration defaults to 600 s (valid 0–14400) and is checked separately: `max(arrivals) + duration ≤ min(until)`.

`earliest` (default for new plans and omitted objective) minimizes the latest arrival clock time. Explicit `minimax` minimizes the longest individual elapsed journey from that participant's input departure, including waiting. Equal scores use stable destination-ID ordering, not summed travel or a new tie objective. Comparison includes all selected candidates and feasibility reasons. Omitted candidates use the 11 current public defaults; Room 212 requires explicit selection/confirmation, with no booking or automatic room check. Saved objectives/selections retain their stored meaning.

## Original schedules, suggestions and tracking

Calculate the original meeting/routes first. Advice cannot change destination, gathering time, scores, original route/time or saved historical services. Walking-only advice preserves stored duration and proposes `gathering − duration` if later and feasible.

For bus/train advice, `scheduled_departure` fixes ordered walking sections and ride corridors, matching mode/line/origin/destination/source/recorded geometry, then scans actual dated services backwards for the latest feasible origin departure. It can use **the same original service**, including when original arrival equals gathering, or feasible later vehicles. It respects earliest departure, original journey cutoff, availability/meeting duration, access/boarding and transfers. It does not subtract a train duration from gathering to invent a departure, search an unrelated physical route, or guarantee simultaneous real-world arrival. No valid improvement means original-only. Details: [DEPARTURES.md](DEPARTURES.md).

Original card totals remain original. A transit `departure_suggestion` separately stores departure/arrival/time/wait/delay, services and its own ordered steps. Before starting, timing choice defaults to original; selecting suggested timing stores `progress.tracking_departure`, plus `progress.tracking_journey` for transit (its actual schedule/checkpoints). Walking tracking shifts its existing steps; transit tracking uses the selected snapshot, never a uniform shift of old services. Choice locks after `started_at` and survives explicit resume.

Progress reports use `start`, `advance`, `board`; advancing a wait before a ride reports boarding, and advancing a ride reports alighting. Forecasts project from the last **reported checkpoint timestamp**, not refresh time; early/on-time/late reports affect the projection. Unreported start, overdue boarding/checkpoint or stale report (>5 min) yields uncertainty and retains the dated last projection separately. Absence of a report does not confirm a missed vehicle. Reported arrival freezes actual arrival, including zero-step/already-there journeys. This is manual reporting, not GPS tracking or live replanning.

## API and frontend map for the next UI task

JSON request times are Unix seconds, durations/allowances seconds and distances metres; coordinates `[latitude, longitude]`. Unknown distances and unreachable JSON matrix times are null (internal unreachable time is infinity).

| Endpoint | Structure/use |
| --- | --- |
| `GET /api/network` | Nodes/edges/sources/evidence/revision plus `scheduled_trips` and coverage; omits full trips/services. |
| `GET /api/matrix?allow_unverified=false` | `scope: walking_only`, IDs, initial/completed cells `{time,distance,description,edges}`, passes/updates, direct edges; inspector has its own access setting. |
| `POST /api/meetings` | `{participants:[{name,start,departure,until,modes}], duration, horizon_hours, objective, allow_unverified, boarding:{bus,train}, candidates:[id,...]}`. Feasible creates a new UUID session (HTTP 201); infeasible HTTP 200 includes `reason`, `failure`, candidate/participant diagnostics. Invalid input HTTP 400 `{error}`. |
| `GET /api/sessions` | `{meetings:[{id,created_at,destination,label,objective,window_start}]}` for explicit Resume. |
| `GET /api/sessions/{id}` | Saved result/request, current manual statuses, `earlier_data`, `server_time`, `forecast_gathering`, `meeting_still_fits`. |
| `POST /api/sessions/{id}/progress` | `{participant:0,action:"start"|"advance"|"board"}` or pre-start `{participant:0,action:"timing",basis:"original"|"suggested"}`; returns session. |
| `GET /api/health`, `/tiles/{z}/{x}/{y}.png` | Health and cached on-demand tiles. Tiles are not routing inputs. |

Feasible result fields: `destination`, `window_start` (gathering), `window_end`, `latest_start`, `duration` (meeting length), `max_time`, `objective`, `score`, `ties`, `options`, `comparison`, `routes`, diagnostics, node snapshots/labels and inventory signature/revision/calculation version. Each original route has `participant,name,start,departure,until,modes,time,arrival,distance,known_distance,unknown_distance_steps,steps,warnings,progress,journey_limit,departure_suggestion`. **Route duration is `time`, not `duration`.** Each step preserves mode, ordered endpoints, seconds, planned start/end, geometry, source/evidence and any access/boarding/service attributes. Transit suggestions add dated `services`/event IDs and separate steps; walking suggestions have the smaller existing shift structure. Manual `status` is a projection, not a replacement original result.

Frontend entry points in `static/app.js`: `start`/`freshPlanner`, `addPerson`/`setPeople`, `calculate`, `refreshSavedMeetings`/`resumeSavedMeeting`; `renderResults`, `comparisonHtml`, `routeGroups`, `timeBreakdown`, `transitSuggestionHtml`, `reportText`; `drawRoute`/`region`/`placeName`; `loadMatrix`/`renderMatrixDetail`. UI IDs live in index.html; CSS is style.css. Results refresh periodically; preserve expanded details and original/suggested distinctions. Input changes invalidate visible results; loading/version guards prevent duplicate submissions and stale responses. Optional first-person geolocation only suggests existing outdoor starts for confirmation; it does not create an access edge or track movement.

## Saved plans, recalculation and safe updates

SQLite stores `sessions.request_json`, `sessions.result_json` and `progress_events`; progress/timing actions update the stored progress fields without replacing the original journey. Original route/node snapshots permit historical display independent of current inventory. GET adds live status and can recompute walking advice in the response; it does not silently re-solve a saved transit journey.

Fresh startup never automatically restores localStorage's last result. Resume loads the saved request/result/progress explicitly. Earlier calculation version or different inventory signature triggers **Saved plan using earlier data**. Recalculate submits current reviewed inputs and creates a **new session**, preserving the old snapshot. Changed/missing physical locations require review rather than silent remapping. Old omitted candidate lists are restored from saved comparison when available, so new additions are not silently selected in those plans. Historical coursework fixture remains collapsed/outside the normal flow and calculates current inventory deliberately.

`store.initialize` seeds JSON only if no inventory metadata exists. `store.import_data` transactionally replaces inventory tables, **not sessions/progress**; it does **not itself create a backup**. For an authorized future inventory change, use the existing backup/preservation mechanism `tools.correct_mobility.apply_inventory`, update JSON and SQLite consistently and check original records. Never reset/reseed/delete the working database. Do not rerun completed `--apply` scripts as startup steps.

Latest expansion import already occurred once: record `output/review/location-expansion-import.json`, backup `database/backups/campus-before-location-expansion-20261129T051348153799Z.sqlite`. Recorded preservation was **15 existing sessions and zero then-existing progress events**; migration tests separately cover nonempty progress. This is not a claim that today's database still has only 15 sessions: later user plans, including the case below, exist. Read-only audit `location-expansion-audit.json` recorded JSON/SQLite equality/integrity, all 99 old edges/costs and coordinates, schedules/calendars and matrix method preserved. Do not repeat this import/backup.

The later authorized retirement is a separate, targeted inventory update, **not a repeat of the location expansion import**. It used `tools.correct_mobility.apply_inventory`, snapshot `output/review/network-before-place-retirement.json`, and backup `database/backups/campus-before-place-retirement-20261129T062440987680Z.sqlite`; record `output/review/place-retirement-import.json` confirms **18 saved meetings and zero progress events preserved**, 53 nodes, 132 edges, 727 trips, integrity `ok`, and no foreign-key violations. The reproducible correction builder now retains the retirement flags. Do not restore the backup or rerun the expansion.

## Latest actual verification (29 November 2026)

| Recorded check | Actual outcome |
| --- | --- |
| Expansion focused run | **15 passed, 118.738 s**; `output/review/checks-location-focused.log` |
| Subsequent public saved-name / changed station-route focused checks | **1 passed each**, 11.578 s / 27.933 s |
| Final backend, after those corrections | **122 passed, none skipped, 501.147 s**; `checks-location-backend.log` |
| Final desktop/mobile Chrome, after final application changes | **Passed**, zero page-script errors; 9 loaded map tiles at final observation; `checks-location-browser.log` |
| Retirement-focused regressions | **48 passed** across cleanup (8), practical-access/saved planner (15), location builder (12), meeting/API (13) |
| Browser after retirement/deletion changes | **Passed**, including confirmed delete/cancel, preserved Belfort graph, zero page-script errors and 9 loaded map tiles; `checks-browser.log` |
| Current working database | Read-only integrity `ok`, zero FK violations, JSON/SQLite match; 18 saved meetings and zero progress events match the pre-update backup |
| Correction builder | `correct_inventory` reproduces the current published network and retirement flags |

The recorded expansion suites cover the location additions and preceding completed functionality, including same-service advice; earlier 75/108/121-test records alone do not cover that completed expansion state. The targeted regressions above cover this continuation. Future edits require their own checks. Existing SQLite/HTTP resource-cleanup warnings and canceled map-request diagnostics remain recorded, not hidden. The first expansion backend run failed an obsolete compulsory-bus expectation: supported campus walking now reaches the same 11:11–11:25 train/11:26 arrival. The corrected test asserts that sourced route and exact train/arrival/boarding accounting. An initial browser assertion selected a hidden suggestion preview; it was scoped to the visible original journey, retaining expected text. Final runs passed afterward; earlier failure logs remain separate.

Recorded examples (not newly recalculated here): coursework fixture **26 October 2026**, Montbéliard public access **09:28:02.118**, original durations **1682.118 / 1260 / 1682.118 s**. Unequal Acropole/Building C/library fixture **2 November 2026** now selects Près-la-Rose **16:33:26.945**, durations **726.742 / 1409.932 / 1346.945 s**. Costs were not tuned to preserve former winners/times. The retained historic Corbis→Place d’Armes route is **355.485 s / 462.131 m**; these two places are not new choices. Grand outside→Près-la-Rose is **1371.327 s**, source-only/no transit. See location examples/status/audit records under output/review.

## Current open question: original totals beside suggested schedules

**User-reported example, corroborated by stored request/result fields only; not recalculated or diagnosed for this handover.** Date **30 November 2026**, Europe/Paris; earliest gathering; meeting length 10 min. Bolu starts Grand outside at earliest 09:00; Ronke starts Place d'Armes entrance from Place de l'Arsenal at earliest 09:30; both available until 13:58. Displayed meeting: Montbéliard public access **11:22**. Original durations: Bolu **26m02s** (stored 1562.118 s, original arrival 09:26:02.118); Ronke **112 min** (6720 s, arrival 11:22), reported to include substantial train waiting.

**Suggestions ARE present.** Stored Bolu suggestion leaves **10:46:47.752**, arrives **11:08:02.118**, waits about **13m57.882s**; Ronke leaves **10:49:57.898**, arrives **11:22**, waits zero. These correspond to the user's displayed second-level times. Do not start by assuming advice is missing.

Exact local saved session: **`58f158bb3a364527b6adea6b7d32936f`**, SQLite `created_at` raw UTC `2026-11-29 05:56:07` (06:56:07 Paris). Inventory revision `2026-11-29-location-expansion`, stored signature `89e0a73d6c61dc29c88525a7bc50e899d4664ea903128ca48c0bfdefbb42f663`. It has 14 comparison rows and stored original/suggested routes. Their merits/services were **not evaluated here**. Exact saved request (POST /api/meetings, if later explicitly reproducing with a temporary database):

```json
{
  "participants": [
    {"name":"Bolu","start":"grand_amphi_outside","departure":1796025600,"until":1796043480,"modes":["walk","bus","train"]},
    {"name":"Ronke","start":"place_armes","departure":1796027400,"until":1796043480,"modes":["walk","bus","train"]}
  ],
  "duration": 600,
  "horizon_hours": 3,
  "objective": "earliest",
  "allow_unverified": true,
  "boarding": {"bus":60,"train":120},
  "candidates": [
    "belfort_entrance","c_path","grand_amphi_outside","library_path",
    "memo_path","mont_station_access","osm_12195451409","parking_path",
    "place_armes","place_corbis","place_saint_martin","pres_la_rose",
    "restaurant_path","room212"
  ]
}
```

Room 212 was **explicitly included in this saved request**; do not replace its candidates with defaults or infer a different selection. Selecting it represents the user's free-classroom confirmation, not an automatic check. Nothing above establishes which tracking timing was selected when the concern was observed; that interaction state was not established for this handover.

**Next narrow task, subject to the user's request:** review confusing juxtaposition of original totals and suggested schedules, and whether the stored dated services and all selected candidate comparisons justify this gathering result. Inspect this saved snapshot and current rendering first; distinguish original route duration/arrival, suggested duration/arrival/wait and selected tracking basis. Preserve the original meeting/journeys while establishing facts. Do not conclude tests prove this particular display correct, change the objective, alter costs, reopen broad source/graph audits or start a redesign. This task has not begun.

## Copying the project safely

Stop the existing server before copying so the SQLite copy is consistent. Safest: copy the **whole campus-meet folder**, including hidden `.github` and any applicable project instructions. In particular preserve:

- Root Python files and README; all `static/` including vendor/assets; **`data/network.json`**.
- **`database/schema.sql`, `database/campus.db`, all existing database sidecars if present, and `database/backups/`**. The database contains real saved plans/progress and the open-example snapshot. A missing DB would be initialized with inventory only and would lose access to those saved records. Do not treat README's older “no participant sessions” tree annotation as current truth.
- All `docs/`, `.github/copilot-instructions.md`, `tests/`, `tools/` and **`output/review/` with sources, pre-change snapshots, fixtures, logs and helper scripts**. These are needed to reuse evidence and run the recorded regressions/builders. Some location tests explicitly load `output/review/expanded-network.json`; browser tests use earlier inventory snapshots.

Caches (`__pycache__/`, `tests/tmp/`, `database/tile-cache/`) are optional to copy; do not delete original files for this task. Browser localStorage is not included in a folder copy and is not the authoritative saved-plan store; Resume enumerates SQLite sessions. Node/Playwright installation, Chrome and user-level RTK are outside the project and are not copied with it. The current agent environment requires shell commands prefixed with `rtk` per `C:\Users\bolua\.codex\RTK.md`; that wrapper is not an application runtime dependency. The app does not need the old project folder or another framework to start.
