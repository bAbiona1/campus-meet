import copy,gc,json,math,os,random,shutil,sys,tempfile,threading,unittest,uuid
from datetime import datetime,date
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from zoneinfo import ZoneInfo
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from solver import closure,solve,instantiate,active,progress,safe_json,coordinated_departure
from store import initialize,load,import_data,connect
from server import handler

def edge(a,b,t,d=1):return dict(id=a+'-'+b,origin=a,destination=b,seconds=t,metres=d,description=a+' → '+b,mode='walk',quality='measured',source='test',evidence='test',geometry=None)
def physical(*ids):return [dict(id=id,label=id,meeting_allowed=True) for id in ids]
def network(ids,edges,trips=None,services=None):return dict(nodes=physical(*ids),edges=edges,trips=trips or [],services=services or {})
def person(id,start,departure=1000,until=10000,modes=None):return dict(name=id,start=start,departure=departure,until=until,modes=modes or ['walk','bus','train'])
def stamp(day='2026-10-26',clock='09:00:00'):return datetime.fromisoformat(day+'T'+clock).replace(tzinfo=ZoneInfo('Europe/Paris')).timestamp()
def ride(id,a,b,dep,arr,mode='bus'):return dict(id=id,origin=a,destination=b,departure=dep,arrival=arr,mode=mode,line=id,service='s',quality='sourced',source='test',geometry=None,metres=None)
SERVICE={'s':{'calendar':None,'exceptions':{'20261026':1}}}

class ClosureTests(unittest.TestCase):
 def test_repeated_xyz_identity_initial_unreachable(self):
  c=closure(physical('A','B','C','D'),[edge('A','D',1),edge('D','C',1),edge('C','B',1)])
  self.assertEqual(c['initial'][0][0]['time'],0);self.assertTrue(math.isinf(c['initial'][0][1]['time']));self.assertGreater(c['updates'][1],0);self.assertEqual(c['updates'][-1],0)
  self.assertEqual(c['completed'][0][1]['edges'],['A-D','D-C','C-B']);self.assertIsNone(safe_json(c)['initial'][0][1]['time'])
 def test_fastest_route_distance_and_text(self):
  c=closure(physical('A','B','C'),[edge('A','C',10,1),edge('A','B',2,50),edge('B','C',2,50)])
  self.assertEqual(c['completed'][0][2]['distance'],100);self.assertEqual(c['completed'][0][2]['description'],'A → B\nB → C')
 def test_zero_time_events_and_unknown_distance(self):
  c=closure(physical('A','B','C'),[edge('A','B',0,0),edge('B','C',4,None)])
  self.assertEqual(c['completed'][0][2]['time'],4);self.assertIsNone(c['completed'][0][2]['distance'])
 def test_directed_asymmetry(self):
  c=closure(physical('A','B','C'),[edge('A','B',2),edge('B','A',9)])
  self.assertEqual(c['completed'][1][0]['time'],9);self.assertTrue(math.isinf(c['completed'][0][2]['time']))
 def test_invalid_arcs_and_size(self):
  for t in (-1,True,float('inf'),float('nan')):
   with self.subTest(t=t),self.assertRaises(ValueError):closure(physical('A','B'),[edge('A','B',t)])
  with self.assertRaises(ValueError):closure(physical('A'),[edge('A','A',1)])
  with self.assertRaises(ValueError):closure(physical(*map(str,range(181))),[])
 def test_35_graphs_independent_exhaustive_oracle(self):
  rng=random.Random(907)
  for _ in range(35):
   ids=list('ABCDE');es=[edge(a,b,rng.randrange(1,20),rng.randrange(1,50)) for a in ids for b in ids if a!=b and rng.random()<.35];c=closure(physical(*ids),es);byid={e['id']:e for e in es}
   def best(a,b,visited):
    if a==b:return 0
    return min((e['seconds']+best(e['destination'],b,visited|{e['destination']}) for e in es if e['origin']==a and e['destination'] not in visited),default=math.inf)
   for i,a in enumerate(ids):
    for j,b in enumerate(ids):
     p=c['completed'][i][j];self.assertEqual(p['time'],best(a,b,{a}))
     if math.isfinite(p['time']):self.assertEqual(p['distance'],sum(byid[e]['metres'] for e in p['edges']))

class MeetingTests(unittest.TestCase):
 def test_minimax_not_sum(self):
  n=network('ABMN',[edge('A','M',1),edge('B','M',10),edge('A','N',6),edge('B','N',6)])
  self.assertEqual(solve(n,dict(participants=[person('a','A'),person('b','B')],objective='minimax'))['destination'],'N')
 def test_already_together_identity(self):
  r=solve(network('AB',[edge('A','B',5),edge('B','A',5)]),dict(participants=[person('a','A'),person('b','A')]))
  self.assertEqual(r['destination'],'A');self.assertEqual(r['max_time'],0);self.assertEqual(r['routes'][0]['steps'],[])
 def test_ties_and_exact_window_boundary(self):
  n=network('ABMN',[edge('A','M',2),edge('A','N',2),edge('B','M',2),edge('B','N',2)])
  req=dict(participants=[person('a','A',1000,1062),person('b','B',1000,1062)],duration=60)
  r=solve(n,req);self.assertEqual(r['ties'],['M','N']);self.assertEqual(r['latest_start'],1002);self.assertFalse(solve(n,{**req,'duration':61})['feasible'])
 def test_earliest_with_unequal_departures(self):
  t=stamp();n=network('ABMN',[edge('A','M',600),edge('B','M',600),edge('A','N',1200),edge('B','N',60)])
  req=dict(participants=[person('Alice','A',t,t+3600,['walk']),person('Bob','B',t+1200,t+3600,['walk'])],candidates=['M','N'],horizon_hours=1,duration=600)
  default=solve(n,req);explicit=solve(n,{**req,'objective':'earliest'});minimax=solve(n,{**req,'objective':'minimax'})
  self.assertEqual(default,explicit);self.assertEqual(default['objective'],'earliest');self.assertEqual(default['destination'],'N')
  self.assertEqual(default['window_start'],t+1260);self.assertEqual([r['time'] for r in default['routes']],[1200,60])
  self.assertEqual(minimax['destination'],'M');self.assertEqual(minimax['window_start'],t+1800)
  self.assertEqual([r['time'] for r in minimax['routes']],[600,600])
 def test_earliest_ties_keep_destination_id_rule(self):
  t=stamp();n=network('ABMN',[edge('A','M',1500),edge('B','M',60),edge('A','N',600),edge('B','N',300)])
  req=dict(participants=[person('Alice','A',t,t+3600,['walk']),person('Bob','B',t+1200,t+3600,['walk'])],candidates=['M','N'])
  r=solve(n,req);self.assertEqual(r['window_start'],t+1500);self.assertEqual(r['ties'],['M','N']);self.assertEqual(r['destination'],'M')
  self.assertEqual(solve(n,{**req,'objective':'minimax'})['destination'],'N')
 def test_walk_bus_wait_train_connection(self):
  n=network('ABCD',[edge('A','B',120)],[ride('bus','B','C','09:05:00','09:10:00'),ride('train','C','D','09:12:00','09:20:00','train')],SERVICE)
  r=solve(n,dict(participants=[person('p','A',stamp(),stamp()+7200)],candidates=['D'],boarding={'bus':60,'train':120}))
  self.assertTrue(r['feasible']);self.assertEqual(r['routes'][0]['time'],1200);self.assertEqual([s['mode'] for s in r['routes'][0]['steps']],['walk','wait','bus','wait','train']);self.assertEqual(r['routes'][0]['steps'][1]['seconds'],180)
 def test_missed_connection_uses_next_train(self):
  n=network('ABCD',[edge('C','D',120)],[ride('bus','A','C','09:01:00','09:10:00'),ride('early','D','B','09:11:00','09:20:00','train'),ride('later','D','B','09:15:00','09:25:00','train')],SERVICE)
  r=solve(n,dict(participants=[person('p','A',stamp(),stamp()+7200)],candidates=['B'],boarding={'bus':60,'train':120}))
  self.assertEqual(r['routes'][0]['arrival'],stamp(clock='09:25:00'));self.assertEqual(r['routes'][0]['steps'][-1]['line'],'later')
 def test_per_person_allowed_modes(self):
  n=network('AB',[],[ride('train','A','B','09:05:00','09:15:00','train')],SERVICE);req=dict(participants=[person('p','A',stamp(),stamp()+7200,['walk','bus'])],candidates=['B'])
  self.assertFalse(solve(n,req)['feasible']);req['participants'][0]['modes'].append('train');self.assertTrue(solve(n,req)['feasible'])
 def test_calendar_exception_and_no_date_substitution(self):
  s={'calendar':dict(start_date='20261001',end_date='20261031',monday='1',tuesday='0',wednesday='0',thursday='0',friday='0',saturday='0',sunday='0'),'exceptions':{'20261026':2}}
  self.assertFalse(active(s,date(2026,10,26)));self.assertTrue(active(s,date(2026,10,19)))
  n=network('AB',[],[ride('r','A','B','09:05:00','09:20:00')],SERVICE);self.assertEqual(instantiate(n,stamp('2026-10-27'),stamp('2026-10-27')+7200,['bus']),[])
 def test_overnight_gtfs_24_hour_times(self):
  n=network('AB',[],[ride('r','A','B','24:05:00','24:15:00')],SERVICE);rs=instantiate(n,stamp('2026-10-27','00:00:00'),stamp('2026-10-27','01:00:00'),['bus'])
  self.assertEqual(len(rs),1);self.assertEqual(rs[0]['arrival_epoch'],stamp('2026-10-27','00:15:00'))
 def test_invalid_requests(self):
  n=network('AB',[])
  for req in [dict(participants=[]),dict(participants=[person('p','bad')]),dict(participants=[person('p','A')],allow_unverified='yes'),dict(participants=[person('p','A')],horizon_hours=8),dict(participants=[person('p','A',True)])]:
   with self.subTest(req=req),self.assertRaises(ValueError):solve(n,req)
 def test_unverified_links_require_opt_in(self):
  e=edge('A','B',60);e['quality']='unverified';n=network('AB',[e]);req=dict(participants=[person('p','A')],candidates=['B'])
  self.assertFalse(solve(n,{**req,'allow_unverified':False})['feasible']);self.assertTrue(solve(n,{**req,'allow_unverified':True})['feasible'])

class JourneyHorizonTests(unittest.TestCase):
 def multimodal(self,final_walk):
  return network('ABCDEF',[edge('A','B',120),edge('C','D',120),edge('E','F',final_walk)],
                 [ride('bus','B','C','09:05:00','09:10:00'),ride('train','D','E','09:15:00','09:20:00','train')],SERVICE)
 def test_40_minute_walk_requires_larger_horizon(self):
  n=network('AB',[edge('A','B',2400)]);req=dict(participants=[person('Walker','A')],candidates=['B'],horizon_hours=.5)
  self.assertFalse(solve(n,req)['feasible'])
  r=solve(n,{**req,'horizon_hours':1})
  self.assertTrue(r['feasible']);self.assertEqual(r['routes'][0]['time'],2400)
  self.assertEqual([s['description'] for s in r['routes'][0]['steps']],['A → B'])
 def test_walk_wait_bus_transfer_train_final_walk_share_one_limit(self):
  t=stamp();req=dict(participants=[person('Traveller','A',t,t+10800)],candidates=['F'],horizon_hours=.5)
  self.assertFalse(solve(self.multimodal(1200),req)['feasible'])
  r=solve(self.multimodal(1200),{**req,'horizon_hours':1})
  self.assertTrue(r['feasible']);route=r['routes'][0]
  self.assertEqual(route['time'],2400);self.assertEqual(route['arrival'],t+2400)
  self.assertEqual([s['mode'] for s in route['steps']],['walk','wait','bus','walk','wait','train','walk'])
  self.assertEqual(sum(s['seconds'] for s in route['steps']),route['time'])
 def test_walking_arrival_at_horizon_is_inclusive(self):
  req=dict(participants=[person('Walker','A')],candidates=['B'],horizon_hours=.5)
  r=solve(network('AB',[edge('A','B',1800)]),req)
  self.assertTrue(r['feasible']);self.assertEqual(r['routes'][0]['arrival'],2800)
  self.assertFalse(solve(network('AB',[edge('A','B',1801)]),req)['feasible'])
 def test_multimodal_arrival_at_horizon_is_inclusive(self):
  t=stamp();req=dict(participants=[person('Traveller','A',t,t+10800)],candidates=['F'],horizon_hours=.5)
  r=solve(self.multimodal(600),req)
  self.assertTrue(r['feasible']);self.assertEqual(r['routes'][0]['arrival'],t+1800)
  self.assertFalse(solve(self.multimodal(601),req)['feasible'])
 def test_availability_end_can_be_the_earlier_inclusive_limit(self):
  t=stamp()
  for multimodal in (False,True):
   with self.subTest(multimodal=multimodal):
    req=dict(participants=[person('Traveller','A',t,t+1800)],candidates=['F' if multimodal else 'B'],horizon_hours=1,duration=0)
    n=self.multimodal(600) if multimodal else network('AB',[edge('A','B',1800)])
    r=solve(n,req);self.assertTrue(r['feasible']);self.assertEqual(r['routes'][0]['arrival'],t+1800)
    req['participants'][0]['until']=t+1799
    self.assertFalse(solve(n,req)['feasible'])
 def test_meeting_duration_is_separate_from_journey_horizon(self):
  n=network('AB',[edge('A','B',1800)])
  req=dict(participants=[person('Walker','A',1000,3400)],candidates=['B'],horizon_hours=.5,duration=600)
  r=solve(n,req);self.assertTrue(r['feasible']);self.assertEqual(r['window_start'],2800)
  self.assertEqual(r['latest_start'],2800)
  r=solve(n,{**req,'duration':601})
  self.assertFalse(r['feasible']);self.assertEqual(r['failure']['code'],'time_window')

class OptionalRoomTests(unittest.TestCase):
 def setUp(self):self.n=json.loads((Path(__file__).resolve().parents[1]/'data/network.json').read_text(encoding='utf-8'))
 def request(self,starts):
  return dict(participants=[person(str(i),s,stamp(),stamp()+3600,['walk']) for i,s in enumerate(starts)],duration=600)
 def test_room_is_eligible_but_omitted_from_default_candidates(self):
  self.assertTrue(next(n['meeting_allowed'] for n in self.n['nodes'] if n['id']=='room212'))
  r=solve(self.n,{**self.request(['c_path']),'allow_unverified':True})
  self.assertEqual(len(r['comparison']),11);self.assertNotIn('room212',[c['destination'] for c in r['comparison']])
 def test_explicit_room_uses_existing_connections_and_unknown_distance(self):
  r=solve(self.n,{**self.request(['c_path','room212']),'candidates':['room212'],'allow_unverified':True})
  self.assertTrue(r['feasible']);self.assertEqual(r['destination'],'room212');self.assertEqual([p['time'] for p in r['routes']],[90,0])
  self.assertIsNone(r['routes'][0]['distance']);self.assertEqual([s['id'] for s in r['routes'][0]['steps']],['c_path__c_ground','ground_to_212'])
  self.assertEqual([s['quality'] for s in r['routes'][0]['steps']],['unverified','user_estimate'])
 def test_room_selection_does_not_enable_disabled_access(self):
  r=solve(self.n,{**self.request(['c_path','room212']),'candidates':['room212'],'allow_unverified':False})
  self.assertFalse(r['feasible']);self.assertEqual(r['failure']['destinations'][0]['participants'][0]['code'],'disabled_access')
 def test_already_in_room_needs_explicit_selection_but_no_access_link(self):
  req=self.request(['room212','room212'])
  r=solve(self.n,{**req,'candidates':['room212']});self.assertTrue(r['feasible']);self.assertEqual(r['max_time'],0)
  r=solve(self.n,req);self.assertNotIn('room212',[c['destination'] for c in r['comparison']])

class DepartureSuggestionTests(unittest.TestCase):
 def route(self):
  return dict(departure=1000,arrival=1172,time=172,until=5000,journey_limit=4600,steps=[dict(mode='walk',seconds=100),dict(mode='walk',seconds=72)])
 def test_whole_walk_shift_preserves_route_and_matches_example(self):
  r=self.route();before=copy.deepcopy(r);s=coordinated_departure(r,1345,600)
  self.assertEqual(s['departure'],1173);self.assertEqual(s['arrival'],1345);self.assertEqual(s['delay'],173);self.assertEqual(r,before)
  t=stamp(clock='09:50:00');self.assertEqual(datetime.fromtimestamp(t+s['delay'],ZoneInfo('Europe/Paris')).strftime('%H:%M:%S'),'09:52:53')
 def test_no_transit_wait_zero_or_earlier_departure_shift(self):
  for mode in ['bus','train','wait']:
   r=self.route();r['steps'].append(dict(mode=mode,seconds=30));self.assertIsNone(coordinated_departure(r,1345,600))
  r=self.route();r.update(time=0,steps=[]);self.assertIsNone(coordinated_departure(r,1345,600))
  self.assertIsNone(coordinated_departure(self.route(),1172,600));self.assertIsNone(coordinated_departure(self.route(),1100,600))
 def test_original_cutoff_and_meeting_availability_still_apply(self):
  r=self.route();r['journey_limit']=1344;self.assertIsNone(coordinated_departure(r,1345,600))
  r['journey_limit']=1345;self.assertIsNotNone(coordinated_departure(r,1345,600))
  r['until']=1944;self.assertIsNone(coordinated_departure(r,1345,600));r['until']=1945;self.assertIsNotNone(coordinated_departure(r,1345,600))

class CheckpointForecastTests(unittest.TestCase):
 def walk(self,seconds=60):
  return dict(departure=1000,arrival=1000+seconds,steps=[dict(mode='walk',seconds=seconds,planned_start=1000,planned_end=1000+seconds)],progress=dict(started_at=1000,completed=0,reported_at=1000))
 def test_refresh_does_not_restart_unfinished_walking(self):
  r=self.walk()
  for now in [1000,1015,1030,1060]:self.assertEqual(progress(r,now,1060,2000)['forecast_arrival'],1060)
  s=progress(r,1061,1060,2000);self.assertIsNone(s['forecast_arrival']);self.assertEqual(s['projected_arrival'],1060)
  self.assertEqual(s['uncertainty_reason'],'checkpoint_unreported');self.assertEqual(s['checkpoint_delta'],0)
 def test_early_on_time_and_late_checkpoints_anchor_remaining_duration(self):
  for reported,eta,delta in [(1020,1050,-10),(1030,1060,0),(1040,1070,10)]:
   with self.subTest(reported=reported):
    r=self.walk();r['steps']=[dict(mode='walk',seconds=30,planned_start=1000,planned_end=1030),dict(mode='walk',seconds=30,planned_start=1030,planned_end=1060)]
    r['progress'].update(completed=1,reported_at=reported)
    for now in [reported,reported+10]:
     s=progress(r,now,1060,2000);self.assertEqual(s['forecast_arrival'],eta);self.assertEqual(s['checkpoint_delta'],delta)
 def test_stale_projection_is_dated_not_restarted(self):
  r=self.walk(600);self.assertEqual(progress(r,1300,1600,2000)['forecast_arrival'],1600)
  s=progress(r,1301,1600,2000);self.assertIsNone(s['forecast_arrival']);self.assertEqual(s['projected_arrival'],1600)
  self.assertTrue(s['report_stale']);self.assertEqual(s['estimate_as_of'],1000);self.assertEqual(s['uncertainty_reason'],'stale_report')
 def test_not_started_and_already_here_require_reports(self):
  r=self.walk();r['progress']=dict(started_at=None,completed=0,reported_at=None)
  self.assertEqual(progress(r,999,1060,2000)['forecast_kind'],'conditional_plan')
  self.assertEqual(progress(r,1001,1060,2000)['uncertainty_reason'],'start_unreported')
  r.update(arrival=1000,steps=[])
  self.assertNotEqual(progress(r,1001,1000,2000)['state'],'arrived')
  r['progress'].update(started_at=1005,reported_at=1005)
  for now in [1005,5000]:
   s=progress(r,now,1000,2000);self.assertEqual(s['state'],'arrived');self.assertEqual(s['forecast_arrival'],1005);self.assertFalse(s['report_stale'])
 def test_completed_arrival_is_frozen_even_when_late(self):
  r=self.walk();r['progress'].update(completed=1,reported_at=1070)
  self.assertEqual(progress(r,5000,1060,2000)['forecast_arrival'],1070)
 def test_suggested_tracking_basis_and_actual_start_are_separate(self):
  r=self.walk(172);r['progress'].update(started_at=1173,reported_at=1173,tracking_departure=1173)
  for now in [1173,1200]:
   s=progress(r,now,1345,2000);self.assertEqual(s['forecast_arrival'],1345);self.assertEqual(s['arrival_delta'],0);self.assertEqual(s['checkpoint_delta'],0);self.assertEqual(s['tracking_basis'],'suggested')
  r['progress'].pop('tracking_departure');s=progress(r,1200,1345,2000)
  self.assertEqual(s['forecast_arrival'],1345);self.assertEqual(s['arrival_delta'],173);self.assertEqual(s['meeting_delta'],0)
 def test_boarding_and_connection_allowance_without_confirmed_miss(self):
  r=dict(departure=1000,arrival=1200,steps=[dict(mode='wait',seconds=100,planned_start=1000,planned_end=1100),dict(mode='train',seconds=100,planned_start=1100,planned_end=1200)],progress=dict(started_at=1000,completed=0,reported_at=1000))
  s=progress(r,1101,1200,2000);self.assertEqual(s['uncertainty_reason'],'boarding_unreported');self.assertIsNone(s['forecast_arrival'])
  r['progress'].update(completed=1,reported_at=1080)
  s=progress(r,1080,1200,2000,{'train':30});self.assertEqual(s['uncertainty_reason'],'connection_uncertain')
  r['progress'].update(reported_at=1110,boarded_step=1,boarded_at=1110)
  s=progress(r,1150,1200,2000,{'train':30});self.assertEqual(s['state'],'onboard');self.assertEqual(s['forecast_arrival'],1200);self.assertFalse(s['missed_service'])

class CandidateComparisonTests(unittest.TestCase):
 def test_comparison_preserves_chosen_score_and_excluded_places(self):
  n=network('ABMNU',[edge('A','M',1),edge('B','M',10),edge('A','N',6),edge('B','N',6)])
  r=solve(n,dict(participants=[person('Alice','A'),person('Bob','B')],candidates=['M','N','U'],objective='minimax'))
  c={x['destination']:x for x in r['comparison']}
  self.assertEqual(r['destination'],'N');self.assertEqual(c['N']['max_time'],r['max_time'])
  self.assertEqual([p['time'] for p in c['M']['participants']],[1,10])
  self.assertFalse(c['U']['feasible']);self.assertIsNone(c['U']['participants'][0]['time'])
 def test_shared_window_exclusion_visible_in_successful_plan(self):
  n=network('ABMN',[edge('A','M',100),edge('B','M',100),edge('A','N',5),edge('B','N',5)])
  r=solve(n,dict(participants=[person('Alice','A',1000,1100),person('Bob','B',1000,1100)],duration=10,candidates=['M','N']))
  c={x['destination']:x for x in r['comparison']}
  self.assertEqual(r['destination'],'N');self.assertFalse(c['M']['feasible']);self.assertIn('shared time',c['M']['reason'])
 def test_screenshot_two_campus_one_acropole(self):
  n=json.loads((Path(__file__).resolve().parents[1]/'data/network.json').read_text());t=stamp('2026-11-02','16:08:00')
  r=solve(n,dict(participants=[person('Acropole','bus:ACR3',t,t+10800),person('Building C','c_path',t+60,t+10860),person('Library','library_path',t+180,t+10980)],allow_unverified=True))
  self.assertEqual(r['destination'],'pres_la_rose');self.assertAlmostEqual(r['max_time'],1409.932,places=3)
  self.assertAlmostEqual(r['window_start'],stamp('2026-11-02','16:33:26')+.945,places=3)
  steps=r['routes'][0]['steps'];self.assertTrue(all(s['mode']=='walk' for s in steps))
  self.assertAlmostEqual(sum(s['seconds'] for s in steps),726.742,places=3)
  self.assertEqual(sum(s['seconds'] for s in steps if s.get('shared_access_allowance')),60)
  c={x['destination']:x for x in r['comparison']}
  self.assertGreater(c['c_path']['max_time'],r['max_time']);self.assertEqual([round(p['time'],3) for p in c[r['destination']]['participants']],[726.742,1409.932,1346.945])

class FailureExplanationTests(unittest.TestCase):
 def test_no_candidates_is_actionable(self):
  r=solve(network('AB',[]),dict(participants=[person('Alice','A')],candidates=[]))
  self.assertEqual(r['failure']['code'],'no_candidates');self.assertEqual(r['failure']['destinations'],[])
 def test_disabled_access_is_not_a_schedule_guarantee(self):
  e=edge('A','B',60);e['quality']='unverified'
  r=solve(network('AB',[e]),dict(participants=[person('Alice','A')],candidates=['B'],allow_unverified=False))
  self.assertEqual(r['failure']['destinations'][0]['participants'][0]['code'],'disabled_access')
 def test_missing_link_even_with_estimates(self):
  r=solve(network('AB',[]),dict(participants=[person('Alice','A')],candidates=['B'],allow_unverified=True))
  self.assertEqual(r['failure']['destinations'][0]['participants'][0]['code'],'network_gap')
 def test_schedule_not_available_on_requested_date(self):
  n=network('AB',[],[ride('bus','A','B','09:05:00','09:20:00')],SERVICE)
  t=stamp('2026-10-27');r=solve(n,dict(participants=[person('Alice','A',t,t+7200)],candidates=['B']))
  self.assertEqual(r['failure']['destinations'][0]['participants'][0]['code'],'schedule_or_time')
 def test_shared_window_excludes_otherwise_reachable_place(self):
  n=network('ABM',[edge('A','M',60),edge('B','M',120)])
  r=solve(n,dict(participants=[person('Alice','A',1000,1150),person('Bob','B',1000,1300)],duration=60,candidates=['M']))
  f=r['failure'];self.assertEqual(f['code'],'time_window')
  self.assertEqual([p['code'] for p in f['destinations'][0]['participants']],['available','time_window'])

class ProgressTests(unittest.TestCase):
 def test_missed_train_invalidates_eta(self):
  r=dict(departure=1000,arrival=1200,steps=[dict(mode='wait',seconds=100,planned_start=1000,planned_end=1100),dict(mode='train',seconds=100,planned_start=1100,planned_end=1200)],progress=dict(started_at=1000,completed=0,reported_at=1000))
  self.assertEqual(progress(r,1050,1200,1300)['forecast_arrival'],1200);self.assertIsNone(progress(r,1101,1200,1300)['forecast_arrival'])
 def test_reported_boarding_keeps_onboard_eta_after_departure(self):
  r=dict(departure=1000,arrival=1200,steps=[dict(mode='train',seconds=100,planned_start=1100,planned_end=1200)],progress=dict(started_at=1000,completed=0,reported_at=1100,boarded_step=0))
  self.assertEqual(progress(r,1150,1200,1300)['forecast_arrival'],1200)
  self.assertFalse(progress(r,1150,1200,1300)['missed_service'])
 def test_actual_arrival_frozen_and_checkpoint_delta(self):
  r=dict(departure=1000,arrival=1030,steps=[dict(mode='walk',seconds=30,planned_start=1000,planned_end=1030)],progress=dict(started_at=1000,completed=1,reported_at=1040))
  s=progress(r,2000,1030,1200);self.assertEqual(s['forecast_arrival'],1040);self.assertEqual(s['checkpoint_delta'],10)

class DatabaseHttpTests(unittest.TestCase):
 def setUp(self):
  # Inherit directory permissions: Windows sandbox tokens cannot reopen the
  # private ACL created by tempfile.TemporaryDirectory's mode 0o700.
  self.tmp_root=Path(os.environ.get('CAMPUS_MEET_TEST_TMP',tempfile.gettempdir())).resolve()
  self.tmp_root.mkdir(parents=True,exist_ok=True)
  self.tmp=self.tmp_root/('campus-meet-test-'+uuid.uuid4().hex);self.tmp.mkdir();self.addCleanup(self.cleanup_tmp)
  self.path=self.tmp/'db.sqlite';initialize(self.path);self.server=ThreadingHTTPServer(('127.0.0.1',0),handler(self.path));self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.base=f'http://127.0.0.1:{self.server.server_port}'
  from urllib.request import build_opener,HTTPCookieProcessor
  from http.cookiejar import CookieJar
  self.http=build_opener(HTTPCookieProcessor(CookieJar()))
  with self.http.open(Request(self.base+'/api/guest',data=b'{"name":"Test guest"}',headers={'Content-Type':'application/json','Origin':self.base})) as r:self.guest=json.load(r)['guest']
 def cleanup_tmp(self):
  if self.tmp.resolve().parent!=self.tmp_root or not self.tmp.name.startswith('campus-meet-test-'):raise ValueError('Temporary test path escaped its root')
  # Release unreachable SQLite connection cycles before Windows file removal.
  gc.collect()
  shutil.rmtree(self.tmp)
 def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join()
 def call(self,url,body=None):
  with self.http.open(Request(self.base+url,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json','Origin':self.base,'X-CSRF-Token':self.guest['csrf_token']})) as r:return json.load(r)
 def request(self):
  t=stamp();return dict(participants=[person('Room 212','room212',t,t+10800),person('Belfort','belfort_entrance',t,t+10800),person('Library','library_path',t,t+10800)],allow_unverified=True)
 def test_real_snapshot_complete_scenario(self):
  n=load(self.path);self.assertEqual(len(n['nodes']),53);self.assertEqual(len(n['trips']),727);s=self.call('/api/meetings',self.request());self.assertTrue(s['feasible']);self.assertEqual(s['destination'],'mont_station_access');self.assertTrue({'walk','wait','bus','train'}<={step['mode'] for r in s['routes'] for step in r['steps']});self.assertTrue(any(r['distance'] is None for r in s['routes']))
  self.assertEqual([r['time'] for r in s['routes']],[1682.118,1260,1682.118]);self.assertEqual(s['window_start'],stamp(clock='09:28:02')+.118)
  self.assertEqual(s['objective'],'earliest')
  self.assertEqual(len(s['comparison']),11);self.assertNotIn('room212',[c['destination'] for c in s['comparison']])
 def test_walking_timing_choice_persists_without_rewriting_plan(self):
  t=stamp(clock='09:50:00');n=network('ABM',[edge('A','M',172),edge('B','M',345)])
  n.update(title='Walking timing test',sources=[dict(id='test')])
  for node in n['nodes']:node['source']='test'
  import_data(self.path,n)
  req=dict(participants=[person('Short walk','A',t,t+3600,['walk']),person('Long walk','B',t,t+3600,['walk'])],candidates=['M'],duration=600,horizon_hours=1)
  with patch('server.time.time',return_value=t):
   s=self.call('/api/meetings',req);url='/api/sessions/'+s['id']+'/progress'
   self.assertEqual(s['window_start'],t+345);self.assertEqual(s['routes'][0]['departure_suggestion']['departure'],t+173)
   self.assertIsNone(s['routes'][1]['departure_suggestion'])
   chosen=self.call(url,dict(participant=0,action='timing',basis='suggested'))
   self.assertIsNone(chosen['routes'][0]['progress']['reported_at']);self.assertEqual(chosen['routes'][0]['status']['tracking_basis'],'suggested')
   self.call(url,dict(participant=0,action='timing',basis='original'))
   self.call(url,dict(participant=0,action='timing',basis='suggested'))
   restored=self.call('/api/sessions/'+s['id']);self.assertEqual(restored['routes'][0]['progress']['tracking_departure'],t+173)
  with patch('server.time.time',return_value=t+173):
   started=self.call(url,dict(participant=0,action='start'))
   self.assertEqual(started['routes'][0]['status']['forecast_arrival'],t+345);self.assertEqual(started['routes'][0]['status']['arrival_delta'],0)
   with self.assertRaises(HTTPError):self.call(url,dict(participant=0,action='timing',basis='original'))
  with patch('server.time.time',return_value=t+203):
   latest=self.call('/api/sessions/'+s['id'])
   self.assertEqual(latest['routes'][0]['status']['forecast_arrival'],t+345)
  self.assertEqual(latest['destination'],s['destination']);self.assertEqual(latest['window_start'],s['window_start'])
  for original,current in zip(s['routes'],latest['routes']):
   for key in ['departure','arrival','time','steps']:self.assertEqual(original[key],current[key])
 def test_scheduled_suggestion_uses_real_services_instead_of_subtracted_arrival(self):
  s=self.call('/api/meetings',self.request())
  r=s['routes'][1];suggestion=r['departure_suggestion'];self.assertEqual(suggestion['kind'],'transit')
  self.assertEqual(suggestion['departure'],stamp(clock='09:02:00'));self.assertEqual(suggestion['arrival'],r['arrival'])
  self.assertNotEqual(suggestion['arrival'],r['arrival']+suggestion['delay'])
  self.assertEqual([t['id'] for t in suggestion['services']],[step['id'] for step in r['steps'] if step['mode']=='train'])
  last_arriver=s['routes'][0];same_service=last_arriver['departure_suggestion']
  self.assertEqual(same_service['kind'],'transit');self.assertEqual(same_service['arrival'],s['window_start'])
  self.assertEqual([t['id'] for t in same_service['services']],[step['id'] for step in last_arriver['steps'] if step['mode'] in ('bus','train')])
  self.call('/api/sessions/'+s['id']+'/progress',dict(participant=0,action='start'))
  with self.assertRaises(HTTPError):self.call('/api/sessions/'+s['id']+'/progress',dict(participant=0,action='timing',basis='suggested'))
 def test_room_choice_and_access_policy_persist(self):
  t=stamp();req=dict(participants=[person('Outside','c_path',t,t+3600,['walk'])],candidates=['room212'],allow_unverified=True)
  s=self.call('/api/meetings',req);self.assertEqual(s['destination'],'room212');self.assertEqual(s['routes'][0]['time'],90)
  self.assertEqual(self.call('/api/sessions/'+s['id'])['destination'],'room212')
  self.assertFalse(self.call('/api/meetings',{**req,'allow_unverified':False})['feasible'])
 def test_walking_inspector_exposes_exact_direct_edges_and_access(self):
  strict=self.call('/api/matrix');estimated=self.call('/api/matrix?allow_unverified=true')
  self.assertEqual(strict['scope'],'walking_only');self.assertFalse(strict['allow_unverified']);self.assertTrue(estimated['allow_unverified'])
  self.assertEqual(len(strict['direct_edges']),105);self.assertEqual(len(estimated['direct_edges']),132)
  ix={id:i for i,id in enumerate(estimated['ids'])};x,z=ix['c_path'],ix['library_path']
  self.assertIsNone(estimated['initial'][x][z]['time']);self.assertAlmostEqual(estimated['completed'][x][z]['time'],63.366)
  cell=estimated['completed'][x][z];es={e['id']:e for e in estimated['direct_edges']}
  self.assertEqual(cell['description'],'\n'.join(es[e]['description'] for e in cell['edges']))
  x,z=ix['room212'],ix['bus:CAMS'];self.assertIsNone(strict['completed'][x][z]['time']);self.assertAlmostEqual(estimated['completed'][x][z]['time'],235.169)
  with self.assertRaises(HTTPError):self.call('/api/matrix?allow_unverified=maybe')
 def test_api_unequal_departure_objective_default(self):
  t=stamp();n=network('ABMN',[edge('A','M',600),edge('B','M',600),edge('A','N',1200),edge('B','N',60)])
  n.update(title='Objective test network',sources=[dict(id='test')])
  for node in n['nodes']:node['source']='test'
  import_data(self.path,n)
  req=dict(participants=[person('Alice','A',t,t+3600,['walk']),person('Bob','B',t+1200,t+3600,['walk'])],candidates=['M','N'],horizon_hours=1,duration=600)
  default=self.call('/api/meetings',req);minimax=self.call('/api/meetings',{**req,'objective':'minimax'})
  self.assertEqual(default['objective'],'earliest');self.assertEqual(default['destination'],'N');self.assertEqual(default['window_start'],t+1260)
  self.assertEqual(minimax['objective'],'minimax');self.assertEqual(minimax['destination'],'M');self.assertEqual(minimax['window_start'],t+1800)
 def test_saved_minimax_snapshot_survives_new_default(self):
  req=self.request();saved=self.call('/api/meetings',{**req,'objective':'minimax'});sid=saved['id']
  # A pre-change request could omit the objective while its result used minimax.
  with connect(self.path) as db:
   db.execute('UPDATE sessions SET request_json=? WHERE id=?',(json.dumps(req),sid))
   original=db.execute('SELECT request_json,result_json FROM sessions WHERE id=?',(sid,)).fetchone()
  initialize(self.path);restored=self.call('/api/sessions/'+sid)
  self.assertEqual(restored['objective'],'minimax');self.assertEqual(restored['routes'],saved['routes'])
  new=self.call('/api/meetings',req);self.assertEqual(new['objective'],'earliest')
  self.assertEqual(new['destination'],saved['destination']);self.assertEqual(new['window_start'],stamp(clock='09:28:02')+.118)
  self.assertEqual([r['time'] for r in new['routes']],[1682.118,1260,1682.118])
  self.assertEqual([r['steps'] for r in new['routes']],[r['steps'] for r in saved['routes']])
  with connect(self.path) as db:
   self.assertEqual(tuple(db.execute('SELECT request_json,result_json FROM sessions WHERE id=?',(sid,)).fetchone()),tuple(original))
 def test_strict_access_mode_does_not_invent_room_route(self):
  req=self.request();req['allow_unverified']=False;self.assertFalse(self.call('/api/meetings',req)['feasible'])
 def test_saved_progress_and_immutable_journey(self):
  s=self.call('/api/meetings',self.request());sid=s['id'];url=f'/api/sessions/{sid}/progress'
  with self.assertRaises(HTTPError):self.call(url,dict(participant=0,action='advance'))
  self.call(url,dict(participant=0,action='start'));self.call(url,dict(participant=0,action='advance'));initialize(self.path);self.assertEqual(self.call('/api/sessions/'+sid)['routes'][0]['progress']['completed'],1)
  current=self.call('/api/sessions/'+sid)['routes'][0]
  while current['steps'][current['progress']['completed']]['mode']=='walk':
   current=self.call(url,dict(participant=0,action='advance'))['routes'][0]
  self.assertEqual(current['steps'][current['progress']['completed']]['mode'],'wait')
  current=self.call(url,dict(participant=0,action='advance'))['routes'][0]
  self.assertEqual(current['progress']['boarded_step'],current['progress']['completed'])
  with self.assertRaises(HTTPError):self.call(url,dict(participant=0,action='board'))
  n=load(self.path);next(e for e in n['edges'] if e['id']=='room212__c_path')['seconds']+=20;import_data(self.path,n);self.assertEqual(self.call('/api/sessions/'+sid)['routes'][0]['steps'],s['routes'][0]['steps'])
 def test_import_validation_persistence_and_integrity(self):
  n=load(self.path);n['title']='Survey version';import_data(self.path,n);initialize(self.path);self.assertEqual(load(self.path)['title'],'Survey version');bad=copy.deepcopy(n);bad['edges'][0]['seconds']=-2
  with self.assertRaises(ValueError):import_data(self.path,bad)
  self.assertEqual(load(self.path),n)
  with connect(self.path) as db:self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
 def test_http_static_json_and_rejection(self):
  for path in ('/','/app.js','/style.css','/vendor/leaflet.js','/assets/buildings.geojson'):
   with urlopen(self.base+path) as r:self.assertEqual(r.status,200)
  c=self.call('/api/matrix');self.assertTrue(any(cell['time'] is None for row in c['completed'] for cell in row))
  with self.assertRaises(HTTPError):self.call('/api/meetings',{})
  with self.assertRaises(HTTPError):self.call('/../server.py')
  req=Request(self.base+'/api/meetings',data=b'{}',headers={'Origin':'https://elsewhere.example'})
  with self.assertRaises(HTTPError) as e:urlopen(req)
  self.assertEqual(e.exception.code,403)

if __name__=='__main__':unittest.main(verbosity=2)
