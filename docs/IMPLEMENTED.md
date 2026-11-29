# Implementation summary — Campus Meet, 24 October 2026

## Current location additions

The active inventory contains 53 nodes and 132 directed walking/access edges, with 19 public starting places and 11 default public meeting candidates plus optional Room 212. Place Georges-Corbis and Place d’Armes remain in the graph and old snapshots but are retired from new public choices. Official campus identities are Amphi B (15) and Grand Amphithéâtre STGI / François Vion-Delphin (13), with user outbound estimates 60 / 60 / 30 seconds and no inferred inbound eligibility. The source expansion and retained city-place connections are detailed in [LOCATIONS.md](LOCATIONS.md). Existing costs, published schedules and algorithms are preserved; earlier counts/defaults below are historical.


## Current cleanup — 29 November 2026

The functional cleanup is complete: one 90-second total outbound Room 212 estimate; one 60-second minor-access allowance per walking transfer, counted toward boarding preparation; public physical start/destination choices; grouped directions with expandable atomic/source details; required names; fresh startup and explicit Resume; modelled access enabled by default; participant errors and loading protection. Room 212 remains an explicitly confirmed, initially unchecked destination.

New plans use the existing public station-access nodes rather than rail timetable references. Saved results/progress remain intact; earlier-data plans are flagged, changed locations require review, and recalculation creates a separate current session. The repeated matrix method, objectives, horizon/availability, meeting duration, walking departure suggestions and manual progress remain. Two accounting states charge shared access once; source geometry/directions and published schedules are preserved.

The current coursework fixture gives Montbéliard public access at 09:28:02.118, with 1682.118 / 1260 / 1682.118-second journeys. Six saved meetings were preserved after one backed-up inventory import. See [DATA.md](DATA.md) for exact costs/limitations and [TESTS.md](TESTS.md) for actual verification. Restart with py -3 -B server.py, then Ctrl+F5; no reset/import is needed.

Optional scheduled coordination is now implemented: new calculations can suggest later personal departures using actual bus/train services on the original route, without changing the meeting or original journeys. Walking advice is unchanged. Full behavior, tracking snapshots and limits: [DEPARTURES.md](DEPARTURES.md).

## Archived implementation/source records

The sections below record earlier stages. Their older costs, defaults, eligibility IDs and test totals are superseded by the current cleanup above; retained source findings still provide provenance.


The revised application concentrates on the complete meeting workflow. It uses a small campus network, a clear OpenStreetMap interface, and walking/bus/train journeys connecting Montbéliard campus, Montbéliard station and Belfort-Ville.

**Latest Room 212 correction:** 44 nodes / 99 directed walking-access edges. One user-provided, opt-in **120-second Room 212 → c_path** edge replaces both former outbound assumptions (60+30 seconds). Distance/geometry remain unknown. Reverse costs, all other routing edges, candidate flags, coordinates and timetables remain unchanged. Estimate filtering, diagnostics and warnings explicitly support this opt-in user estimate without changing the repeated matrix, scoring, horizon, journey construction or progress methods. Saved historical plans are retained unchanged.

**Current practical-access/startup batch:** 44 nodes and 100 directed walking/access edges separate supported outdoor sections from opt-in residual access, timetable waiting and boarding margins. Campus platform access, Acropole-to-Montbéliard and Belfort X-to-station routes now retain their sourced outdoor geometry even when the remaining interface is unmapped. Residuals have a disclosed provisional policy and unknown distances; old whole 45/300-second edges are removed. The restaurant's last entrance section is similarly estimated from its mapped courtyard approach. X arrival/departure platforms at Belfort are distinct, while published GTFS fields/calendars remain preserved. The current historical fixture gives Montbéliard at 09:28:32.118; an unequal real-campus/Acropole case now chooses the library. No data were tuned to retain 09:29.

Normal startup has two blank participants, current times and no result. **Resume saved meeting** explicitly restores a chosen original plan/progress; **New meeting** resets the visible planner without deleting records. The historical scenario is retained only under collapsed **Coursework fixture (historical)**. New calculations use current inventory. Source matrix/meeting/progress functions are unchanged. See DATA.md for policy, exact endpoints/costs and the new backup preserving all five existing sessions.

Previous 75-test mobility batch: 33 nodes and 72 directed walking edges separated the actual CROUS building, connected western courtyard approach and former mislabelled bus-road point. Its missing-access findings and sources are retained as the baseline for the current practical section model above.

## What is implemented

| Feature | Result |
| --- | --- |
| Main web interface | One page with participant controls, map, destination, routes and progress |
| Small indoor scope | Room 212 and ground-floor transition only; second-floor identity supplied by user |
| Geographic map | OSM raster basemap, bundled offline vector context, building outlines and sourced place markers |
| Clear route presentation | Select participant to highlight walking geometry, bus shape and clearly schematic train/access links |
| Outdoor network | Actual connected OSM paths reduced to necessary junctions and representative campus approach locations |
| Public transport | 727 extracted corridor-trip records: 578 bus and 149 train records across calendars; not 727 daily departures |
| Service calendars | Active service dates, additions/removals and GTFS 24+ hour overnight times |
| Correct waiting/transfers | Reach a stop, respect a boarding allowance, then take a feasible scheduled departure; no same-wait-at-every-edge shortcut |
| Professor's algorithm | Full repeated X/Y/Z passes until unchanged, on walking and timetable-event graphs; no Dijkstra/routing library |
| Meeting optimization | Enumerate feasible candidates and choose earliest gathering by default; explicit minimax minimizes the longest individual journey |
| Time window | Respect each availability end and required meeting duration; show earliest gathering and latest possible start |
| Individual outputs | Ordered walking/waiting/bus/train instructions, travel time, expected arrival and known/unknown distance |
| Progress | Timestamped checkpoint projections without refresh drift; uncertain stale/overdue reports; frozen actual arrival; selectable walking tracking baseline |
| Optional Room 212 meeting | Explicit per-plan classroom-free confirmation; unchecked by default; existing access controls/costs retained |
| Coordinated departures | Walking-only later-departure suggestions after meeting selection; original plan and scheduled transit unchanged |
| Persistence | SQLite inventory, schedules, immutable journey snapshots and progress-event log |
| Demonstration | One button fills and calculates the reproducible multimodal example |
| Verification | Backend and Chromium desktop/mobile acceptance checks; actual integrated results in TESTS.md |

There are **16 physical nodes**, of which **13 can be selected as starts**, and **24 directed walking/access edges**. Of these, 12 are OSM geometry-derived directed edges, one is the user's ascent estimate, and 11 are unverified access assumptions. The unverified edges are disabled until explicitly enabled. Ground-floor coordinates are left unknown.

## What the complete example shows

At **09:00 Paris time, 26 October 2026**, participants start from Room 212, Belfort-Ville and the campus library approach path. With walking/bus/train and the marked access assumptions enabled, the selected destination is **Montbéliard station**, gathering at **09:29**.

| Participant | Journey | Duration | Arrival |
| --- | --- | --- | --- |
| Room 212 | Assumed descent/exit → mapped campus path → estimated platform access → wait → official T1 bus → estimated station transfer | 29 min | 09:29 |
| Belfort | Wait → official scheduled train to Montbéliard | 20 min | 09:20 |
| Campus library path | Mapped walking path → estimated platform access → wait → official T1 bus → estimated station transfer | 29 min | 09:29 |

The common presence window ends at 12:00. For a 10-minute meeting, the latest start is 11:50. The earliest gathering is 09:29 and the longest journey is 29 minutes. All depart at 09:00, so earliest gathering and minimax produce the same destination and routes. This is the optimum for the supplied reduced network, allowed modes, candidate set, timetable horizon and assumptions—not an assertion about every possible real-world journey.

New plans and API requests without an objective use earliest gathering, including each person's departure time. Minimax remains an explicit alternative under Advanced settings. Saved plans retain their original objective and journeys. The agreed interpretation follows transcript Source 3's time-until-all-gather explanation and Part 1's earliest-meeting brief; the conflicting total/overall-movement wording in later slides is documented in REPORT.md.

## What is estimated or still missing

- User information: Room 212 on the second floor; approximately one minute **upstairs from the ground floor**. It is not a measured descent or outside journey.
- Opt-in scenario assumptions: 60-second descent, 30-second Building C exit/path link, 45-second campus-platform access, 300-second Acropole/train transfer. Exact public door, crossings, physical connectivity and these costs need field confirmation.
- OSM walking times: full mapped segment lengths divided by **1.3 m/s**. These are model estimates, not measured walking times.
- Bus distances: derived from the official trip-shape segment. Train distance and track geometry are unavailable in this extract. A route with such a step shows known metres plus an incomplete total.
- Schedules: official downloaded snapshots and calendar rules, with no live delays/cancellations. Past the feed's service dates the app does not invent departures.
- Waiting-place suitability, building opening/access conditions and accessibility have not been field-validated.
- Progress is manual, with no GPS or indoor sensor. It does not automatically rebook or reroute a missed connection.

## How this meets the course brief

MSC slides 11–12: mapped locations and OD matrix. Slides 13–16: earliest meeting place/window, individual journeys and step progress. Slide 17: subject, necessary data and architecture. The supplied recording Account 2/current user instruction determines the exact repeated X/Y/Z loop; the older students' project was used to understand scope, not copied as assignment authority.

The previous exhaustive room inventory is no longer the main application. Our retained calculation principle is presented through a connected, small multimodal journey and a simpler map-led interface.

Boarding reports are explicit: Finish wait / report boarding confirms the next ride, Report boarding handles a ride without a preceding wait, and Report alighting completes it. Dated projections retain scheduled rides; stale or overdue reports make current arrival uncertain. An absent report never confirms a missed vehicle.

The walking inspector now exposes direct edges, access inclusion, initial/completed matrices, ordered route edges and concatenated directions. It is explicitly distinct from the timetable-event calculation used by multimodal meetings. The latest local 60–90-second and restaurant estimates remain documentation only; no routing costs or coordinates have been calibrated to them.

## Interface refinement - 2 November 2026

- Every participant's named, numbered starting marker is shown before calculation. Show all starts fits them in view; shared starts stay at their real stored coordinate.
- Meeting length and Possible meeting places are visible. Search horizon, boarding allowances and objective choice are under Advanced settings with plain-English explanations.
- Outdoor points have simpler “outside” labels. These are still mapped path points, not surveyed entrances.
- Failed plans report each participant's status for each candidate, separating disabled access estimates, missing stored connections, timetable/time constraints and insufficient shared meeting time. An empty candidate list has its own explanation.
- Unknown distance is displayed as unavailable, or as a recorded subtotal with the full total unavailable. It is never presented as a zero-length journey. Unknown distance does not block a time-based result.
- Input changes clear the previous result. Live progress warnings explicitly distinguish an unreported passed departure from a confirmed missed vehicle.
- Existing locations and the repeated X/Y/Z calculation are retained. Adding/editing places through the interface is future work. No missing physical connection has been invented.

## Agreed usability update - 2 November 2026

- Separate labelled Name fields and consecutive Person headings; map and journey cards use entered names or numbered fallbacks.
- Optional one-time browser location assistance for Person 1. Nearby supported outdoor starts require explicit confirmation; manual origin selection remains available. No indoor room detection, new connection, GPS travel-time estimate or continuous tracking is added.
- Short route summaries group consecutive walking steps. Walking/waiting/bus/train subtotals, departure stops and ride times remain visible. Original atomic directions, distances and provenance are under Detailed directions and sources.
- Why this meeting place? compares each selected destination, individual durations, longest duration, gathering time and feasibility. It explains why a destination can win even when most participants begin elsewhere.
- Manual tracking and group forecasts are collapsed separately from the original planned route; open sections survive periodic refreshes.
- Campus bus labels show direction in plain language. CAMS/CAMS2 remain timetable codes in source popups/details.
- The existing physical dataset, unverified access policy and professor's X/Y/Z loop remain unchanged. Adding meeting places remains future work.
