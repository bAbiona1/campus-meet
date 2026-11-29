"""OSM line topology and lossless corridors, reduced for the existing places.

No proximity links or pedestrian-area boundary routes are fabricated. The
course's repeated X/Y/Z closure selects weighted routes on sourced corridors.
"""
from collections import defaultdict, deque
from copy import deepcopy
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from solver import closure


def tags(element):
    return {t.get('k'): t.get('v') for t in element.findall('tag')}


def osm_lines(xml, length, bounds=None):
    coords = {n.get('id'): [float(n.get('lat')), float(n.get('lon'))] for n in xml.findall('node')}
    node_tags = {n.get('id'): tags(n) for n in xml.findall('node')}
    arcs = []
    for way in xml.findall('way'):
        t = tags(way)
        if t.get('highway') not in ('footway', 'pedestrian', 'path', 'steps', 'service', 'living_street', 'residential', 'unclassified') or t.get('area') == 'yes':
            continue
        if t.get('foot') in ('no', 'private') or (t.get('access') in ('no', 'private') and t.get('foot') not in ('yes', 'designated', 'permissive')):
            continue
        refs = [n.get('ref') for n in way.findall('nd')]
        for index, (a, b) in enumerate(zip(refs, refs[1:])):
            if a == b or a not in coords or b not in coords:
                continue
            if bounds and not all(bounds[0] < coords[n][0] < bounds[1] and bounds[2] < coords[n][1] < bounds[3] for n in (a, b)):
                continue
            # Blocking node restrictions cannot be bypassed by joining ways.
            if any(node_tags[n].get('foot') in ('no', 'private') or (node_tags[n].get('access') in ('no', 'private') and node_tags[n].get('foot') not in ('yes', 'designated', 'permissive')) for n in (a, b)):
                continue
            distance = length([coords[a], coords[b]])
            if distance < .01:
                continue
            for origin, destination, direction in ((a, b, 'forward'), (b, a, 'backward')):
                # Vehicle oneway is not a pedestrian restriction.
                if t.get('oneway:foot') in ('yes', '1', 'true') and direction == 'backward':
                    continue
                if t.get('oneway:foot') == '-1' and direction == 'forward':
                    continue
                if t.get('foot:' + direction) == 'no':
                    continue
                geometry = [coords[origin], coords[destination]]
                arcs.append(dict(id=f'way{way.get("id")}-{index}-{direction}', origin=origin, destination=destination, metres=distance, seconds=distance / 1.3, description='Follow ' + t.get('name', 'the mapped ' + t['highway']) + '.', geometry=geometry, way_ids=[way.get('id')], node_ids=[origin, destination]))
    return coords, arcs


def compress_corridors(arcs, anchors):
    """Preserve directed parallel corridors and their ordered instructions."""
    outgoing = defaultdict(list); incoming = defaultdict(list); neighbours = defaultdict(set)
    for arc in arcs:
        outgoing[arc['origin']].append(arc); incoming[arc['destination']].append(arc)
        neighbours[arc['origin']].add(arc['destination']); neighbours[arc['destination']].add(arc['origin'])
    ends = set(anchors) | {n for n, adjacent in neighbours.items() if len(adjacent) != 2}
    # A parallel raw segment is itself a junction, not a choice to overwrite.
    for n, candidates in outgoing.items():
        if len({a['destination'] for a in candidates}) != len(candidates): ends.add(n)
    result = []
    for start in sorted(ends):
        for first in outgoing[start]:
            chain = [first]; seen = {start}; current = first['destination']
            while current not in ends and current not in seen:
                seen.add(current)
                choices = [a for a in outgoing[current] if a['destination'] != chain[-1]['origin']]
                if len(choices) != 1: break
                chain.append(choices[0]); current = choices[0]['destination']
            if current == start: continue
            # Dead ends caused by pedestrian direction restrictions remain ends.
            result.append(dict(id='corridor-' + str(len(result)), origin=start, destination=current,
                               seconds=sum(a['seconds'] for a in chain), metres=sum(a['metres'] for a in chain),
                               geometry=chain[0]['geometry'] + [p for a in chain[1:] for p in a['geometry'][1:]],
                               node_ids=[chain[0]['origin']] + [a['destination'] for a in chain],
                               way_ids=[w for a in chain for w in a['way_ids']],
                               description='\n'.join(a['description'] for a in chain)))
    return result


def weighted_scope(arcs, anchors):
    """Keep each anchor-pair optimum, then all parallel corridors among them.

Unanchored leaf branches cannot improve a nonnegative route. Pruning them
before closure keeps the evidence graph within the existing matrix limit.
"""
    anchors = set(anchors); remaining = list(arcs)
    while True:
        neighbours = defaultdict(set)
        for e in remaining:
            neighbours[e['origin']].add(e['destination']); neighbours[e['destination']].add(e['origin'])
        leaves = {n for n, adjacent in neighbours.items() if len(adjacent) <= 1 and n not in anchors}
        if not leaves: break
        remaining = [e for e in remaining if e['origin'] not in leaves and e['destination'] not in leaves]
    corridors = compress_corridors(remaining, anchors)
    ids = sorted(anchors | {e[k] for e in corridors for k in ('origin', 'destination')})
    matrix = closure([dict(id=i) for i in ids], corridors)
    ix = {n: i for i, n in enumerate(ids)}
    chosen = {edge for a in anchors for b in anchors for edge in matrix['completed'][ix[a]][ix[b]]['edges']}
    used = anchors | {e[k] for e in corridors if e['id'] in chosen for k in ('origin', 'destination')}
    return [deepcopy(e) for e in corridors if e['id'] in chosen or (e['origin'] in used and e['destination'] in used)]


def campus_graph(xml, old_nodes, length, access_points=None):
    coords, arcs = osm_lines(xml, length, (47.4935, 47.4970, 6.8005, 6.8065))
    projections = {}
    # Access references are service-snapped points on a verified OSM line, not doors.
    for spec in access_points or []:
        target=spec['coord']; candidates=[]
        for e in arcs:
            a,b=e['geometry'];scale=__import__('math').cos(__import__('math').radians(target[0]))
            dx=(b[1]-a[1])*scale;dy=b[0]-a[0]
            fraction=max(0,min(1,((target[1]-a[1])*scale*dx+(target[0]-a[0])*dy)/(dx*dx+dy*dy)))
            point=[a[k]+fraction*(b[k]-a[k]) for k in (0,1)]
            candidates.append((length([target,point]),e,point,fraction))
        gap,segment,point,fraction=min(candidates,key=lambda x:x[0])
        if gap>.15:raise ValueError('Service access point does not match campus OSM line: '+spec['id'])
        raw=spec['id'];coords[raw]=point
        projections[raw]={**spec,'coord':point,'way':segment['way_ids'][0],'segment':[segment['origin'],segment['destination']],'fraction':fraction,'precision_gap':gap}
        changed=[]
        for e in arcs:
            if set([e['origin'],e['destination']])!=set([segment['origin'],segment['destination']]) or e['way_ids'][0]!=segment['way_ids'][0]:changed.append(e);continue
            for index,(a,b) in enumerate([(e['origin'],raw),(raw,e['destination'])]):
                part=deepcopy(e);part.update(id=e['id']+'-split'+str(index),origin=a,destination=b,node_ids=[a,b],geometry=[coords[a],coords[b]])
                part['metres']=length(part['geometry']);part['seconds']=part['metres']/1.3;changed.append(part)
        arcs=changed
    fixed_ids = {'memo_path', 'c_path', 'library_path', 'parking_path', 'restaurant_path', 'campus_road', 'restaurant_courtyard', 'osm_12195451404', 'osm_12195451411'}
    aliases = {n['source_ref'].split('/')[1]: n['id'] for n in old_nodes if n['id'] in fixed_ids and n.get('source') == 'osm' and n.get('source_ref', '').startswith('node/')}
    # The road stop-position and restaurant courtyard are distinct physical points.
    aliases['8744120719'] = 'campus_road'
    aliases['12269241178'] = 'restaurant_courtyard'
    aliases.update({id:id for id in projections})
    corridors = weighted_scope(arcs, aliases)
    labels = {n['id']: n['label'] for n in old_nodes}
    labels.update(campus_road='Campus · shared-street reference (not platform)', restaurant_courtyard='CROUS restaurant · western courtyard approach (not entrance)')
    labels.update({id:spec['label'] for id,spec in projections.items()})
    vertices = set(aliases) | {e[k] for e in corridors for k in ('origin', 'destination')}
    for raw in vertices: aliases.setdefault(raw, 'osm_' + raw)
    nodes = []
    old_by_id = {n['id']: n for n in old_nodes}
    for raw in sorted(vertices):
        id = aliases[raw]
        n = deepcopy(old_by_id.get(id, dict(id=id, kind='junction', selectable=False, meeting_allowed=False, floor=None)))
        n.update(coord=coords[raw], label=labels.get(id, 'Mapped campus junction ' + raw[-4:]), source='osm', source_ref='node/' + raw,
                 evidence='Connected OSM pedestrian/shared-street vertex; not a building entrance or passenger platform. Source checked 2026-11-28.')
        if raw in projections:
            p=projections[raw];n.update(selectable=True,source_ref='way/'+p['way'],projection=p,reference_type='pedestrian_line_access',evidence='Pedestrian service endpoint projected within 0.15 m onto the recorded OSM line. Outdoor access reference only; platform access remains a separate estimate. '+p['source_file'])
        nodes.append(n)
    edges = []
    for index, corridor in enumerate(corridors):
        e = deepcopy(corridor); e.update(id='osm-corridor-' + str(index), origin=aliases[e['origin']], destination=aliases[e['destination']],
                                        mode='walk', quality='derived', source='osm',
                                        seconds=round(e['seconds'], 3), metres=round(e['metres'], 3),
                                        evidence='OSM ways ' + ', '.join(dict.fromkeys(e['way_ids'])) + '. Full connected line geometry, pedestrian direction/access filters. Distance / 1.3 m/s; model estimate, not measured. Collected 2026-11-28.')
        edges.append(e)
    return nodes, edges
