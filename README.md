# Campus Meet

**Collaborative multimodal meeting planner for Montbéliard and Belfort, France.**

Campus Meet helps groups choose a feasible shared meeting location based on individual starting points, departure times, transport options and availability.

**[Live application](https://campus-meet-beta.vercel.app/)**

## Application preview

### Plan a meeting

Configure participants, starting locations and availability on an interactive campus map.

![Campus Meet planning interface](docs/assets/plan.png)

### Meet

Review the selected meeting location, gathering time and individual itineraries.

![Campus Meet calculated meeting results](docs/assets/meet.png)

### Track

Follow planned journey stages and manually report progress.

![Campus Meet journey tracking interface](docs/assets/track.png)

### Mobile experience

<img src="docs/assets/mobile-welcome.png" alt="Campus Meet mobile welcome screen" width="280">

*Original application captures from the project demonstration. Map data © OpenStreetMap contributors.*

## Features

- Interactive Leaflet map with OpenStreetMap context.
- Walking, scheduled bus and train journey planning for up to eight participants.
- Earliest gathering optimization and an alternative minimax objective.
- Individual itineraries, candidate comparisons and coordinated departure suggestions.
- Guest-based invitations, shared planning, saved meetings and manual journey progress.

## Technical approach

The Python solver uses repeated X/Y/Z matrix relaxation method on walking and timetable-event graphs. It evaluates feasible meeting candidates against each participant's availability and required meeting duration. The default objective minimizes the time when everyone has arrived; minimax instead minimizes the longest individual journey.

The current documented network contains **53 nodes, 132 directed walking/access edges, 19 public starting places and 11 default meeting destinations**, plus an optional confirmed classroom.

| Layer | Implementation |
| --- | --- |
| Interface | HTML, CSS, JavaScript, Leaflet |
| Routing and API | Python, repeated matrix relaxation, timetable events |
| Local persistence | SQLite |
| Hosted configuration | Flask WSGI entrypoint, Vercel, Supabase PostgreSQL |
| Mobility data | OpenStreetMap and downloaded GTFS schedules |

## Example

In the documented planning scenario, three participants departing at 09:00 from Room 212, Belfort-Ville and the campus library approach gather at Montbéliard station at approximately 09:28:02. Their respective journeys take about 28 minutes, 21 minutes and 28 minutes. This is a reproducible planning scenario using the supplied network and explicit access estimates, not a live travel forecast.

## Run locally

Requires Python 3.10 or newer. From the repository root:

```bash
python -m pip install tzdata
python server.py
```

Open http://localhost:8000. On Windows, use `py -3` in place of `python` if needed. A fresh local database is initialized automatically; private working databases are not distributed.

## Verification and limitations

The project records backend and desktop/mobile browser acceptance checks in [TESTS.md](docs/TESTS.md). Timetables are snapshots, some entrance and platform access times are estimated, and progress is manually reported. There is no live disruption feed, automatic rerouting or surveyed indoor navigation.

## Authors

- Boluwatife Abiona
- Cynthia Ayetolou


## Further documentation

- [Implementation summary](docs/IMPLEMENTED.md)
- [Technical report](docs/REPORT.md)
- [Data and modelling assumptions](docs/DATA.md)
- [Demonstration scenarios](docs/DEMO.md)
- [Collaboration](docs/COLLABORATION.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Data and software attribution](docs/ATTRIBUTION.md)

---

<details>
<summary>Detailed implementation and operational instructions</summary>

## Campus Meet Montbéliard ↔ Belfort

Current location network: **53 nodes / 132 directed walking-access edges**, **19 public starting places** and **11 default meeting destinations** plus optional confirmed Room 212. Place d’Armes and Place Georges-Corbis remain in the Belfort graph for transit and historical snapshots but are no longer choices for new plans. See [LOCATIONS.md](docs/LOCATIONS.md).

Cleanup complete: one shared access allowance, public location choices, readable grouped directions and explicitly preserved historical snapshots. See [current data policy](docs/DATA.md), [verification](docs/TESTS.md) and [manual demonstration](docs/DEMO.md).

A simpler multimodal version of the coursework application: **walking + bus + train**, a real OpenStreetMap interface, a small Building C example and the professor's repeated X/Y/Z matrix algorithm.

**Start with `docs/IMPLEMENTED.md` for a plain-English implementation summary.** This folder is the revised project; you do not need the earlier `campus-rendezvous` version or the past students' files.

The current practical-access model separates mapped outdoor walking from explicit residual entrance/platform estimates, timetable waiting and boarding allowances. The CROUS building, courtyard approach and old bus-road reference remain distinct. Positive outdoor sections are retained even when the final interface is unmapped; estimated interfaces are enabled for new plans, can be disabled under Advanced settings, and share one disclosed 60-second allowance per walking transfer. See [data findings and before/after costs](docs/DATA.md).

Room 212 → the existing Building C outside-path point now uses your **90-second complete outbound planning estimate**, replacing the prior 120-second estimate and older outbound assumptions. It is clearly user-provided and remains controlled by the modelled-access setting, with unknown distance/geometry. Reverse costs and saved historical routes are unchanged. No further indoor investigation is needed.

After updating this folder, stop the old server with **Ctrl+C**, run `py -3 -B server.py` again and refresh the browser (**Ctrl+F5**). The working SQLite inventory has already been updated and backed up; do not delete it or run another import just to restart. Saved meetings/progress and their original route snapshots are retained. An older plan involving the former restaurant point is labelled as a legacy bus-road reference; recalculate deliberately to use corrected data.

For a fresh private GitHub clone, follow [sharing/setup instructions](docs/SHARING.md) and [HANDOFF.md](HANDOFF.md). Private databases/backups are intentionally not shipped.

## Run on Windows

1. Extract the archive. Open a terminal inside **`campus-meet`**, where `server.py` is located.
2. Use Python **3.10 or newer**. Install timezone data once (needed on many Windows installations):

```powershell
py -3 -m pip install tzdata
```

3. Start:

```powershell
py -3 server.py
```

4. Open **http://localhost:8000**. Keep the terminal running. Stop with **Ctrl+C**.

If your installation uses `python`, substitute that for `py -3`. Do not open `static/index.html` directly: the interface needs the backend.

## Run on Linux / macOS

```bash
cd /path/to/campus-meet
python3 server.py
```

If the server reports missing timezone data, run `python3 -m pip install tzdata`. All other Python components are standard-library modules. No Flask, Streamlit, Pandas, API token, Node or routing package is needed to run the app.

Port busy? Run `python3 server.py --port 8001`, then open http://localhost:8001.

## Start a normal meeting

See [guest entry, ownership, migration and restart requirements](docs/GUEST_ENTRY.md). Existing ownerless meetings/progress remain preserved privately and are not assigned to new guests.

First visit opens the landing page and guest-name form. Guest setup and later fresh plans start one participant with the editable guest display name, a blank starting place, current dates/times, earliest gathering and no calculated result. Refresh retains the guest-scoped draft. Optionally enter a meeting name, which titles Saved, Meet and Track without changing routes. Enter required participant names (duplicates are allowed), choose public starting places, enter availability and calculate. Every feasible calculation is saved automatically. Modelled access is enabled; source-only restriction is under Advanced settings. Use **New meeting** to clear the visible form/result without deleting saved records. **Resume saved meeting** explicitly loads a chosen stored request, original result and progress; startup never resumes it automatically. **Delete selected meeting** permanently removes only the selected saved meeting after confirmation, including its recorded progress. Earlier-data plans are flagged. Recalculating creates a new session from current data and reviewed location choices without overwriting the original snapshot.

Normal choices expose public physical places; timetable boarding and routing references remain internal. New plans enable **Allow modelled access** under Advanced settings; turn it off for source-only routing. Detailed steps state their basis. One shared 60-second allowance covers minor uncertainty per complete walking transfer and counts toward boarding preparation. The time breakdown keeps walking, estimates, remaining waiting, boarding and rides distinct.

## Reproduce the historical coursework fixture

The historical scenario remains in internal test fixtures and coursework documentation; its public card and navigation entry have been removed. Existing saved snapshots are preserved (owned meetings remain resumable; ownerless records remain private). The retained scenario uses:

- Room 212, Building C;
- Belfort-Ville train stop;
- The mapped path beside the campus library;
- Departure **26 October 2026, 09:00 Europe/Paris**, availability until 12:00;
- Walking, bus and train enabled; a 10-minute meeting;
- **Explicit access estimates enabled** for this example.

With the current inventory, the result is **Montbéliard station**, gathering at approximately **09:28:02**. Journeys take approximately **28m02s, 21m and 28m02s** respectively. Room 212/library participants use bus T1; the Belfort participant uses a scheduled train. This changed from the earlier 09:29 result; costs were not tuned to preserve it. Select **Show this route** to highlight each person's journey.

This is a complete *planning scenario*, not a claim of surveyed access. It deliberately enables marked access assumptions. Supported outdoor portions use source geometry at 1.3 m/s; minor interfaces share one 60-second allowance. Room 212's complete outbound connection is separately estimated at 90 seconds. Turn off **Allow modelled access** under Advanced settings to exclude uncertain interfaces while retaining supported outdoor sections.

The earlier approximate one-minute ascent is retained only in the existing reverse route. Outbound Room 212 → c_path is now the single 90-second user-provided estimate; it does not add separate descent/exit costs. Distances and indoor geometry remain unknown.

## Interface

1. Add/remove participants (maximum 8), enter required names and select public starts by dropdown or map marker. Duplicate names remain separate participants.
2. Choose each person's transport modes. Walking remains enabled for access.
3. Enter departure and availability-end times. Inputs use the browser's displayed timezone; schedules use Europe/Paris.
4. Set Meeting length and check the Possible meeting places. The default chooses where everyone can gather earliest, using each person's departure time. Advanced settings offers Minimize the longest individual journey (minimax), the search horizon and boarding allowances.
5. Calculate. Read the destination, common window and short individual routes. Open Why this meeting place? to compare every checked destination.
6. Select a route to highlight its actual stored edge sequence. Solid walking/bus lines have sourced geometry. Dashed train/access illustrations do not claim a surveyed track or path.
7. Open Track this journey to report start/step completion/boarding/alighting. Browser location assistance is optional and does not track movement. Reload opens a fresh planner; use **Resume saved meeting** explicitly to restore an original result and progress.

Schedules are a downloaded **snapshot**, not a live API. Feed calendars/exceptions are applied and dates are never silently changed. The train extract covers service dates from 2026-10-23 to 2027-03-31; bus services have their own calendars/exceptions. Outside coverage, no service is invented. The complete example date remains fixed for reproducibility.

New plans and API requests that omit `objective` use `earliest`: minimize the clock time when the last participant arrives at a feasible eligible destination. Explicit `objective: "minimax"` minimizes the longest individual journey instead. Both respect allowed modes, complete-journey horizons, availability and required meeting duration. Equal scores retain the stable destination-ID tie rule. The historical fixture selects earliest gathering; simultaneous departures give the same current Montbéliard result under either objective. Saved plans retain their stored objective/routes and require explicit resume; startup itself uses the fresh earliest default.

## Map and internet

Leaflet is bundled locally. Standard OpenStreetMap raster tiles require an internet connection. The server fetches only requested viewport tiles, identifies the app, and caches them for seven days under `database/tile-cache/`; the browser also caches them. There is no prefetch/bulk-download feature. Keep OpenStreetMap attribution visible.

An offline vector context of actual OSM roads, buildings and paths around the campus and the two stations is bundled. If raster tiles fail, local context, markers and route calculations remain available. The local context is **not** a complete regional basemap and does not add routing connections. No map API key is required.

## Folder and file placement

Keep this structure after extracting:

```text
campus-meet/
  README.md                    Setup and demonstration
  server.py                    Local HTTP API, map-tile cache, saved meetings/progress
  solver.py                    Exact X/Y/Z closure, timetable events, meeting objectives, forecasts
  store.py                     Validated imports and SQLite persistence
  data/
    network.json               Compact OSM/GTFS extract, sources and explicit assumptions
  database/
    schema.sql                 Inventory, timetable, session and progress tables
    campus.db                  Generated locally on first startup; never committed
    tile-cache/                Created during normal use; not shipped
  static/
    index.html                 The one main interface
    app.js                     Participants, map, meeting results and manual progress
    style.css                  Desktop/mobile presentation
    assets/
      buildings.geojson        Sourced OSM building outlines
      context.geojson          Sourced offline OSM road/path/land-use context
    vendor/
      leaflet.js               Bundled Leaflet 1.9.4
      leaflet.css
      LEAFLET-LICENSE.txt
  tools/
    build_data.py              Rebuild network from supplied OSM XML + official GTFS ZIPs
    build_context.py           Rebuild offline map context from OSM XML
  tests/
    test_project.py            Standard-library algorithm/database/API checks
    browser.cjs                Optional Playwright acceptance checks
  docs/
    IMPLEMENTED.md             Requested implementation summary
    REPORT.md                  Requirements, architecture, algorithm and limitations
    DATA.md                    Source URLs, estimation policy and refresh instructions
    DEMO.md                    Reproducible scenarios and expected outcomes
    TESTS.md                   Executed checks and observed limitations
    ATTRIBUTION.md             OSM/GTFS/Leaflet attribution and licence references
```

## Database behavior

No private working database is shipped in Git. An absent database is generated automatically from `data/network.json` and both SQL schemas, with empty guest/meeting/progress tables. Normal restarts preserve inventory edits, saved meetings and progress. Changing JSON alone does not overwrite SQLite.

To replace the inventory deliberately, stop the server, back up `database/campus.db`, then run:

```bash
python server.py --import-data data/network.json
```

Imports validate first and run in a transaction. Saved journey snapshots and progress are retained. Recalculate a meeting to use revised data. For a separate experiment without touching saved work:

```bash
python server.py --db database/experiment.db --port 8001
```

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests use temporary databases, including real snapshot scenarios and 35 small graphs checked against independent exhaustive path enumeration.

`tests/browser.cjs` is optional development tooling requiring Playwright and Chromium. Run `py -3 -B output/review/run_checks.py browser` to create disposable servers/databases, including an empty database and a historical-plan fixture. Do not run acceptance tests against the working database. The harness uses this machine's installed Playwright/Chrome paths; no Node package is needed for ordinary app use. Its temporary screenshots, test databases and tile caches are removed afterward.

## API

| Endpoint | Purpose |
| --- | --- |
| `GET /api/network` | Physical locations, walking edges, sources, coverage and counts |
| `GET /api/matrix` | Walking direct edges and initial/completed matrices; optional `?allow_unverified=true`; infinity serializes as null |
| `POST /api/meetings` | Calculate and save a group plan |
| `GET /api/sessions/{id}` | Saved routes and current manual forecasts |
| `POST /api/sessions/{id}/progress` | `participant` index and `action` (`start`, `advance`, `board`, or pre-start `timing` with `basis: "original"` / `"suggested"`) |
| `GET /api/health` | Health check |
| `GET /tiles/{z}/{x}/{y}.png` | On-demand OSM tile, with 7-day cache |

Executable request examples are in the tests. Times in the API are Unix seconds; travel/meeting costs are seconds and metres. Unknown distance is null and is displayed as unknown, never zero. Unreachable time is mathematical infinity internally and JSON null in matrix responses.

## Completion limits

The software and connected planning example work. Physical navigation remains conditional on the explicitly unverified access links; the app is not a surveyed campus navigation service. Train distance/track geometry is absent in the supplied extract, so train journeys display an incomplete total distance rather than an invented value. No real-time disruption feed, account authentication, ticket booking, indoor positioning, automatic re-routing or accessibility guarantee is implemented.

Boarding reports are explicit: Finish wait / report boarding confirms the next ride, Report boarding handles a ride without a preceding wait, and Report alighting completes it. Scheduled projections are based on reports; overdue/stale information is uncertain. An unreported departure never confirms a missed vehicle.

## Optional room, departure suggestions and report-based tracking

Room 212 is unchecked by default. Selecting it confirms that the classroom is free for this plan; no booking or automatic availability check occurs. Omitted-candidate API requests use the eleven current public meeting destinations, with the station choices at their existing public-access nodes. Place d’Armes and Place Georges-Corbis are retained for existing Belfort routes and saved snapshots but are retired from new public choices. Existing access assumptions are still required where the stored route uses them.

Walking-only journeys keep their existing later-departure advice. Early-arriving bus/train participants can now receive a separate suggestion using actual services on the same ordered route and lines, including feasible later vehicles. It finds the latest departure reaching the fixed gathering time within the original constraints, counting access/boarding preparation once. Expand the suggestion for its services, steps and times. In Track this journey, choose Use suggested timing for tracking before starting if desired; otherwise reports use the original. The transit choice stores its own schedule and checkpoints rather than shifting timestamps. Reload preserves the choice, which locks after starting. Existing saved results are not rewritten; recalculate explicitly to obtain new advice. See [coordinated departure behavior and limits](docs/DEPARTURES.md).

Forecasts project remaining durations from the last reported checkpoint timestamp. Refresh does not restart an unfinished walk. An unreported start, overdue checkpoint or report older than five minutes makes the current ETA uncertain; the last dated projection is shown separately. Only an arrival report establishes actual arrival, which then stays frozen. No GPS movement or confirmed missed vehicle is inferred.

## Interface refinement - 2 November 2026

All participants now have named, numbered start markers before calculating. Shared starts are grouped at the actual stored coordinate; Show all starts fits the group in view. Input changes clear old results so a saved plan is not mistaken for a calculation using new inputs.

Outside-place labels replace the technical “nearby mapped path” wording. They still refer to outdoor path points, not confirmed doorways. Existing places are retained; adding places through an editor is future work.

Unknown distance displays **Distance unavailable - travel time is available** if no distance is recorded, or a recorded subtotal with the full distance unavailable. A genuine zero remains zero (for example, already at the destination). Unknown distance does not prevent time-based planning.

Failed calculations explain each person's status for each selected candidate: can arrive, insufficient shared time, disabled estimated access, no stored connection for selected modes, or a schedule/time constraint. Structural diagnostic checks ignore timetable dates only to classify missing connectivity; they do not produce routes or guarantee a service. The class algorithm and meeting objective are unchanged.

Progress text distinguishes the original planned journey from current manual reports. A passed departure without a sufficient boarding report is uncertainty, not confirmation that a vehicle was missed.

## Names, optional location and concise journeys

Each participant has a required Name field; blank names produce an inline error. Headings and map labels use entered names. Removing a participant updates colours while preserving other names and origins. People remain separate array entries even if names match.

**Use my current location** is offered only for the first participant and only runs after a click. Browser permission is required; use localhost or HTTPS. The detected coordinate and accuracy are shown on the map. With reported accuracy at most 100 m, up to three supported outdoor starts within 200 m are suggested, using straight-line proximity only. These thresholds are interface choices, not access guarantees. Indoor rooms are never suggested. Confirm a point only when it is an appropriate actual start. A suggestion never creates a GPS-to-network walking edge or includes that unmodeled access time. Low accuracy, denial, timeout, unsupported location or an insecure context leaves manual selection available. You can always change the selected origin afterward.

Detected coordinates are used only in browser memory for this one-time suggestion and reference marker; they are not sent to the meeting API or saved as a participant's start. The confirmed existing network ID is used for routing. Normal map tiles may load for the viewed area. This is location assistance, not live GPS progress tracking.

The main journey card groups consecutive walking edges and shows wait/ride steps with bus/train lines, stops and clock times. Time totals and the computed route do not change. Detailed directions and sources contains the original atomic steps, distance completeness and evidence. Track this journey contains the original manual checkpoints and forecasts; forecasts do not replace the original planned route. Expanded sections stay open across periodic status updates.

Why this meeting place? shows per-participant durations, the longest journey, gathering time and feasibility for every selected candidate. Earliest gathering is now the default; minimax remains an explicit alternative. The longest journey is informational under earliest gathering. Feasibility rules, the tie rule and the exact repeated X/Y/Z loop are unchanged. For saved plans created before candidate comparisons were added, recalculate to populate the full comparison.

The 29 November focused stabilization preserves a loaded meeting and its progress while draft inputs change. Review the plan and calculate explicitly to create a new result. No-feasible results and request errors offer review/retry controls; they do not imply an algorithm defect. See [focused verification](docs/TESTS.md).

## Collaborative guest meetings

Invite from an eligible participant card, explicitly accept in the recipient’s guest browser, and let each person Apply their own details. The organiser calculates/recalculates; each member tracks only their own itinerary stages. Shared planning locks when anyone starts. The simple non-invited planner remains available. [Flow, permissions, migration and local-server limitations](docs/COLLABORATION.md).


</details>
