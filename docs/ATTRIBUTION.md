# Attribution and third-party data

The requested location additions reuse the retained university plan and campus/city OSM evidence, with narrowly scoped new park/Belfort extracts and eighteen directed pedestrian-service records. User indoor observations are kept separate from mapped identities. Exact references, endpoint handling, costs and retained raw records: [LOCATIONS.md](LOCATIONS.md).

## Current cleanup — 29 November 2026

No new external sources were collected. Existing OSM extracts, university identity evidence and retained FOSSGIS Valhalla pedestrian records are reused; geometry-derived outdoor times remain distance / 1.3 m/s. Requested/snapped endpoints and rejected zero-time transfer evidence remain in the original records. The user supplied 90 seconds TOTAL for outbound Room 212 → existing Building C outside, superseding 120 seconds. Unknown distance/geometry and the unchanged reverse evidence remain explicit.

The single 60-second minor-access allowance per walking transfer is a user-approved planning policy, not a measurement or confirmation of access. It counts toward boarding preparation. Station public choices use existing mapped access nodes; no rail stop reference is renamed as an entrance. See [DATA.md](DATA.md) for endpoint identities, assumptions and limitations.

## Archived implementation/source records

The sections below record earlier stages. Their older costs, defaults, eligibility IDs and test totals are superseded by the current cleanup above; retained source findings still provide provenance.


- **OpenStreetMap contributors**: geographic data and map tiles, © OpenStreetMap contributors. Data is available under the Open Data Commons Open Database License (ODbL) 1.0. The derived `network.json` OSM portions, `context.geojson` and `buildings.geojson` retain OSM source IDs and attribution. See https://www.openstreetmap.org/copyright and https://opendatacommons.org/licenses/odbl/1-0/ . The supplied derivative geographic database is made available under those applicable share-alike terms.
- **évolitY / CA Pays de Montbéliard Agglomération**: official GTFS timetable extract and bus shapes, via https://transport.data.gouv.fr/resources/81944 and its linked publisher dataset. Source catalogue identifies ODbL and applicable publisher terms. The subset retains trip/stop/service identifiers and source metadata; it is a theoretical snapshot, not an operator endorsement or live guarantee.
- **SNCF Voyageurs**: official theoretical timetable extract via https://transport.data.gouv.fr/datasets/horaires-sncf . Source catalogue identifies ODbL and applicable publisher conditions. The extract retains identifiers and dates; real-time information is not included.
- **FOSSGIS / Valhalla**: offline pedestrian-route cross-checks and direct outdoor sections collected 28 November 2026 from https://valhalla1.openstreetmap.de using OSM data, `pedestrian`, requested walking speed 4.68 km/h. Raw requests/responses, endpoint snapping and collection dates are retained under `output/review/sources/`. Runtime outdoor costs use recorded geometry / 1.3 m/s; raw provider time stays separate. These are not measured access times, an externally calculated matrix, a meeting solution or a live navigation service. OSM attribution/licence obligations remain applicable to derived geographic data.
- **University campus plan**: July 2024 campus guide, https://stgi.umlp.fr/wp-content/uploads/2024/08/2024_Mode-d-emploi-campus_Montbeliard.pdf . Used to corroborate building identities, not to assign entrance coordinates/costs. The original source document is retained for inspection.
- **Leaflet 1.9.4**: Vladimir Agafonkin and contributors, BSD 2-Clause. Bundled JavaScript/CSS are unmodified distributions; licence text is in `static/vendor/LEAFLET-LICENSE.txt`. Documentation: https://leafletjs.com/reference.html . Leaflet only displays the map; it does not choose routes.

The application fetches standard raster tiles only on demand as the user views the map. It keeps visible attribution, uses an identifying server User-Agent, caches for seven days and provides no tile prefetch/bulk-download option. See https://operations.osmfoundation.org/policies/tiles/ . Cached tiles are not part of the downloadable project. The bundled offline layer is vector OSM data, not a downloaded raster-tile archive.

User statements and scenario assumptions are separately identified in `data/network.json`; they do not gain authority from OSM/GTFS attribution. No map attribution makes an unverified entrance or transfer a sourced physical connection.
