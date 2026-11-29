from pathlib import Path
import contextlib,gc,os,sys,tempfile,threading,subprocess
from http.server import ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];HERE=Path(__file__).parent;WORK=ROOT/'output/review/collaboration-20261129';WORK.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(ROOT))
from store import initialize
from server import handler
with tempfile.TemporaryDirectory(prefix='shared-browser-',dir=WORK) as tmp:
 db=Path(tmp)/'test.sqlite';initialize(db);http=ThreadingHTTPServer(('127.0.0.1',0),handler(db));http.daemon_threads=True;t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
 env={**os.environ,'APP_URL':'http://127.0.0.1:'+str(http.server_port),'UI_ARTIFACTS':str(WORK.resolve()),'NODE_PATH':r'C:\Users\bolua\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules','CHROMIUM_PATH':r'C:\Program Files\Google\Chrome\Application\chrome.exe'}
 try:
  with (WORK/'browser-server.log').open('w',encoding='utf-8') as errors,contextlib.redirect_stderr(errors):
   mode='state' if 'state' in sys.argv else 'browser'
   with (WORK/(mode+'.log')).open('w',encoding='utf-8') as log:r=subprocess.run(['node',str(HERE/('collaboration_state.cjs' if mode=='state' else 'collaboration_browser.cjs'))],env=env,stdout=log,stderr=subprocess.STDOUT)
  print((WORK/(mode+'.log')).read_text(encoding='utf-8'));sys.exit(r.returncode)
 finally:http.shutdown();http.server_close();t.join();gc.collect()
