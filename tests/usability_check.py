"""One focused desktop/mobile pass using retained journeys and disposable DBs."""
from pathlib import Path
import contextlib,copy,gc,json,os,subprocess,sys,tempfile,threading,uuid
from http.server import ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];HERE=Path(__file__).parent;WORK=ROOT/'output/review/usability-20261129';WORK.mkdir(parents=True,exist_ok=True)
fixture=json.loads((WORK/'fixture.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(ROOT))
from store import initialize,connect
from server import handler
with tempfile.TemporaryDirectory(prefix='usability-',dir=WORK) as tmp:
 db=Path(tmp)/'test.sqlite';initialize(db)
 class TestHandler(handler(db)):
  def do_POST(self):
   if self.path!='/__test_seed':return super().do_POST()
   guest=self.write_guest();self.rfile.read(int(self.headers.get('Content-Length','0')))
   result=copy.deepcopy(fixture['result'])
   for r in result['routes']:r['progress']=dict(started_at=None,completed=0,reported_at=None)
   id=uuid.uuid4().hex
   with contextlib.closing(connect(db)) as c:
    with c:c.execute('INSERT INTO sessions(id,request_json,result_json,owner_guest_id) VALUES (?,?,?,?)',(id,json.dumps(fixture['request']),json.dumps(result),guest['id']))
   return self.reply({'id':id})
 http=ThreadingHTTPServer(('127.0.0.1',0),TestHandler);http.daemon_threads=True;t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
 finish='finish' in sys.argv
 resume='track' in sys.argv or 'mobile' in sys.argv
 if resume and not (WORK/'desktop-ui-checks.json').exists():
  checks=[line[5:] for line in (WORK/'browser.log').read_text(encoding='utf-8').splitlines() if line.startswith('PASS desktop:')];assert len(checks)==2
  (WORK/'desktop-ui-checks.json').write_text(json.dumps(checks),encoding='utf-8')
 mobile='mobile' in sys.argv
 if mobile and not (WORK/'desktop-checks.json').exists():
  checks=json.loads((WORK/'desktop-ui-checks.json').read_text());checks += [line[5:] for line in (WORK/'remaining-browser.log').read_text(encoding='utf-8').splitlines() if line.startswith('PASS desktop:')];assert len(checks)==3
  (WORK/'desktop-checks.json').write_text(json.dumps(checks),encoding='utf-8')
 env={**os.environ,'APP_URL':'http://127.0.0.1:'+str(http.server_port),'UI_ARTIFACTS':str(WORK.resolve()),'NODE_PATH':r'C:\Users\bolua\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules','CHROMIUM_PATH':r'C:\Program Files\Google\Chrome\Application\chrome.exe','USABILITY_RESUME_TRACK':'1' if resume else '','USABILITY_MOBILE':'1' if mobile else ''}
 try:
  with (WORK/'browser-server.log').open('w',encoding='utf-8') as log,contextlib.redirect_stderr(log):
   logfile=WORK/('desktop-finish.log' if finish else 'mobile-browser.log' if mobile else 'remaining-browser.log' if resume else 'browser.log')
   with logfile.open('w',encoding='utf-8') as results:r=subprocess.run(['node',str(HERE/('usability_finish.cjs' if finish else 'usability_browser.cjs'))],env=env,stdout=results,stderr=subprocess.STDOUT)
  print(logfile.read_text(encoding='utf-8'));sys.exit(r.returncode)
 finally:http.shutdown();http.server_close();t.join();gc.collect()
