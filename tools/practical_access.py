"""Outdoor legs and separately disclosed, opt-in residual-access assumptions."""
import math
from copy import deepcopy

POLICY=dict(speed=1.3,shared_transfer_seconds=60,
            basis='User-approved planning policy, not a measurement: one 60-second allowance for minor unmapped access uncertainty per complete walking transfer. Intermediate interfaces share it. It counts toward boarding preparation; a larger boarding margin replaces it for that purpose. Unknown distances and geometry remain unknown. This is not proof of a physical path or permission.')


def room_outbound_estimate():
    return dict(id='room212__c_path',origin='room212',destination='c_path',seconds=90,metres=None,geometry=None,mode='walk',quality='user_estimate',source='user',requires_estimates=True,cost_component='indoor_or_exit_access',
                description='User-provided planning estimate: leave Room 212 and reach the existing Building C outside-path point (c_path). This complete outbound connection takes approximately 90 seconds, including indoor movement and exit access.',
                evidence='User explicitly supplied 90 seconds for the COMPLETE outbound Room 212 → c_path connection. Replaces the former 60-second descent plus 30-second exit assumption; not an additional cost. Distance and geometry are unknown. No reverse duration is inferred.',source_ref='conversation-room212-outbound-90s')


def access_specs(checks):
    return [dict(id=id,label=label,coord=next(x for x in checks if x['origin']=='library' and x['destination']==dest)['snapped'][1],source_file=next(x for x in checks if x['origin']=='library' and x['destination']==dest)['source_file'])
            for id,label,dest in [('campus_cams_access','Campus CAMS · mapped outdoor access reference','cams_platform'),('campus_cams2_access','Campus CAMS2 · mapped outdoor access reference','cams2_platform')]]


def apply_access(data,checks,xmls,length):
    data=deepcopy(data);ns={n['id']:n for n in data['nodes']}
    data['edges']=[e for e in data['edges'] if not (e['quality']=='unverified' and (e['seconds'] in (45,300)) and ('campus_road' in (e['origin'],e['destination']) or e['origin'].startswith('bus:ACR') or e['destination'].startswith('bus:ACR')))]
    def point(id,label,coord,source_ref,source='osm',**extra):
        if id not in ns:
            n=dict(id=id,label=label,coord=coord,kind='access',selectable=True,meeting_allowed=False,source=source,source_ref=source_ref,floor=None,batch='practical-access-v1',evidence='Source-supported pedestrian access reference, not a surveyed doorway-to-platform route.',**extra)
            data['nodes'].append(n);ns[id]=n
        return ns[id]
    def raw_point(city,raw,id,label,**extra):
        n=next(n for n in xmls[city].findall('node') if n.get('id')==raw)
        return point(id,label,[float(n.get('lat')),float(n.get('lon'))],'node/'+raw,**extra)
    def residual(a,b,label,station=False):
        separation=length([ns[a]['coord'],ns[b]['coord']])
        seconds=60
        data['edges'].append(dict(id='access:'+a+'__'+b,origin=a,destination=b,seconds=seconds,metres=None,mode='walk',geometry=None,quality='unverified',source='scenario',batch='practical-access-v1',cost_component='residual_access',
                                 description='Unverified access estimate: '+label+'. No doorway/crossing geometry is established.',
                                 evidence=POLICY['basis'],shared_access_allowance=True,allowance_basis=dict(policy='shared-transfer-v2',endpoint_separation=round(separation,3),transfer_seconds=60)))
    def pair(a,b,label,station=False):
        residual(a,b,label,station);residual(b,a,label+' (reverse direction assumed separately)',station)
    for access,platform in [('campus_cams_access','bus:CAMS'),('campus_cams2_access','bus:CAMS2')]:
        pair(access,platform,'between the mapped outdoor access reference and '+ns[platform]['label']+' passenger platform')
    # The restaurant coordinate remains a building reference, never a fabricated door.
    venue=ns['restaurant_path'];venue.update(label='CROUS restaurant · estimated entrance access',access_status='estimated',evidence=venue['evidence']+' A separately enabled residual allowance connects the mapped western courtyard approach to the venue reference; the actual entrance remains unconfirmed.')
    ns['restaurant_courtyard']['selectable']=True
    pair('restaurant_courtyard','restaurant_path','cross the remaining courtyard and reach the CROUS restaurant; actual entrance and permissions need confirmation')
    raw_point('montbeliard','10785351948','mont_station_access','Montbéliard station · public sidewalk access (not boarding point)')
    raw_point('montbeliard','12715682791','acropole_crossing','Acropole · mapped platform-walkway/crossing junction')
    mont=next(n['id'] for n in data['nodes'] if n['label']=='Montbéliard station')
    pair('mont_station_access',mont,'station entry and access from the public sidewalk to the GTFS rail boarding reference',True)
    # Native service geometries begin/end on explicitly inspected surface references.
    for quai,key in [('bus:ACR3','acr3_platform'),('bus:ACR6','acr6_platform')]:
        outgoing=next(c for c in checks if c['origin']==key and c['destination']=='mont_access')
        id=quai.replace('bus:','').lower()+'_walk_access'
        point(id,ns[quai]['label']+' · outdoor walking reference',outgoing['snapped'][0],outgoing['source_file'],'walking-service',reference_type='service_pedestrian_endpoint')
        pair(quai,id,'between '+ns[quai]['label']+' passenger platform and its outdoor pedestrian route')
        for a,b,origin,dest in [(id,'mont_station_access',key,'mont_access'),('mont_station_access',id,'mont_access',key)]:
            c=next(c for c in checks if c['origin']==origin and c['destination']==dest)
            if max(length([ns[a]['coord'],c['geometry'][0]]),length([ns[b]['coord'],c['geometry'][-1]]))>.15:raise ValueError('Station outdoor route endpoint mismatch')
            indices=[i for i,p in enumerate(c['geometry']) if length([p,ns['acropole_crossing']['coord']])<=.15]
            if len(indices)!=1:raise ValueError('Shared Acropole crossing is not identifiable in service geometry')
            cut=indices[0]
            outdoor(a,'acropole_crossing',c,data,ns,length,(0,cut))
            outdoor('acropole_crossing',b,c,data,ns,length,(cut,len(c['geometry'])-1))
    # X uses different physical platforms by direction; retain original GTFS references.
    x=ns['bus:GDBE'];x['gtfs_coord']=x.get('gtfs_coord',x['coord']);x.update(coord=[47.6336987,6.8539157],label='Belfort · X towards Acropole (departure platform)',physical_source_ref='node/13830654548',evidence='Official GTFS stop GDBE retained in gtfs_coord; X departure platform is OSM node 13830654548 (relation 12838704). Arrival uses a separate physical node. Platform-to-street access is an explicit estimate.')
    arrival=raw_point('belfort','13830654547','bus:GDBE:arrival','Belfort · X from Acropole (arrival platform)');arrival.update(kind='bus_stop',selectable=True,gtfs_stop_id='GDBE',evidence='OSM X arrival platform, relation 12838703. Official stop remains GDBE; outgoing X trips use the distinct departure platform.')
    for trip in data['trips']:
        original=trip.get('gtfs_destination',trip['destination'])
        if original=='bus:GDBE':trip['gtfs_destination']=original;trip['destination']='bus:GDBE:arrival'
    raw_point('belfort','2711332076','belfort_arrival_street','Belfort X arrival · surface sidewalk/crossing reference')
    raw_point('belfort','994886642','belfort_departure_street','Belfort X departure · surface sidewalk reference')
    raw_point('belfort','2711332258','belfort_station_access','Belfort-Ville · public surface access reference')
    raw_point('belfort','6150526009','belfort_entrance','Belfort-Ville · mapped main entrance')
    pair('bus:GDBE:arrival','belfort_arrival_street','between the X arrival platform and the public surface walking reference')
    pair('bus:GDBE','belfort_departure_street','between the X departure platform and the public surface walking reference')
    pair('belfort_station_access','belfort_entrance','between the public surface access reference and the mapped main station entrance')
    belf=next(n['id'] for n in data['nodes'] if n['label']=='Belfort-Ville station')
    pair('belfort_entrance',belf,'indoor station access from the mapped main entrance to the GTFS rail boarding reference',True)
    for c in checks:
        if c['origin'].startswith('belfort_') and c['destination'].startswith('belfort_'):
            a='belfort_station_access' if c['origin']=='belfort_access' else c['origin'];b='belfort_station_access' if c['destination']=='belfort_access' else c['destination']
            outdoor(a,b,c,data,ns,length)
    for e in data['edges']:
        e.setdefault('cost_component','outdoor_walk' if e['quality']=='derived' else 'indoor_or_exit_access')
    # Replace both old outbound legs, not their reverse counterparts.
    data['edges']=[e for e in data['edges'] if (e['origin'],e['destination']) not in {('room212','c_ground'),('c_ground','c_path'),('room212','c_path')}]
    data['edges'].append(room_outbound_estimate())
    ns['room212']['evidence']='User reports Room 212 as a top-floor classroom. Coordinate is inherited from the Building C footprint, not a room-door position. Current explicit user planning estimate: 90 seconds for the complete outbound Room 212 → existing c_path connection, replacing the former 60+30 seconds. Distance/geometry unknown. Reverse retains earlier separate estimates; no reverse duration is inferred.'
    for n in data['nodes']:
        if n['id'] in ('bus:CAMS','bus:CAMS2','bus:ACR3','bus:ACR6'):
            n['evidence']+=' Supported outdoor routing and separately enabled residual access are now modelled; residual access is not confirmed.'
    data['access_model']=dict(version='practical-access-v1',policy=POLICY,comparisons=checks,old_blanket_allowances_removed=True,
                              room212_outbound=dict(seconds=90,origin='room212',destination='c_path',basis='Explicit user-provided complete outbound planning estimate; replaces the old 60+30 s legs. Reverse costs unchanged.',distance=None,geometry=None,requires_estimates=True),
                              gaps=['Room 212 → c_path: user planning estimate 90 s; distance/geometry unknown. Reverse retains earlier estimates; no further indoor investigation required for this stage.','Campus passenger-platform interfaces/crossings (policy estimate)','Acropole platform-to-route interface and Montbéliard station boarding access (policy estimates)','Belfort X platform interfaces, surface-to-main-entrance and indoor boarding access (policy estimates)','CROUS final courtyard/entrance route and permission (policy estimate)'],
                              note='Supported outdoor legs remain available with estimates disabled; only journeys needing a residual interface require opt-in. Boarding margins are not part of access edges.')
    data['missing']=data['access_model']['gaps']+['Rail geometry/distances and real-time disruptions unavailable; meeting suitability/opening conditions require confirmation']
    # Public choices refer to these existing physical points, never rail stop
    # coordinates masquerading as entrances. Technical references remain routable.
    public={'belfort_entrance':'Belfort-Ville station — main entrance','mont_station_access':'Montbéliard station — public access',
            'bus:ACR3':'Acropole — Quai 3','bus:ACR6':'Acropole — Quai 6','bus:CAMS':'Campus bus stop — towards Montbéliard',
            'bus:CAMS2':'Campus bus stop — from Montbéliard','c_path':'Building C — outside','room212':'Room 212',
            'library_path':'Campus library — outside','memo_path':'MéMO — outside','parking_path':'Campus parking','restaurant_path':'CROUS restaurant'}
    meetings={'belfort_entrance','mont_station_access','c_path','room212','library_path','memo_path','parking_path','restaurant_path'}
    for n in data['nodes']:
        n['selectable']=n['id'] in public;n['meeting_allowed']=n['id'] in meetings
        if n['id'] in public:n['public_label']=public[n['id']]
    data['access_model']['version']='shared-transfer-v2'
    data['access_model']['note']='Modelled access is enabled for new plans. Source-only mode excludes uncertain connections. Residual edges declare a shared 60-second allowance; the matrix uses two accounting states to charge it once per walking transfer. A subsequent boarding margin uses only the amount exceeding that shared allowance. Room 212 and unchanged reverse indoor durations are separate travel estimates.'
    data['mobility_revision']='2026-11-28-cleanup-90s-shared-access'
    for source in data['sources']:
        if source['id']=='walking-service':source['supports']='Offline pedestrian direct outdoor sections and cross-checks, with explicit requested/snapped endpoints. Runtime walking time uses geometry / 1.3 m/s; raw provider time is a separate estimate. No external matrix or meeting solution.'
        if source['id']=='user':source.update(reviewed='2026-11-28',supports='Room 212 top-floor identity and earlier approximate ascent description. Latest explicit planning estimate: COMPLETE outbound Room 212 → c_path = 90 seconds, replacing the old combined indoor/exit assumption. Distance/geometry unknown; no reverse duration supplied or inferred.')
    return data


def outdoor(a,b,c,data,ns,length,shape_range=None):
    lo,hi=shape_range or (0,len(c['geometry'])-1)
    geo=deepcopy(c['geometry'][lo:hi+1])
    if c['service_metres']<=0 or length(geo)<=.01:raise ValueError('Zero-length service result cannot establish an outdoor section')
    if max(length([ns[a]['coord'],geo[0]]),length([ns[b]['coord'],geo[-1]]))>.15:raise ValueError('Unrepresented endpoint gap in outdoor section')
    # Millimetre/coordinate rounding is normalized to the identified source endpoints.
    geo[0]=ns[a]['coord'];geo[-1]=ns[b]['coord'];distance=length(geo)
    instructions=[]
    for m in c['maneuvers']:
        if m['type'] in (4,5,6) or not lo<=m['begin_shape_index']<hi:continue
        instruction=m['instruction']
        if lo>0 and m['begin_shape_index']==lo:
            # A turn at a joined corridor depends on the incoming approach.
            # Keep internal turns, but make the first instruction approach-neutral.
            instruction=instruction.replace('Turn right onto','Continue onto').replace('Turn left onto','Continue onto')
        instructions.append(instruction)
    if not instructions or not any(m['begin_shape_index']==lo for m in c['maneuvers'] if m['type'] not in (4,5,6)):instructions.insert(0,'Continue along the mapped pedestrian route.')
    # Parallel source corridors retain distinct IDs/evidence even with shared ends.
    data['edges'].append(dict(id='outdoor:'+a+'__'+b+':'+c['origin']+'-'+c['destination'],origin=a,destination=b,seconds=round(distance/1.3,3),metres=round(distance,3),mode='walk',geometry=geo,quality='derived',source='walking-service',batch='practical-access-v1',cost_component='outdoor_walk',
                             description='Outdoor pedestrian section from '+ns[a]['label']+' to '+ns[b]['label']+'. '+' '.join(instructions)+' Remaining entrance/platform access, if needed, is a separate estimated step.',
                             evidence='FOSSGIS Valhalla '+c['profile']+'; '+c['collected']+'; '+c['source_file']+'. Distance sums the returned outdoor geometry; time = metres / 1.3 m/s, not measured. Endpoints normalized only within 0.15 m coordinate precision.',service_seconds=c['service_seconds'],source_file=c['source_file'],shape_range=[lo,hi]))
