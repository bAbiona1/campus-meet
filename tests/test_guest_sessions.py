"""Focused guest/security tests, disposable databases only."""
import contextlib,copy,gc,http.cookiejar,json,sqlite3,sys,tempfile,threading,time,unittest
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.request import Request,urlopen,build_opener,HTTPCookieProcessor
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1];WORK=ROOT/'output/review/guest-entry-20261129';WORK.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(ROOT))
from store import initialize,connect,resolve_guest
from server import handler
class GuestTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory(prefix='guest-tests-',dir=WORK);cls.db=Path(cls.tmp.name)/'test.sqlite';initialize(cls.db)
  cls.http=ThreadingHTTPServer(('127.0.0.1',0),handler(cls.db));cls.http.daemon_threads=True;cls.thread=threading.Thread(target=cls.http.serve_forever,daemon=True);cls.thread.start();cls.base='http://127.0.0.1:'+str(cls.http.server_port)
 @classmethod
 def tearDownClass(cls):cls.http.shutdown();cls.http.server_close();cls.thread.join();gc.collect();cls.tmp.cleanup()
 def client(self):return build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def call(self,client,path,body=None,method=None,csrf=None,origin=True,base=None,extra=None):
  base=base or self.base;headers={}
  if body is not None:headers['Content-Type']='application/json'
  if origin is not False:headers['Origin']=base if origin is True else origin
  if csrf:headers['X-CSRF-Token']=csrf
  headers.update(extra or {});req=Request(base+path,data=json.dumps(body).encode() if body is not None else None,method=method,headers=headers)
  try:
   with client.open(req) as r:return r.status,json.load(r),r.headers
  except HTTPError as e:
   with e:return e.code,json.load(e),e.headers
 def guest(self,name='Alex'):
  c=self.client();status,body,headers=self.call(c,'/api/guest',{'name':name});self.assertEqual(status,201);return c,body['guest'],headers
 def meeting(self,c,g,**extra):
  req=dict(participants=[dict(name='Stored name',start='c_path',departure=1796025600,until=1796036400,modes=['walk'])],candidates=['c_path'],objective='earliest',duration=600,horizon_hours=.5,**extra)
  status,r,_=self.call(c,'/api/meetings',req,csrf=g['csrf_token']);self.assertEqual(status,201,r);return r['id']
 def test_01_cookie_and_opaque_storage(self):
  c,g,h=self.guest();cookie=h['Set-Cookie'];self.assertIn('HttpOnly',cookie);self.assertIn('SameSite=Lax',cookie);self.assertIn('Max-Age=2592000',cookie);self.assertNotIn('Secure',cookie)
  token=cookie.split(';')[0].split('=',1)[1];self.assertEqual(len(token),43)
  with contextlib.closing(connect(self.db)) as db:row=db.execute('SELECT token_hash,expires_at,created_at FROM guest_sessions WHERE id=?',(g['id'],)).fetchone()
  self.assertNotEqual(row[0],token);self.assertAlmostEqual(row[1]-row[2],30*86400);self.assertEqual(self.call(c,'/api/guest')[1]['guest']['id'],g['id']);self.assertIsNone(self.call(self.client(),'/api/guest')[1]['guest'])
 def test_02_names_validation_and_distinct_identity(self):
  self.assertEqual(self.call(self.client(),'/api/guest',{'name':'   '})[0],400)
  a,ga,_=self.guest('Same');b,gb,_=self.guest('Same');self.assertNotEqual(ga['id'],gb['id']);self.assertEqual(ga['display_name'],gb['display_name'])
 def test_03_ownership_and_spoofed_body(self):
  a,ga,_=self.guest();b,gb,_=self.guest();id=self.meeting(a,ga);bid=self.meeting(b,gb,guest_id=ga['id'],owner_guest_id=ga['id'])
  self.assertEqual([m['id'] for m in self.call(a,'/api/sessions')[1]['meetings']],[id]);self.assertEqual([m['id'] for m in self.call(b,'/api/sessions')[1]['meetings']],[bid])
  with contextlib.closing(connect(self.db)) as db:self.assertEqual(db.execute('SELECT owner_guest_id FROM sessions WHERE id=?',(bid,)).fetchone()[0],gb['id'])
  self.assertEqual(self.call(a,'/api/sessions/'+id)[0],200);self.assertEqual(self.call(self.client(),'/api/sessions/'+id)[0],401)
 def test_04_cross_guest_read_write_delete_export_tracking(self):
  a,ga,_=self.guest();b,gb,_=self.guest();id=self.meeting(a,ga)
  for tail in ['', '/export','/tracking','/progress','/recalculate']:
   self.assertEqual(self.call(b,'/api/sessions/'+id+tail)[0],404,tail)
  for path,body,method in [('/api/sessions/'+id+'/progress',dict(participant=0,action='start'),'POST'),('/api/sessions/'+id+'/recalculate',{},'POST'),('/api/sessions/'+id,None,'DELETE')]:self.assertEqual(self.call(b,path,body,method,gb['csrf_token'])[0],404)
  self.assertEqual(self.call(a,'/api/sessions/'+id)[0],200)
 def test_05_csrf_and_cross_site(self):
  c,g,_=self.guest();id=self.meeting(c,g);path='/api/sessions/'+id+'/progress';body=dict(participant=0,action='start')
  for csrf,origin in [(None,True),('wrong',True),(g['csrf_token'],'https://evil.example'),(g['csrf_token'],False)]:self.assertEqual(self.call(c,path,body,csrf=csrf,origin=origin)[0],403)
  self.assertEqual(self.call(self.client(),'/api/guest',{'name':'x'},origin='https://evil.example')[0],403)
  self.assertEqual(self.call(c,path,body,csrf=g['csrf_token'])[0],200)
 def test_06_expiry_retains_owned_records(self):
  c,g,_=self.guest();id=self.meeting(c,g)
  with contextlib.closing(connect(self.db)) as db:
   with db:db.execute('UPDATE guest_sessions SET expires_at=? WHERE id=?',(time.time()-1,g['id']))
  self.assertEqual(self.call(c,'/api/sessions')[0],401);self.assertEqual(self.call(c,'/api/sessions/'+id)[0],401);self.assertEqual(self.call(c,'/api/sessions/'+id,None,'DELETE',g['csrf_token'])[0],401)
  with contextlib.closing(connect(self.db)) as db:self.assertIsNotNone(db.execute('SELECT 1 FROM sessions WHERE id=?',(id,)).fetchone())
  new=self.call(c,'/api/guest',{'name':'Alex'})[1]['guest'];self.assertNotEqual(new['id'],g['id']);self.assertEqual(self.call(c,'/api/sessions')[1]['meetings'],[])
 def test_07_session_persists_new_server_instance(self):
  c,g,_=self.guest();id=self.meeting(c,g);other=ThreadingHTTPServer(('127.0.0.1',0),handler(self.db));other.daemon_threads=True;t=threading.Thread(target=other.serve_forever,daemon=True);t.start()
  try:
   base='http://127.0.0.1:'+str(other.server_port);self.assertEqual(self.call(c,'/api/guest',base=base)[1]['guest']['id'],g['id']);self.assertEqual(self.call(c,'/api/sessions/'+id,base=base)[0],200)
  finally:other.shutdown();other.server_close();t.join()
 def test_08_secure_cookie_proxy_mode(self):
  http=ThreadingHTTPServer(('127.0.0.1',0),handler(self.db,True));http.daemon_threads=True;t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
  try:
   base='http://127.0.0.1:'+str(http.server_port);status,_,headers=self.call(self.client(),'/api/guest',{'name':'Secure'},base=base,origin=base.replace('http:','https:'));self.assertEqual(status,201);self.assertIn('Secure',headers['Set-Cookie'])
  finally:http.shutdown();http.server_close();t.join()
 def test_09_legacy_isolation_and_private_handover(self):
  c,g,_=self.guest();id='f'*32
  with contextlib.closing(connect(self.db)) as db:
   with db:db.execute('INSERT OR IGNORE INTO sessions(id,request_json,result_json) VALUES (?,?,?)',(id,'{}','{}'))
  self.assertNotIn(id,[m['id'] for m in self.call(c,'/api/sessions')[1]['meetings']]);self.assertEqual(self.call(c,'/api/sessions/'+id)[0],404);self.assertEqual(self.call(c,'/docs/HANDOVER.md')[0],404)
 def test_10_owned_progress_delete_and_source_guard(self):
  c,g,_=self.guest();id=self.meeting(c,g)
  self.assertEqual(self.call(c,'/api/meetings',dict(source_session_id='f'*32),csrf=g['csrf_token'])[0],404)
  status,result,_=self.call(c,'/api/sessions/'+id+'/progress',dict(participant=0,action='start'),csrf=g['csrf_token']);self.assertEqual(status,200);self.assertEqual(result['routes'][0]['status']['state'],'arrived')
  self.assertEqual(self.call(c,'/api/sessions/'+id,None,'DELETE',g['csrf_token'])[0],200)
  with contextlib.closing(connect(self.db)) as db:self.assertEqual(db.execute('SELECT count(*) FROM progress_events WHERE session=?',(id,)).fetchone()[0],0)
 def test_11_additive_migration_backup_and_idempotence(self):
  path=Path(self.tmp.name)/'legacy.sqlite';old_schema=(ROOT/'tests/fixtures/pre-guest-schema.sql').read_text(encoding='utf-8')
  with contextlib.closing(sqlite3.connect(path)) as db:
   db.executescript(old_schema)
   with db:
    db.execute('INSERT INTO metadata VALUES (?,?)',('legacy_marker','true'));db.execute('INSERT INTO sessions(id,request_json,result_json) VALUES (?,?,?)',('e'*32,'{"old":"request"}','{"old":"snapshot"}'));db.execute('INSERT INTO progress_events(session,participant,action,completed,reported_at) VALUES (?,?,?,?,?)',('e'*32,0,'start',0,1234))
   prior=db.execute('SELECT * FROM sessions').fetchall();reports=db.execute('SELECT * FROM progress_events').fetchall()
  initialize(path);initialize(path)
  backups=list((path.parent/'backups').glob('legacy-before-guest-ownership-*'));self.assertEqual(len(backups),1)
  with contextlib.closing(sqlite3.connect(path)) as db:self.assertEqual(db.execute('SELECT id,request_json,result_json,created_at FROM sessions').fetchall(),prior);self.assertEqual(db.execute('SELECT * FROM progress_events').fetchall(),reports);self.assertIsNone(db.execute('SELECT owner_guest_id FROM sessions').fetchone()[0])
  with contextlib.closing(sqlite3.connect(backups[0])) as db:self.assertNotIn('owner_guest_id',{r[1] for r in db.execute('PRAGMA table_info(sessions)')})
if __name__=='__main__':unittest.main(verbosity=2)
