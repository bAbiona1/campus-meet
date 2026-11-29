import contextlib,copy,json,sqlite3,sys,time,unittest
from pathlib import Path
from urllib.request import Request,build_opener,HTTPCookieProcessor
from urllib.error import HTTPError
from http.cookiejar import CookieJar
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tests'),str(ROOT)]
import test_project as f
from store import connect,initialize
from collaboration import groups,stages
class CollaborationTests(unittest.TestCase):
 setUp=f.DatabaseHttpTests.setUp;tearDown=f.DatabaseHttpTests.tearDown;cleanup_tmp=f.DatabaseHttpTests.cleanup_tmp;call=f.DatabaseHttpTests.call
 def other(self,name='Same name'):
  client=build_opener(HTTPCookieProcessor(CookieJar()));r=self.send(client,'/api/guest',{'name':name});return client,r['guest']
 def send(self,client,url,body=None,guest=None,method=None):
  headers={'Origin':self.base,'Content-Type':'application/json'}
  if guest:headers['X-CSRF-Token']=guest['csrf_token']
  with client.open(Request(self.base+url,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)) as response:return json.load(response)
 def denied(self,code,fn):
  with self.assertRaises(HTTPError) as e:fn()
  self.assertEqual(e.exception.code,code);e.exception.close()
 def person(self,name='Same name',start='c_path'):
  t=f.stamp();return dict(name=name,start=start,departure=t,until=t+7200,modes=['walk'])
 def draft(self):return self.call('/api/shared',dict(meeting_name='Shared test',duration=600,horizon_hours=3,objective='earliest',allow_unverified=True,participants=[self.person(),{'name':'Same name'}],candidates=['c_path']))
 def invited(self):
  d=self.draft();v=self.call('/api/shared/'+d['id']+'/invitations',dict(slot=1,version=d['version']));return d['id'],v['invitation_token'],v['shared']
 def ready(self):
  id,token,d=self.invited();client,guest=self.other();d=self.send(client,'/api/invitations/'+token+'/accept',{},guest)
  d=self.send(client,'/api/shared/'+id+'/personal',dict(version=d['version'],details=self.person(start='grand_amphi_outside')),guest);return id,d,client,guest
 def published(self):
  id,d,c,g=self.ready();out=self.call('/api/shared/'+id+'/calculate',dict(version=d['version']));return id,out['shared'],out['session_id'],c,g
 def test_01_invitation_get_is_not_consumption_and_duplicate_names(self):
  id,token,d=self.invited();c,g=self.other();self.assertEqual(self.send(c,'/api/invitations/'+token)['participant_name'],'Same name');self.send(c,'/api/invitations/'+token)
  with contextlib.closing(connect(self.path)) as db:self.assertIsNone(db.execute('SELECT guest FROM shared_members WHERE meeting=? AND slot=1',(id,)).fetchone()[0]);self.assertNotIn(token,[r[0] for r in db.execute('SELECT token_hash FROM shared_invitations')])
  joined=self.send(c,'/api/invitations/'+token+'/accept',{},g);self.assertEqual(joined['my_slot'],1);self.assertEqual(joined['members'][1]['state'],'Details needed');self.assertEqual(self.send(c,'/api/invitations/'+token+'/accept',{},g)['my_slot'],1)
  x,xg=self.other();self.denied(409,lambda:self.send(x,'/api/invitations/'+token+'/accept',{},xg))
 def test_02_one_slot_per_guest_and_uninvited_isolation(self):
  id,token,d=self.invited();self.denied(409,lambda:self.call('/api/invitations/'+token+'/accept',{}));c,g=self.other();self.denied(404,lambda:self.send(c,'/api/shared/'+id));self.assertEqual(self.send(c,'/api/shared')['meetings'],[])
 def test_03_expiry_revocation_and_replacement(self):
  id,token,d=self.invited();new=self.call('/api/shared/'+id+'/invitations',dict(slot=1,version=d['version']));self.denied(410,lambda:self.call('/api/invitations/'+token));c,g=self.other()
  with contextlib.closing(connect(self.path)) as db:
   with db:db.execute('UPDATE shared_invitations SET expires_at=0 WHERE revoked=0')
  self.denied(410,lambda:self.send(c,'/api/invitations/'+new['invitation_token']+'/accept',{},g));self.denied(404,lambda:self.call('/api/invitations/invalid'))
 def test_04_permissions_readiness_and_conflicts(self):
  id,token,d=self.invited();self.denied(409,lambda:self.call('/api/shared/'+id+'/calculate',dict(version=d['version'])));c,g=self.other();joined=self.send(c,'/api/invitations/'+token+'/accept',{},g)
  for kind,body in [('options',{'options':{'meeting_name':'hijack'}}),('members',{'name':'hijack'}),('invitations',{'slot':1}),('calculate',{}),('delete',{})]:self.denied(403,lambda kind=kind,body=body:self.send(c,'/api/shared/'+id+'/'+kind,dict(version=joined['version'],**body),g))
  self.denied(403,lambda:self.send(c,'/api/shared/'+id+'/personal',dict(version=joined['version'],slot=0,details=self.person()),g));self.denied(409,lambda:self.call('/api/shared/'+id+'/options',dict(version=d['version'],options={})))
 def test_05_publish_stale_start_block_recalculate_snapshot_preservation(self):
  id,d,sid,c,g=self.published();old=self.call('/api/sessions/'+sid);self.assertEqual(self.send(c,'/api/sessions/'+sid)['destination'],old['destination']);self.assertEqual(self.send(c,'/api/sessions')['meetings'],[])
  d=self.send(c,'/api/shared/'+id+'/personal',dict(version=d['version'],details=self.person(start='library_path')),g);self.assertTrue(d['stale']);self.denied(409,lambda:self.call('/api/sessions/'+sid+'/progress',dict(version=d['version'],participant=0,action='start')))
  out=self.call('/api/shared/'+id+'/calculate',dict(version=d['version']));self.assertNotEqual(out['session_id'],sid);self.assertEqual(self.call('/api/sessions/'+sid)['routes'][1]['steps'],old['routes'][1]['steps'])
 def test_06_start_locks_everyones_planning_and_own_reporting(self):
  id,d,sid,c,g=self.published();self.denied(403,lambda:self.call('/api/sessions/'+sid+'/progress',dict(version=d['version'],participant=1,action='start')))
  result=self.send(c,'/api/sessions/'+sid+'/progress',dict(version=d['version'],participant=1,action='start'),g);self.assertTrue(result['shared']['locked']);version=result['shared']['version']
  for who,guest in [(self.http,self.guest),(c,g)]:self.denied(409,lambda who=who,guest=guest:self.send(who,'/api/shared/'+id+'/personal',dict(version=version,details=self.person()),guest))
  self.denied(409,lambda:self.call('/api/shared/'+id+'/calculate',dict(version=version)));self.denied(403,lambda:self.send(c,'/api/sessions/'+sid+'/progress',dict(version=version,participant=0,action='start'),g))
 def test_07_genuine_stage_event_idempotence_and_compact_refresh(self):
  id,d,sid,c,g=self.published();r=self.send(c,'/api/sessions/'+sid+'/progress',dict(version=d['version'],participant=1,action='start'),g);stage=r['routes'][1]['stages'][0];steps=copy.deepcopy(r['routes'][1]['steps']);req=dict(version=r['shared']['version'],participant=1,action='stage',stage_id=stage['id'])
  result=self.send(c,'/api/sessions/'+sid+'/progress',req,g);again=self.send(c,'/api/sessions/'+sid+'/progress',req,g);self.assertEqual(again['routes'][1]['progress'],result['routes'][1]['progress']);self.assertEqual(result['routes'][1]['status']['forecast_kind'],'actual')
  with contextlib.closing(connect(self.path)) as db:self.assertEqual(db.execute('SELECT count(*) FROM stage_reports WHERE session=?',(sid,)).fetchone()[0],1);self.assertEqual(db.execute("SELECT count(*) FROM progress_events WHERE session=? AND action='stage'",(sid,)).fetchone()[0],1)
  status=self.call('/api/shared/'+id+'/status');self.assertEqual(status['routes'][1]['progress'],result['routes'][1]['progress']);self.assertNotIn('steps',status['routes'][1]);self.assertEqual(again['routes'][1]['steps'],steps)
 def test_08_legacy_partial_stage_and_original_reports_survive(self):
  fixture=json.loads((ROOT/'output/review/usability-20261129/fixture.json').read_text());r=fixture['result'];req=fixture['request'];sid='a'*32;r['routes'][0]['progress'].update(started_at=100,completed=2,reported_at=110)
  with contextlib.closing(connect(self.path)) as db:
   with db:db.execute('INSERT INTO sessions(id,request_json,result_json,owner_guest_id) VALUES (?,?,?,?)',(sid,json.dumps(req),json.dumps(r),self.guest['id']));db.execute('INSERT INTO progress_events(session,participant,action,completed,reported_at) VALUES (?,?,?,?,?)',(sid,0,'advance',2,110))
  value=self.call('/api/sessions/'+sid);self.assertTrue(value['routes'][0]['stages'][0]['partial']);s=value['routes'][0]['stages'][0]
  done=self.call('/api/sessions/'+sid+'/progress',dict(participant=0,action='stage',stage_id=s['id']));self.assertEqual(done['routes'][0]['progress']['completed'],4);self.assertEqual(done['routes'][0]['stage_reports'][0]['first_step'],2)
  with contextlib.closing(connect(self.path)) as db:self.assertEqual(tuple(db.execute("SELECT completed,reported_at FROM progress_events WHERE action='advance'").fetchone()),(2,110))
 def test_09_stage_ranges_and_timing_cannot_be_forged(self):
  req={'participants':[self.person(start='grand_amphi_outside')],'candidates':['c_path']};value=self.call('/api/meetings',req);sid=value['id'];self.call('/api/sessions/'+sid+'/progress',dict(participant=0,action='start'));self.denied(409,lambda:self.call('/api/sessions/'+sid+'/progress',dict(participant=0,action='stage',stage_id='made-up',first_step=0,last_step=999)))
  self.denied(400,lambda:self.call('/api/sessions/'+sid+'/progress',dict(participant=0,action='timing',basis='suggested')))
 def test_10_backed_up_migration_is_idempotent_and_preserves_rows(self):
  path=self.tmp/'old.sqlite';old=(ROOT/'tests/fixtures/pre-guest-schema.sql').read_text()
  with contextlib.closing(sqlite3.connect(path)) as db:
   db.executescript(old)
   with db:db.execute('INSERT INTO metadata VALUES (?,?)',('marker','true'));db.execute('INSERT INTO sessions(id,request_json,result_json) VALUES (?,?,?)',('e'*32,'{}','{}'));db.execute('INSERT INTO progress_events(session,participant,action,completed,reported_at) VALUES (?,?,?,?,?)',('e'*32,0,'advance',1,123))
  initialize(path);initialize(path);self.assertEqual(len(list((path.parent/'backups').glob('old-before-collaboration-*'))),1)
  with contextlib.closing(connect(path)) as db:self.assertEqual(db.execute('SELECT result_json FROM sessions').fetchone()[0],'{}');self.assertEqual(db.execute('SELECT reported_at FROM progress_events').fetchone()[0],123);self.assertIsNone(db.execute('SELECT owner_guest_id FROM sessions').fetchone()[0])
 def test_11_concurrent_stage_delivery_has_one_event(self):
  from concurrent.futures import ThreadPoolExecutor
  id,d,sid,c,g=self.published();r=self.send(c,'/api/sessions/'+sid+'/progress',dict(version=d['version'],participant=1,action='start'),g);req=dict(version=r['shared']['version'],participant=1,action='stage',stage_id=r['routes'][1]['stages'][0]['id'])
  with ThreadPoolExecutor(2) as pool:responses=list(pool.map(lambda _:self.send(c,'/api/sessions/'+sid+'/progress',req,g),range(2)))
  self.assertEqual(responses[0]['routes'][1]['progress'],responses[1]['routes'][1]['progress'])
  with contextlib.closing(connect(self.path)) as db:self.assertEqual(db.execute("SELECT count(*) FROM progress_events WHERE session=? AND action='stage'",(sid,)).fetchone()[0],1)
 def test_12_concurrent_edits_and_start_vs_calculation_are_versioned(self):
  from concurrent.futures import ThreadPoolExecutor
  from unittest.mock import patch
  import threading
  id,d,sid,c,g=self.published();version=d['version']
  def update(name):
   try:return self.call('/api/shared/'+id+'/personal',dict(version=version,details=self.person(name=name)))['version']
   except HTTPError as e:code=e.code;e.close();return code
  with ThreadPoolExecutor(2) as pool:responses=list(pool.map(update,['First','Second']))
  self.assertEqual(responses.count(409),1);d=self.call('/api/shared/'+id);fresh=self.call('/api/shared/'+id+'/calculate',dict(version=d['version']));sid=fresh['session_id'];d=fresh['shared'];entered=threading.Event();release=threading.Event()
  saved=self.call('/api/sessions/'+sid)
  def delayed(*args):entered.set();release.wait(10);return copy.deepcopy(saved)
  with patch('collaboration.solve',side_effect=delayed),ThreadPoolExecutor(1) as pool:
   future=pool.submit(self.call,'/api/shared/'+id+'/calculate',dict(version=d['version']));self.assertTrue(entered.wait(10));self.call('/api/sessions/'+sid+'/progress',dict(version=d['version'],participant=0,action='start'));release.set()
   with self.assertRaises(HTTPError) as e:future.result()
   self.assertEqual(e.exception.code,409);e.exception.close()
  self.assertEqual(self.call('/api/shared/'+id)['published_session'],sid)
 def test_13_transit_stages_keep_services_and_one_actual_endpoint_each(self):
  from unittest.mock import patch
  fixture=json.loads((ROOT/'output/review/usability-20261129/fixture.json').read_text());sid='b'*32;data=fixture['result'];data['routes'][0]['progress']=dict(started_at=None,completed=0,reported_at=None)
  with contextlib.closing(connect(self.path)) as db:
   with db:db.execute('INSERT INTO sessions(id,request_json,result_json,owner_guest_id) VALUES (?,?,?,?)',(sid,json.dumps(fixture['request']),json.dumps(data),self.guest['id']))
  original=copy.deepcopy(data['routes'][0]['steps']);self.call('/api/sessions/'+sid+'/progress',dict(participant=0,action='start'))
  for stageIndex,end in enumerate([3,5,14]):
   view=self.call('/api/sessions/'+sid);stage=view['routes'][0]['stages'][stageIndex];self.assertEqual(stage['last'],end);reported=original[end]['planned_end']+10
   with patch('server.time.time',return_value=reported):view=self.call('/api/sessions/'+sid+'/progress',dict(participant=0,action='stage',stage_id=stage['id']))
   self.assertEqual(view['routes'][0]['progress']['completed'],end+1);self.assertEqual(view['routes'][0]['stage_reports'][stageIndex]['reported_at'],reported);self.assertEqual(view['routes'][0]['steps'],original)
   if stageIndex==1:self.assertAlmostEqual(view['routes'][0]['status']['projected_arrival'],reported+sum(s['seconds'] for s in original[6:]),places=5)
  self.assertEqual(view['routes'][0]['status']['forecast_arrival'],reported)
  with contextlib.closing(connect(self.path)) as db:self.assertEqual(db.execute("SELECT count(*) FROM progress_events WHERE session=? AND action='stage'",(sid,)).fetchone()[0],3);self.assertEqual(db.execute("SELECT count(*) FROM progress_events WHERE session=? AND action IN ('advance','board')",(sid,)).fetchone()[0],0)
 def test_14_status_does_not_write_solve_or_reload_inventory(self):
  from unittest.mock import patch
  id,d,sid,c,g=self.published()
  with contextlib.closing(connect(self.path)) as db:before=[tuple(r) for r in db.execute('SELECT * FROM shared_meetings')]
  with patch('collaboration.solve',side_effect=AssertionError('Must not solve on refresh')),patch('server.load',side_effect=AssertionError('Must not reload inventory on compact refresh')):
   value=self.send(c,'/api/shared/'+id+'/status');self.assertNotIn('options',value);self.assertNotIn('steps',value['routes'][0]);self.assertNotIn('report_events',value['routes'][0])
  with contextlib.closing(connect(self.path)) as db:self.assertEqual([tuple(r) for r in db.execute('SELECT * FROM shared_meetings')],before)
 def test_15_invitation_label_and_csrf_guards(self):
  d=self.draft();id=d['id'];value=self.call('/api/shared/'+id+'/invitations',dict(version=d['version'],slot=1,name='Updated invitation label'))
  self.assertEqual(self.call('/api/invitations/'+value['invitation_token'])['participant_name'],'Updated invitation label')
  for headers in [{'Content-Type':'application/json','Origin':self.base},{'Content-Type':'application/json','Origin':'https://elsewhere.example','X-CSRF-Token':self.guest['csrf_token']}]:
   with self.assertRaises(HTTPError) as e:
    with self.http.open(Request(self.base+'/api/shared',data=b'{}',headers=headers)) as response:response.read()
   self.assertEqual(e.exception.code,403);e.exception.close()
 def test_16_walking_suggestion_stage_times_follow_selected_schedule(self):
  a=self.person(start='grand_amphi_outside');b=self.person();b['departure']+=600;result=self.call('/api/meetings',dict(participants=[a,b],candidates=['c_path'],duration=600));sid=result['id'];route=result['routes'][0];self.assertIsNotNone(route['departure_suggestion']);original=copy.deepcopy(route['steps']);oldid=route['stages'][0]['id']
  selected=self.call('/api/sessions/'+sid+'/progress',dict(participant=0,action='timing',basis='suggested'));r=selected['routes'][0];self.assertEqual(r['stages'][0]['planned_start'],r['departure_suggestion']['departure']);self.assertNotEqual(r['stages'][0]['id'],oldid);self.assertEqual(r['steps'],original);self.assertEqual(selected['window_start'],result['window_start'])
 def test_17_malformed_shared_inputs_and_unrelated_history(self):
  self.denied(400,lambda:self.call('/api/shared',{'participants':['invalid record']}))
  plain=self.call('/api/meetings',{'participants':[self.person()],'candidates':['c_path']});id,d,sid,c,g=self.published();self.denied(404,lambda:self.send(c,'/api/sessions/'+plain['id']));self.denied(404,lambda:self.send(c,'/api/sessions/'+plain['id']+'/export'))
  self.assertEqual(self.send(c,'/api/sessions')['meetings'],[]);self.assertEqual(len(self.send(c,'/api/shared')['meetings']),1)
 def test_18_compact_selected_transit_does_not_return_route_snapshots(self):
  from unittest.mock import patch
  fixture=json.loads((ROOT/'output/review/usability-20261129/fixture.json').read_text());sid='c'*32;data=fixture['result'];self.assertEqual(data['routes'][0]['departure_suggestion']['kind'],'transit')
  with contextlib.closing(connect(self.path)) as db:
   with db:db.execute('INSERT INTO sessions(id,request_json,result_json,owner_guest_id) VALUES (?,?,?,?)',(sid,json.dumps(fixture['request']),json.dumps(data),self.guest['id']))
  chosen=self.call('/api/sessions/'+sid+'/progress',dict(participant=0,action='timing',basis='suggested'))
  with patch('server.load',side_effect=AssertionError('No inventory on status refresh')):status=self.call('/api/sessions/'+sid+'/status')
  self.assertNotIn('tracking_journey',status['routes'][0]['progress']);self.assertTrue(status['routes'][0]['has_tracking_snapshot']);self.assertNotIn('steps',status['routes'][0]);self.assertNotIn('report_events',status['routes'][0]);self.assertEqual(status['routes'][0]['status']['tracking_departure'],chosen['routes'][0]['departure_suggestion']['departure']);self.assertEqual(chosen['routes'][0]['steps'],data['routes'][0]['steps'])
if __name__=='__main__':unittest.main(verbosity=2)
