"""Apply the checked source correction without recalculating saved plans.

Reproducible, offline: source snapshots and pedestrian checks are inputs, never
runtime dependencies. Run with --apply only after reviewing --output.
"""
import argparse, hashlib, json, sqlite3, sys
from copy import deepcopy
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.walking_graph import campus_graph, tags
from store import validate, import_data, load

PLAN_URL = 'https://stgi.umlp.fr/wp-content/uploads/2024/08/2024_Mode-d-emploi-campus_Montbeliard.pdf'


def correct_inventory(original, source_dir):
    from tools.build_data import length
    data = deepcopy(original); source_dir = Path(source_dir)
    data['nodes']=[n for n in data['nodes'] if n.get('batch') not in ('practical-access-v1','locations-20261129')]
    data['edges']=[e for e in data['edges'] if e.get('batch') not in ('practical-access-v1','locations-20261129')]
    xmls = {city: ET.parse(source_dir / (city + '-20261128.osm')).getroot() for city in ('campus', 'montbeliard', 'belfort')}
    checks = json.loads((source_dir / 'walking-service-comparison.json').read_text(encoding='utf-8'))
    for check in checks:
        if 'error' in check:
            check['assessment'] = 'Service unavailable for this comparison; no connection inferred.'
        elif check['service_metres'] == 0 and check['origin'] != check['destination']:
            check['assessment'] = 'REJECTED as transfer evidence: distinct requested endpoints snap to the same location.'
        elif max(check['snap_gaps_metres']) > .15:
            check['assessment'] = 'Partial street/path comparison only; endpoint access is unresolved, not a complete transfer.'
        else:
            check['assessment'] = 'Existing mapped path endpoints agree within coordinate precision; service time remains a separate model estimate.'
    from tools.practical_access import access_specs,apply_access
    practical=json.loads((source_dir/'practical-access-sections.json').read_text(encoding='utf-8'))
    for comparison in practical:
        native=json.loads((source_dir/comparison['source_file']).read_text(encoding='utf-8'))
        comparison['maneuvers']=native['trip']['legs'][0]['maneuvers']
    nodes, edges = campus_graph(xmls['campus'], data['nodes'], length,access_specs(practical))
    # Keep the restaurant destination's ID/eligibility, correct its physical identity.
    old_restaurant = next((n for n in data['nodes'] if n['id'] == 'restaurant_path'), dict(id='restaurant_path', selectable=True, meeting_allowed=True, kind='place', floor=None))
    restaurant = deepcopy(old_restaurant)
    raw_nodes = {n.get('id'): n for n in xmls['campus'].findall('node')}
    footprint = next(w for w in xmls['campus'].findall('way') if w.get('id') == '155028296')
    refs = [n.get('ref') for n in footprint.findall('nd')][:-1]
    coords = [[float(raw_nodes[i].get('lat')), float(raw_nodes[i].get('lon'))] for i in refs]
    restaurant.update(label='CROUS restaurant · building (access unresolved)', coord=[sum(p[k] for p in coords)/len(coords) for k in (0, 1)], source='osm', source_ref='way/155028296',
                      evidence='Actual Restaurant universitaire des portes du Jura footprint, corroborated by university plan building 20. Coordinate is a footprint reference, NOT an entrance. No supported final connection from the western courtyard approach to a restaurant doorway. The former coordinate was a bus stop-position.', access_node='restaurant_courtyard', access_status='gap', reference_type='building_footprint')
    nodes.append(restaurant)
    for n in nodes:
        if n['id'] == 'c_path': n['evidence'] += ' Near university plan building 3 (Building C); actual exit is unresolved.'
        if n['id'] == 'library_path': n['evidence'] += ' Outside university plan building 17 (library); no indoor access is asserted.'
        if n['id'] == 'restaurant_courtyard': n['evidence'] += ' Footway 1326066103 meets pedestrian courtyard 1334515495 here. This is an approach to the courtyard, not proof of a restaurant entrance.'
    # Preserve official GTFS IDs, timetable records and coordinates in explicit fields.
    # OSM identities come from named quays / route relations, never nearest-point matching.
    physical = {'bus:CAMS': ('campus', '4876779236', 'northbound Campus platform; THNS relation 12731099'),
                'bus:CAMS2': ('campus', '4876779235', 'southbound Campus platform; THNS relation 12727864'),
                'bus:ACR3': ('montbeliard', '8742718767', 'named Acropole Quai 3; X relation 12838704'),
                'bus:ACR6': ('montbeliard', '8742718748', 'named Acropole Quai 6')}
    for old in data['nodes']:
        if old.get('source') == 'osm': continue
        n = deepcopy(old)
        if n['id'] in physical:
            city, raw, identity = physical[n['id']]
            element = next(x for x in xmls[city].findall('node') if x.get('id') == raw)
            n['gtfs_coord'] = n.get('gtfs_coord', n['coord'])
            n['coord'] = [float(element.get('lat')), float(element.get('lon'))]
            n['physical_source_ref'] = 'node/' + raw
            n['evidence'] = 'Official GTFS stop ID/times retained; gtfs_coord retains publisher position. Display/routing reference is OSM ' + identity + '. Platform walking access remains unresolved; nearby street snapping is not platform access.'
        if n['id'] == 'bus:GDBE':
            n['physical_platforms'] = [dict(source_ref='node/13830654547', direction='X arrives from Acropole', coord=[47.6334809,6.8541974]), dict(source_ref='node/13830654548', direction='X departs towards Acropole', coord=[47.6336987,6.8539157])]
            n['evidence'] = n['evidence'].split(' OSM X relations')[0] + ' OSM X relations 12838703/12838704 use different arrival/departure platforms. This remains a logical GTFS stop reference, not a confirmed common boarding point. No walking transfer to Belfort-Ville is established.'
        if n['id'] == 'room212': n['evidence'] = n['evidence'].split(' Latest local report:')[0] + ' Latest local report: classroom on the top floor; complete Room 212–Campus estimate 60–90 s has unresolved route/endpoints and is not an indoor cost.'
        nodes.append(n)
    for old in data['edges']:
        if old['quality'] == 'derived' and old['source'] == 'osm': continue
        e = deepcopy(old)
        for key in ('origin', 'destination'):
            if e[key] == 'restaurant_path': e[key] = 'campus_road'
        if 'restaurant_path' in e['id']: e['id'] = e['id'].replace('restaurant_path', 'campus_road')
        if e['quality'] == 'unverified':
            e['evidence'] = 'Retained whole-link planning assumption; seconds are not a measured or service-verified access duration. Distance remains unknown. Source review 2026-11-28: '
            if e['origin'].startswith('bus:ACR') or e['destination'].startswith('bus:ACR'):
                e['evidence'] += 'GTFS and OSM quay positions differ; street-snapped service routes do not establish quay-to-train boarding access. See walking_review comparisons.'
            elif 'campus_road' in (e['origin'], e['destination']):
                e['evidence'] += 'Road stop-position and passenger platform are distinct; no connected platform path/crossing was established. See walking_review comparisons.'
            else:
                e['evidence'] += 'Building C doorway, corridor and descent remain unconfirmed. The 60–90 s local observation covers the COMPLETE journey and is not added.'
        edges.append(e)
    data['nodes'] = nodes; data['edges'] = edges
    data['sources'] = [s for s in data['sources'] if s['id'] not in ('walking-service', 'university-plan')]
    data['sources'] += [dict(id='walking-service', title='FOSSGIS Valhalla pedestrian cross-checks', url='https://valhalla1.openstreetmap.de', reviewed='2026-11-28', supports='Pedestrian profile, walking_speed=4.68 km/h. Requested and snapped endpoints, geometry, service duration and separate 1.3 m/s model recorded in walking_review. Cross-check only; not measured access or runtime routing.'), dict(id='university-plan',title='University Montbéliard campus plan (July 2024)',url=PLAN_URL,reviewed='2026-11-28',supports='Building identity: C=3, library=17, restaurant=20. Schematic plan does not establish exact doorway or walking segment costs.')]
    for s in data['sources']:
        if s['id']=='osm': s['reviewed']='2026-11-28';s['supports']='Connected campus pedestrian/shared-street line geometry and inspected platform/building identities. Pedestrian areas/buildings are not converted into inferred line connections.'
    data['walking_review'] = dict(collected='2026-11-28', speed_metres_per_second=1.3, cost_policy='Geometry length / 1.3, rounded once per retained corridor to 0.001 s and m; no boarding allowance in walking costs. Service time is a separate estimate.',
                                  comparisons=checks, platform_mapping={k:list(v) for k,v in physical.items()},
                                  source_files={name:dict(sha256=hashlib.sha256((source_dir/name).read_bytes()).hexdigest(),path='output/review/sources/'+name) for name in ['campus-20261128.osm','montbeliard-20261128.osm','belfort-20261128.osm','walking-service-comparison.json','university-campus-plan-2024.pdf']},
                                  gaps=['Building C actual doorway, corridor/descent and link to c_path', 'Campus street-to-each-platform access/crossings', 'CROUS courtyard approach to actual restaurant entrance', 'Acropole quay-to-walking-network and station boarding access', 'Belfort X direction-specific platform access to Belfort-Ville; zero snapped route rejected'],
                                  service_rejection='A route with missing endpoint access is not a complete transfer. No zero-time/straight-line bridge is introduced.')
    data['missing'] = list(dict.fromkeys(data.get('missing', []) + data['walking_review']['gaps']))
    data['mobility_revision'] = '2026-11-28-source-correction'
    data['walking_review']['role']='Historical source findings before practical section modelling; see access_model for the current split outdoor/access model.'
    data=apply_access(data,practical,xmls,length)
    data['access_model']['source_file']=dict(path='output/review/sources/practical-access-sections.json',sha256=hashlib.sha256((source_dir/'practical-access-sections.json').read_bytes()).hexdigest())
    from tools.expand_locations import expand_inventory
    data=expand_inventory(data,source_dir)
    for node in data['nodes']:
        if node['id'] in ('place_corbis','place_armes'):
            node.update(retired=True,selectable=False,meeting_allowed=False)
    return validate(data)


def apply_inventory(database, data, backup_dir,label='mobility'):
    """Backup the live SQLite database; transactionally replace inventory only."""
    database = Path(database); backup_dir = Path(backup_dir); backup_dir.mkdir(parents=True, exist_ok=True)
    backup = backup_dir / ('campus-before-'+label+'-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.sqlite')
    with closing(sqlite3.connect(database)) as db, closing(sqlite3.connect(backup)) as target:
        db.backup(target)
        before = {table: db.execute('SELECT * FROM ' + table + ' ORDER BY id').fetchall() for table in ('sessions', 'progress_events')}
    import_data(database, data)
    with closing(sqlite3.connect(database)) as db:
        after = {table: db.execute('SELECT * FROM ' + table + ' ORDER BY id').fetchall() for table in before}
        if after != before: raise RuntimeError('Saved records changed; retain backup and investigate')
        if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok': raise RuntimeError('Database integrity check failed')
    return backup, {t:len(rows) for t,rows in before.items()}


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--sources',type=Path,default=ROOT/'output/review/sources');p.add_argument('--output',type=Path,default=ROOT/'output/review/corrected-network.json');p.add_argument('--apply',action='store_true');p.add_argument('--label',choices=['practical-access','room212-outbound','cleanup'],default='cleanup');args=p.parse_args()
    original=json.loads((ROOT/'data/network.json').read_text(encoding='utf-8'))
    corrected=correct_inventory(original,args.sources)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(corrected,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    if args.apply:
        snapshot=ROOT/'output/review'/('network-before-'+args.label+'.json')
        if snapshot.exists():raise SystemExit('Pre-change snapshot already exists; review the prior import before applying again.')
        snapshot.write_text(json.dumps(original,ensure_ascii=False),encoding='utf-8')
        backup,counts=apply_inventory(ROOT/'database/campus.db',corrected,ROOT/'database/backups',label=args.label)
        (ROOT/'data/network.json').write_text(json.dumps(corrected,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
        print('Backup',backup,'preserved',counts)
        record=args.label+'-import.json'
        (ROOT/'output/review'/record).write_text(json.dumps(dict(backup=str(backup.relative_to(ROOT)),preserved=counts),indent=2),encoding='utf-8')
    def published_trips(rows):
        return [{**{k:v for k,v in t.items() if k!='gtfs_destination'},'destination':t.get('gtfs_destination',t['destination'])} for t in rows]
    print('Corrected',len(corrected['nodes']),'nodes',len(corrected['edges']),'walking edges; published GTFS fields/calendars unchanged:',published_trips(corrected['trips'])==published_trips(original['trips']),corrected['services']==original['services'])
