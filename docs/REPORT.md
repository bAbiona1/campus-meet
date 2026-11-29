# Campus Meet — project report

## Current location additions

The active inventory contains 53 nodes and 132 directed walking/access edges, with 19 public starting places and 11 default public meeting candidates plus optional Room 212. Place Georges-Corbis and Place d’Armes remain in the graph and old snapshots but are retired from new public choices. Official campus identities are Amphi B (15) and Grand Amphithéâtre STGI / François Vion-Delphin (13), with user outbound estimates 60 / 60 / 30 seconds and no inferred inbound eligibility. The source expansion and retained city-place connections are detailed in [LOCATIONS.md](LOCATIONS.md). Existing costs, published schedules and algorithms are preserved; earlier counts/defaults below are historical.


## Current cleanup — 29 November 2026

Current behavior and exact costs are documented in [DATA.md](DATA.md), with reproducible checks in [DEMO.md](DEMO.md) and actual results in [TESTS.md](TESTS.md). The active model has 44 physical nodes, 99 directed walking/access edges and 727 timetable records. Room 212 outbound uses the user-provided 90-second total estimate; reverse costs remain unchanged. Minor access shares one 60-second allowance per complete walking transfer and counts toward boarding preparation instead of stacking with it.

The professor's full repeated X–Y–Z improvement loop is unchanged. Walking adds two accounting states to preserve weighted alternatives while charging minor access once; the timed event graph still handles published departures, arrival times, waiting and feasible boarding. Ordered instructions and physical geometry are retained. Earliest gathering remains default, with explicit minimax, complete-journey limits and separate meeting-duration checks.

Normal planning uses public physical points, required participant names, current times, default modelled access and readable grouped routes. Original saved plans/progress remain preserved; outdated signatures trigger a notice, changed physical choices require review and recalculation creates a new session. The fixture now meets at Montbéliard public access 09:28:02.118 with 1682.118 / 1260 / 1682.118-second journeys. No source research, new locations or redesign was added.

Optional scheduled coordination is now implemented: new calculations can suggest later personal departures using actual bus/train services on the original route, without changing the meeting or original journeys. Walking advice is unchanged. Full behavior, tracking snapshots and limits: [DEPARTURES.md](DEPARTURES.md).

## Archived implementation/source records

The sections below record earlier stages. Their older costs, defaults, eligibility IDs and test totals are superseded by the current cleanup above; retained source findings still provide provenance.


Mobilities in Smart Cities · Professor Philippe Canalda · Revised implementation, 24 October 2026

**Latest Room 212 update:** the active model has one directed, user-provided 120-second planning estimate from Room 212 to the existing `c_path` outside point. It replaces both former outbound legs (60+30 seconds); distance/geometry are unknown. An explicit opt-in property keeps it controlled by the planner/inspector estimate settings while retaining `quality=user_estimate`. Reverse costs and all other routing data remain unchanged. Only estimate filtering, failure classification and warning inclusion were extended; the matrix, journey construction, objective/constraints and progress functions are unchanged. Historical saved results/progress were preserved after a new backup. No further indoor investigation is required for this stage.

**Current practical-access/startup batch:** 44 physical nodes and 100 directed walking/access edges retain supported outdoor geometry and separate opt-in residual interfaces, timetable waiting and boarding. Campus platforms, Acropole-to-Montbéliard, Belfort X-to-station and CROUS courtyard/entrance access use the source identities/policy documented in DATA.md. X arrival/departure platforms at Belfort are distinct; published timetable fields and calendars are retained. The professor's solver file is unchanged. The historical fixture now produces Montbéliard at 09:28:32.118; the unequal real-campus/Acropole scenario chooses the library. Normal startup has two blank current-time participants and no result. Saved results require explicit resume and are never reused for new calculations. The historical fixture is collapsed coursework tooling. The working database was backed up before import and all five sessions/progress rows retained.

**Mobility correction, 28 November 2026:** the current source-based inventory contains 33 nodes and 72 directed walking edges, retaining all 727 GTFS records and their calendars. The CROUS restaurant building, western courtyard approach and former bus-road reference are distinct. The road point is not eligible for meetings; the actual restaurant retains its candidate ID with access explicitly unresolved. Campus reduction preserves weighted alternatives, directed geometry and ordered instructions. Thirty-two offline pedestrian-service comparisons record endpoint snapping; zero-time Belfort transfer evidence is rejected. Unsupported 45/300-second access remains opt-in, and no doorway or platform connection is inferred. The runtime professor's matrix method and completed planning/progress functions are unchanged. See DATA.md for sources, costs, remaining gaps and the backup preserving saved sessions/progress.

## Subject and intended behavior

A group starts in different places and wants a common meeting destination. Campus Meet models a reduced mobility network covering representative Montbéliard campus paths, Building C Room 212, campus bus platforms, Acropole, Montbéliard station and Belfort-Ville station. It supports walking, buses and trains. Each participant chooses a start, modes, earliest departure and availability end. The application selects a meeting, displays individual journeys and provides manual step progress.

The revised project concentrates on the user journey rather than a large room inventory. It retains one indoor example and necessary transition records. Sourced timetable/location data is separated from explicit unverified access assumptions. The working full demonstration requires enabling those assumptions; a fully surveyed physical indoor/outdoor service is not claimed.

## Authority and requirement mapping

| Requirement | Evidence | Implementation |
| --- | --- | --- |
| Web/mobile app; mapped places, distances, times and OD routes | Supplied `01-MSC-Course.pdf`, slides 11–12 | Plain browser interface, geographic map, walking/event OD matrices and route cards |
| Earliest meeting place and time window | Slides 13–16 | Earliest gathering by default, optional minimax, departure/availability inputs, required meeting duration and feasible window |
| Routes for each friend | Slides 14–16 | Ordered walk/wait/bus/train instructions, duration, arrival and distance completeness |
| Step-by-step progress, delay/advance | Slides 15–16 | Manual reports, stored checkpoint deltas, forecasts and potential missed-connection status |
| Subject, necessary data, functions and architecture | Slide 17 | This report, source/data guide, schema, tests and scenarios |
| Reduced physical graph; indoor/outdoor continuity and written guidance | Supplied classroom transcript, 03:00–12:20 | A small mapped physical network with direction-specific edges; missing access is explicitly opt-in, not inferred as fact |
| Minimize the time until all gather, not summed participant times | Transcript Source 3 | Candidate enumeration using the latest individual arrival timestamp; minimax duration remains optional |
| Repeated X/Y/Z improvements until unchanged | Recording notes Account 2 and current user instruction | Exact full passes in `solver.closure`, used for walking and timetable events; no Dijkstra/library substitution |

The slides/recordings are the assignment authority. The older students' implementation informed the small graph and direct meeting workflow but is not grading evidence or a source of real-campus measurements. Their generic indoor instructions, simulated schedules, zero-diagonal meeting bug and independent map-route calculation are not reused.

Python/SQLite, the event graph, waiting-place flags, tie policy and manual report design are implementation choices. The Louage lecture is modeling background and does not require implementing its offer-demand pairing system.

The meeting rule agreed on 28 November 2026 is to choose the eligible destination where everyone can be together earliest, respecting individual departures, availability, permitted transport, the journey horizon and meeting duration. Part 1 slides 13–16 ask for the earliest meeting; transcript Source 3 explicitly excludes accumulating participant times. Part 2 slide 14, Part 3b slide 13 and Part 4 slide 7 instead use total/overall movement wording, which could imply a sum objective. These sources conflict. Earliest gathering is the user's agreed interpretation for this application, not a claim that every slide states the same rule. No sum objective is added.

## Architecture and stored data

```mermaid
flowchart TD
 U["Browser: people, map, routes"] --> A["Python HTTP API"]
 A --> D["SQLite inventory and schedules"]
 D --> W["Walking X/Y/Z closure"]
 W --> E["Dated departure / arrival event graph"]
 E --> C["Same X/Y/Z loop and meeting comparison"]
 C --> A
 A --> S["Saved journey snapshots and manual reports"]
 S --> U
```

The runtime uses plain HTML/CSS/JavaScript, bundled Leaflet and Python's HTTP, SQLite, datetime and zoneinfo facilities. Windows may need the small `tzdata` package for Europe/Paris. There is no mapping/routing API key. External map tiles are only presentation; routing operates locally on the stored data.

| SQLite table | Stored information |
| --- | --- |
| metadata | Network version, title, speed assumption, reproducible example date, missing-data list |
| sources | Publisher, URL/download link, review date, evidence scope and licence reference |
| nodes | Stable physical ID, label, coordinate or null, source, kind, selection/candidate flags, floor |
| edges | Directed physical/assumed access connection, seconds, known/unknown metres, evidence category, geometry and instructions |
| services | GTFS calendar rules and dated additions/removals |
| trips | Origin/destination stop, service, mode, line/headsign, local departure/arrival, shape segment where provided |
| sessions | Request and immutable journey-result snapshot, timestamps |
| progress_events | Session, participant, report action, completed-step count and server time |

The dataset contains 16 physical nodes, 24 directed walking/access edges and 727 corridor trip records across service calendars. Twelve directed edges have OSM-derived geometry/time, one is the user's one-minute ascent estimate and eleven are unverified access assumptions. The latter are excluded unless explicitly selected. There are 578 bus and 149 train trip records; this is not a count of trips on a single day.

First launch creates/initializes the database only when missing. Normal restart does not overwrite data. Explicit validated import replaces inventory transactionally and retains journey/progress snapshots. Every new calculation uses the current stored inventory; no stale global time-dependent matrix is reused.

## Physical walking network and evidence

Actual OSM way/node topology defines retained campus paths. Scope selection takes a connected subset joining representative approach points; degree-two chains are compressed while preserving their full geometry and length. A BFS used only during data preparation chooses that small connected scope; it does not compute participant routes. At runtime all walking journeys use the required X/Y/Z closure. Genuine direct links between retained vertices are retained.

Public amenity identities and their outlines guide the labels “nearby mapped path.” Those markers are actual path vertices, not asserted public door positions. Room 212 is shown at the Building C footprint's approximate position and is labelled indoor; no room-level GPS coordinate is invented. The ground-floor transition has no coordinate. Stop/station coordinates come from official GTFS stop references and are not claimed doorway surveys.

Polyline distance sums geodesic segment lengths, and the model estimates walking time at 1.3 metres/second. This is map-derived/model-based, not a field measurement. Bus distance uses the matched segment of the official GTFS trip shape. Shape matching chooses the nearest ordered endpoint indices; looped/repeated geometry needs review when expanding to new services. The current rail extract lacks shapes/distances. Rail geometry is dashed schematic and its distance is null. A route with an unknown-distance step has an incomplete total, with the known subtotal displayed separately.

## Initial matrix and fixed-point class algorithm

Each ordered cell contains time, corresponding distance and ordered instruction text, with edge IDs for reconstruction. Identity is `[0,0,""]`. An eligible direct arc supplies its values; absent time/distance are infinite. A known-time arc with unknown length stores distance null, and concatenation propagates that unknown value instead of adding zero.

The initial matrix is deep-copied and retained. The working matrix is improved in this exact order:

```text
modified = true
while modified:
    modified = false
    for every X:
        for every Y:
            for every Z:
                if time[X,Y] + time[Y,Z] < time[X,Z]:
                    time[X,Z] = time[X,Y] + time[Y,Z]
                    distance[X,Z] = corresponding sum (unknown propagates)
                    instructions[X,Z] = instructions[X,Y] followed by instructions[Y,Z]
                    edge_ids[X,Z] = edge_ids[X,Y] followed by edge_ids[Y,Z]
                    modified = true
```

Whole passes continue through a final unchanged pass. Equal-time alternatives retain the first chosen path; distance is not optimized independently. Matrix infinity serializes as JSON null and is displayed as ∞. This differs from distance null: one means no route, the other means an existing route lacks a known length.

The physical graph has nonnegative costs. Generated event connector arcs can have zero cost, which is an identity of event state, not a physical self-loop. Strict improvement prevents equal-cost zero cycles from repeatedly modifying the matrix. Nonnegative weights admit shortest simple-path representatives; after a finite number of strict improvements the matrix is stable. Any shorter path would provide an intermediate split contradicting stability. All distances and instructions remain attached to those chosen journeys.

With n graph nodes, P full passes, U updates and maximum route/text length L, numeric scanning costs O(P n³), with concatenation O(U L) and stored routes/text O(n² L). No one-pass or Louage-greedy complexity claim is made. The implementation caps physical nodes at 60, events at 180 and active rides at 72 per participant. If exceeded, it reports the limit and asks for a shorter horizon; it never silently discards departures.

## Timetables without replacing the professor's method

A static travel-cost matrix alone cannot correctly model actual schedules: a train at 09:10 is catchable only if the person reaches its stop early enough. Assigning every leg the waiting time at the original request time is wrong.

Our model first computes the walking closure. For each participant and their allowed modes/date/horizon, it instantiates the relevant scheduled rides using Europe/Paris local times and GTFS calendars/exceptions. Each departure and arrival becomes a separate event node. A dedicated origin node represents that person's departure, and terminal nodes represent potential physical destinations.

Generated arcs are:

1. **Origin → destination:** the computed walking journey, including the zero-time already-there case.
2. **Departure event → arrival event:** the official scheduled ride duration, carrying its mode, line and stored shape/distance.
3. **Origin → departure event:** walking to the boarding stop plus the actual wait, only if the person arrives before departure by the selected boarding allowance.
4. **Arrival event → later departure event:** walking transfer plus wait, only if that specific connection is catchable.
5. **Arrival event → destination:** the final walking journey.

The same full repeated X/Y/Z loop solves this finite event graph. Event-to-event time differences are fixed. Summing them yields elapsed time from that participant's departure, and reconstruction expands generated transfer arcs into their original ordered walking/waiting/ride steps. No external journey planner chooses the result, and the map draws those same steps.

Each complete journey must arrive no later than `min(participant availability end, departure + horizon_hours * 3600)`. After the event closure, routes arriving later are excluded before candidate comparison. This includes initial walking, every wait and ride, walking transfers and final walking. Arrival exactly at the cutoff is accepted. The horizon limits travel to the destination; it does not require the meeting itself to finish within that horizon. Meeting duration remains a separate check against the group's shared availability end.

Within the retained physical network and scheduled rides, every permitted scheduled sequence can be represented by these arcs, and every represented sequence respects the included timing and transfer constraints. This gives earliest arrival per participant/destination within the finite horizon and model. This event expansion is our modeling extension; it is not claimed to have been dictated by a professor slide.

Every participant can independently enable bus and train; walking remains required for access. There is no automatic car fallback. Dated service exceptions override weekly calendars. 24+ hour GTFS values are carried into the following civil day. The application does not invent service outside the calendar or substitute a different date. Live cancellations/delays and unspecified intermediate opening conditions remain outside the snapshot model.

## Meeting objective and time window

For candidate R, calculate each participant's earliest elapsed time using their own departure/modes and the event closure. Reject R if any participant cannot reach it within their complete-journey limit. The default `earliest` score is `max(departure[p]+travel_duration[p,R])`: minimize the clock time when everyone can gather. An explicit `minimax` score is `max(travel_duration[p,R])`: minimize the longest individual journey. With simultaneous departures both objectives rank destinations identically; with unequal departures they can differ. Travel duration includes walking, waiting, rides and final walking. The separate wait for other group members at the destination is shown in the route card.

New plans, omitted-objective API requests and the complete-example button use earliest gathering. Explicit minimax requests remain supported. Saved result snapshots are not recalculated or migrated; the browser restores the saved objective. If a legacy form omitted objective, restoration uses the saved result's objective. The longest-journey figure remains available as information under earliest gathering, without becoming a secondary objective.

The common presence window is:

- start = maximum individual arrival timestamp;
- end = minimum participant availability-end timestamp;
- feasible only if start + required meeting duration ≤ end;
- latest possible start = end − required duration.

Early arrivals can wait. Availability is user-supplied continuous availability through the stated end; return travel is not included. Candidate suitability flags are transparent planning choices, not an assertion of field-verified permissions. Users can restrict candidates. The supplied default candidates are campus approach locations and the two train stops; bus platforms are not automatically designated gathering places. Ties are shown and resolved by stable location ID, not summed durations.

Room 212 is additionally eligible only when explicitly included in `candidates`. Its checkbox starts unchecked, including in the complete example and forms without an explicit candidate list. Selecting it is the user's confirmation that the classroom is free for that meeting; no booking or availability lookup occurs. Requests omitting candidates keep the original seven destinations. Saved explicit selections remain attached to their saved plan. Room connections, access controls, costs and unknown distances are unchanged; the ground-floor transition is not newly enabled as a destination.

## Walking departure suggestions

After destination selection, a walking-only journey may receive an advisory departure of `gathering time - stored walking duration`. It must be later than the participant's stated earliest departure, arrive within the original complete-journey cutoff, and leave enough availability for the required meeting. A 172-second walk to a 09:55:45 gathering can therefore suggest 09:52:53. Zero-movement journeys and routes containing waits, buses or trains receive no shifted departure. This is an estimate using the same model duration, not a promise of arrival or a recalculation of the meeting score.

The original departure, arrival, steps, destination and meeting time stay fixed. Before starting, the user can explicitly choose suggested timing for manual tracking or revert to original timing. Only the tracking baseline is stored in progress; choosing it is not a location or checkpoint report. Actual start/checkpoint reports anchor projections regardless of the selected baseline. Transit schedules are never shifted by subtraction.

## Manual progress

The server records Start journey and Complete next step actions with timestamps. It prevents advancing before start or after arrival. Checkpoint delta is actual report time minus that checkpoint's planned time; negative is early and positive is late. Completed arrival timestamps remain frozen rather than drifting forward on refresh.

Forecasts are anchored to the latest manually reported checkpoint and its report timestamp, not to the clock on every refresh. Remaining walking durations are added once to that anchor. Early, on-time and late reports therefore produce corresponding checkpoint deltas and projections; an unfinished step does not restart during polling. Checkpoint deltas and arrival comparisons use the explicitly selected tracking baseline (original or suggested walking timing).

Until a start is reported, a future arrival is labelled a conditional plan. A passed unreported start, an overdue checkpoint or a report older than five minutes makes the current ETA uncertain; the last dated projection is shown separately. Five minutes is a presentation policy, not evidence of movement. No partial-step progress is inferred. Long unfinished steps can consequently have an unknown current ETA until the next checkpoint report.

Scheduled rides retain their departure/arrival times and boarding allowances. A reported boarding keeps that ride represented by its scheduled arrival; stale information or overdue alighting still needs an update. An unreported passed departure, or a checkpoint report that no longer supports a connection, yields uncertainty, not confirmation of a missed vehicle. Completed/zero-movement arrival is frozen at the user's actual arrival report. No GPS, automatic movement detection or silent appointment rescheduling is claimed.

Group forecast is the latest individual forecast, when all are available; the app checks whether the meeting duration still fits the original availability end. The browser refreshes saved statuses every 15 seconds. Reports in the fixed-date example are explicitly scenario/manual reports, not evidence of real travel.

## Results and validation

The fixed 26 October 2026 09:00 Paris scenario with explicit access assumptions chooses Montbéliard station. Room 212 and campus-library participants take 29 minutes; Belfort-Ville takes 20 minutes, giving gathering 09:29. The participants' routes include stairs/exit, sourced walking paths, wait, T1 bus, train and the marked station-transfer allowance. The common window ends 12:00, so a 10-minute meeting can start no later than 11:50.

The backend checks cover the original closure/objective/horizon/persistence behavior plus explicit Room 212 selection, walking-only coordination, persisted tracking baselines, non-drifting checkpoint projections, uncertainty, boarding allowances and the walking inspector. Browser acceptance covers those controls alongside the existing desktop/mobile workflows. See `TESTS.md` for the actual integrated run results and remaining limitations.

## Remaining real-world work

Confirm Room 212's corridor/descent, the public ground-floor exit and path connection, safe access to each campus platform, Acropole-to-train access, all corresponding lengths/times, waiting suitability and opening conditions. Obtain track geometry/distance if a complete rail-distance total is required. Keep GTFS current and add a disruption feed only if its operational support is explicitly in scope. The software is a working planning prototype; these physical-data gaps prevent claiming fully verified end-to-end campus navigation.

Boarding reports are explicit: Finish wait / report boarding confirms the next ride, Report boarding handles a ride without a preceding wait, and Report alighting completes it. Reports support a dated scheduled projection; stale reports and unreported departures remain uncertain.

## Usability and failure explanations - 2 November 2026

The interface shows all participant starts with names/colours before planning and retains them while highlighting a route. Main meeting choices are separate from Advanced settings; no network editor is added. Input changes invalidate the on-screen saved result.

When no candidate is feasible, an additional diagnostic uses the same X/Y/Z closure on structural arcs for the allowed modes, ignoring timetable dates only for classification. A structural path is never presented as a catchable journey. Each candidate lists participant outcomes: arrival possible, shared time insufficient, access estimates disabled, a stored connection missing, or schedule/time constraints. This does not automatically repair or invent an access link.

Distance null remains independent of route reachability: no recorded metres is labelled unavailable; a genuine zero is preserved. Original planned times remain separate from report-based projections. Beyond the explicit Room 212 option, additional meeting places remain future work.

## Names, location assistance and result explanation

A one-time, user-invoked browser location request may suggest existing outdoor graph starts for Person 1. Suggestions use proximity thresholds (200 m maximum; reported accuracy at most 100 m) as interface policy, not proof of traversability. No room/floor detection or GPS-to-network arc is inferred. The user confirms an appropriate start or chooses manually, and only that existing node ID reaches the solver. Optional location assistance does not replace manual progress reporting.

Consecutive walking edges are grouped only for presentation; the original atomic route, source evidence and manual checkpoints are retained. Durations are summed without altering solver costs. Detailed directions and sources exposes all atomic steps and distance completeness. The main route shows movement/wait totals and scheduled ride times. Live progress and group forecasts are placed in optional tracking sections, separate from the saved plan.

Candidate comparisons are recorded directly from the same per-participant route results used for selection. Each checked candidate includes individual times/arrivals, longest time, gathering time and feasibility. No alternate route calculation is used for this explanation. Comparisons follow the selected objective: earliest gathering by default, or explicit minimax. Both scoring formulas and the destination-ID tie policy are unchanged. Names do not serve as dictionary keys: participants remain separate entries even if their display names match.
