"""Shared drafts, membership and genuine stage endpoints; routing stays in solver.py."""
import copy,hashlib,json,math,re,secrets,time,uuid
from contextlib import closing
from solver import tracking_route,progress,solve
from store import connect,load,lock_sql

class AccessError(Exception):
 def __init__(self,status,message):self.status=status;super().__init__(message)

def groups(steps):
 """Same ordered walking groups and transit-associated waiting as the UI."""
 raw=[]
 for i,s in enumerate(steps):
  if raw and raw[-1]['mode']=='walk' and s['mode']=='walk':
   raw[-1].update(last=i,seconds=raw[-1]['seconds']+s['seconds'],destination=s['destination'],estimated=raw[-1]['estimated'] or s.get('quality')=='unverified' or s.get('requires_estimates') is True)
  else:raw.append(dict(first=i,last=i,mode=s['mode'],seconds=s['seconds'],origin=s['origin'],destination=s['destination'],line=s.get('line'),estimated=s.get('quality')=='unverified' or s.get('requires_estimates') is True))
 out=[];pending=[]
 for g in raw:
  if g['mode']=='wait' or g['mode']=='walk' and g['seconds']==0:pending.append(g);continue
  out.append({**g,'first':pending[0]['first'] if pending else g['first'],'seconds':g['seconds']+sum(p['seconds'] for p in pending),'waiting':sum(p['seconds'] for p in pending if p['mode']=='wait'),'estimated':g['estimated'] or any(p['estimated'] for p in pending)});pending=[]
 if pending:
  if out:out[-1].update(last=pending[-1]['last'],seconds=out[-1]['seconds']+sum(p['seconds'] for p in pending))
  else:out.append({**pending[0],'last':pending[-1]['last'],'seconds':sum(p['seconds'] for p in pending)})
 return out

def stages(session_id,index,route):
 r=tracking_route(route);p=route['progress'];shift=p.get('tracking_departure',route['departure'])-route['departure'] if not p.get('tracking_journey') else 0;steps=[{**s,'planned_start':s['planned_start']+shift,'planned_end':s['planned_end']+shift} for s in r['steps']];fingerprint=json.dumps([(s.get('id'),s.get('event_id'),s['planned_start'],s['planned_end']) for s in steps],separators=(',',':'))
 return [dict(g,index=i,id=hashlib.sha256(f'{session_id}:{index}:{fingerprint}:{i}'.encode()).hexdigest(),completed=p['completed']>g['last'],partial=g['first']<p['completed']<=g['last'],planned_start=steps[g['first']]['planned_start'],planned_end=steps[g['last']]['planned_end']) for i,g in enumerate(groups(steps))]

def membership(db,meeting,guest):
 row=db.execute('SELECT s.*,m.slot FROM shared_meetings s JOIN shared_members m ON m.meeting=s.id WHERE s.id=? AND m.guest=?',(meeting,guest)).fetchone()
 if not row:raise AccessError(404,'Shared meeting not found')
 return dict(row)

def publication(db,session):return db.execute('SELECT meeting FROM shared_publications WHERE session=?',(session,)).fetchone()
def lock_meeting(db,meeting):db.execute(lock_sql('SELECT id FROM shared_meetings WHERE id=?'),(meeting,))
def lock_session(db,session):db.execute(lock_sql('SELECT id FROM sessions WHERE id=?'),(session,))
def authorize_session(db,session,guest):
 shared=publication(db,session)
 if shared:return membership(db,shared['meeting'],guest)
 if not db.execute('SELECT 1 FROM sessions WHERE id=? AND owner_guest_id=?',(session,guest)).fetchone():raise AccessError(404,'Saved meeting not found')
 return None

def organizer(s,guest):
 if s['organizer']!=guest:raise AccessError(403,'Only the organiser can do that')
def expected(s,req):
 if type(req.get('version')) is not int or req['version']!=s['version']:raise AccessError(409,'This meeting changed. Refresh shared state, review your unsaved edits and try again.')
def unlocked(s):
 if s['locked_at'] is not None:raise AccessError(409,'Tracking has started. Planning is locked; create a separate new plan.')
def bump(db,id,planning=False):db.execute('UPDATE shared_meetings SET version=version+1,revision=revision+? WHERE id=?',(int(planning),id))
def valid_name(name):
 if not isinstance(name,str) or not 1<=len(name.strip())<=80:raise ValueError('Enter a participant name (1–80 characters)')
 return name.strip()
def personal(network,p):
 if not isinstance(p,dict):raise ValueError('Personal details required')
 p={k:copy.deepcopy(p.get(k)) for k in ('name','start','departure','until','modes')};p['name']=valid_name(p['name'])
 n=next((n for n in network['nodes'] if n['id']==p['start'] and n.get('selectable') and not n.get('retired')),None)
 if not n:raise ValueError('Choose a current public starting place')
 if any(type(p[k]) not in (int,float) or not math.isfinite(p[k]) or not 0<=p[k]<=4102444800 for k in ('departure','until')) or p['until']<p['departure']:raise ValueError('Enter valid departure and availability times, in order')
 if not isinstance(p['modes'],list) or 'walk' not in p['modes'] or any(m not in ('walk','bus','train') for m in p['modes']):raise ValueError('Choose walking, bus and/or train')
 return p
def options(network,req):
 value={k:copy.deepcopy(req[k]) for k in ('meeting_name','duration','horizon_hours','objective','allow_unverified','boarding','candidates') if k in req}
 title=value.get('meeting_name','')
 if not isinstance(title,str) or len(title.strip())>100:raise ValueError('Meeting name must be at most 100 characters')
 value['meeting_name']=title.strip()
 # Reuse solver input validation without route computation: an empty candidate
 # list still validates all options, but would build matrices; validate here instead.
 if value.get('objective','earliest') not in ('earliest','minimax'):raise ValueError('Unknown meeting objective')
 for key,low,high in [('duration',0,14400),('horizon_hours',.5,3)]:
  v=value.get(key,600 if key=='duration' else 3)
  if type(v) not in (int,float) or not math.isfinite(v) or not low<=v<=high:raise ValueError('Invalid '+key)
 if type(value.get('allow_unverified',True)) is not bool:raise ValueError('Access flag must be boolean')
 b=value.get('boarding',{'bus':60,'train':120})
 if not isinstance(b,dict) or any(type(b.get(k)) not in (int,float) or not math.isfinite(b[k]) or not 0<=b[k]<=1800 for k in ('bus','train')):raise ValueError('Invalid boarding allowances')
 if 'candidates' in value and (not isinstance(value['candidates'],list) or any(c not in {n['id'] for n in network['nodes'] if n.get('meeting_allowed') and not n.get('retired')} for c in value['candidates'])):raise ValueError('Unknown meeting candidate')
 return value

def compact_route(session_id,index,route,data,now):
 p=route['progress']
 return dict(participant=index,progress={k:v for k,v in p.items() if k!='tracking_journey'},has_tracking_snapshot=bool(p.get('tracking_journey')),status=progress(route,now,data['window_start'],data['window_end'],data.get('boarding')),stages=stages(session_id,index,route))

class Shared:
 def __init__(self,path):self.path=path
 def state(self,id,guest,compact=False):
  with closing(connect(self.path)) as db:
   s=membership(db,id,guest);members=db.execute('SELECT * FROM shared_members WHERE meeting=? ORDER BY slot',(id,)).fetchall()
   response=dict(id=id,version=s['version'],revision=s['revision'],published_session=s['published_session'],stale=s['published_session'] is not None and s['published_revision']!=s['revision'],locked=s['locked_at'] is not None,role='organiser' if s['organizer']==guest else 'participant',my_slot=s['slot'],meeting_name=json.loads(s['options_json']).get('meeting_name',''))
   response['members']=[]
   for m in members:
    invited=db.execute('SELECT 1 FROM shared_invitations WHERE meeting=? AND slot=? AND revoked=0 AND expires_at>?',(id,m['slot'],time.time())).fetchone()
    item=dict(slot=m['slot'],name=m['name'],is_you=m['slot']==s['slot'],joined=m['guest'] is not None,state='Ready' if m['ready'] else 'Invited' if not m['guest'] and invited else 'Details needed')
    if not compact:item['details']=json.loads(m['details_json']) if m['details_json'] else None
    response['members'].append(item)
   if not compact:response['options']=json.loads(s['options_json'])
   if compact and s['published_session']:
    row=db.execute('SELECT result_json FROM sessions WHERE id=?',(s['published_session'],)).fetchone();data=json.loads(row[0]);now=time.time()
    response['routes']=[compact_route(s['published_session'],i,r,data,now) for i,r in enumerate(data['routes'])]
   return response
 def listing(self,guest):
  with closing(connect(self.path)) as db:ids=[r[0] for r in db.execute('SELECT meeting FROM shared_members WHERE guest=? ORDER BY meeting',(guest,))]
  return [self.state(id,guest,True)|{'routes':[]} for id in ids]
 def create(self,guest,req):
  net=load(self.path);opts=options(net,req);people=req.get('participants')
  if not isinstance(people,list) or not 1<=len(people)<=8 or any(not isinstance(p,dict) for p in people):raise ValueError('Choose 1–8 participant records')
  names=[valid_name(p.get('name')) for p in people];id=uuid.uuid4().hex
  try:own=personal(net,people[0])
  except ValueError:own=None
  with closing(connect(self.path)) as db,db:
   db.execute('INSERT INTO shared_meetings(id,organizer,options_json) VALUES (?,?,?)',(id,guest,json.dumps(opts)))
   for i,name in enumerate(names):db.execute('INSERT INTO shared_members(meeting,slot,guest,name,details_json,ready) VALUES (?,?,?,?,?,?)',(id,i,guest if i==0 else None,name,json.dumps(own) if i==0 and own else None,int(i==0 and own is not None)))
  return self.state(id,guest)
 def edit(self,id,guest,req,kind):
  net=load(self.path)
  with closing(connect(self.path)) as db,db:
   db.execute('BEGIN IMMEDIATE');lock_meeting(db,id);s=membership(db,id,guest);expected(s,req);unlocked(s)
   if kind=='personal':
    if req.get('slot',s['slot'])!=s['slot']:raise AccessError(403,'You can edit only your own details')
    p=personal(net,req.get('details'));db.execute('UPDATE shared_members SET name=?,details_json=?,ready=1 WHERE meeting=? AND slot=?',(p['name'],json.dumps(p),id,s['slot']))
   elif kind=='options':organizer(s,guest);db.execute('UPDATE shared_meetings SET options_json=? WHERE id=?',(json.dumps(options(net,req.get('options',{}))),id))
   elif kind=='members':
    organizer(s,guest);slot=db.execute('SELECT count(*) FROM shared_members WHERE meeting=?',(id,)).fetchone()[0]
    if slot>=8:raise ValueError('Maximum eight participants')
    db.execute('INSERT INTO shared_members(meeting,slot,name) VALUES (?,?,?)',(id,slot,valid_name(req.get('name'))))
   bump(db,id,True)
  return self.state(id,guest)
 def invite(self,id,guest,req):
  with closing(connect(self.path)) as db,db:
   db.execute('BEGIN IMMEDIATE');lock_meeting(db,id);s=membership(db,id,guest);organizer(s,guest);expected(s,req);unlocked(s)
   slot=req.get('slot');m=db.execute('SELECT * FROM shared_members WHERE meeting=? AND slot=?',(id,slot)).fetchone() if type(slot) is int else None
   if not m:raise ValueError('Unknown participant slot')
   if m['guest']:raise AccessError(409,'This participant has already joined')
   name=valid_name(req.get('name',m['name']));db.execute('UPDATE shared_members SET name=? WHERE meeting=? AND slot=?',(name,id,slot))
   db.execute('UPDATE shared_invitations SET revoked=1 WHERE meeting=? AND slot=?',(id,slot))
   if req.get('revoke'):
    bump(db,id,name!=m['name']);token=None
   else:
    token=secrets.token_urlsafe(32);db.execute('INSERT INTO shared_invitations(token_hash,meeting,slot,expires_at) VALUES (?,?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),id,slot,time.time()+7*86400));bump(db,id,name!=m['name'])
  return {'invitation_token':token,'expires_in':7*86400,'shared':self.state(id,guest)}
 def token(self,db,token):
  if not isinstance(token,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',token):raise AccessError(404,'Invalid invitation')
  row=db.execute('SELECT i.*,m.name,s.options_json FROM shared_invitations i JOIN shared_members m ON m.meeting=i.meeting AND m.slot=i.slot JOIN shared_meetings s ON s.id=i.meeting WHERE token_hash=?',(hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
  if not row:raise AccessError(404,'Invalid invitation')
  if row['revoked']:raise AccessError(410,'This invitation was revoked; ask for a replacement')
  if row['expires_at']<=time.time():raise AccessError(410,'This invitation expired. If already joined, use Saved meetings; otherwise ask for a replacement')
  return row
 def preview(self,token,guest=None):
  with closing(connect(self.path)) as db:
   row=self.token(db,token)
   if row['claimed_by'] and row['claimed_by']!=guest:raise AccessError(409,'This invitation has already been claimed')
   return dict(meeting_name=json.loads(row['options_json']).get('meeting_name') or 'Untitled meeting',participant_name=row['name'],claimed_by_you=row['claimed_by']==guest if guest else False)
 def accept(self,token,guest):
  with closing(connect(self.path)) as db,db:
   db.execute('BEGIN IMMEDIATE')
   if not isinstance(token,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',token):self.token(db,token)
   candidate=db.execute('SELECT meeting FROM shared_invitations WHERE token_hash=?',(hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
   if candidate:lock_meeting(db,candidate['meeting'])
   row=self.token(db,token)
   if row['claimed_by']:
    if row['claimed_by']!=guest:raise AccessError(409,'This invitation has already been claimed')
    id=row['meeting']
   else:
    own=db.execute('SELECT slot FROM shared_members WHERE meeting=? AND guest=?',(row['meeting'],guest)).fetchone()
    if own:raise AccessError(409,'You already occupy another participant slot in this meeting. Your identity was not changed.')
    s=db.execute('SELECT * FROM shared_meetings WHERE id=?',(row['meeting'],)).fetchone();unlocked(s)
    if db.execute('SELECT guest FROM shared_members WHERE meeting=? AND slot=?',(row['meeting'],row['slot'])).fetchone()[0]:raise AccessError(409,'Participant already joined')
    db.execute('UPDATE shared_members SET guest=? WHERE meeting=? AND slot=?',(guest,row['meeting'],row['slot']));db.execute('UPDATE shared_invitations SET claimed_by=? WHERE token_hash=?',(guest,row['token_hash']));id=row['meeting'];bump(db,id)
  return self.state(id,guest)
 def calculate(self,id,guest,req):
  with closing(connect(self.path)) as db:
   s=membership(db,id,guest);organizer(s,guest);expected(s,req);unlocked(s)
   members=db.execute('SELECT * FROM shared_members WHERE meeting=? ORDER BY slot',(id,)).fetchall()
   if any(not m['ready'] or not m['guest'] for m in members):raise AccessError(409,'Everyone must join and save valid personal details before calculation')
   request=json.loads(s['options_json'])|{'participants':[json.loads(m['details_json']) for m in members]}
  result=solve(load(self.path),request)
  with closing(connect(self.path)) as db,db:
   db.execute('BEGIN IMMEDIATE');lock_meeting(db,id);current=membership(db,id,guest);expected(current,req);unlocked(current)
   if not result['feasible']:return dict(result=result,shared=self.state(id,guest))
   sid=uuid.uuid4().hex;db.execute('INSERT INTO sessions(id,request_json,result_json,owner_guest_id) VALUES (?,?,?,?)',(sid,json.dumps(request),json.dumps(result,allow_nan=False),guest));db.execute('INSERT INTO shared_publications VALUES (?,?,?)',(sid,id,current['revision']));db.execute('UPDATE shared_meetings SET published_session=?,published_revision=revision,version=version+1 WHERE id=?',(sid,id))
  return dict(session_id=sid,shared=self.state(id,guest))
 def remove(self,id,guest,req):
  with closing(connect(self.path)) as db,db:
   db.execute('BEGIN IMMEDIATE');lock_meeting(db,id);s=membership(db,id,guest);organizer(s,guest);expected(s,req)
   ids=[r[0] for r in db.execute('SELECT session FROM shared_publications WHERE meeting=?',(id,))]
   db.execute('DELETE FROM shared_meetings WHERE id=?',(id,))
   for sid in ids:db.execute('DELETE FROM progress_events WHERE session=?',(sid,));db.execute('DELETE FROM sessions WHERE id=?',(sid,))
  return {'deleted':True,'id':id}
