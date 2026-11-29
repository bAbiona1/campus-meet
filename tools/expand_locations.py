"""Requested campus/city additions, compiled offline from retained evidence."""
import argparse,hashlib,json,sys,xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from solver import closure
from tools.walking_graph import osm_lines,weighted_scope
from tools.build_data import length

BATCH='locations-20261129'
B_OUT='osm_12195451409'
G_OUT='grand_amphi_outside'
PUBLIC={B_OUT:'Amphi B — outside, north-east path junction',G_OUT:'Grand Amphithéâtre François Vion-Delphin — outside, MéMO-side path bend',
        'place_saint_martin':'Place Saint-Martin — Georges Cuvier statue',
        'pres_la_rose':'Parc du Près-la-Rose — Fontaine de Galilée path junction',
        'place_corbis':'Place Georges-Corbis — Pont Carnot north-side pedestrian entrance',
        'place_armes':"Place d’Armes — pedestrian entrance from Place de l’Arsenal"}


def expand_inventory(original,source_dir):
    data=deepcopy(original);source_dir=Path(source_dir)
    data['nodes']=[n for n in data['nodes'] if n.get('batch')!=BATCH]
    data['edges']=[e for e in data['edges'] if e.get('batch')!=BATCH]
    ns={n['id']:n for n in data['nodes']}
    campus=ET.parse(source_dir/'campus-20261128.osm').getroot()
    def point(id,raw,file,**extra):
        xml=campus if file=='campus-20261128.osm' else ET.parse(source_dir/file).getroot()
        n=xml.find("node[@id='"+raw+"']");coord=[float(n.get('lat')),float(n.get('lon'))]
        value=dict(id=id,label=PUBLIC.get(id,id),public_label=PUBLIC.get(id,id),coord=coord,kind='place',selectable=True,meeting_allowed=True,floor=None,source='osm',source_ref='node/'+raw,batch=BATCH,
                   evidence='Specific public pedestrian gathering point; mapped source '+file+' node/'+raw+'. Small outdoor meeting candidate, not a reservation or guarantee of opening/access.',**extra)
        data['nodes'].append(value);ns[id]=value
    # Reuse the existing physical junction instead of duplicating its coordinate.
    ns[B_OUT].update(public_label=PUBLIC[B_OUT],selectable=True,meeting_allowed=True,kind='place',venue_ref='way/32428348',university_plan_number=15)
    ns[B_OUT]['evidence']='OSM footway junction node/12195451409 on ways 496462068 and 1317689140, outside the north-east side of Amphi B (way/32428348; university plan building 15). A distinct point from Building C outside; no doorway or reverse indoor route is inferred.'
    point(G_OUT,'12856253198','campus-20261128.osm',venue_ref='way/155113726',university_plan_number=13)
    ns[G_OUT]['evidence']='OSM footway 1320125790, node/12856253198: MéMO-side bend outside the Grand Amphithéâtre STGI / François Vion-Delphin, way/155113726. University plan building 13 beside MéMO (21); user confirms this is the amphitheatre formerly called C locally. Not Building C or a surveyed doorway.'
    point('place_saint_martin','7065835450','montbeliard-20261128.osm',landmark='Georges Cuvier statue',area_ref='way/32900262')
    point('pres_la_rose','7190403983','expansion-mont-rose.osm',landmark_ref='node/7822112227',area_ref='relation/8327968')
    point('place_corbis','10704734655','expansion-belfort-centre.osm',area_ref='way/286349169')
    point('place_armes','2896016573','expansion-belfort-centre.osm',area_ref='way/35209923',approach_ref='way/92874638')
    positions=[('amphi_b_inside','Amphi B — indoor starting position',B_OUT,60,'32428348',15,'position not surveyed'),
               ('grand_amphi_upper','Grand Amphithéâtre François Vion-Delphin — upper position',G_OUT,60,'155113726',13,'upper position, user observation'),
               ('grand_amphi_ground','Grand Amphithéâtre François Vion-Delphin — ground-level position',G_OUT,30,'155113726',13,'ground-level position, user observation')]
    for id,label,outside,seconds,building,number,position in positions:
        ns[id]=dict(id=id,label=label,public_label=label,coord=None,kind='room',selectable=True,meeting_allowed=False,floor=None,source='user',source_ref='conversation-location-expansion',venue_ref='way/'+building,university_plan_number=number,position=position,batch=BATCH,
                    evidence='Building identity is from OSM/university plan; indoor position and complete outbound '+str(seconds)+'-second timing are user observations, not plan facts. Exact indoor coordinate, distance and geometry unknown. No inbound route or automatic room availability is established.')
        data['nodes'].append(ns[id])
        data['edges'].append(dict(id=BATCH+':'+id+'__'+outside,origin=id,destination=outside,seconds=seconds,metres=None,geometry=None,mode='walk',quality='user_estimate',requires_estimates=True,source='user',source_ref='conversation-location-expansion',batch=BATCH,cost_component='indoor_or_exit_access',
                                 description='User-provided complete outbound estimate: leave '+label+' and reach '+PUBLIC[outside]+'. Includes relevant indoor movement, stairs where applicable and exit movement; no additional indoor/exit charge.',
                                 evidence='User planning estimate '+str(seconds)+' seconds TOTAL to this outdoor point. Unknown distance/geometry. Outbound only; no reverse duration or inbound permission is inferred.'))
    # Compile only the new campus point's links; existing physical corridors and
    # costs remain unchanged. Raw intermediate vertices stay inside geometry.
    anchors={G_OUT:'12856253198',B_OUT:'12195451409',**{id:ns[id]['source_ref'].split('/')[1] for id in ('c_path','memo_path','library_path','parking_path')}}
    _,arcs=osm_lines(campus,length,(47.4935,47.4970,6.8005,6.8065))
    corridors=weighted_scope(arcs,anchors.values());ids=sorted({e[k] for e in corridors for k in ('origin','destination')}|set(anchors.values()))
    matrix=closure([dict(id=id) for id in ids],corridors);ix={id:i for i,id in enumerate(ids)};byid={e['id']:e for e in corridors}
    def derived(id,a,b,geo,description,source,evidence,**extra):
        geo=deepcopy(geo);geo[0]=ns[a]['coord'];geo[-1]=ns[b]['coord'];metres=length(geo)
        if metres<=.01:raise ValueError('Zero-length outdoor addition')
        data['edges'].append(dict(id=id,origin=a,destination=b,seconds=round(metres/1.3,3),metres=round(metres,3),geometry=geo,mode='walk',quality='derived',source=source,batch=BATCH,cost_component='outdoor_walk',description=description,evidence=evidence,**extra))
    for other in anchors:
        if other==G_OUT:continue
        for a,b in ((G_OUT,other),(other,G_OUT)):
            path=matrix['completed'][ix[anchors[a]]][ix[anchors[b]]]
            if not path['edges']:raise ValueError('Requested campus connection is unmapped')
            es=[byid[id] for id in path['edges']];geo=es[0]['geometry']+[p for e in es[1:] for p in e['geometry'][1:]]
            derived(BATCH+':campus:'+a+'__'+b,a,b,geo,path['description'],'osm','Connected directed OSM pedestrian lines, access/foot-direction filters; full ordered geometry. Distance / 1.3 m/s, not measured.',way_ids=[w for e in es for w in e['way_ids']],node_ids=[es[0]['node_ids'][0]]+[n for e in es for n in e['node_ids'][1:]],source_file='campus-20261128.osm')
    rows=json.loads((source_dir/'expansion-routes.json').read_text(encoding='utf-8'))+json.loads((source_dir/'expansion-campus-park.json').read_text(encoding='utf-8'))
    snap=rows[0]['geometry'][0]
    ns['saint_martin_access']=dict(id='saint_martin_access',label='Saint-Martin pedestrian route endpoint (internal)',coord=snap,kind='junction',selectable=False,meeting_allowed=False,floor=None,source='walking-service',source_ref=rows[0]['source_file'],batch=BATCH,evidence='Pedestrian-service endpoint 4.036 m from the mapped Georges Cuvier statue, within Place Saint-Martin. Minor final public-square access is separately disclosed; no exact path/distance is invented.')
    data['nodes'].append(ns['saint_martin_access'])
    for a,b in [('place_saint_martin','saint_martin_access'),('saint_martin_access','place_saint_martin')]:
        data['edges'].append(dict(id=BATCH+':access:'+a+'__'+b,origin=a,destination=b,seconds=60,metres=None,geometry=None,mode='walk',quality='unverified',source='scenario',shared_access_allowance=True,batch=BATCH,cost_component='residual_access',
                                 allowance_basis=dict(policy='shared-transfer-v2',endpoint_separation=round(length([ns[a]['coord'],ns[b]['coord']]),3),transfer_seconds=60),
                                 description='Minor estimated access between the public-square walking route and the Georges Cuvier statue gathering point.',evidence='Known public Place Saint-Martin square, way/32900262; service endpoint differs 4.036 m from landmark node/7065835450. Provisional planning policy, not a measurement: existing one-60-second-per-walking-transfer allowance, shared with any other minor interface and counted toward boarding. Exact remaining geometry/distance unknown.'))
    aliases={'saint_martin':'saint_martin_access','rose':'pres_la_rose','corbis':'place_corbis','armes':'place_armes'}
    for row in rows:
        a=aliases.get(row['origin'],row['origin']);b=aliases.get(row['destination'],row['destination']);geo=row['geometry'];lo=0;hi=len(geo)-1
        # Main-door requests snap onto the station surface. Reuse the existing
        # mapped departure-street node and its proven outdoor/access chain;
        # never create another entrance allowance or inferred platform route.
        if 'belfort_entrance' in (a,b):
            indices=[i for i,p in enumerate(geo) if length([p,ns['belfort_departure_street']['coord']])<=.15]
            if len(indices)!=1:raise ValueError('Existing Belfort outdoor chain not identifiable')
            if a=='belfort_entrance':a='belfort_departure_street';lo=indices[0]
            else:b='belfort_departure_street';hi=indices[0]
        if G_OUT in (a,b) and 'pres_la_rose' in (a,b):
            matches=[(i,n['id']) for n in ns.values() if n['id']!=G_OUT and n.get('source')=='osm' and n.get('coord') and n['coord'][0]<47.497 and n.get('source_ref','').startswith('node/') for i,p in enumerate(geo) if length([p,n['coord']])<=.15]
            if matches:
                # Join the existing campus graph at its real source vertex,
                # rather than making other campus walkers backtrack via G_OUT.
                if a==G_OUT:lo,a=max(matches)
                else:hi,b=min(matches)
        part=geo[lo:hi+1]
        if max(length([part[0],ns[a]['coord']]),length([part[-1],ns[b]['coord']]))>.15:raise ValueError('Unrepresented outdoor endpoint gap')
        instructions=[]
        for m in row['maneuvers']:
            if m['type'] in (4,5,6) or not lo<=m['begin_shape_index']<hi:continue
            instruction=m['instruction']
            if lo and m['begin_shape_index']==lo:instruction=instruction.replace('Turn right onto','Continue onto').replace('Turn left onto','Continue onto')
            instructions.append(instruction)
        if lo:instructions.insert(0,'Continue along the recorded pedestrian route.')
        derived(BATCH+':city:'+a+'__'+b,a,b,part,' '.join(instructions),'walking-service','FOSSGIS Valhalla pedestrian direct connection; '+row['source_file']+'. Directed geometry and internal turns retained. Only source precision differences <=0.15 m normalized; distance / 1.3 m/s, not measured.',source_file=row['source_file'],shape_range=[lo,hi],service_seconds=row['service_seconds'])
    ns['room212'] # Its existing single outbound 90-second edge is untouched.
    files=['expansion-routes.json','expansion-campus-park.json','expansion-mont-rose.osm','expansion-belfort-centre.osm']
    data['location_expansion']=dict(version=BATCH,university_plan=dict(amphi_b=15,grand_amphitheatre=13,memo=21),user_identity='User confirms Grand Amphithéâtre STGI / François Vion-Delphin, not Amphi C or Building C; indoor positions/timings are user observations.',public_points=PUBLIC,indoor_meeting_eligibility='False: inbound access/availability not established; outbound estimates do not justify reversal.',
                                    sources={f:hashlib.sha256((source_dir/f).read_bytes()).hexdigest() for f in files},route_records=rows,
                                    endpoint_policy='Saint-Martin: 4.036 m minor access, shared 60 s policy, unknown remaining geometry/distance. Belfort main entrance request snaps 21.417 m away; route truncated at the existing departure-street vertex and reuses the old station surface/access chain. Other public endpoints match within 0.15 m. Fully mapped walks have no extra allowance.')
    data['mobility_revision']='2026-11-29-location-expansion'
    for source in data['sources']:
        if source['id']=='user':source['supports']=source['supports'].split(' Additional user observations:')[0]+' Additional user observations: Amphi B complete outbound 60 s; Grand Amphithéâtre François Vion-Delphin upper position 60 s, ground-level 30 s. These do not establish inbound routes or availability.'
    data['missing']=list(dict.fromkeys(data['missing']+['New amphitheatre inbound routes/availability not established; indoor positions/exit costs are user estimates only.','New outdoor gathering points: local opening/event/obstruction conditions are not automatically verified; Saint-Martin final 4.036 m access is estimated.']))
    return data


if __name__=='__main__':
    from tools.correct_mobility import apply_inventory
    from store import validate
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');args=p.parse_args()
    old=json.loads((ROOT/'data/network.json').read_text(encoding='utf-8'));data=validate(expand_inventory(old,ROOT/'output/review/sources'))
    (ROOT/'output/review/expanded-network.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    if args.apply:
        snapshot=ROOT/'output/review/network-before-location-expansion.json'
        if snapshot.exists():raise SystemExit('Expansion import checkpoint already exists; do not import twice.')
        snapshot.write_text(json.dumps(old,ensure_ascii=False),encoding='utf-8')
        backup,counts=apply_inventory(ROOT/'database/campus.db',data,ROOT/'database/backups',label='location-expansion')
        (ROOT/'data/network.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
        (ROOT/'output/review/location-expansion-import.json').write_text(json.dumps(dict(backup=str(backup.relative_to(ROOT)),preserved=counts),indent=2),encoding='utf-8')
        print('Backed up once:',backup,'preserved',counts)
    print('Expanded',len(data['nodes']),'nodes',len(data['edges']),'edges')
