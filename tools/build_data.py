"""Rebuild the compact project data from local OpenStreetMap XML and official GTFS ZIPs.
Usage: python tools/build_data.py --osm ../osm-campus.osm --bus ../evolity.zip --rail ../sncf.zip
Checked OSM topology is reduced using weighted routes and the repeated X/Y/Z closure.
Offline review snapshots and pedestrian-service comparisons are required via --review-dir.
"""
import argparse,csv,io,json,math,zipfile,xml.etree.ElementTree as ET,sys
from collections import defaultdict,Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
URL_BUS='https://static.data.gouv.fr/resources/evolity-horaires-theoriques-de-transport-public/20260709-133238/2026-07-13-au-2027-06-11-gtfs-mpm-rs-v2.zip'
URL_RAIL='https://eu.ftp.opendatasoft.com/sncf/plandata/Export_OpenData_SNCF_GTFS_NewTripId.zip'
def length(points):
 def segment(a,b):
  x,y=map(math.radians,a);u,v=map(math.radians,b)
  h=math.sin((u-x)/2)**2+math.cos(x)*math.cos(u)*math.sin((v-y)/2)**2
  return 6371000*2*math.asin(min(1,math.sqrt(h)))
 return sum(segment(a,b) for a,b in zip(points,points[1:]))
def readzip(path):
 z=zipfile.ZipFile(path)
 def rows(name):
  return list(csv.DictReader(io.TextIOWrapper(z.open(name),encoding='utf-8-sig'))) if name in z.namelist() else []
 return rows

def build(osm,bus,rail,review_dir=None):
 xml=ET.parse(osm).getroot()
 def tags(x):return {t.attrib['k']:t.attrib['v'] for t in x.findall('tag')}
 coords={n.attrib['id']:[float(n.attrib['lat']),float(n.attrib['lon'])] for n in xml.findall('node')}
 # Stable source vertices preserve saved origin IDs; no nearest-building inference.
 outlines=[]
 for w in xml.findall('way'):
  t=tags(w);ids=[n.attrib['ref'] for n in w.findall('nd')]
  if t.get('building') and ids and all(i in coords for i in ids):
   outlines.append({'type':'Feature','properties':{'name':t.get('name',''),'osm_way':w.attrib['id']},'geometry':{'type':'Polygon','coordinates':[[list(reversed(coords[i])) for i in ids]]}})
 center=[47.4951869,6.80466177]
 refs=[('memo_path','MéMO · nearby mapped path','12195084374'),('osm_12195451404','Mapped campus junction 1404','12195451404'),('c_path','Building C · nearby mapped path','12195451407'),('osm_12195451411','Mapped campus junction 1411','12195451411'),('library_path','Library · nearby mapped path','12346049936'),('parking_path','Campus parking · mapped access area','3086006397'),('restaurant_path','CROUS restaurant · building (access unresolved)','8744120719')]
 nodes=[dict(id=i,label=label,coord=coords[raw],kind='junction' if i.startswith('osm_') else 'place',selectable=not i.startswith('osm_'),meeting_allowed=not i.startswith('osm_'),source='osm',source_ref='node/'+raw,floor=None,evidence='Stable source reference; checked correction applied below.') for i,label,raw in refs]
 edges=[]
 alltrips=[];services={};shapes={}
 def extract(path,mode):
  read=readzip(path);stops={s['stop_id']:s for s in read('stops.txt')};routes={r['route_id']:r for r in read('routes.txt')};trips={t['trip_id']:t for t in read('trips.txt')}
  if mode=='bus':
   relevant={i for i,s in stops.items() if s['stop_name']=='CAMPUS' or 'ACROPOLE' in s['stop_name'] or s['stop_name']=='GARE DE BELFORT'}
   accepted={i for i,r in routes.items() if r['route_short_name'] in ('T1','T2','X')}
   relevant_trips={i:t for i,t in trips.items() if t['route_id'] in accepted}
  else:
   relevant={i for i,s in stops.items() if s['stop_name'] in ('Montbéliard','Belfort-Ville') and i.startswith('StopPoint:OCETrain')}
   relevant_trips={i:t for i,t in trips.items() if routes[t['route_id']].get('route_type')=='2'}
  times=defaultdict(list)
  for st in read('stop_times.txt'):
   if st['trip_id'] in relevant_trips and st['stop_id'] in relevant:times[st['trip_id']].append(st)
  usedstops=set();usedservices=set();usedshapes=set()
  for tid,ts in times.items():
   ts.sort(key=lambda r:int(r['stop_sequence']))
   if len(ts)<2:continue
   t=relevant_trips[tid];r=routes[t['route_id']]
   # Only campus↔Acropole and Acropole↔Belfort bus corridors, and the two named train stations.
   for a,b in zip(ts,ts[1:]):
    an,bn=stops[a['stop_id']]['stop_name'],stops[b['stop_id']]['stop_name']
    if mode=='bus' and not (('CAMPUS' in (an,bn) and ('ACROPOLE' in an or 'ACROPOLE' in bn)) or ('GARE DE BELFORT' in (an,bn) and ('ACROPOLE' in an or 'ACROPOLE' in bn))):continue
    if mode=='train' and an==bn:continue
    if a.get('pickup_type')=='1' or b.get('drop_off_type')=='1':continue
    depart=a['departure_time'];arrive=b['arrival_time']
    if not depart or not arrive:continue
    sid=mode+':'+t['service_id'];usedservices.add(t['service_id']);usedstops|={a['stop_id'],b['stop_id']}
    shape=t.get('shape_id');usedshapes.add(shape)
    alltrips.append(dict(id=mode+':'+tid+':'+a['stop_sequence'],origin=mode+':'+a['stop_id'],destination=mode+':'+b['stop_id'],departure=depart,arrival=arrive,service=sid,mode=mode,line=(r.get('route_short_name') or 'TER')[:60],headsign=t.get('trip_headsign',''),quality='sourced',source='evolity' if mode=='bus' else 'sncf',geometry=None,metres=None,shape_id=(mode+':'+shape) if shape else None))
  for id in sorted(usedstops):
   s=stops[id]
   nodes.append(dict(id=mode+':'+id,label=('Belfort-Ville station' if s['stop_name']=='Belfort-Ville' else 'Montbéliard station' if s['stop_name']=='Montbéliard' else s['stop_name'].title()),coord=[float(s['stop_lat']),float(s['stop_lon'])],kind='station' if mode=='train' else 'bus_stop',selectable=True,meeting_allowed=(mode=='train'),source='sncf' if mode=='train' else 'evolity',source_ref=id,evidence='Official GTFS stop coordinate; a stop/platform reference, NOT a surveyed station doorway.',floor=None))
  for s in read('calendar.txt'):
   if s['service_id'] in usedservices:services[mode+':'+s['service_id']]={'calendar':s,'exceptions':{}}
  for x in read('calendar_dates.txt'):
   if x['service_id'] in usedservices:services.setdefault(mode+':'+x['service_id'],{'calendar':None,'exceptions':{}})['exceptions'][x['date']]=int(x['exception_type'])
  if mode=='bus':
   shape_rows=defaultdict(list)
   for s in read('shapes.txt'):
    if s['shape_id'] in usedshapes:shape_rows[s['shape_id']].append(s)
   for id,rows in shape_rows.items():
    rows.sort(key=lambda r:int(r['shape_pt_sequence']));shapes[mode+':'+id]=[[float(p['shape_pt_lat']),float(p['shape_pt_lon'])] for p in rows]
 extract(bus,'bus');extract(rail,'train')
 for n in nodes:
  if n['id']=='bus:CAMS':n['label']='Campus · towards Acropole (CAMS)'
  elif n['id']=='bus:CAMS2':n['label']='Campus · from Acropole (CAMS2)'
  elif n['id']=='bus:GDBE':n['label']='Belfort · bus X stop'
 coord={n['id']:n['coord'] for n in nodes}
 for trip in alltrips:
  shape=shapes.get(trip.pop('shape_id',None))
  if shape:
   i=min(range(len(shape)),key=lambda k:length([shape[k],coord[trip['origin']]]));j=min(range(len(shape)),key=lambda k:length([shape[k],coord[trip['destination']]]))
   if i<j:trip['geometry']=shape[i:j+1];trip['metres']=round(length(trip['geometry']),1)
 # User confirmed only the floor and approximate ascent. Position is inherited from building footprint, not a room GPS location.
 nodes+= [dict(id='room212',label='Building C · Room 212 · floor 2',coord=center,kind='room',selectable=True,meeting_allowed=True,source='user',source_ref='conversation-2026-10-24',evidence='User reports Room 212 on second floor; about 1 minute from ground floor upstairs. No room door coordinates or descent measurement.',floor=2),dict(id='c_ground',label='Building C · ground floor / exit pending',coord=None,kind='transition',selectable=False,meeting_allowed=False,source='user',evidence='Ground-floor-to-stair connection reported by user; exact public exit and outdoor link remain unknown.',floor=0)]
 edges.append(dict(id='ground_to_212',origin='c_ground',destination='room212',seconds=60,metres=None,mode='walk',description='From the Building C ground floor, take the stairs up to Room 212 on floor 2. User estimate: about 1 minute; corridor details unconfirmed.',geometry=None,quality='user_estimate',source='user',evidence='Approximate ascent time supplied by user; distance unknown.'))
 # Simulation connectors are explicit opt-in, never represented as surveyed campus facts.
 def connector(a,b,seconds,description,source='scenario'):
  edges.append(dict(id=a+'__'+b,origin=a,destination=b,seconds=seconds,metres=None,mode='walk',description='Unverified access estimate: '+description,geometry=None,quality='unverified',source=source,evidence='Scenario assumption only. Must be confirmed on site; no measured distance.'))
 from tools.practical_access import room_outbound_estimate
 edges.append(room_outbound_estimate())
 connector('c_path','c_ground',30,'leave the nearby mapped path and enter Building C at ground floor; exact entrance unconfirmed.')
 # Approximate platform access and station transfers are separately stated assumptions; no straight-line geometry is drawn.
 for n in nodes[:]:
  if n['id'].startswith('bus:CAM'):
   a='campus_road';connector(a,n['id'],45,'reach '+n['label']+' platform; side/crossing/access need confirmation.');connector(n['id'],a,45,'leave '+n['label']+' platform for the mapped campus path; side/crossing need confirmation.')
 for n in nodes[:]:
  if n['id'].startswith('bus:ACR'):
   railid=next(n['id'] for n in nodes if n['id'].startswith('train:') and n['label']=='Montbéliard station')
   connector(n['id'],railid,300,'transfer from '+n['label']+' to Montbéliard train stop, including station access. Five minutes is an unverified planning allowance.')
   connector(railid,n['id'],300,'leave Montbéliard train stop for '+n['label']+'. Five minutes is an unverified planning allowance.')
 all_dates=[d for s in services.values() for d in s['exceptions']]
 sources=[dict(id='osm',title='OpenStreetMap contributors',url='https://www.openstreetmap.org/copyright',download='https://www.openstreetmap.org/api/0.6/map?bbox=6.799,47.492,6.808,47.498',reviewed='2026-10-24',licence='ODbL 1.0',supports='Building footprints and explicitly mapped connected campus paths. Derived lengths/time, not surveyed access.'),dict(id='evolity',title='évolitY official GTFS',url='https://transport.data.gouv.fr/resources/81944',download=URL_BUS,reviewed='2026-10-24',licence='ODbL',supports='Named bus stops, coordinates, trip stop times, service calendar/exceptions and route shapes; no live delays.'),dict(id='sncf',title='SNCF official timetable GTFS',url='https://transport.data.gouv.fr/datasets/horaires-sncf',download=URL_RAIL,reviewed='2026-10-24',licence='ODbL and publisher conditions',supports='Belfort-Ville–Montbéliard train stop coordinates, scheduled trips and service dates. Rail distance and track shape absent in this extract.'),dict(id='user',title='User’s Building C description',url=None,reviewed='2026-10-24',supports='Room 212, second floor, stairs from ground floor, approximate one-minute ascent. Not a measured descent or outside journey.'),dict(id='scenario',title='Explicit access assumptions',url=None,reviewed='2026-10-24',supports='Opt-in unverified access links for demonstrating a complete journey. These are NOT sourced physical connections or measurements.')]
 data=dict(version=2,title='Campus Meet · Montbéliard ↔ Belfort',nodes=nodes,edges=edges,trips=alltrips,services=services,sources=sources,walking_speed=1.3,default_date='2026-10-26',missing=['Building C public exit position and outdoor link','Room 212 descent/corridor details and walking distances','Campus platform side/crossings and walking access','Acropole-to-train-stop physical access and durations','Train path geometry and travel distance','Waiting/access suitability and opening conditions; manual progress only'])
 from tools.correct_mobility import correct_inventory
 data=correct_inventory(data,review_dir or ROOT/'output/review/sources')
 (ROOT/'data/network.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
 (ROOT/'static/assets/buildings.geojson').write_text(json.dumps({'type':'FeatureCollection','features':outlines},ensure_ascii=False),encoding='utf-8')
 print('Nodes',len(data['nodes']),'walk edges',len(data['edges']),'scheduled corridor trips',len(alltrips),'services',len(services))
 print('Trip modes',Counter(t['mode'] for t in alltrips))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--osm',required=True);p.add_argument('--bus',required=True);p.add_argument('--rail',required=True);p.add_argument('--review-dir',type=Path,default=ROOT/'output/review/sources');a=p.parse_args();build(a.osm,a.bus,a.rail,a.review_dir)
