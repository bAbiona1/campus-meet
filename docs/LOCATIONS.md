# Requested location expansion — 29 November 2026

This document records the source expansion and original routes. The current inventory has **53 physical nodes, 132 directed walking/access edges and 727 unchanged timetable records**. It offers **19 public starting positions** and **11 default public meeting destinations**, plus the existing explicitly confirmed Room 212 option. Place Georges-Corbis and Place d’Armes are retained as physical graph nodes and in saved snapshots, but retired from new public choices. Their original walking links and all Belfort station/transit connections remain. No meeting score, matrix algorithm, planning limit, transport calendar, departure-suggestion or tracking rule was changed.

## Campus identity and indoor estimates

The retained [university campus plan](https://stgi.umlp.fr/wp-content/uploads/2024/08/2024_Mode-d-emploi-campus_Montbeliard.pdf) identifies **Amphi B STGI as building 15** and **François Vion-Delphin as building 13**, beside MéMO (21). The user confirmed that the amphitheatre previously called C locally means **Grand Amphithéâtre STGI / François Vion-Delphin**. It is not Building C and is not relabelled Amphi A. The plan establishes building identity; the indoor positions and timings below are user observations, not facts established by the plan.

| Starting position | Complete outbound connection | Evidence/eligibility |
| --- | --- | --- |
| Amphi B — indoor starting position | **60 s** to the north-east outside junction | User planning estimate; building way/32428348, plan 15 |
| Grand Amphithéâtre François Vion-Delphin — upper position | **60 s** to the MéMO-side outside path bend | User observation/estimate; building way/155113726, plan 13 |
| Grand Amphithéâtre François Vion-Delphin — ground-level position | **30 s** to the same outside path bend | User observation/estimate; no inferred floor geometry |

Each is one directed edge including the relevant indoor movement, stairs where applicable and exit movement. There is no extra stairs/exit charge or inferred reverse edge. Indoor coordinates, distance and geometry are unknown/null. All three are origins only, with `meeting_allowed=false`: outbound evidence establishes neither inbound access nor room availability. No booking/automatic availability claim is added. The existing Room 212 confirmation and its complete **90-second** outbound edge/reverse data are unchanged.

## Precise public gathering points

The six outside points were added as origins and meeting candidates by the source expansion. Suitability is based on an identifiable pedestrian place/path rather than an arbitrary building, road-stop or square centre. The two Belfort square points are now retired from new plans; their physical identities remain for old routes and snapshots. Current use is not a reservation or guarantee of opening, unobstructed circulation or event access.

| Public point | Coordinate (latitude, longitude) | Source and connection |
| --- | --- | --- |
| Amphi B — north-east path junction | 47.4951353, 6.8051129 | Existing node **12195451409**, footways **496462068 / 1317689140**, outside building 15. Its existing internal graph ID is reused/promoted; no duplicate physical point or Building C entrance is invented. |
| Grand Amphithéâtre — MéMO-side path bend | 47.4948964, 6.8038663 | Node **12856253198**, footway **1320125790**, outside building 13. It is a path reference, not a surveyed door. |
| Place Saint-Martin — Georges Cuvier statue | 47.5101624, 6.7979425 | Landmark node **7065835450**, within square **32900262**. Meeting means beside the statue; the remaining four-metre interface is explicitly estimated. |
| Parc du Près-la-Rose — Fontaine de Galilée path junction | 47.5054714, 6.7987070 | Node **7190403983**, junction of paved paths **128223824 / 770271439**, about four metres from fountain **7822112227**; park relation **8327968**. The gathering point is on the path, not in the fountain. |
| Place Georges-Corbis — Pont Carnot north-side pedestrian entrance (retired) | 47.6376624, 6.8580704 | Node **10704734655**, footway **1150750157**, on pedestrian square **286349169**; not a vehicle bridge/stop position. Retained for existing routes and saved plans only. |
| Place d’Armes — entrance from Place de l’Arsenal (retired) | 47.6380378, 6.8631575 | Node **2896016573**, on Place d’Armes boundary **35209923**, adjoining pedestrian area **92874638** and path **267418248**. Retained for existing routes and saved plans only. |

The Amphi B outside node was already a routing junction; giving that precise physical point a public gathering role preserves its coordinates and existing edges. All other routing junctions, street references, platforms/rail boarding references retain their prior visibility/eligibility. New indoor origins are manual choices, not geolocation suggestions.

## Directed connections and cost accounting

- The Grand Amphithéâtre outside point connects both ways to Amphi B outside, MéMO, Building C outside, library and parking using connected OSM pedestrian lines. The offline compiler uses the existing repeated matrix closure over reduced source corridors, preserving pedestrian restrictions/directions, geometry, source way/node IDs and concatenated instructions. It does not fabricate turns or shortcuts.
- Saint-Martin and Près-la-Rose connect both ways to Montbéliard public station access and the existing Acropole Quai 3 pedestrian access, and directly to each other. Existing quay access remains separate, so walks need not detour through the station.
- Corbis and Place d’Armes connect directly both ways and to the existing Belfort departure-street walking node, which already connects to station surface/main entrance and directional bus access. No extra entrance/platform connector is added.
- A further sourced campus–Près-la-Rose walk joins the existing campus graph at its real node **8969163368** on the retained provider geometry. This avoids forcing campus/park pedestrians through a bus or station, or making other campus origins backtrack through the amphitheatre.

Outdoor distance is the geodesic sum of stored geometry, with time **distance / 1.3 m/s**, rounded to 0.001 metres and seconds per retained edge, consistently with the existing model. Provider distance/time remain separate comparison records. Both directions were obtained independently; they are not assumed equal. Existing edges, costs, coordinates and all published trips/calendars remain intact.

Only the Saint-Martin statue needs a new minor interface: the walking service ends **4.036 m** from the landmark, within the known public square. Its exact remaining walking distance/geometry stays unknown, and the current shared **60-second allowance per complete walking transfer** applies. It shares that allowance with any other minor interface and counts toward boarding preparation. Fully mapped walks have no extra allowance; the amphitheatre estimates are their complete indoor/outbound travel durations, not additional minor-interface fees.

Belfort main-entrance requests snap **21.417 m** away. That is not accepted as proof of doorway/platform access. Instead, each new outdoor route is cropped at the existing departure-street vertex **994886642** (matched within 0.15 m) and reuses the original outdoor/access chain. This avoids duplicate station allowances. Other source-coordinate precision differences are at most 0.15 m and are normalized to the identified points. A source-internal initial relative turn after cropping is made approach-neutral; the native instructions remain in the source records.

Selected model totals:

| Walk | Model time / distance |
| --- | --- |
| Grand outside ↔ MéMO | **19.331 s / 25.131 m** |
| Grand outside ↔ Amphi B outside | **132.141 s / 171.783 m** |
| Corbis ↔ Place d’Armes | **355.485 s / 462.131 m**, fully mapped |
| Saint-Martin → Montbéliard public access | **317.791 s** = 257.791 sourced + one 60 s allowance; full distance unknown |
| Saint-Martin → Acropole Quai 3 platform | **430.290 s**, with one shared allowance across both minor interfaces |
| Grand outside → Près-la-Rose | **1371.327 s** (about 22m51s), source-only walking with no timetable or access allowance |

Current complete coursework fixture remains **Montbéliard public access at 09:28:02.118**, original journeys **1682.118 / 1260 / 1682.118 s**. The unequal Acropole / Building C / library case now selects **Près-la-Rose at 16:33:26.945**, with **726.742 / 1409.932 / 1346.945 s** journeys. This legitimate change follows the new candidate and supported campus–park walk; costs were not tuned to preserve a previous result.

## Sources and persistence

Reused: `campus-20261128.osm`, `montbeliard-20261128.osm`, the retained university plan and existing access/service evidence. New collection is limited to `expansion-mont-rose.osm`, `expansion-belfort-centre.osm`, sixteen directed city-route records in `expansion-routes.json`, and two campus/park records in `expansion-campus-park.json`. Native Valhalla responses and URL/time/hash sidecars are retained beside them. Profile: pedestrian at 4.68 km/h, endpoint layer 0, excluding tunnels/steps from endpoint snapping (not an assertion that route interiors contain no steps). These direct connections feed the existing matrix; no external optimizer replaces it. There is no runtime routing-service dependency.

`tools/expand_locations.py` is the reproducible offline addition compiler. The normal builder/correction pipeline calls it using the same retained sources. All indoor positions/outbound directions and public-node identities are explicit. The original location-expansion import and its preservation record are in `output/review/location-expansion-import.json`; it is not to be repeated. The later place-retirement update changes only the two node eligibility flags, preserves graph edges/services and saved requests/results/progress, and records its own preservation backup. Resume uses the saved comparison's candidates when an older request omitted them, so retired choices are not silently reintroduced into new calculations.

The import preserved all **15 existing saved meetings**, their original route snapshots and the existing progress table (empty at import). A separate migration regression checks nonempty progress preservation. Final verification passed **122 backend tests in 501.147 seconds**, the complete desktop/mobile browser suite, the 15-check expansion run and two subsequent focused corrections. Full results and diagnostic limitations are in [TESTS.md](TESTS.md).

Remaining limitations: no supported inbound routes or confirmed indoor amphitheatre availability; no exact indoor/doorway geometry; estimated Saint-Martin final access; original platform/station access assumptions remain; opening/events/obstructions and live disruptions are not automatically checked. No accounts, hosting or redesign was added.

Restart with `Ctrl+C`, `py -3 -B server.py`, then browser `Ctrl+F5`. Do not reset or import again.

Three manual checks:

1. Choose Grand Amphithéâtre upper and ground-level origins with equal future earliest departures and only its outside destination. Expect **60 / 30 seconds**, the ground walker’s optional **30-second delay**, user-estimate details, and no indoor meeting checkbox.
2. Choose Corbis → Place d’Armes, walking only, source-only access setting. Expect **5m55.485s / 462.131 m**, no access allowance. Use Both cities to see the precise points; optionally inspect campus → Près-la-Rose as a walking journey without transit.
3. Resume an older meeting: retain original results/progress and old candidate choices. Start a new plan or review/recalculate explicitly to include the additions; check both objectives/comparison rows and a departure suggestion before tracking.
