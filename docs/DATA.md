# Data, assumptions and refresh guide

## Current location additions

The active inventory contains 53 nodes and 132 directed walking/access edges, with 19 public starting places and 11 default public meeting candidates plus optional Room 212. Place Georges-Corbis and Place d’Armes remain in the graph and old snapshots but are retired from new public choices. Official campus identities are Amphi B (15) and Grand Amphithéâtre STGI / François Vion-Delphin (13), with user outbound estimates 60 / 60 / 30 seconds and no inferred inbound eligibility. The source expansion and retained city-place connections are detailed in [LOCATIONS.md](LOCATIONS.md). Existing costs, published schedules and algorithms are preserved; earlier counts/defaults below are historical.


## Current cleanup — 29 November 2026

Room 212 → the existing Building C outside point uses **90 seconds TOTAL**, supplied by the user as a planning estimate. It replaces 120 seconds and the older outbound legs. No separate descent/exit cost is added. Distance/geometry remain unknown. The existing reverse 30 + 60 = 90 seconds and its evidence are unchanged. The older 60–90-second complete Room-to-stop observation is historical context, never an indoor-only cost.

Minor unresolved access uses **one 60-second planning allowance per complete walking transfer**, regardless of the number of interfaces. Fully mapped walking has none. Each interface declares the shared policy; the walking matrix has two accounting states (allowance unused/used), improved by the professor's unchanged repeated X–Y–Z method. Original directed physical edges, geometry, source identity and instruction order remain intact. Atomic steps charge the first interface 60 seconds; later interfaces explicitly say the allowance was already counted. A zero additional charge is accounting, not evidence of instantaneous physical access. Unknown metres/geometry stay unknown.

Before a ride, shared access counts toward boarding preparation. Required preparation is `max(shared access, selected boarding margin)`, not their sum. With a 120-second train margin and a shared 60-second allowance, only 60 additional seconds of preparation remain. Walking alternatives with/without access are retained when comparing boarding readiness. A larger explicit margin can genuinely make a connection infeasible. Room 212's travel estimate is separate from preparation. Published departures, calendars and arrival times remain unchanged; remaining timetable waiting is displayed separately.

Normal choices are existing public points: Belfort-Ville main entrance (`belfort_entrance`, mapped entrance node 6150526009), Montbéliard public access (`mont_station_access`, sidewalk node 10785351948), Acropole Quais 3/6, the two Campus passenger platforms, Building C outside, Room 212, library outside, MéMO outside, campus parking and CROUS restaurant. Montbéliard public access is **not a confirmed doorway**. Rail timetable references, intermediate access/crossing nodes, Belfort bus routing references and the old campus bus-road point remain internal. Station meeting flags move to the existing public-access nodes; the default remains seven destinations, with Room 212 separately unchecked until the user confirms that it is free. CROUS retains its building reference and estimated approach; no entrance coordinate is invented.

Consecutive walking/access steps form one readable stage. Stage durations sum to the original journey, with an **Estimated access** badge where applicable. Full atomic steps, technical node IDs, ordered source instructions and assumptions remain expandable. The map uses original stored geometry and snapshot coordinates; uncertain links remain schematic.

Startup opens two blank participants at current times, without a result. Names are required and shown instead of Person 1/2; duplicate names retain separate participant indices. Modelled access is enabled for new plans and omitted API flags; source-only routing is under Advanced settings. A blocked source-only calculation offers **Allow modelled access and recalculate**. Participant errors appear beside their fields; loading status and a busy guard prevent duplicate submissions. The historical fixture remains collapsed coursework tooling.

**Resume saved meeting** loads the original result/progress. Plans with an older/missing inventory signature or calculation version show **Saved plan using earlier data**. Recalculation creates a new session using current form choices and inventory, preserving the historical row. Changed or unidentifiable physical locations must be reviewed: changed starts are cleared and changed candidates unchecked, never silently mapped to another point. Old records without coordinate snapshots do not borrow current coordinates for endpoint markers or schematic links. New plans capture their physical node snapshots and an inventory signature.

Current fixture: **Montbéliard station — public access**, **26 October 2026 at 09:28:02.118 Europe/Paris**, durations **1682.118 / 1260 / 1682.118 seconds** (28m02.118s / 21m / 28m02.118s). T1 still leaves Campus at 09:11 and reaches Acropole at 09:24. The train from Belfort leaves 09:04 and arrives Montbéliard 09:20; the final 60-second access estimate reaches the public point at 09:21. Costs were not tuned to preserve an older demonstration time.

| Complete walking transfer | Previous model | Current model |
| --- | ---: | ---: |
| Room 212 → Building C outside | 120 s | 90 s user estimate |
| Room 212 → Campus towards Montbéliard | 235.169 s | 235.169 s = 90 + 85.169 mapped + 60 shared |
| Library → Campus towards Montbéliard | 85.589 s | 115.589 s |
| Library → Campus from Montbéliard | 92.151 s | 107.151 s |
| Acropole Quai 6 → rail timetable point | 232.590 s | 202.590 s = 142.590 mapped + 60 shared |
| Acropole Quai 3 → rail timetable point | 272.118 s | 242.118 s |
| Belfort X arrival → rail timetable point | 222.670 s | 87.670 s = 27.670 mapped + 60 shared |
| CROUS courtyard → building reference | 120 s | 60 s shared planning allowance; actual entrance unresolved |

The inventory remains **44 nodes / 99 directed walking-access edges / 727 timetable records**. All sourced outdoor geometries/costs, coordinates, trip fields and calendars are preserved. One inventory import was made after backup to `database/backups/campus-before-cleanup-20261129T031040777030Z.sqlite`; all **six saved meetings and zero existing progress-event rows** were preserved exactly. The migration regression also checks nonempty progress. `output/review/network-before-cleanup.json` and `cleanup-import.json` record this checkpoint. Do not rerun the cleanup import or reset the database.

The separate unequal-departure Acropole / Building C / library case still selects the library, with **1667.151 / 63.366 / 0-second journeys**. Its 15-second increase comes from replacing the old 45-second Campus arrival-side residual with the shared 60-second allowance; the published bus arrival stays 16:34.

Remaining limits: minor platform/station interfaces and the CROUS final entrance/permission remain modelled; a building reference or sidewalk is not proof of a doorway. Room 212 availability is manually confirmed, with no booking. No live disruption feed or GPS tracking is implied. Manual forecasts remain report-based, stale/overdue information is uncertain, and reported actual arrival is frozen. Earliest/minimax, complete-journey horizon/availability, meeting duration, walking departure suggestions and transport calendars are preserved. No new locations, source research, framework or visual redesign were added.

Restart: stop the existing server with Ctrl+C, run `py -3 -B server.py` from the project directory, then hard-refresh the browser with Ctrl+F5. No reset or import is needed.

Optional scheduled coordination is now implemented: new calculations can suggest later personal departures using actual bus/train services on the original route, without changing the meeting or original journeys. Walking advice is unchanged. Full behavior, tracking snapshots and limits: [DEPARTURES.md](DEPARTURES.md).

## Archived implementation/source records

The sections below record earlier stages. Their older costs, defaults, eligibility IDs and test totals are superseded by the current cleanup above; retained source findings still provide provenance.


## Historical: explicit Room 212 outbound estimate

The user explicitly supplies **120 seconds for the COMPLETE outbound Room 212 → existing Building C outside-path point (`c_path`) connection**. One directed edge, `room212__c_path`, now replaces both old outbound legs (`room212__c_ground` 60 s and `c_ground__c_path` 30 s). It is a replacement, not 120 seconds added to the previous 90 seconds. No competing shorter outbound route remains.

The edge is `source=user`, `quality=user_estimate`, with `requires_estimates=true`. Both planner and walking-inspection estimate controls exclude it when disabled; failure explanations and warnings use the same control. Its description/badge clearly identify a **user-provided planning estimate**. `metres` and `geometry` remain null. Any dashed map illustration is schematic, not indoor route geometry. At `c_path`, routing continues over the unchanged sourced outdoor network.

No reverse duration is inferred. Existing `c_path → c_ground` (30 s, unverified entry) and `c_ground → room212` (60 s, earlier ascent estimate) remain unchanged: the old reverse route is 90 seconds with its original evidence/controls. No new 120-second reverse edge is added. No further indoor investigation is needed for this stage.

| Connection | Before | Current |
| --- | --- | --- |
| Room 212 → c_path | Two assumed legs, 60 + 30 = 90 s | One explicit user estimate, **120 s**, distance/geometry unknown |
| c_path → Room 212 | Existing 30 + 60 = 90 s | **Unchanged**, not inferred from the outbound estimate |
| Room 212 → CAMS | 205.169 s | **235.169 s**: 120 s user estimate + unchanged 115.169 s outdoor/platform continuation |
| Sourced outdoor network, other access policies and timetables | Previous practical-access model | **Unchanged** |

The current inventory has **44 nodes / 99 directed walking-access edges**, including 77 edges when opt-in access is excluded. Candidate flags, coordinates, meeting objective, horizon and availability rules, progress and departure suggestions are preserved. The builder and offline correction use the same edge factory. Saved historical plans retain their exact original routes, checkpoints, requests and results; they are not rewritten to 120 seconds.

Pre-import backup: `database/backups/campus-before-room212-outbound-20261128T195204426443Z.sqlite`. All five saved sessions and existing progress rows were preserved. The immediate pre-change inventory is `output/review/network-before-room212-outbound.json`; earlier backups/snapshots were not overwritten. The adopted 120-second planning estimate is authoritative for this outbound model; the older approximate 60–90-second Room-to-stop observation is retained only as historical context and is not converted into indoor segment costs.

## Previous baseline: practical outdoor/access sections and fresh startup - 28 November 2026

The following records the preceding 84-test batch. Its outdoor network, access policies and fresh-start/resume functionality remain current; its old outbound Room 212 assumption is superseded above.

The current inventory has **44 nodes, 100 directed walking/access edges and 727 timetable records**. The matrix method and meeting objectives are unchanged. Supported outdoor legs are now usable independently of the remaining unmapped interfaces. Public access references can be selected as starts; they are not new meeting candidates. The original seven destination IDs remain defaults, with Room 212 explicitly selected only when confirming that the classroom is free.

### Separate sections and provisional access policy

A journey can contain **mapped outdoor walking → residual access estimate → timetable waiting/boarding → ride**. Residual access is `quality=unverified`, `metres=null`, `geometry=null`, so unknown distance stays unknown. It is disabled unless estimated access is enabled. Outdoor sections remain in the walking graph when estimates are disabled; their public reference endpoints are available for inspection and as explicit starts. The old road-to-platform 45-second and whole Acropole-to-station 300-second edges have been removed, rather than added on top of their replacements.

Every new residual uses the same **provisional scenario policy**:

`max(minimum, round_up_to_15_seconds(2 × endpoint_separation / 1.3 + 20))`

The minimum is 30 seconds, or 60 seconds for station boarding access. This is a disclosed planning assumption: twice endpoint separation allows for an indirect route, plus 20 seconds of interface uncertainty. It is **not a measured duration, a confirmed connection, a guarantee, or a distance model**. Straight-line separation is only an allowance input; it is never stored as walking distance or drawn as a surveyed path. The policy is independent of the user's complete Room 212 observation, the former blanket costs, timetable waiting, and boarding margins. The resulting 45-second CAMS2 residual is generated by this new policy; it is not a retained old whole-link allowance.

Current residuals, each direction separately assumed: CAMS 30 s; CAMS2 45 s; each Acropole quay-to-outdoor interface 30 s; Montbéliard public sidewalk-to-rail boarding reference 60 s; each Belfort X platform-to-surface interface 60 s; Belfort surface reference-to-mapped main entrance 60 s; main entrance-to-rail boarding reference 75 s; CROUS western courtyard-to-venue/unknown entrance 120 s. All require local confirmation before treating them as established physical access. Existing Building C ascent/descent/exit costs retain their previous evidence and controls (60-second ascent estimate, 60-second assumed descent, 30-second assumed exit link). The user's 60–90 seconds remains the COMPLETE outbound journey and is not added or divided into indoor costs.

Boarding margins remain 60 seconds for bus and 120 seconds for train by default. The solver requires walking/access **plus** that margin before departure. The wait step already includes the margin; the interface displays the margin and remaining waiting separately, with their sum equal to the original wait. Mapped outdoor walking and indoor/residual estimates are also shown separately. Manual progress continues to use the chosen original/suggested tracking basis and atomic steps; no GPS or automatic missed-vehicle claim is added.

### Endpoints, direction and source evidence

- Campus access references are pedestrian-service endpoints projected within **0.15 m** of the recorded, foot-permitted OSM street geometry. The original geometry is split there, preserving weighted alternatives and source vertices. They are labelled outdoor references, distinct from both passenger platforms and the vehicle stop-position. Projection way, source segment, fraction and coordinate-precision gap are recorded on the nodes.
- Montbéliard public pedestrian access uses **OSM node 10785351948**, on sidewalk way 1159760833. This is explicitly not a doorway or rail boarding point. Acropole's service endpoints remain separate from the named passenger platforms. **Node 12715682791**, shared by platform walkway 1373324438 and crossing footway 1373324440, joins the two sourced walks without a detour through the station. Directed parallel corridor evidence is retained. Internal provider turns are kept; at the shared junction, initial relative turns are made approach-neutral because the incoming direction can differ. Raw provider instructions remain in the evidence.
- Belfort uses surface references **2711332076 / 994886642 / 2711332258** on Avenue Thomas Wilson, which has mapped sidewalks/crossings. The main entrance is separately mapped at **6150526009**. The two X passenger platforms remain distinct: arrival **13830654547**, departure **13830654548**. `bus:GDBE` now identifies departure; `bus:GDBE:arrival` identifies arrival. Incoming trip records retain their published stop in `gtfs_destination` while `destination` selects the physical arrival node. All published trip IDs, times, calendars, geometry and original GTFS stop identity/coordinates remain retained. There is no zero-time interchange between the two platforms.
- The CROUS building, western courtyard approach and old bus-road node remain separate. The restaurant label now says **estimated entrance access**; the final courtyard/entrance connection is a policy estimate, not a new door coordinate. The road reference remains ineligible as a start or gathering destination.

Ten targeted pedestrian checks reuse the previous extracts and endpoint findings. `output/review/sources/practical-access-sections.json` records their exact requests, snaps, geometry, provider estimates and instructions; native responses/collection URLs are beside it. Profile: FOSSGIS Valhalla `pedestrian`, requested speed 4.68 km/h, surface layer 0, tunnels/steps excluded from **endpoint snapping**, zero node-snap tolerance. These are endpoint filters, not a claim that all route interiors exclude steps. [Provider API reference](https://valhalla.github.io/valhalla/api/route/api-reference/). No runtime walking-service dependency or external matrix is introduced.

The earlier Belfort zero-time response remains explicitly rejected. The new positive outdoor sections use identified surface references instead of interpreting that response as entrance access. Tiny endpoint differences within 0.15 m are normalized to their source reference coordinates; larger gaps become separate unverified interfaces. Distance is the full stored geometry length, and runtime walking time is consistently distance / 1.3 m/s. Provider times remain separate estimates, not measured durations.

| Journey | Previous batch | Current sections / result |
| --- | --- | --- |
| Library → CAMS | 97.085 s, 67.710 m known | 55.589 s mapped + 30 s residual = **85.589 s**; full distance unknown |
| Library → CAMS2 | 97.085 s | 47.151 s mapped + 45 s residual = **92.151 s**; full distance unknown |
| Room 212 → CAMS | 216.665 s | Existing 90 s indoor/exit + 85.169 s mapped + 30 s residual = **205.169 s** |
| Acropole Quai 3 → Montbéliard boarding reference | 300 s, distance unknown | 30 s interface + 182.118 s mapped (236.753 m) + 60 s station access = **272.118 s** |
| Acropole Quai 6 → Montbéliard boarding reference | 300 s, distance unknown | 30 + 142.590 s mapped (185.367 m) + 60 = **232.590 s** |
| Acropole 3 → 6 | 600 s through station assumptions | **148.544 s**, through the mapped common crossing with two residual interfaces |
| Belfort X arrival → rail boarding reference | No complete route | 60 + 27.670 s mapped + 60 + 75 = **222.670 s** |
| Belfort rail boarding reference → X departure | No complete route | 75 + 60 + 22.852 s mapped + 60 = **217.852 s** |
| CROUS courtyard approach → venue | No complete route | **120 s residual**, no fabricated doorway geometry or distance; mapped courtyard approach remains separate |
| Historical three-person fixture | Montbéliard 09:29; 29/20/29 minutes | **Montbéliard 09:28:32.118; 1712.118/1200/1712.118 s**, using current data |
| Unequal real starts, 2 Nov 16:08/16:09/16:11 | Montbéliard station | **Library outside**, individual journeys **1652.151/63.366/0 s**; data were not tuned to preserve the earlier result |

These are reproducible model values, not field precision. Full route distance remains unknown whenever an access estimate is used. The outside C→library (63.366 s) and parking→library (149.137 s) routes remain unchanged.

### Normal startup and saved meetings

Startup previously preselected three origins and automatically restored the most recent browser-saved result. It did not automatically calculate the historical example. Startup now opens **two blank participants with current departure/availability times, earliest gathering, estimates off and no result**. A separate **Resume saved meeting** selector lists stored plans and restores the chosen original request/result/progress only after a click. An unavailable/failed new calculation does not erase the saved-plan reference. **New meeting** clears the visible plan and resets current dates without deleting stored records. A new calculation gets a new result using the current inventory; it never borrows a saved result.

The fixed historical fixture is retained only under collapsed **Coursework fixture (historical)**. It is explicitly loaded, uses the fixed service date, and calculates against the current inventory. Ordinary startup neither loads that form nor reuses its result. Timetable station starts are visibly labelled as boarding references, distinct from public entrances/access references. A saved old bus-road restaurant plan retains its original routes/times and historical reference explanation.

Before this batch's inventory import, the working database was backed up to **`database/backups/campus-before-practical-access-20261128T192353865164Z.sqlite`**. The five saved sessions and all existing progress-event rows were preserved and compared exactly. The prior mobility backup and original pre-mobility source snapshot remain intact; the immediate pre-access inventory is retained in `output/review/network-before-practical-access.json`. The builder and offline correction produce the same current model from the retained inputs. Do not import again or delete SQLite just to restart.

Remaining physical gaps: Building C doorway/corridor/descent; actual platform interfaces/crossings at Campus and Acropole; Montbéliard entry/boarding access; Belfort platform interfaces, last surface-to-door section and indoor boarding route; CROUS final entrance/permission. These are now separate opt-in estimates rather than reasons to discard supported outdoor geometry. Opening conditions and meeting suitability are not automatically checked.

## Previous batch: mobility source correction - 28 November 2026

Historical record of the 75-test baseline, before the practical section modelling above. Its missing-access findings and retained source comparisons are preserved for traceability; the current model is described above.

The current inventory has **33 nodes, 72 directed walking edges and the same 727 official timetable records**. The earlier source notes below remain historical context. The corrected inventory is imported into SQLite without resetting sessions or progress.

Three restaurant-related objects are now separate:

- `restaurant_path` retains the saved destination ID but now represents the actual [CROUS restaurant footprint, OSM way 155028296](https://www.openstreetmap.org/way/155028296). Its coordinate is a footprint reference, not an entrance. Its existing meeting flag is retained, with **access unresolved** in the label. No entrance edge exists, so a journey from elsewhere cannot currently reach it, even with estimates enabled.
- `restaurant_courtyard` is [node 12269241178](https://www.openstreetmap.org/node/12269241178), where mapped footway 1326066103 meets pedestrian courtyard 1334515495. It is a connected western approach, not a restaurant doorway or an additional meeting candidate.
- `campus_road` is [node 8744120719](https://www.openstreetmap.org/node/8744120719), the old mislabelled restaurant coordinate. It is a bus vehicle stop-position on the pedestrian-permitted shared street, not a passenger platform or confirmed gathering place. It is neither selectable as a start nor eligible as a destination.

The [university plan, July 2024](https://stgi.umlp.fr/wp-content/uploads/2024/08/2024_Mode-d-emploi-campus_Montbeliard.pdf), visually checked, corroborates Building C (3), library (17), restaurant (20) and MéMO (21). It is schematic and does not supply exact doors or walking costs.

Campus platform references now use OSM nodes 4876779236 (CAMS towards Acropole) and 4876779235 (CAMS2 from Acropole), supported by the THNS route relations. Acropole Quais 3/6 use named OSM passenger platforms 8742718767/8742718748. Official GTFS IDs, schedules and original positions are retained; `gtfs_coord` preserves the publisher coordinate where `coord` now identifies the OSM passenger platform. This does **not** establish walking access. Belfort GDBE remains a logical GTFS reference: X route relations 12838703/12838704 identify different arrival/departure platforms, recorded under `physical_platforms`. No common platform or bus-to-rail walk is invented.

### Distances, costs and source comparison

Walking times use full connected line geometry / **1.3 m/s**. Lengths and times are rounded once per retained corridor to three decimal places; these decimal places prevent cumulative rounding changes and do not indicate survey precision. The reduced graph now retains weighted shortest routes between the existing source anchors, plus parallel corridors among retained junctions. Degree-two compression preserves ordered geometry, source ways, directions and instructions. Pedestrian restrictions and `oneway:foot` are respected; vehicle-only one-way tags do not automatically prohibit reverse walking. Buildings, pedestrian-area boundaries and nearby coordinates do not create line edges.

The builder uses the existing repeated X/Y/Z closure for weighted source selection. The runtime professor's matrix algorithm, meeting scoring, horizon/availability checks, progress and departure-suggestion calculations are unchanged. The larger source graph is reduced before runtime; the 60-physical/180-event limits remain.

| Connection | Before | After source correction | Remaining gap / interpretation |
| --- | --- | --- | --- |
| C outside → library outside | 82.4 m / 63.3 s | 82.377 m / 63.366 s | Same mapped route; different rounding |
| Parking → library outside | 204.6 m / 157.3 s | 193.878 m / 149.137 s | Faster mapped eastern path retained; old hop-count selection omitted it |
| Library → CAMS or CAMS2 | 67.7 m known + unknown access / 97.1 s | 67.710 m known + unknown access / 97.085 s | Whole-link 45 s platform assumption retained, separately per direction |
| C outside → either Campus platform | 106.1 m known + unknown access / 126.6 s | 106.164 m known + unknown access / 126.665 s | Same whole-link 45 s assumption |
| Room 212 → either platform | 106.1 m known subtotal / 216.6 s | 106.164 m known subtotal / 216.665 s | 60 s descent + 30 s exit + 45 s platform remain assumptions, not confirmed physical segments |
| Library → restaurant destination | 67.7 m / 52.1 s, actually ending on bus road | No complete route; western courtyard approach is separately reachable in 143.868 m / 110.667 s | Restaurant door/final access unresolved; no zero bridge |
| Acropole 3/6 ↔ Montbéliard rail stop | Unknown distance / 300 s each direction | Same explicitly unverified, opt-in allowance | Quay access, station entry and actual boarding access incomplete |
| Belfort X ↔ Belfort-Ville | No walking connection | Gap retained | Different X platforms and rail access are not joined by proximity |

**32 pedestrian-service comparisons** are recorded in `network.json.walking_review` and `output/review/sources/walking-service-comparison.json`, with raw responses and request URLs beside them. Provider: [FOSSGIS Valhalla](https://valhalla1.openstreetmap.de), `pedestrian`, requested walking speed **4.68 km/h**, collected **2026-11-28**. Each comparison retains requested and snapped coordinates, endpoint gaps, route geometry, provider distance/time, independent 1.3 m/s geometry time and instructions. These are offline cross-checks, not measured durations or runtime routing dependencies. Requests used the pre-correction GTFS coordinates, explicitly retained in the records; platform identity corrections do not retroactively change those requests.

Meaningful differences:

- Library → original CAMS coordinate: service 77 m / 57.607 s, but final endpoint snaps 2.90 m to the shared street. CAMS2 comparison is 42 m / 32.794 s with a 10.11 m endpoint gap. Neither verifies boarding access or replaces a whole 45-second assumption with a partial route.
- C outside → parking: the service chooses Allée Thérèse Rastit, 136 m / 101.716 s; the stored connected footway 1317689140 route is shorter, 122.164 m / 93.972 s. Source geometry supports retaining that route rather than forcing the provider's corridor or time.
- Original Acropole 3/6 coordinates → Montbéliard GTFS rail coordinate: service 162/141 m and 133.657/114.156 s, with about 6 m endpoint gaps. These are street-to-path comparisons, not complete quay-to-train transfers.
- Belfort X → rail reference: service 23 m / 18.083 s, but endpoint gaps are 19.81/18.64 m. X → the mapped main station entrance returns **0 m / 0 s** because both snap to the same point despite 19.81/20.53 m endpoint gaps. That zero result is explicitly **rejected as transfer evidence**.

`walking_review.source_files` records source-file hashes; the small campus extract is reused from the preceding review. The two station extracts, raw service requests/responses, university plan and collection sidecars are retained under `output/review/sources/`. The original background/context layer is not used to infer routing connections.

### Applying this correction and saved plans

`tools/correct_mobility.py` is the same offline correction used by the data builder. Reapplying it to this inventory produces identical data. The actual import made one backup: `database/backups/campus-before-mobility-20261128T183523880000Z.sqlite`; all five saved meetings and all existing progress-event rows were compared exactly before/after. Original request/result JSON, objectives, route snapshots and reported progress remain unchanged. The existing snapshot's 727 trips and all service calendars are unchanged.

Old saved routes that used `restaurant_path` still describe the historical bus-road point. The UI identifies this as a **legacy bus-road reference, not a confirmed meeting place**, retains original geometry/times and uses that historical point for the saved overlay. Current candidate/matrix labels use the corrected inventory. Recalculate deliberately to obtain a new plan; restoration never migrates or recalculates a saved journey.

To regenerate a correction draft from the retained snapshots:

```powershell
py -3 -B tools/correct_mobility.py
```

This writes a review draft only. `--apply` explicitly backs up and imports the inventory without resetting saved records; it is **not** a normal restart step and has already been performed for this batch. Full GTFS rebuilds also require these review snapshots through `--review-dir output/review/sources`.

## Sources reviewed on 24 October 2026

| Source | Used for | Limit |
| --- | --- | --- |
| [OpenStreetMap API campus extract](https://www.openstreetmap.org/api/0.6/map?bbox=6.799,47.492,6.808,47.498) | Actual building footprints, campus path geometry and node connectivity | Not a door/access survey; map labels can be incomplete |
| [OSM Montbéliard station extract](https://www.openstreetmap.org/api/0.6/map?bbox=6.796,47.508,6.802,47.513) | Offline geographic context | Context never adds a routing edge |
| [OSM Belfort station extract](https://www.openstreetmap.org/api/0.6/map?bbox=6.849,47.632,6.854,47.637) | Offline geographic context | No inferred railway or station-access path |
| [Official évolitY resource](https://transport.data.gouv.fr/resources/81944) | Bus stops, schedules, service dates/exceptions and shapes | Snapshot, not real-time service |
| [évolitY GTFS ZIP](https://static.data.gouv.fr/resources/evolity-horaires-theoriques-de-transport-public/20260709-133238/2026-07-13-au-2027-06-11-gtfs-mpm-rs-v2.zip) | T1/T2 campus–Acropole and X Acropole–Belfort corridors | Original service calendars apply; not all recorded trips run daily |
| [SNCF national GTFS catalogue](https://transport.data.gouv.fr/datasets/horaires-sncf) | Primary timetable publisher/coverage/licence context | Operational information can change |
| [SNCF GTFS ZIP](https://eu.ftp.opendatasoft.com/sncf/plandata/Export_OpenData_SNCF_GTFS_NewTripId.zip) | Belfort-Ville–Montbéliard scheduled train calls and calendars | Extract service dates 2026-10-23 through 2027-03-31; no rail shapes/length supplied |
| User's description in this conversation | Room 212, second floor, stairs from ground floor, about 1 minute upstairs | Approximate ascent only; no measured descent, exact room coordinate or outside journey |

The older students' coordinates/speeds/simulated schedules were not imported. The obsolete standalone TER ZIP endpoint was investigated and found to contain a 2025 feed; it was discarded in favor of the current merged SNCF feed. A broad Overpass context request failed and did not supply any data or topology.

The official university campus map and supplied Building C photograph establish wider context. They do not establish an exact public entrance or a Room 212 door position. The new application does not assign that room number to a labelled room in the photograph.

## Evidence categories

- `derived`: connected OSM line geometry or explicitly recorded pedestrian-service outdoor geometry, with inspected endpoints; distance sums its segments, time = metres / 1.3 m/s. All such times are model estimates, not measured seconds.
- `sourced`: transit stop times/calendar and available geometry extracted from official GTFS.
- `user_estimate`: the explicit 120-second complete Room 212 → c_path outbound estimate and the earlier approximate 60-second ascent in the reverse route. Distances are null. The outbound edge explicitly requires the estimate control; the legacy ascent retains its prior controls.
- `unverified`: explicit access assumptions, disabled unless the user checks the option or deliberately loads the complete example.

### Current planning estimates and opt-in access

| Link | Scenario duration | Actual evidence missing |
| --- | --- | --- |
| Room 212 → existing c_path | 120 seconds, user-provided complete outbound planning estimate | Distance/geometry unknown; no further indoor investigation required for this stage |
| c_path → ground floor → Room 212 | Existing 30 + 60 seconds, reverse only | Earlier entry/ascent estimates retained; no reverse duration inferred from 120 seconds |
| Mapped Campus access reference ↔ CAMS / CAMS2 platform | 30 / 45 seconds each way under the current residual policy | Side-specific interface/crossing and its actual cost; the old blanket edges are removed |
| Acropole quay ↔ outdoor route; Montbéliard public access ↔ rail reference | 30 seconds / 60 seconds residual access | Actual platform interface and station boarding route; sourced outdoor walking is separate |
| Belfort X platform ↔ surface reference; surface ↔ main entrance; indoor boarding access | 60 / 60 / 75 seconds residual access | Confirmed interface paths, indoor route and actual costs |
| CROUS western courtyard ↔ restaurant venue | 120 seconds residual access | Actual entrance, permission and final route |

No distances or polyline shapes are invented for these links. Ground floor remains geographically unknown. Where both endpoints have known coordinates, a dashed illustration may be shown, labelled unverified/schematic; it is never a surveyed path.

Boarding margins default to 60 seconds for bus and 120 seconds for train, editable in Meeting preferences. These are additional user-visible planning allowances, not operator-mandated transfer times or a guarantee that a vehicle can be boarded.

### Local timing clarification - 28 November 2026

The user estimates approximately **60–90 seconds for the complete outbound walk from Room 212 to the Campus bus stop near the restaurant**, including leaving the classroom, stairs, exit and outdoor walking. This is a whole-journey experience estimate, not an additional indoor cost or a timed measurement. The platform and match to the stored exit/path remain unconfirmed; no individual segment times or reverse-direction costs can be inferred.

The user also estimates **at most about 10 seconds from that stop to the restaurant shown on OpenStreetMap**. Its exact platform and restaurant endpoint remain unresolved. These observations alone changed no routing costs and were not split into invented segment durations. The later source-based location correction above separates the actual restaurant from the former bus-road marker; it does not validate the ten-second route. No observation system is introduced.

## Geometry and distance

Walking geometry follows retained OSM vertices; a nearby-amenity marker is an approach path location rather than an entrance. Bus geometry is sliced from that trip's official shape between nearest ordered stop indices. OSM/GTFS geometry-derived distances are not field measurements. A bus loop/repeated stop requires review if extending this compact extractor.

Rail shape and distance are absent. Do not compute rail/walking distance from endpoint straight lines. The application propagates unknown distance through a journey and displays a known subtotal plus an incomplete total.

The offline context layer contains roads/path/land-use data around the three source boxes, with building outlines stored separately. It does not contain complete roads between the cities and is never used to infer participant connections. Standard OSM raster tiles supply the normal regional background when internet is available.

## Refreshing data

The application uses SQLite after initialization. Rebuilding JSON does not silently reset the database. To refresh deliberately:

1. Download the primary OSM XML extracts and official bus/rail GTFS ZIPs using the source URLs above. Keep their publication date/coverage and publisher conditions with your collection notes.
2. From the project root, run:

```bash
python tools/build_data.py --osm /path/campus.osm --bus /path/evolity.zip --rail /path/sncf.zip --review-dir output/review/sources
python tools/build_context.py /path/campus.osm /path/mont-station.osm /path/belfort.osm
```

3. Review stable IDs, stop names, lines, calendars, geometries, assumptions and the example date. The extractor targets this specific corridor and does not promise automatic compatibility with changed publisher identifiers/schema or different regions. It filters pickup/drop-off prohibitions and retains per-service calendar exceptions. Adding through-services, frequency-only services, different bus routes or complex loop shapes needs explicit extension/testing.
4. Stop the server and back up `database/campus.db`. Import:

```bash
python server.py --import-data data/network.json
```

5. Run tests and calculate new meetings. Old saved journey snapshots retain their previous instructions/geometry/times.

The compact extract contains source identifiers and calendar/shape information needed for its journeys; full national GTFS ZIPs are not required at runtime and are not shipped. The builder reproduces the correction from retained offline review inputs; it does not call a routing service during rebuilding. The earlier collection scripts obtained service results solely as source cross-checks.

## Edit actual surveyed access data

Add actual intermediate landings/doors/junctions if needed, provide measured direction-specific seconds/metres and a source note, then change only supported links from `unverified` to `measured` (or `derived` with the real inputs/method explained). Do not simply enable a status to make a route appear. Keep the missing-data list and summary current.

The import validator checks IDs, endpoints, basic costs, provenance references and timetable fields. It cannot verify the truth of a survey or assess the physical safety of a crossing. Nonnegative costs are required; unknown metres stay null. Physical/event self-loops are rejected. No physical connection or ground-floor coordinate is inferred just from nearby points.

## Practical operating limits

Room 212's `meeting_allowed` flag means it may be explicitly requested. It remains excluded from default candidate lists. Selecting it confirms classroom availability for that plan; neither this flag nor the solver checks bookings or opening hours. Eleven current destination IDs are defaults; the two retired Belfort places are not new candidates or starts. New routing junctions, the bus-road reference and courtyard approach are not additional meeting candidates. The restaurant's retained flag is eligibility only; its label/evidence clearly identify unresolved access, and no incoming journey is fabricated. JSON, builder and SQLite agree; saved plans/progress are retained. Every successful calculation is saved automatically; deleting a saved meeting requires selecting it and confirming the deletion.

Local loopback server, trusted group, 1–8 participants, at most 60 physical nodes, 0.5–3 hour planning horizon, at most 72 instantiated rides / 180 event nodes per participant. Larger requests receive an explicit error. No routes are silently truncated. Existing source trip calendars may have no service on a selected day; the app does not extrapolate schedules beyond them.

## Browser position and start confirmation

The optional first-person location feature reads browser latitude, longitude and reported accuracy after an explicit request. Suggested starts are existing selectable outdoor points within 200 m when reported accuracy is at most 100 m. These are chosen usability thresholds, not sourced campus measurements. The proximity figure is straight-line distance, not a walking route. Rooms are excluded; no floor is inferred. Confirmation selects an existing network origin and does not connect the detected coordinate to it or include such travel in the journey total. Invalid/poor accuracy, denied/unavailable position and points outside the suggestion radius retain manual selection. No browser coordinates are stored in SQLite or sent in the meeting request.

## Later work

- Extend coordinated departure suggestions to transit only with actual departure, transfer and boarding constraints. Walking-only suggestions are now implemented; they preserve destination selection and the earliest-gathering result.
- Discuss required participant names and removal of visible Person 1/2 labels, a clearer organizer-led creation flow, visual redesign, hosting and possible shared join links. These are not implemented; no invitations, accounts or hosting are added in this batch.
