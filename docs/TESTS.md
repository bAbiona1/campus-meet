# Verification — Belfort choice retirement and saved-meeting deletion, 29 November 2026

The interrupted implementation was resumed only after a read-only database check: `PRAGMA integrity_check` returned `ok`, foreign-key check was empty, no SQLite journal/WAL sidecar was present, and the JSON inventory matched the live database. The targeted inventory update used the established backup/preservation mechanism and changed only `place_corbis` / `place_armes` public eligibility. No completed location import was repeated.

| Check | Result |
| --- | --- |
| Pre-update working database | **18 saved meetings / 0 progress events**, integrity `ok`; all session rows were compared with the preservation backup |
| Updated inventory | **53 nodes / 132 edges / 727 trips**; 19 selectable starts, 11 default destinations plus optional Room 212; JSON and SQLite agree |
| Correction builder | `correct_inventory` reproduces the published inventory including both retirement flags |
| Cleanup/public-choice tests | **8 passed** |
| Saved planner/practical-access tests | **15 passed**, including deletion of only the selected session and its progress, retired start/candidate rejection, and preservation of an earlier Belfort route/progress |
| Location expansion/builder tests | **12 passed** |
| Meeting/API regression subset | **13 passed** |
| Desktop/mobile browser | **Passed**, including cancel and confirm deletion, no new Belfort choice, preserved Belfort transit graph, zero page-script errors and 9 loaded map tiles; `output/review/checks-browser.log` |

Python 3.15 emitted `ResourceWarning`s from the existing HTTP/SQLite test helpers during test cleanup; assertions passed. The working database remained separate from all test databases and passed the final integrity/foreign-key and backup-preservation comparisons.

## Previous completed location-expansion verification

The final focused expansion run passed **15 checks in 118.738 seconds**. It verifies source identities and exact outbound directions/costs, unknown indoor geometry/distance, absence of invented reverse access, precise public landmarks, directed outdoor geometry and source ranges, shared allowance accounting, existing Belfort chain reuse, direct nearby and campus/park walking, both objectives with unequal departures, source-only/availability refusals, suggestions/tracking, builder reproducibility, preservation of existing costs/calendars and the backup migration with nonempty progress.

Final results: **122 backend tests passed, none skipped, in 501.147 seconds**. The complete desktop/mobile Chrome suite passed, including the new public/indoor choices, precise city points and map bounds, 60/30-second amphitheatre journeys, source-only Corbis–Place d’Armes walking, human-readable saved Amphi B labels, older implicit candidate selections, departure suggestions and tracking. There were **zero page-script errors**; nine map tiles were loaded at the final observation. All tests use writable temporary databases.

Two additional focused checks passed for the public saved-name correction and the changed Room 212–Belfort route. The initial backend run found an obsolete compulsory-bus assertion: the new supported campus walk can reach the same **11:11–11:25 train**, with final arrival **11:26**. The replacement checks the actual sourced walking connection, train times, arrival and existing boarding accounting; no cost or timetable was changed to satisfy it. An initial browser assertion matched a hidden suggestion preview instead of the visible original journey; its scope was corrected while retaining the expected journey text. Final suites passed after these corrections. Earlier logs remain archived separately.

One backed-up working inventory import preserved all **15 existing saved meetings** and their original snapshots; there were no pre-existing progress events in that database. The migration regression separately verifies preservation of nonempty progress. Read-only checks confirm JSON/SQLite equality and integrity, all **99 pre-existing directed edges/costs**, old coordinates, published trips/calendars and the repeated matrix method unchanged. See `output/review/location-expansion-audit.json` and `location-expansion-import.json`. Existing SQLite/HTTP resource-cleanup warnings and canceled map-request diagnostics remain recorded; no failures or assertions were suppressed. Source identities, limits and manual checks are documented in [LOCATIONS.md](LOCATIONS.md).

## Previous verification records

# Verification — scheduled departure suggestions

## Same original train when arrival sets the gathering time

The Ronke regression first reproduced a missing suggestion: the existing same-service search was skipped when original arrival equalled gathering time. The guard now excludes only arrivals after the meeting, preserving inclusive arrival and the original result. Existing inventory gives earliest departure 10:30, the same 11:06–11:21 Belfort train, and meeting arrival/gathering 11:22. Default preparation yields departure **11:04**: 60 seconds of shared access plus 60 seconds remaining train boarding preparation. Final estimated access remains 60 seconds. The original 10:30 departure, 52-minute journey, service and meeting stay unchanged; suggested tracking uses arrival 11:22, not a shifted original arrival.

**26 focused tests passed in 40.955 seconds**, including this exact inventory/calendar case, no-improvement at equal arrival, original-service identity, access/boarding counts, tracking, waiting/departure constraints and unchanged walking suggestions. No full backend/browser suite was repeated for this bounded fix; the results below describe the preceding feature batch. Log: output/review/checks-ronke-focused.log. Read-only boundaries still pass, with no inventory import or saved-record edits. Restart and explicitly recalculate to generate advice for an existing saved plan; historical snapshots are not rewritten.

## Previous scheduled-departure batch

The scheduled-departure focused run passed **23 tests in 5.877 seconds**. These cover later/no later service, transfers, calendar exceptions, a one-second boarding failure, shared preparation, original horizon and inclusive arrival, fixed route/geometry, overtaking events with an independent enumeration, preserved original schedules, unchanged walking advice/forecasts, different checkpoint counts, selected-service tracking, frozen arrival and historical snapshots.

Final results: **108 backend tests passed, none skipped, in 279.171 seconds**. The complete desktop/mobile Chrome suite also passed, with zero page-script errors and no horizontal overflow, including the existing walking flow and a third temporary server for the synthetic later-service example. The browser verifies a 09:20 departure, 09:33 arrival and seven-minute meeting wait, its actual `later` service/calendar record, selected schedule persistence, next-checkpoint instructions, unchanged original arrival/steps/duration and a fixed meeting place/time. Nine map tiles were loaded at its final observation. Tests use disposable writable databases; no production inventory import or database migration occurred.

The current coursework result remains Montbéliard public access at **09:28:02.118**, with original **1682.118 / 1260 / 1682.118-second journeys**. Its early Belfort participant can leave **09:02**, take the original 09:04 train, arrive at the public point **09:21**, and wait about **7m02s**; the advice removes idle origin time rather than fabricating a later service. Walking-only suggestion values and tracking behavior remain unchanged.

Read-only checks confirm the inventory file hash is unchanged, SQLite inventory still matches, all **nine pre-existing saved meetings** and progress records are unchanged, and the repeated matrix/timetable methods, original walking-advice body and meeting calculation are preserved. The code comparison strips only post-selection advice assignments, traversing nested blocks, before comparing meeting logic. This is a focused boundary check, not a new graph audit. Evidence: `transit-audit.json`, `transit-status.json`, `checks-transit-focused.log`, `checks-transit-backend.log`, and `checks-transit-browser.log`. The baseline cleanup logs remain separate. Existing SQLite/HTTP resource-cleanup and canceled tile diagnostics remain recorded; no assertions were skipped or hidden.

Production changes are limited to `solver.py`, `server.py`, and `static/app.js`, plus focused tests, the disposable browser harness and documentation. Behavior and limitations are described in [DEPARTURES.md](DEPARTURES.md).

## Previous completed cleanup verification

# Verification — cleanup, 29 November 2026

## Current run

The interrupted run completed **30 focused checks in 28.204 seconds**, all passing. It was not repeated on resume. The focused checks cover single transfer allowance accounting, an independent simple-path oracle, weighted boarding alternatives, exact horizon boundaries, public choices, required/duplicate names, Room 212 outbound/reverse, source evidence, builder idempotence and preservation of nonempty saved progress.

The final backend run passed **95 tests, none skipped, in 229.950 seconds**. The desktop/mobile Chrome suite passed at **1440×1100** and **390×844**, with **zero page-script errors**, no horizontal overflow and six map tiles at final observation. Tests use isolated writable temporary databases under `tests/tmp`; the working database is never used by test suites. The passing browser suite was not repeated after backend-only test-fixture corrections.

The first backend run reported one failure and one error (95 tests, 270.265 seconds). The unequal real-departure case still correctly chose the library, but its old 1652.151-second expectation used the previous 45-second Campus residual; the current 60-second shared allowance yields **1667.151 seconds**, with bus arrival at 16:34 and an independently asserted **107.151-second final walk**. The snapshot-preservation test modified the alphabetically first edge, which now declares a fixed shared 60-second allowance; changing it to 80 seconds correctly failed validation. The fixture now updates the temporary Room 212 travel estimate instead, preserving the original snapshot assertion. Neither application costs nor assertions were weakened. Both corrected checks passed individually in **34.811 seconds**, followed by the final complete backend pass. The initial failure log is retained as `checks-backend-cleanup-initial.log`.

The browser also verifies required names and duplicate names, public place IDs, adjacent date-order feedback, loading/busy duplicate-submit prevention, default modelled access under Advanced, exact grouped/breakdown totals, absence of technical labels from normal stages, Room 212 confirmation, the current demonstration, explicit earliest/minimax, independent walking inspection, fresh startup with/without saved meetings, original saved progress and historical identity warnings. Recalculation creates a different session and leaves original route steps intact.

`cleanup-audit.json` confirms JSON/SQLite equality and integrity, unchanged sourced edges/coordinates/calendars/trips and reverse Room edges, unchanged repeated matrix closure, and exact preservation of **six saved meetings / zero existing progress rows** against the single cleanup backup. The migration regression additionally preserves a nonempty progress fixture. No second inventory import was made. `cleanup-status.json` is the final checkpoint.

Existing SQLite/HTTP resource-cleanup warnings and canceled tile-request `ConnectionAbortedError` diagnostics remain recorded; they are not hidden or treated as assertion successes. All assertions passed and temporary browser data/caches were removed. Physical access/entrance uncertainty remains a modelling limitation described in DATA.md. No further source investigation or graph expansion occurred.

## Archived verification records

Older totals/costs below are historical, superseded by the cleanup run and current DATA.md.

## Historical: explicit 120-second Room 212 outbound estimate

**87 backend tests passed, none skipped**, in **251.817 seconds** on Python 3.15. **27 focused checks passed first** in **56.567 seconds**. The full native Chrome browser suite also passed at desktop **1440x1100** and mobile **390x844**, with zero page-script errors, no horizontal overflow and six loaded map tiles. Both suites used isolated temporary databases; test directories/caches/screenshots were removed afterward.

The three new regression checks verify one complete `room212__c_path` edge at 120 seconds with `source=user`, `quality=user_estimate`, unknown metres/geometry and an explicit opt-in property; removal of both former outbound legs; no shorter competing outbound path; strict refusal with `disabled_access`, enabled-route warnings, boolean validation of the control property, the unchanged 90-second reverse route, and continuation over the unchanged outdoor network. The builder contract and correction-idempotence tests passed with **44 nodes / 99 directed connections**.

The browser explicitly checks **USER-PROVIDED ESTIMATE** and 120 seconds in detailed instructions, direct Room 212 → c_path at **120 seconds / distance unknown**, reverse c_path → Room 212 at **90 seconds**, and Room 212 → CAMS at **235.169 seconds** only when the inspector's estimate setting is enabled. The planner and inspector controls remain independent. All previous fresh-start, explicit-resume, saved objective/progress, classroom-free confirmation, departure suggestion, access refusal, route highlighting and current-data calculation checks remain in the complete suite.

The complete historical fixture still gives **Montbéliard station at 09:28:32.118**, with **1712.118 / 1200 / 1712.118-second journeys**. The extra 30 seconds outbound walking/access is offset by 30 seconds less waiting before the same scheduled bus. This is a verified schedule result; no outdoor costs or timetable data were adjusted to retain it. The separate unequal real-departure case still chooses library outside.

The bounded-change audit confirmed that the **only routing-edge changes** are removal of `room212__c_ground` and `c_ground__c_path`, and addition of `room212__c_path`. Every other edge, all other nodes, candidate flags, coordinates, trips and calendars match the pre-change inventory. Room-node/user-source evidence and the current-model metadata describe the new estimate. JSON/SQLite equality and `PRAGMA integrity_check` passed.

Estimate filtering, structural failure classification and warning inclusion now recognize `requires_estimates=true` in addition to the existing unverified category. This keeps the new edge honestly classified as a user estimate without silently enabling it in strict mode. The validator rejects a non-boolean flag. The repeated matrix closure, journey construction, timetable instantiation, availability/horizon/meeting scoring, coordinated departures and manual progress are unchanged: source-function comparisons against `output/review/solver-before-room212.py` passed, and `solve` differs only in its warning predicate. No indoor research or geometry inference was performed.

Before import, the working database was backed up to **`database/backups/campus-before-room212-outbound-20261128T195204426443Z.sqlite`**. All **five saved sessions and zero pre-existing progress-event rows** match that backup exactly; historical requests/results/steps are not rewritten. The migration fixture also retains nonempty progress. Earlier backups and source snapshots remain intact. Evidence: `output/review/room212-import.json`, `room212-audit.json`, `network-before-room212-outbound.json`, and the focused/backend/browser logs. The earlier 84-test backend/browser logs were retained with `-before-room212.log` suffixes.

Existing nonfatal SQLite/HTTP cleanup warnings and canceled tile-request diagnostics remain. Restart the real server before checking the new estimate control (`Ctrl+C`, `py -3 -B server.py`, then browser Ctrl+F5); no database reset or further import is needed.

## Previous baseline: practical access and fresh normal startup

**84 backend tests passed, none skipped**, on Python 3.15 in **259.122 seconds**. The **24 focused source/access/migration/API checks passed** first in **43.760 seconds**. This preserves the previous 75-test coverage and adds nine checks for split sections, independent residual-policy calculation, the shared Acropole crossing, direction-specific Belfort platforms, restaurant residual access, strict availability of outdoor sections, saved-plan listing/explicit resume and new calculations reading changed inventory rather than borrowing an old result.

The full headless Google Chrome suite passed at **1440x1100** and **390x844**, with **zero page-script errors**, no horizontal mobile overflow and six loaded map tiles at the final observation. It used two isolated temporary databases/servers: one initially empty, the other seeded with a genuine historical plan calculated from the retained pre-correction inventory. It checked:

- Fresh startup without saved meetings: two blank names/origins, current departure time, no result, no automatic session, no resume offer, and the historical coursework fixture collapsed/invisible in normal flow.
- Reload with saved meetings/browser storage: still a fresh planner with no result; explicit Resume restores the stored objective, request, route steps, tracking basis and manual progress. A separate historical-server origin verifies that a saved plan is offered even without a browser-local saved pointer, but no result appears until Resume is clicked.
- Historical bus-road restaurant snapshots retain their exact times/steps and correct old overlay/reference warning. Current candidate/matrix labels continue to identify the actual restaurant separately.
- Explicit coursework loading, earliest/minimax selection, unchanged saved-choice semantics, assumptions disabled/refusal, source comparison, grouped routes, optional location confirmation, progress reports/reload, frozen report-based forecasts and mobile layout.
- Exact breakdown totals: mapped walking, indoor/residual access, remaining waiting, boarding allowance and rides sum to the original journey time. Boarding is split out of the existing wait, not added again.
- Matrix direct-edge counts **77 without / 100 with unverified access**, readable three-decimal completed values and independent access controls. Room 212 → CAMS is **205.169 s** only with estimates enabled; C outside → library remains **63.366 s**.
- A current-time walking calculation and adopted departure suggestion retain the same destination/route; C outside and parking → library remain **63.366/149.137 s**, with **85.771 s** suggested delay for the shorter walk.

Observed historical-fixture result using current data: **Montbéliard station at 09:28:32.118 Europe/Paris on 26 October 2026**, individual durations **1712.118/1200/1712.118 s**. Earliest and explicit minimax agree for these equal departures. The old 09:29 assertions were updated to this independently checked model result, without tuning source data. The separate unequal real-departure case (Acropole/C outside/library, 2 November 16:08/16:09/16:11) now chooses **library outside**, with **1652.151/63.366/0 s** individual journeys.

Two browser issues were resolved before the final complete pass. First, completed matrix sums displayed binary floating-point noise (`205.16899999999998`); the inspector now formats values to the stored three-decimal precision without changing calculation/boundary logic. The original numeric expectation remains. Second, a refusal check exceeded its old 20-second heading deadline under concurrent load. A focused native-Chrome check verified HTTP 200, `feasible=false`, `no_common_destination` and the correct heading in **16.897 seconds**. The full test now waits for the completed API response (60-second limit), asserts that exact refusal response, then checks the heading. No refusal assertions were removed or weakened. The complete subsequent browser run passed.

The independent read-only audit verified **116 directed OSM geometry segments** plus **12 provider-sourced directed outdoor sections**, their endpoint normalization and geometry-derived costs. Campus generated access points are confirmed on their recorded source segments within 0.15 m precision. Provider sections are checked against their recorded shape ranges. Residual distances/geometry remain null. JSON and SQLite payloads match, integrity check passes, and published GTFS trip fields/calendars are unchanged after restoring the explicit `gtfs_destination` overlay for the distinct Belfort arrival platform. `solver.py` remains byte-for-byte unchanged, covering the repeated matrix, constraints, objective and progress logic.

The new pre-import backup is `database/backups/campus-before-practical-access-20261128T192353865164Z.sqlite`. All **five saved sessions and zero pre-existing progress-event rows** match it exactly after import. The migration test additionally preserves a nonempty progress-event fixture and its original request/result JSON. Earlier backups and `network-before-mobility.json` were not overwritten. The immediate pre-access inventory is retained as `output/review/network-before-practical-access.json`.

All test databases, screenshots and tile caches were isolated beneath writable `tests/tmp`; none used the working database. Existing Python SQLite/HTTP ResourceWarnings and canceled tile-request ConnectionAbortedError messages remain nonfatal. Server diagnostics are retained separately in `output/review/checks-browser-server.log`. Logs include `checks-focused.log`, `checks-backend.log`, `checks-browser.log`, the two unsuccessful browser-attempt logs, the focused refusal probe, and `practical-inventory-audit.json`.

Repeat the isolated checks with:

```powershell
py -3 -B output/review/run_checks.py focused
py -3 -B output/review/run_checks.py backend
py -3 -B output/review/run_checks.py browser
```

Restart the real app with Ctrl+C, `py -3 -B server.py`, then Ctrl+F5. No reset or new import is needed. Check fresh blank/current-time startup; explicit Resume of an old plan; New meeting followed by a current walking calculation; strict versus estimated access in the matrix; and the split walking/access/wait/boarding breakdown. The classroom-free confirmation remains unchecked for new plans and coursework loading. Physical entrance/crossing/indoor access remains provisional, as specified in DATA.md.

## Mobility-data correction: final integrated verification

**75 backend tests passed, none skipped**, on Python 3.15 in **166.568 seconds**. This includes the previous 60 tests and 15 new source/reduction/migration checks. The new focused suite passed first (15 tests, 29.850 seconds); an independently targeted inspector check also passed after updating the expected graph inventory counts (1 test, 2.988 seconds).

The first full backend run passed 74 tests and failed one stale inspector assertion expecting 13/24 direct edges from the old graph. The assertion now checks the exact new counts, **61 strict / 72 including unverified access**, alongside the original unreachable/direct/completed matrix and access-control checks. No assertions were weakened or skipped. The complete subsequent run passed all 75. An earlier focused command loaded the old inventory because nested-shell environment setup failed; the disposable runner now passes the draft path and writable temporary root directly in the subprocess environment, and the focused run was repeated successfully.

The full **headless Chrome desktop/mobile suite passed** at **1440x1100** and **390x844**, with zero page-script errors, no horizontal mobile overflow and **six loaded map tiles** at the final observation. It retains all prior workflows and additionally verifies:

- Actual restaurant footprint, courtyard approach and bus-road reference are distinct; the road/courtyard are absent from meeting candidates.
- Current matrix costs, 72 direct edges with assumptions enabled, and independent strict-mode refusal.
- A source-based walking example: C outside → library **63.366 s**, parking → library **149.137 s**, and the shorter walk's optional departure delay **85.771 s**. Destination, route steps and gathering time remain unchanged when choosing a tracking basis.
- A real historical restaurant-road plan seeded into the disposable database from the pre-correction inventory. Reload retains its exact saved steps/times, labels it as a legacy bus-road reference rather than a confirmed gathering place, and plots the historical reference at the old road coordinate. The current matrix/candidate labels remain distinct.
- The complete example still yields **Montbéliard station, 09:29 Europe/Paris on 26 October 2026, 1740/1200/1740 seconds (29/20/29 minutes)** under earliest and explicit minimax. This was observed after correction; no data were tuned to preserve it.

Chrome initially failed to launch under the sandbox (`spawn EPERM`). The authorized suite was rerun with browser-launch permissions and passed in full. A temporary fixture connection was explicitly closed to permit Windows cleanup. The test databases, screenshots and tile caches were isolated under writable `tests/tmp` and removed after verification. The working database was not used by either suite. Existing SQLite/HTTP cleanup ResourceWarnings and canceled tile-request `ConnectionAbortedError` messages remain; they did not fail the completed checks.

New regression coverage includes a faster route with more hops than the slower route, preservation of parallel corridors/IDs, asymmetric pedestrian directions, reversed geometry/instruction order, shared-street foot permission overriding vehicle restrictions, exclusion of pedestrian-area boundaries/building outlines as line paths, continuous source geometry and consistent model costs, restaurant access gaps, preserved 45/300-second opt-in assumptions, GTFS coordinate retention, endpoint snapping, rejection of the zero-time Belfort transfer result, idempotent correction, and builder consistency. A real Room 212 → Belfort train journey checks transfer walking **plus** bus/train boarding allowances; strict mode rejects its unsupported access. A temporary database with nonempty saved progress verifies exact preservation and the pre-import backup.

The independent source audit checked **112 directed OSM segments** against ordered source node/way membership and pedestrian direction. It confirmed unchanged 727 timetable records/calendars, identical saved-session/progress rows against the single working backup, and a byte-for-byte unchanged `solver.py`. Final JSON/SQLite payload comparisons and `PRAGMA integrity_check` passed. Working import backup: `database/backups/campus-before-mobility-20261128T183523880000Z.sqlite`; **five saved sessions, zero pre-existing progress-event rows** retained.

Logs and evidence: `output/review/checks-focused.log`, `checks-inspector.log`, `checks-backend-initial.log`, `checks-backend.log`, `checks-browser.log`, `inventory-audit.json`, and the retained source responses under `output/review/sources/`. To repeat this batch's disposable checks from the project root:

```powershell
py -3 -B output/review/run_checks.py focused
py -3 -B output/review/run_checks.py backend
py -3 -B output/review/run_checks.py browser
```

The browser runner uses the installed bundled Playwright module and Google Chrome paths on this machine. It creates its own temporary server/database and a historical-plan fixture; it never imports into the working database. The retained pre-correction inventory is required for that historical fixture. These checks establish software behavior and source consistency, not surveyed entrance access, classroom availability, accessibility or real-world arrival accuracy.

Restart only: stop the old server with Ctrl+C, run `py -3 -B server.py`, then Ctrl+F5 in the browser. Do not reset SQLite or repeat the inventory import. Manually load the complete example; inspect C outside → library in the walking matrix; toggle its access setting for Room 212 → CAMS; inspect the unresolved restaurant candidate and a retained older plan if available. Leave Room 212 unchecked unless confirming that the classroom is free.

## Integrated functional batch: optional room, coordination, forecasts and inspection

The integrated backend suite passed **60 tests, none skipped**, on Python 3.15 (58.546 seconds). This retains the previous 42 tests and adds 18 focused checks for optional Room 212, walking-only departure suggestions, report-anchored forecasts, tracking timing persistence, transit refusal and walking inspection. Focused checks ran during implementation before this full integrated run.

The full desktop/mobile browser suite passed against an isolated temporary database at 1440x1100 and 390x844. It exercised all earlier workflows plus:

- Room 212 initially unchecked and excluded from the example; classroom-free confirmation; existing 90-second outside-to-room journey with assumptions enabled and unknown distance; disabled-access refusal; saved selection; unchecking to leave no candidate.
- A real campus walking-only case (63.3/157.3 seconds to the library) with a 94-second later-departure suggestion. Adopting suggested timing survives reload without changing destination, meeting time or route steps. Refreshing a started unfinished walk preserves its report-based forecast.
- Walking-only inspector labelling, direct edges, initial absent versus completed 63.3-second route, concatenated instructions, and Room 212→CAMS changing from unreachable to 216.6 seconds only in the inspector's own access setting. The planner's access control remains independent.
- The original complete demonstration: Montbéliard station at 09:29, durations 29/20/29 minutes, unchanged route steps under earliest/minimax, and Room 212 still excluded as a destination unless selected.

The first integrated browser attempt stopped at an ambiguous test locator after nesting the direct-edge panel inside the existing inspector. Both summary locators were scoped to the intended parent panel; no assertions were removed or weakened. The subsequent full run passed with zero page-script errors, no mobile overflow and four loaded map tiles. The temporary server logged 54 canceled-map-request connection-aborted messages. Existing Python resource-cleanup warnings remain; these did not fail either suite.

Checkpoint tests explicitly cover early/on-time/late reports, refresh invariance, an overdue checkpoint, the five-minute stale boundary, conditional unstarted plans, already-there reporting, frozen completed arrivals, suggested versus original tracking timing, boarding reports, absent boarding reports and boarding allowances. Suggestions preserve the original request cutoff and availability/meeting duration; transit/wait/zero-movement journeys are not shifted. The 172-second illustrative walk yields 09:52:53 for a 09:55:45 gathering.

The working database was backed up to `database/backups/campus-before-functional-batch-20261128T162333Z.sqlite`. Its Room 212 payload alone was updated transactionally, preserving all five saved session rows and the existing progress-event rows. Inventory comparisons confirm JSON/SQLite consistency. All other node fields, flags, edges, geometry, costs, services and trip records are unchanged. The matrix closure and timetable/route-construction functions match the pre-batch source. Temporary test databases, screenshots and tile caches are removed after verification; the working backup is retained.

## Earliest gathering default

All **42 backend tests passed** on Python 3.15 after changing the new-plan and omitted-request default to earliest gathering. This includes all 39 tests from the horizon stage, updated to explicitly request minimax where that objective is under test, plus three additional tests. No tests were skipped. The full suite ran against unique disposable databases under writable `tests/tmp`, using the command below.

- The solver and HTTP API select N at 09:21 for the agreed unequal-departure example when objective is omitted; explicit earliest is identical. Explicit minimax selects M at 09:30. Alice leaves at 09:00, Bob at 09:20; availability, horizon and meeting duration are respected.
- Equal earliest scores preserve the stable destination-ID rule, even when the chosen destination has a longer maximum journey. No minimax secondary objective is introduced.
- A stored minimax result with a legacy omitted-objective request retains its exact request/result JSON after restart, retrieval and creation of a new earliest plan.
- The complete demonstration selects Montbéliard station at 09:29, with durations 1740/1200/1740 seconds (29/20/29 minutes). Default earliest and explicit minimax produce identical route steps.
- Existing horizon boundaries, separate meeting duration, allowed modes, calendars, candidate comparison, failure explanations, matrix closure, persistence and progress checks still pass.

The full `tests/browser.cjs` acceptance workflow passed with installed headless Google Chrome using a separate temporary database. It verifies initial earliest selection, the complete-example button resetting an explicit minimax choice to earliest, objective-aware hints, switching to minimax, preserving the earlier saved plan, restoring earliest/minimax choices, and restoring legacy forms without an objective from the saved result. Repeated reloads retain browser storage and the same saved plan. All previous desktop/mobile, route, optional location, progress, matrix and refusal checks ran as well. The run reported zero page-script errors, no mobile overflow and four loaded map tiles. The temporary server logged 39 connection-aborted messages from canceled map requests; these did not fail the checks. Existing Python resource-cleanup warnings remain as described below.

All test databases, screenshots and temporary tile caches were removed. Scope checks confirmed that the solver differs only in its omitted-objective default; its matrix, route construction, scoring formulas and progress function are unchanged. The existing `database/campus.db`, mobility data and candidate flags remain unchanged. UI restoration is adjusted only to preserve saved plans/choices while rebuilding the form; saved sessions are never migrated or recalculated during restoration.

## Complete-journey horizon correction

All **39 backend tests passed** on Python 3.15: the original 33 tests (including all five database/HTTP tests previously blocked by temporary-directory permissions) and six new journey-horizon tests. No tests were skipped. The new checks cover:

- A 40-minute walk excluded by a 30-minute horizon and restored by a one-hour horizon.
- Initial walking, waiting, bus, walking transfer, waiting, train and final walking sharing one elapsed journey limit; the 40-minute journey is excluded at 30 minutes and restored at one hour.
- Walking and multimodal arrival exactly at the horizon accepted; arrival one second later excluded.
- Availability end taking precedence over a larger horizon, with arrival exactly at availability end accepted for a zero-duration meeting.
- Meeting duration checked separately: a 30-minute journey can be followed by a 10-minute meeting outside the journey horizon if shared availability permits it; insufficient meeting time still rejects the plan.

The existing complete-example HTTP test now also asserts Montbéliard station, individual durations **1740/1200/1740 seconds (29/20/29 minutes)** and gathering at **09:29 Europe/Paris on 26 October 2026**.

Tests ran against unique disposable SQLite databases under the writable `tests/tmp` directory. To repeat from PowerShell:

```powershell
$env:CAMPUS_MEET_TEST_TMP = Join-Path $PWD 'tests\tmp'
py -3 -B -m unittest discover -s tests -v
```

The fixture creates directories with inherited permissions instead of the restrictive Windows ACL created by `tempfile.TemporaryDirectory`. It validates the resolved cleanup path and collects unreachable SQLite connection cycles before removing each test directory, avoiding Windows file-lock cleanup errors. Without `CAMPUS_MEET_TEST_TMP`, it uses the system temporary directory as its parent. The existing `database/campus.db` is never used by these tests.

Python 3.15 reports ResourceWarnings about existing SQLite connections and HTTP error responses being cleaned up implicitly. These warnings do not fail the tests; changing runtime connection management is outside this horizon-only stage.

The unchanged `tests/browser.cjs` acceptance workflow also passed with installed headless Google Chrome against a separate temporary database: desktop 1440x1100 and mobile 390x844, the complete example, names/location suggestions, candidate comparisons, route highlighting, progress/reload, access-estimate refusal and matrix inspection. It reported zero page-script errors, no mobile overflow and four loaded map tiles at the final check. Some canceled tile requests produced Windows connection-aborted server messages and some external tile requests timed out; the acceptance checks still passed. All temporary databases, tile caches and screenshots from this run were removed.

SHA-256 checks before and after verification confirmed that `database/campus.db` and `data/network.json` remained byte-for-byte unchanged. The matrix loop, route instructions, meeting objectives and candidate flags were not changed.

## Earlier backend verification: 33 tests passed

Run from the project root:

```bash
python -m unittest discover -s tests -v
```

| Area | Executed verification |
| --- | --- |
| Class closure | Initial identity/direct/absent values; preserved initial matrix; a chain requiring repeated changing passes; final unchanged pass |
| Path consistency | Corresponding distance/text/edge sequence for the fastest-time route; asymmetric directions; unreachable pairs |
| Independent oracle | 35 seeded small graphs checked against exhaustive simple-path enumeration for every OD pair |
| Event semantics | Zero-time event connectors, unknown-distance propagation, full walking→wait→bus→wait→train sequence |
| Meeting selection | Minimax differs correctly from sum; already-together zero-time destination; ties and exact duration/window boundary |
| Departure objectives | Unequal departures give the expected difference between minimax duration and earliest absolute gathering |
| Schedules | Waiting after reaching the stop; missed transfer takes the later train; per-person allowed modes; service removals/additions; out-of-date services not extrapolated; 24+ hour overnight GTFS times |
| Evidence policy | Unverified links are explicitly opt-in; strict mode refuses the unsupported Room 212 journey |
| Real snapshot | 16 physical nodes, 727 corridor trip records; complete example chooses Montbéliard station and includes walking, wait, bus and train |
| Manual progress | Checkpoint deltas, frozen actual arrival, potential missed departure invalidates ETA, explicit boarding retains onboard ETA |
| Persistence | Validated/transactional imports, rejected import preserves inventory, ordinary initialization retains edits, integrity check passes |
| Sessions/API | Saved progress restored, boarding reports persisted and duplicate boarding rejected, route snapshot unchanged after inventory import, assets and JSON responses, path/origin/request rejection |

The tests use temporary databases. They do not reset the delivered or user's database.

## Browser: actual Chromium checks passed

`tests/browser.cjs` was run against the Python server using an actual headless Chromium browser, including desktop **1440×1100** and mobile **390×844** viewports.

The executed workflow covered:

1. Load the page, participant controls, geographic markers and bundled map assets.
2. Click Try the complete example and verify the Montbéliard-station result and three route cards.
3. Verify bus/train instructions and explicit access-estimate opt-in.
4. Highlight the Belfort route and confirm the map bounds contain the Belfort coordinate.
5. Report start/first walking step; reload and verify persisted progress.
6. Disable unverified links and verify refusal of the unsupported indoor journey.
7. Recalculate the example; open initial/completed matrices and inspect an identity cell.
8. Switch to mobile width and verify no horizontal page overflow.
9. Verify no page-script errors.

Desktop/mobile renders were inspected during development. The initial date-input overflow was corrected, and map view changes now apply immediately so the selected route stays in frame. Standard OSM raster tiles were observed loading through the on-demand cached endpoint; network loading was partial/variable in this environment. Bundled vector context, outlines, markers and route overlays remain available when tiles are unavailable. No claim of guaranteed external tile availability is made. Development screenshots are not part of the deliverables.

Browser tests are optional developer tooling and require Playwright/Chromium. They are not runtime dependencies. The test uses `APP_URL`, an optional `CHROMIUM_PATH`, and temporary screenshots unless `SCREENSHOT_DIR` is set.

## Packaging checks

The source files compile / pass JavaScript syntax checks. The delivered SQLite database passes `PRAGMA integrity_check`, contains the compact inventory/schedules and has **zero saved participant sessions**. The archive is extracted to an independent folder and the Python suite is run from that extracted folder before delivery. Tile caches, national source ZIPs, screenshots and Python cache files are excluded.

## What these checks do not establish

They validate calculation, UI behavior and persistence—not the truth of an unverified entrance, crossing, station transfer, opening condition or field measurement. There was no on-site walking trial and no live disruption/cancellation integration. Rail distance remains unknown. Manual reports are user assertions, not GPS/sensor evidence.

## Refinement verification

Five additional backend tests distinguish: no selected candidates, disabled estimated access, a stored network gap even with estimates, no scheduled journey on the selected day, and insufficient shared time despite reachable destinations. Structural diagnosis never substitutes for the dated journey solver.

The updated browser workflow checks named starting markers before planning and after failure, visible meeting length versus collapsed advanced controls, clearing old results after input changes, per-candidate failure explanations, and correct zero/unknown/partial-distance labels.

On 2 November 2026, the refinement browser workflow passed in Chromium 143 at desktop 1440x1100 and mobile 390x844. It reported zero page-script errors, no mobile overflow, and four loaded raster tiles at the final observation. Both rendered layouts were inspected. Tile loading remains dependent on external connectivity.

## Agreed usability update checks

Three additional backend tests verify per-candidate individual times, unchanged minimax selection, unreachable and time-window-excluded alternatives, and the exact two-campus/one-Acropole screenshot scenario (5/29/27 minutes to Montbéliard station, gathering 16:38).

Browser acceptance covers visible names and numbering after removal/addition; simulated position confirmation without automatic origin replacement; exclusion of rooms; poor accuracy, outside coverage and denied permission; shorter grouped routes and preserved summed durations; complete candidate comparison; collapsed evidence/progress and persisted reports. These checks use simulated geolocation, not a real-device location survey.

The complete usability browser workflow passed on 2 November 2026 in Chromium 143, at desktop 1440x1100 and mobile 390x844. It observed four loaded raster tiles at the final check, no page-script errors and no horizontal mobile overflow. Rendered page and route-card screenshots were inspected. A focused grouping check also confirmed that stairs remain identified while consecutive walking durations are summed without altering the route.


## 29 November 2026 — focused state/navigation stabilization

Four meeting metadata checks passed (16.877 s): optional/trimmed title, identical route snapshots with/without title, untitled legacy snapshot preservation, validation and cross-guest denial. Existing Python 3.15 SQLite ResourceWarnings remain; no assertions failed.

Eight desktop/mobile browser groups passed (1440×1000 and 390×844), with no page errors: actual insufficient shared availability → review/edit/Apply → successful calculation; collapsed diagnostics and request-error retry; marker inspection/selection and shared start/destination popup; stored geometry and route pane above features; Meet/Track and mobile map fitting; New meeting preserving earlier progress and explicit Resume; dirty-plan notice without discarding saved results; named/unnamed titles, navigation alignment, algorithm inspector and removal of the public coursework control. The initial reproduction confirmed hidden-overflow/zero-padding failure markup and a Meet popup that cleared the loaded result. Mobile checks also found and corrected coincident-marker inspection. Test-harness visibility/settling failures were investigated before the final passing run.

Artifacts: `output/review/stabilize-20261129/verification.json`, logs and desktop/mobile screenshots. All write checks used disposable databases. No working database change, schema migration, inventory update, production recalculation or unrelated full regression run. Solver, store, schema and network JSON hashes match the pre-change versions.

Repeat only when relevant to later edits: `py -3 -B tests/test_meeting_metadata.py`; `py -3 -B tests/stabilization_check.py` (existing Playwright/Chrome tooling). The browser runner also accepts `mobile` for a remaining mobile-only check.


## 29 November 2026 — focused usability pass

Six desktop/mobile browser groups passed using retained journeys and disposable databases: complete participant Apply/Cancel and overnight validation without calculation; guest profile/sidebar/footer; actual wheel zoom and outside-panel scrolling (touch handler enabled and emulated pinch dispatched); grouped tracking and individual reporting. A final desktop follow-up passed after correcting focus into closed Technical details. No unrelated suites were repeated. Application JavaScript syntax passed.

The retained fixture uses T2 and 15 underlying steps, displayed as three stages (walk, departure wait + bus, walk). Every explicit advance incremented exactly one checkpoint; stages completed only after checkpoints 4, 6 and 15. Boarding semantics, original steps/place/time, recorded progress and frozen actual arrival were preserved. The API has no grouped completion action: multi-step stages still require explicit internal reports under Technical details. No synthetic reports or timestamps were sent.

Frontend files only changed in the application. Backend/store/solver/schema/network hashes are unchanged; the working database was not touched. Screenshots and exact coverage: `output/review/usability-20261129/verification.json`. Focused runner for future relevant changes: `py -3 -B tests/usability_check.py` (existing Playwright/Chrome tooling).


## 29 November 2026 — collaborative guest plans and stage endpoints

Passed 18 new focused collaboration tests in incremental batches, 11 existing guest tests, 4 metadata tests and 3 transit-tracking API tests: **36 backend cases**. Coverage includes preview/accept/revoke/expiry, duplicate names/one slot, role/CSRF/unrelated-history denial, readiness/stale/lock rules, racing edits/calculation/start, idempotent concurrent stage reports, legacy partial reports, transit projections, selected walking stage timing and compact status without route/history/inventory reloads. Existing Python 3.15 SQLite ResourceWarnings remain; no assertions were skipped.

Four paired desktop/mobile browser groups passed the complete invitation→personal Save→organiser publication→recalculation→own tracking flow. Six affected existing usability groups passed with genuine stage endpoint assertions. Four final state checks passed reload preservation, role-aware map/ordinary Resume, and retained selected transit snapshots without repeated full requests. Per-card refresh preserved focus/disclosures/scroll. JavaScript/Python syntax checked. All write tests used disposable databases; no unrelated routing suites or production calculations.

The one-time working migration backed up and preserved 19 sessions, 27 progress events, one guest and all original tables; no historical memberships were inferred. Exact evidence: `output/review/collaboration-20261129/verification.json`. Future focused commands: `py -3 -B tests/test_collaboration.py`; `py -3 -B tests/collaboration_check.py`; optional remaining state check `py -3 -B tests/collaboration_check.py state` (existing Chrome/Playwright tooling).
