"""Disposable guest-entry browser runner; no working meetings/calculations."""
import contextlib,gc,json,os,subprocess,sys,tempfile,threading
from pathlib import Path
from http.server import ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];WORK=ROOT/'output/review/guest-entry-20261129';WORK.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
from store import initialize,connect
from server import handler
with tempfile.TemporaryDirectory(prefix='entry-browser-',dir=WORK) as tmp:
 db=Path(tmp)/'test.sqlite';initialize(db)
 class TestHandler(handler(db)):
  def do_GET(self):
   if self.path=='/__test_expire':
    guest=self.guest()
    with contextlib.closing(connect(db)) as c:
     with c:c.execute('UPDATE guest_sessions SET expires_at=0 WHERE id=?',(guest['id'],))
    return self.reply({'expired':True})
   return super().do_GET()
 http=ThreadingHTTPServer(('127.0.0.1',0),TestHandler);http.daemon_threads=True;t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
 env={**os.environ,'APP_URL':'http://127.0.0.1:'+str(http.server_port),'UI_ARTIFACTS':str(WORK.resolve()),'NODE_PATH':r'C:\Users\bolua\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules','CHROMIUM_PATH':r'C:\Program Files\Google\Chrome\Application\chrome.exe'}
 try:
  mode='visual' if 'visual' in sys.argv else 'browser'
  with (WORK/(mode+'-server.log')).open('w',encoding='utf-8') as log,contextlib.redirect_stderr(log):
   with (WORK/(mode+'.log')).open('w',encoding='utf-8') as results:r=subprocess.run(['node',str(Path(__file__).with_name('guest_entry_'+mode+'.cjs'))],env=env,stdout=results,stderr=subprocess.STDOUT)
  print((WORK/(mode+'.log')).read_text(encoding='utf-8'));sys.exit(r.returncode)
 finally:http.shutdown();http.server_close();t.join();gc.collect()
