from pathlib import Path
import contextlib,gc,hashlib,json,os,subprocess,sys,tempfile,threading
from http.server import ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];WORK=ROOT/'output/review/stabilize-20261129';WORK.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
from store import initialize
from server import handler
mode=sys.argv[1] if len(sys.argv)>1 else 'browser'
with tempfile.TemporaryDirectory(prefix='state-',dir=WORK) as tmp:
 db=Path(tmp)/'test.sqlite';initialize(db)
 http=ThreadingHTTPServer(('127.0.0.1',0),handler(db));http.daemon_threads=True;t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
 env={**os.environ,'APP_URL':'http://127.0.0.1:'+str(http.server_port),'UI_ARTIFACTS':str(WORK.resolve()),'NODE_PATH':r'C:\Users\bolua\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules','CHROMIUM_PATH':r'C:\Program Files\Google\Chrome\Application\chrome.exe','BROWSER_SIZE':'mobile' if mode=='mobile' else ''}
 try:
  with (WORK/(mode+'-server.log')).open('w',encoding='utf-8') as log,contextlib.redirect_stderr(log):
   with (WORK/(mode+'.log')).open('w',encoding='utf-8') as result:r=subprocess.run(['node',str(Path(__file__).with_name('stabilization_browser.cjs'))],env=env,stdout=result,stderr=subprocess.STDOUT)
  print((WORK/(mode+'.log')).read_text(encoding='utf-8'));sys.exit(r.returncode)
 finally:http.shutdown();http.server_close();t.join();gc.collect()
