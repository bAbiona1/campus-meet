"""Focused meeting metadata checks, all writes on disposable DBs."""
import contextlib,copy,json,sys,unittest
from pathlib import Path
from urllib.request import Request,build_opener,HTTPCookieProcessor
from urllib.error import HTTPError
from http.cookiejar import CookieJar
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tests'),str(ROOT)]
import test_project as f
from store import connect
class MeetingTitleTests(unittest.TestCase):
 setUp=f.DatabaseHttpTests.setUp
 tearDown=f.DatabaseHttpTests.tearDown
 cleanup_tmp=f.DatabaseHttpTests.cleanup_tmp
 call=f.DatabaseHttpTests.call
 def request(self,**extra):
  t=f.stamp();return dict(participants=[f.person('Display name','c_path',t,t+3600,['walk'])],candidates=['c_path'],duration=600,objective='earliest',horizon_hours=1,**extra)
 def snapshot(self,id):
  with contextlib.closing(connect(self.path)) as db:return db.execute('SELECT request_json,result_json FROM sessions WHERE id=?',(id,)).fetchone()
 def test_title_is_request_metadata_without_route_changes(self):
  plain=self.call('/api/meetings',self.request());named=self.call('/api/meetings',self.request(meeting_name='  Project catch-up  '))
  self.assertEqual(named['meeting_name'],'Project catch-up');self.assertEqual(named['saved_request']['meeting_name'],'Project catch-up')
  self.assertEqual(json.loads(self.snapshot(plain['id'])[1]),json.loads(self.snapshot(named['id'])[1]));self.assertNotIn('meeting_name',json.loads(self.snapshot(named['id'])[1]))
  listing={s['id']:s for s in self.call('/api/sessions')['meetings']};self.assertEqual(listing[named['id']]['meeting_name'],'Project catch-up');self.assertEqual(listing[plain['id']]['meeting_name'],'')
 def test_legacy_untitled_snapshot_and_progress_remain_unchanged(self):
  saved=self.call('/api/meetings',self.request());req,result=self.snapshot(saved['id']);old=json.loads(result);old.pop('calculation_version',None)
  with contextlib.closing(connect(self.path)) as db:
   with db:db.execute('UPDATE sessions SET result_json=? WHERE id=?',(json.dumps(old),saved['id']))
  before=tuple(self.snapshot(saved['id']));restored=self.call('/api/sessions/'+saved['id']);self.assertEqual(restored['meeting_name'],'');self.assertTrue(restored['earlier_data']);self.assertEqual(restored['routes'][0]['steps'],old['routes'][0]['steps']);self.assertEqual(tuple(self.snapshot(saved['id'])),before)
 def test_title_validation_and_safe_literal_storage(self):
  title='<img src=x onerror=alert(1)>';saved=self.call('/api/meetings',self.request(meeting_name=title));self.assertEqual(saved['meeting_name'],title)
  for invalid in ['x'*101,42,None]:
   with self.assertRaises(HTTPError) as e:self.call('/api/meetings',self.request(meeting_name=invalid))
   self.assertEqual(e.exception.code,400);e.exception.close()
 def test_ownership_is_preserved_for_named_meetings(self):
  saved=self.call('/api/meetings',self.request(meeting_name='Private title'));other=build_opener(HTTPCookieProcessor(CookieJar()))
  def call(path,body=None,method=None,csrf=None):
   headers={'Origin':self.base,'Content-Type':'application/json'}
   if csrf:headers['X-CSRF-Token']=csrf
   with other.open(Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)) as r:return json.load(r)
  guest=call('/api/guest',{'name':'Test guest'})['guest'];self.assertEqual(call('/api/sessions')['meetings'],[])
  for method,tail,body in [('GET','',None),('GET','/export',None),('DELETE','',None),('POST','/progress',{'participant':0,'action':'start'})]:
   with self.assertRaises(HTTPError) as e:call('/api/sessions/'+saved['id']+tail,body,method,guest['csrf_token'])
   self.assertEqual(e.exception.code,404);e.exception.close()
  with self.assertRaises(HTTPError) as e:call('/api/meetings',self.request(source_session_id=saved['id'],meeting_name='Overwrite attempt'),csrf=guest['csrf_token'])
  self.assertEqual(e.exception.code,404);e.exception.close();self.assertEqual(self.call('/api/sessions/'+saved['id'])['meeting_name'],'Private title')
if __name__=='__main__':unittest.main(verbosity=2)
