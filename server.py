"""Campus Meet: Python 3.10+ standard library + IANA Europe/Paris timezone data."""
import hashlib,secrets,ssl
from contextlib import closing
from collaboration import Shared,AccessError,authorize_session,publication,membership,expected,stages,unlocked,bump,compact_route,lock_meeting,lock_session
from http.cookies import SimpleCookie,CookieError
import argparse,json,mimetypes,time,uuid,re,threading,urllib.request
from copy import deepcopy
from functools import lru_cache
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from solver import solve,progress,safe_json,walking_network,coordinated_departure,inventory_signature,tracking_route
from store import ROOT,connect,initialize,import_data,load,resolve_guest,create_guest,storage_backend,database_errors

class GuestAccess(Exception):
    def __init__(self,status,message):self.status=status;super().__init__(message)

def handler(db_path,secure_cookies=False,tile_cache_dir=None):
    tile_lock=threading.BoundedSemaphore(4)
    tile_cache_dir=Path(tile_cache_dir) if tile_cache_dir else Path(db_path).parent/'tile-cache'
    class Handler(BaseHTTPRequestHandler):
        def handle(self):
            try:super().handle()
            except (BrokenPipeError,ConnectionResetError):pass  # Normal when a map viewport cancels an old tile.
        def log_message(self,*args):pass
        def reply(self,value,status=200,headers=None):
            b=json.dumps(safe_json(value),allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');
            for key,value in (headers or {}).items():self.send_header(key,value)
            self.end_headers();self.wfile.write(b)
        def guest(self,required=True):
            try:
                cookies=SimpleCookie();cookies.load(self.headers.get('Cookie',''));token=cookies['campus_guest'].value if 'campus_guest' in cookies else None
            except CookieError:token=None
            guest=resolve_guest(db_path,token)
            if guest:
                guest['csrf_token']=hashlib.sha256(('csrf:'+token).encode()).hexdigest()
            if not guest and required:raise GuestAccess(401,'Guest session required or expired')
            return guest
        def check_origin(self):
            origin=self.headers.get('Origin');scheme='https' if secure_cookies or isinstance(self.connection,ssl.SSLSocket) else 'http'
            expected=urlparse(scheme+'://'+self.headers.get('Host',''));actual=urlparse(origin or '')
            if (actual.scheme,actual.netloc.lower())!=(expected.scheme,expected.netloc.lower()) or actual.path not in ('','/') or actual.query or actual.fragment or self.headers.get('Sec-Fetch-Site')=='cross-site':
                raise GuestAccess(403,'Cross-site writes disabled')
        def write_guest(self):
            self.check_origin();guest=self.guest()
            if not secrets.compare_digest(self.headers.get('X-CSRF-Token',''),guest['csrf_token']):raise GuestAccess(403,'Invalid request token')
            return guest
        def owned(self,id,guest):
            if not isinstance(id,str) or not re.fullmatch(r'[0-9a-f]{32}',id):raise GuestAccess(404,'Saved meeting not found')
            with closing(connect(db_path)) as db:
                authorize_session(db,id,guest['id']);row=db.execute('SELECT result_json,request_json FROM sessions WHERE id=?',(id,)).fetchone()
            if not row:raise GuestAccess(404,'Saved meeting not found')
            return row
        def status(self,id):
            row=self.owned(id,self.guest());data=json.loads(row[0]);now=time.time()
            return {'id':id,'server_time':now,'routes':[compact_route(id,i,r,data,now) for i,r in enumerate(data['routes'])]}
        def session(self,id):
            r=self.owned(id,self.guest())
            data=json.loads(r[0]);request=json.loads(r[1]);now=time.time()
            for route in data['routes']:
                limit=min(route['until'],route['departure']+request.get('horizon_hours',3)*3600)
                if (route.get('departure_suggestion') or {}).get('kind')!='transit':
                    route['departure_suggestion']=coordinated_departure(route,data['window_start'],data['duration'],limit)
                route['status']=progress(route,now,data['window_start'],data['window_end'],data.get('boarding'))
                route['stages']=stages(id,route['participant'],route)
                with closing(connect(db_path)) as db:route['stage_reports']=[dict(r) for r in db.execute('SELECT stage_id,stage_index,first_step,last_step,reported_at FROM stage_reports WHERE session=? AND participant=? ORDER BY reported_at',(id,route['participant']))]
                with closing(connect(db_path)) as db:route['report_events']=[dict(r) for r in db.execute('SELECT id,action,completed,reported_at FROM progress_events WHERE session=? AND participant=? ORDER BY id',(id,route['participant']))]
            forecasts=[r['status']['forecast_arrival'] for r in data['routes']]
            group=max(forecasts) if all(v is not None for v in forecasts) else None
            earlier=data.get('calculation_version')!='cleanup-v1' or data.get('inventory_signature')!=inventory_signature(load(db_path))
            with closing(connect(db_path)) as db:
                link=publication(db,id);shared=Shared(db_path).state(link['meeting'],self.guest()['id']) if link else None
            return {**data,'shared':shared,'meeting_name':request.get('meeting_name',''),'id':id,'saved_request':request,'earlier_data':earlier,'server_time':now,'forecast_gathering':group,'meeting_still_fits':group is not None and group+data['duration']<=data['window_end']}
        def do_GET(self):
            try:
                path=urlparse(self.path).path
                if path.startswith('/tiles/'):
                    match=re.fullmatch(r'/tiles/(\d{1,2})/(\d+)/(\d+)\.png',path)
                    if not match:return self.reply({'error':'Invalid tile'},400)
                    z,x,y=map(int,match.groups())
                    if not 0<=z<=19 or not 0<=x<2**z or not 0<=y<2**z:return self.reply({'error':'Tile outside range'},400)
                    # On-demand viewport tiles only; cache for 7 days. No prefetch or bulk-download feature.
                    cached=tile_cache_dir/str(z)/str(x)/(str(y)+'.png')
                    if cached.is_file() and time.time()-cached.stat().st_mtime<604800:
                        body=cached.read_bytes()
                    else:
                        request=urllib.request.Request(f'https://tile.openstreetmap.org/{z}/{x}/{y}.png',headers={'User-Agent':'CampusMeet-course-prototype/2.0 (local educational web application)'})
                        try:
                            with tile_lock,urllib.request.urlopen(request,timeout=10) as response:body=response.read()
                            if not body.startswith(b'\x89PNG'):raise ValueError('Tile server did not return PNG')
                            cached.parent.mkdir(parents=True,exist_ok=True);cached.write_bytes(body)
                        except Exception:return self.reply({'error':'Basemap tile unavailable; local vector context remains visible'},502)
                    self.send_response(200);self.send_header('Content-Type','image/png');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','public, max-age=604800');self.end_headers();self.wfile.write(body);return
                if path=='/api/guest':return self.reply({'guest':self.guest(False)})
                if path=='/api/shared':return self.reply({'meetings':Shared(db_path).listing(self.guest()['id'])})
                shared_match=re.fullmatch(r'/api/shared/([0-9a-f]{32})(/status)?',path)
                if shared_match:return self.reply(Shared(db_path).state(shared_match[1],self.guest()['id'],bool(shared_match[2])))
                invite_match=re.fullmatch(r'/api/invitations/([A-Za-z0-9_-]+)',path)
                if invite_match:return self.reply(Shared(db_path).preview(invite_match[1],(self.guest(False) or {}).get('id')))
                if path=='/api/health':return self.reply({'ok':True})
                if path=='/api/sessions':
                    with connect(db_path) as db:rows=db.execute('SELECT id,created_at,result_json,request_json FROM sessions WHERE owner_guest_id=? ORDER BY created_at DESC,id DESC',(self.guest()['id'],)).fetchall()
                    summaries=[]
                    for row in rows:
                        saved=json.loads(row['result_json']);destination=saved.get('destination');label=saved.get('node_snapshots',{}).get(destination,{}).get('public_label') or saved.get('node_labels',{}).get(destination,destination)
                        if destination=='restaurant_path' and isinstance(label,str) and label.startswith('Restaurant · '):label='Earlier saved location — identity needs review'
                        participants=list(dict.fromkeys(route.get('name') for route in saved.get('routes',[]) if isinstance(route,dict) and route.get('name')))
                        with closing(connect(db_path)) as db:link=publication(db,row['id'])
                        summaries.append(dict(shared_meeting=link['meeting'] if link else None,meeting_name=json.loads(row['request_json']).get('meeting_name',''),id=row['id'],created_at=row['created_at'],destination=destination,label=label,objective=saved.get('objective'),window_start=saved.get('window_start'),participants=participants))
                    return self.reply({'meetings':summaries})
                if path=='/api/network':
                    n=load(db_path)
                    coverage={}
                    for s in ('bus','train'):
                        dates=sorted({d for key,v in n['services'].items() if key.startswith(s+':') for d,state in v['exceptions'].items() if state==1})
                        coverage[s]={'from':dates[0] if dates else None,'until':dates[-1] if dates else None}
                    return self.reply({k:v for k,v in n.items() if k not in ('trips','services')}|{'scheduled_trips':len(n['trips']),'coverage':coverage})
                if path=='/api/matrix':
                    value=parse_qs(urlparse(self.path).query,keep_blank_values=True).get('allow_unverified',['false'])
                    if len(value)!=1 or value[0] not in ('true','false'):raise ValueError('Matrix access setting must be true or false')
                    allow=value[0]=='true';edges,c=walking_network(load(db_path),allow)
                    return self.reply({**{k:v for k,v in c.items() if k!='alternatives'},'scope':'walking_only','allow_unverified':allow,'direct_edges':edges})
                if path.startswith('/api/sessions/'):
                    guest=self.guest();match=re.fullmatch(r'/api/sessions/([0-9a-f]{32})(/.*)?',path)
                    if not match:raise GuestAccess(404,'Saved meeting not found')
                    self.owned(match.group(1),guest)
                    if match.group(2)=='/status':return self.reply(self.status(match.group(1)))
                    if match.group(2):return self.reply({'error':'Endpoint not found'},404)
                    return self.reply(self.session(match.group(1)))
                if path.startswith('/api/'):return self.reply({'error':'Endpoint not found'},404)
                base=ROOT/'docs' if path.startswith('/docs/') else ROOT/'static';rel=path[6:] if path.startswith('/docs/') else path.lstrip('/') or 'index.html';file=(base/rel).resolve()
                if not file.is_relative_to(base.resolve()) or not file.is_file():return self.reply({'error':'File not found'},404)
                if base==ROOT/'docs' and file.name.lower()=='handover.md':return self.reply({'error':'File not found'},404)
                b=file.read_bytes();self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(file.name)[0] or 'application/octet-stream');self.send_header('Content-Length',str(len(b)));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(b)
            except (GuestAccess,AccessError) as e:self.reply({'error':str(e)},e.status)
            except (ValueError,TypeError,KeyError) as e:self.reply({'error':str(e)},400)
        def do_POST(self):
            try:
                self.check_origin()
                if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':raise ValueError('Expected application/json')
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=200000:raise ValueError('Invalid request size')
                def constant(x):raise ValueError('Non-finite JSON values are invalid')
                req=json.loads(self.rfile.read(size),parse_constant=constant)
                if not isinstance(req,dict):raise ValueError('Expected JSON object')
                path=urlparse(self.path).path
                if path=='/api/guest':
                    current=self.guest(False)
                    if current:
                        if not secrets.compare_digest(self.headers.get('X-CSRF-Token',''),current['csrf_token']):raise GuestAccess(403,'Invalid request token')
                        return self.reply({'guest':current})
                    guest,token=create_guest(db_path,req.get('name'))
                    cookie=SimpleCookie();cookie['campus_guest']=token;cookie['campus_guest']['httponly']=True;cookie['campus_guest']['path']='/';cookie['campus_guest']['samesite']='Lax';cookie['campus_guest']['max-age']=30*86400
                    if secure_cookies or isinstance(self.connection,ssl.SSLSocket):cookie['campus_guest']['secure']=True
                    guest['csrf_token']=hashlib.sha256(('csrf:'+token).encode()).hexdigest()
                    return self.reply({'guest':guest},201,{'Set-Cookie':cookie.output(header='').strip()})
                guest=self.write_guest()
                if path=='/api/shared':return self.reply(Shared(db_path).create(guest['id'],req),201)
                shared_match=re.fullmatch(r'/api/shared/([0-9a-f]{32})/(personal|options|members|invitations|calculate|delete)',path)
                if shared_match:
                    shared=Shared(db_path);id,kind=shared_match.groups()
                    if kind in ('personal','options','members'):value=shared.edit(id,guest['id'],req,kind)
                    elif kind=='invitations':value=shared.invite(id,guest['id'],req)
                    elif kind=='calculate':value=shared.calculate(id,guest['id'],req)
                    else:value=shared.remove(id,guest['id'],req)
                    return self.reply(value)
                invite_match=re.fullmatch(r'/api/invitations/([A-Za-z0-9_-]+)/accept',path)
                if invite_match:return self.reply(Shared(db_path).accept(invite_match[1],guest['id']))
                if path=='/api/meetings':
                    title=req.get('meeting_name','')
                    if not isinstance(title,str) or len(title.strip())>100:raise ValueError('Meeting name must be at most 100 characters')
                    if 'meeting_name' in req:req['meeting_name']=title.strip()
                    if req.get('source_session_id') is not None:self.owned(req['source_session_id'],guest)

                    result=solve(load(db_path),req)
                    if not result['feasible']:return self.reply(result)
                    id=uuid.uuid4().hex
                    with connect(db_path) as db:db.execute('INSERT INTO sessions(id,request_json,result_json,owner_guest_id) VALUES (?,?,?,?)',(id,json.dumps(req),json.dumps(result,allow_nan=False),guest['id']))
                    return self.reply(self.session(id),201)
                if path.startswith('/api/sessions/'):
                    match=re.fullmatch(r'/api/sessions/([0-9a-f]{32})(/.*)?',path)
                    if not match:raise GuestAccess(404,'Saved meeting not found')
                    self.owned(match.group(1),guest)
                if re.fullmatch(r'/api/sessions/[0-9a-f]{32}/progress',path):
                    id=path.split('/')[3];i=req.get('participant');action=req.get('action')
                    if type(i) is not int or action not in ('start','advance','board','timing','stage'):raise ValueError('Invalid progress action')
                    with connect(db_path) as db:
                        db.execute('BEGIN IMMEDIATE')
                        link=publication(db,id)
                        if link:lock_meeting(db,link['meeting'])
                        lock_session(db,id)
                        shared=authorize_session(db,id,guest['id']);row=db.execute('SELECT result_json,request_json FROM sessions WHERE id=?',(id,)).fetchone()
                        if not row:return self.reply({'error':'Saved meeting not found'},404)
                        result=json.loads(row[0])
                        if not 0<=i<len(result['routes']):raise ValueError('Unknown participant')
                        original_route=result['routes'][i];r=tracking_route(original_route);p=original_route['progress'];now=time.time()
                        if shared:
                            if i!=shared['slot']:raise AccessError(403,'You can report only your own journey')
                            if action=='stage' and db.execute('SELECT 1 FROM stage_reports WHERE session=? AND participant=? AND stage_id=?',(id,i,req.get('stage_id'))).fetchone():return self.reply(self.session(id))
                            if action=='start' and p['started_at'] is not None:return self.reply(self.session(id))
                            expected(shared,req)
                            if id!=shared['published_session'] or shared['published_revision']!=shared['revision']:raise AccessError(409,'Inputs changed. The organiser must explicitly recalculate before tracking.')
                        elif action=='stage' and db.execute('SELECT 1 FROM stage_reports WHERE session=? AND participant=? AND stage_id=?',(id,i,req.get('stage_id'))).fetchone():return self.reply(self.session(id))

                        if action=='timing':
                            if p['started_at'] is not None:raise ValueError('Choose tracking timing before starting')
                            basis=req.get('basis')
                            if basis not in ('original','suggested'):raise ValueError('Choose original or suggested timing')
                            if basis=='original':
                                p.pop('tracking_departure',None);p.pop('tracking_journey',None)
                            else:
                                original=json.loads(row[1]);limit=min(original_route['until'],original_route['departure']+original.get('horizon_hours',3)*3600)
                                suggestion=original_route.get('departure_suggestion')
                                if not suggestion or suggestion.get('kind')!='transit':suggestion=coordinated_departure(original_route,result['window_start'],result['duration'],limit)
                                if suggestion is None:raise ValueError('No feasible departure suggestion is stored for this journey')
                                p['tracking_departure']=suggestion['departure']
                                if suggestion.get('kind')=='transit':
                                    p['tracking_journey']={k:deepcopy(suggestion[k]) for k in ('departure','arrival','time','steps','services','distance','known_distance','unknown_distance_steps')}
                        elif action=='start':
                            if p['started_at'] is not None:raise ValueError('Already started')
                            p['started_at']=now
                        elif action=='stage':
                            if p['started_at'] is None:raise ValueError('Start journey first')
                            current=next((g for g in stages(id,i,original_route) if not g['completed']),None)
                            if not current or req.get('stage_id')!=current['id']:raise AccessError(409,'The next stage changed. Refresh before reporting.')
                            first=p['completed'];p['completed']=current['last']+1;p.pop('boarded_step',None)
                            db.execute('INSERT INTO stage_reports VALUES (?,?,?,?,?,?,?)',(id,i,current['id'],current['index'],first,current['last'],now))
                        elif action=='board':
                            if p['started_at'] is None or p['completed']>=len(r['steps']) or r['steps'][p['completed']]['mode'] not in ('bus','train'):
                                raise ValueError('Boarding report requires a started journey at a bus/train step')
                            if p.get('boarded_step')==p['completed']:raise ValueError('Boarding already reported')
                            p['boarded_step']=p['completed'];p['boarded_at']=now
                        else:
                            if p['started_at'] is None or p['completed']>=len(r['steps']):raise ValueError('Start first; arrived journeys cannot advance')
                            current_step=r['steps'][p['completed']]
                            p['completed']+=1
                            if current_step['mode']=='wait' and p['completed']<len(r['steps']) and r['steps'][p['completed']]['mode'] in ('bus','train'):
                                p['boarded_step']=p['completed'];p['boarded_at']=now
                            elif p.get('boarded_step') is not None and p['boarded_step']<p['completed']:
                                p['boarded_step']=None
                        if action!='timing':p['reported_at']=now
                        event=action+':'+req['basis'] if action=='timing' else action
                        if shared:
                            if action=='start':db.execute('UPDATE shared_meetings SET locked_at=COALESCE(locked_at,?) WHERE id=?',(now,shared['id']))
                            bump(db,shared['id'])
                        db.execute('UPDATE sessions SET result_json=? WHERE id=?',(json.dumps(result),id));db.execute('INSERT INTO progress_events(session,participant,action,completed,reported_at) VALUES (?,?,?,?,?)',(id,i,event,p['completed'],now))
                    return self.reply(self.session(id))
                self.reply({'error':'Endpoint not found'},404)
            except (GuestAccess,AccessError) as e:self.reply({'error':str(e)},e.status)
            except (ValueError,TypeError,KeyError) as e:self.reply({'error':str(e)},400)
            except database_errors():self.reply({'error':'Database update failed and was rolled back'},500)
        def do_DELETE(self):
            try:
                guest=self.write_guest()
                path=urlparse(self.path).path
                match=re.fullmatch(r'/api/sessions/([0-9a-f]{32})',path)
                if not match:return self.reply({'error':'Endpoint not found'},404)
                id=match.group(1)
                with connect(db_path) as db:
                    db.execute('BEGIN IMMEDIATE')
                    authorize_session(db,id,guest['id'])
                    if publication(db,id):raise AccessError(409,'Delete the shared meeting through its organiser controls')
                    lock_session(db,id)
                    row=db.execute('SELECT result_json FROM sessions WHERE id=? AND owner_guest_id=?',(id,guest['id'])).fetchone()
                    if not row:
                        db.rollback()
                        return self.reply({'error':'Saved meeting not found'},404)
                    saved=json.loads(row[0]);destination=saved.get('destination')
                    label=saved.get('node_snapshots',{}).get(destination,{}).get('public_label') or saved.get('node_labels',{}).get(destination,destination)
                    participants=list(dict.fromkeys(route.get('name') for route in saved.get('routes',[]) if isinstance(route,dict) and route.get('name')))
                    db.execute('DELETE FROM stage_reports WHERE session=?',(id,))
                    db.execute('DELETE FROM progress_events WHERE session=?',(id,))
                    db.execute('DELETE FROM sessions WHERE id=?',(id,))
                    db.commit()
                return self.reply({'deleted':True,'id':id,'destination':destination,'label':label,'window_start':saved.get('window_start'),'participants':participants})
            except (GuestAccess,AccessError) as e:self.reply({'error':str(e)},e.status)
            except database_errors():
                return self.reply({'error':'Database update failed and was rolled back'},500)
    return Handler

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8000);p.add_argument('--db',type=Path,default=ROOT/'database/campus.db');p.add_argument('--import-data',type=Path);p.add_argument('--secure-cookies',action='store_true',help='Use Secure cookies behind an HTTPS reverse proxy');a=p.parse_args()
    if storage_backend()=='sqlite':
        initialize(a.db)
        if a.import_data:import_data(a.db,json.loads(a.import_data.read_text(encoding='utf-8')))
    elif a.import_data:
        raise SystemExit('--import-data is available only with SQLite storage')
    from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
    try:ZoneInfo('Europe/Paris')
    except ZoneInfoNotFoundError:raise SystemExit('Timezone data missing. Run: python -m pip install tzdata')
    server=ThreadingHTTPServer(('127.0.0.1',a.port),handler(a.db,a.secure_cookies));print(f'Campus Meet: http://localhost:{a.port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
