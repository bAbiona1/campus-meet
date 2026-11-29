"""Repeated X/Y/Z closure. Timetable events turn time-dependent waits into fixed arc costs."""
import math,hashlib,json
from copy import deepcopy
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo


def add_distance(a,b):
    return None if a is None or b is None else a+b


def closure(nodes,edges):
    ids=[n['id'] for n in nodes];ix={v:i for i,v in enumerate(ids)}
    if len(ids)!=len(ix) or len(ids)>180:raise ValueError('Event graph exceeds 180 nodes; shorten the planning horizon')
    initial=[[dict(time=0 if x==z else math.inf,distance=0 if x==z else math.inf,description='',edges=[]) for z in ids] for x in ids]
    for e in edges:
        if e['origin']==e['destination']:raise ValueError('Physical/event self-loop is not allowed')
        if type(e['seconds']) not in (int,float) or not math.isfinite(e['seconds']) or e['seconds']<0:raise ValueError('Arc time must be finite and nonnegative')
        if e['metres'] is not None and (type(e['metres']) not in (int,float) or not math.isfinite(e['metres']) or e['metres']<0):raise ValueError('Arc distance must be nonnegative or explicitly unknown')
        x,z=ix[e['origin']],ix[e['destination']]
        if e['seconds']<initial[x][z]['time']:
            initial[x][z]=dict(time=e['seconds'],distance=e['metres'],description=e['description'],edges=[e['id']])
    m=deepcopy(initial);modified=True;updates=[]
    while modified:
        modified=False;changed=0
        for x in range(len(ids)):
            for y in range(len(ids)):
                for z in range(len(ids)):
                    xy,yz,xz=m[x][y],m[y][z],m[x][z]
                    if xy['time']+yz['time']<xz['time']:
                        m[x][z]=dict(time=xy['time']+yz['time'],distance=add_distance(xy['distance'],yz['distance']),description='\n'.join(s for s in (xy['description'],yz['description']) if s),edges=xy['edges']+yz['edges'])
                        modified=True;changed+=1
        updates.append(changed)
    return dict(ids=ids,initial=initial,completed=m,passes=len(updates),updates=updates)


def active(service,day):
    date=day.strftime('%Y%m%d');exception=service['exceptions'].get(date)
    if exception is not None:return exception==1
    c=service.get('calendar')
    return bool(c and c['start_date']<=date<=c['end_date'] and c[['monday','tuesday','wednesday','thursday','friday','saturday','sunday'][day.weekday()]]=='1')


def instantiate(network,start,end,modes):
    tz=ZoneInfo('Europe/Paris');day=datetime.fromtimestamp(start,tz).date()-timedelta(days=1);last=datetime.fromtimestamp(end,tz).date();out=[]
    def epoch(date,clock):
        h,m,s=map(int,clock.split(':'))
        return (datetime(date.year,date.month,date.day,tzinfo=tz)+timedelta(hours=h,minutes=m,seconds=s)).timestamp()
    while day<=last:
        for t in network['trips']:
            if t['mode'] not in modes or not active(network['services'][t['service']],day):continue
            departure,arrival=epoch(day,t['departure']),epoch(day,t['arrival'])
            if arrival<departure:raise ValueError('Invalid timetable: arrival precedes departure; use GTFS 24+ hour times for overnight trips')
            if start<=departure<=end and arrival<=end:
                out.append({**t,'event_id':t['id']+':'+str(day),'departure_epoch':departure,'arrival_epoch':arrival})
        day+=timedelta(days=1)
    out.sort(key=lambda t:(t['departure_epoch'],t['id']))
    if len(out)>72:raise ValueError('More than 72 scheduled rides in this window. Shorten the horizon or select fewer modes; no trips were silently discarded.')
    return out


def requires_access_estimates(edge):
    return edge['quality']=='unverified' or edge.get('requires_estimates') is True


def inventory_signature(network):
    values={k:sorted(network.get(k,[]),key=lambda row:row['id']) for k in ('nodes','edges','trips')}
    values['services']=network.get('services',{})
    return hashlib.sha256(json.dumps(values,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def boarding_after_walk(steps,amount):
    """Shared minor-access preparation counts toward the selected margin."""
    return max(0,amount-(60 if any(s.get('shared_access_allowance') for s in steps) else 0))


def walking_network(network,allow_unverified):
    edges=[e for e in network['edges'] if allow_unverified or not requires_access_estimates(e)]
    if not any(e.get('shared_access_allowance') for e in edges):return edges,closure(network['nodes'],edges)
    # Two accounting states, not new physical locations. A complete walking
    # transfer pays the shared allowance once, however many interfaces it uses.
    nodes=[dict(id=str(state)+':'+n['id']) for state in (0,1) for n in network['nodes']]
    expanded=[];original={}
    for e in edges:
        for state in (0,1):
            target=1 if e.get('shared_access_allowance') else state
            id=str(state)+':'+e['id'];original[id]=e['id']
            expanded.append({**e,'id':id,'origin':str(state)+':'+e['origin'],'destination':str(target)+':'+e['destination'],
                             'seconds':0 if state and e.get('shared_access_allowance') else e['seconds']})
    c=closure(nodes,expanded);ix={id:i for i,id in enumerate(c['ids'])}
    ids=[n['id'] for n in network['nodes']]
    def physical(cell):return {**cell,'edges':[original[e] for e in cell['edges']]}
    def matrix(stage):
        return [[physical(min((c[stage][ix['0:'+a]][ix[str(state)+':'+b]] for state in (0,1)),key=lambda v:v['time'])) for b in ids] for a in ids]
    return edges,dict(ids=ids,initial=matrix('initial'),completed=matrix('completed'),passes=c['passes'],updates=c['updates'],
                      alternatives=[[[physical(c['completed'][ix['0:'+a]][ix[str(state)+':'+b]]) for b in ids] for a in ids] for state in (0,1)],
                      accounting='Repeated matrix improvement over two allowance states; one 60-second minor-access allowance per complete walking transfer.')


def participant_routes(network,person,walk,walk_edges,horizon,buffer):
    modes=person.get('modes',['walk','bus','train'])
    rides=instantiate(network,person['departure'],horizon,modes)
    wi={id:i for i,id in enumerate(walk['ids'])};we={e['id']:e for e in walk_edges};wm=walk['completed'];arcs=[];nodes=[dict(id='start')]+[dict(id='dest:'+n['id']) for n in network['nodes']]
    def walk_to(a,b,mode=None):
        choices=[layer[wi[a]][wi[b]] for layer in walk['alternatives']] if mode and 'alternatives' in walk else [wm[wi[a]][wi[b]]]
        return min(choices,key=lambda path:path['time']+margin(path,mode)) if mode else choices[0]
    def walk_steps(path,at):
        steps=[];counted=False
        for eid in path['edges']:
            e=we[eid];seconds=e['seconds']
            if e.get('shared_access_allowance'):
                if counted:seconds=0
                counted=True
            steps.append({**e,'seconds':seconds,'allowance_already_counted':bool(e.get('shared_access_allowance') and seconds==0),'planned_start':at,'planned_end':at+seconds});at+=seconds
        return steps
    def margin(path,mode):
        return boarding_after_walk([we[e] for e in path['edges']],buffer[mode])
    def arc(a,b,seconds,steps):
        distance=0
        for s in steps:distance=add_distance(distance,s['metres'])
        arcs.append(dict(id='a'+str(len(arcs)),origin=a,destination=b,seconds=seconds,metres=distance,description='\n'.join(s['description'] for s in steps),steps=steps))
    def wait_step(place,at,until,boarding_seconds):
        return dict(id='wait',origin=place,destination=place,seconds=until-at,metres=0,mode='wait',description='Wait at '+place+' until the scheduled departure (includes remaining boarding margin).',geometry=None,quality='computed',source='schedule',planned_start=at,planned_end=until,boarding_seconds=boarding_seconds)
    for n in network['nodes']:
        path=walk_to(person['start'],n['id'])
        if math.isfinite(path['time']):arc('start','dest:'+n['id'],path['time'],walk_steps(path,person['departure']))
    for i,t in enumerate(rides):
        dep,arr=t['departure_epoch'],t['arrival_epoch'];nodes.extend([dict(id=f'd{i}'),dict(id=f'r{i}')])
        step=dict(id=t['id'],origin=t['origin'],destination=t['destination'],seconds=arr-dep,metres=t['metres'],mode=t['mode'],description=f"Take {t['mode']} {t['line']} towards {t.get('headsign') or t['destination']}; alight at {t['destination']}.",geometry=t['geometry'],quality=t['quality'],source=t['source'],planned_start=dep,planned_end=arr,line=t['line'])
        arc(f'd{i}',f'r{i}',arr-dep,[step])
        path=walk_to(person['start'],t['origin'],t['mode']);ready=person['departure']+path['time'];boarding=margin(path,t['mode'])
        if ready+boarding<=dep:
            steps=walk_steps(path,person['departure'])
            if dep>ready:steps.append(wait_step(t['origin'],ready,dep,boarding))
            arc('start',f'd{i}',dep-person['departure'],steps)
        for n in network['nodes']:
            path=walk_to(t['destination'],n['id'])
            if math.isfinite(path['time']):arc(f'r{i}','dest:'+n['id'],path['time'],walk_steps(path,arr))
    for i,t in enumerate(rides):
        for j,u in enumerate(rides):
            if i==j:continue
            path=walk_to(t['destination'],u['origin'],u['mode']);ready=t['arrival_epoch']+path['time'];dep=u['departure_epoch']
            boarding=margin(path,u['mode'])
            if ready+boarding<=dep:
                steps=walk_steps(path,t['arrival_epoch'])
                if dep>ready:steps.append(wait_step(u['origin'],ready,dep,boarding))
                arc(f'r{i}',f'd{j}',dep-t['arrival_epoch'],steps)
    c=closure(nodes,arcs);ai={a['id']:a for a in arcs};ix={id:i for i,id in enumerate(c['ids'])};routes={}
    for n in network['nodes']:
        path=c['completed'][0][ix['dest:'+n['id']]]
        if not math.isfinite(path['time']):continue
        # Bound the complete elapsed journey, including waits and final walking.
        # solve supplies min(availability end, departure + search horizon).
        arrival=person['departure']+path['time']
        if arrival>horizon:continue
        steps=[deepcopy(s) for eid in path['edges'] for s in ai[eid]['steps']]
        for k,s in enumerate(steps):s['step']=k
        routes[n['id']]=dict(time=path['time'],distance=path['distance'],steps=steps,arrival=arrival)
    return routes,dict(nodes=len(nodes),rides=len(rides),passes=c['passes'],updates=c['updates'])


def explain_failure(network,people,candidates,routes,allow,duration):
    """Explain exclusions without changing routes or inventing usable connections.

    Structural matrices ignore dates only to distinguish a stored network gap
    from timetable constraints. They are never used to produce a travel plan.
    """
    structural={}
    def topology(modes,include_estimates):
        key=(tuple(sorted(modes)),include_estimates)
        if key not in structural:
            edges=[e for e in network['edges'] if include_estimates or not requires_access_estimates(e)]
            edges=edges+[dict(id='topology:'+t['id'],origin=t['origin'],destination=t['destination'],seconds=0,metres=None,description='',mode=t['mode']) for t in network['trips'] if t['mode'] in modes and t['origin']!=t['destination']]
            structural[key]=closure(network['nodes'],edges)
        return structural[key]
    def linked(person,dest,include_estimates):
        c=topology(person['modes'],include_estimates);ix={v:i for i,v in enumerate(c['ids'])}
        return math.isfinite(c['completed'][ix[person['start']]][ix[dest]]['time'])
    latest=min(p['until'] for p in people);destinations=[]
    for n in candidates:
        members=[]
        for i,(p,rs) in enumerate(zip(people,routes)):
            route=rs.get(n['id']);arrival=route['arrival'] if route else None
            if route:
                code='available' if arrival+duration<=latest else 'time_window'
            elif not linked(p,n['id'],allow):
                code='disabled_access' if not allow and linked(p,n['id'],True) else 'network_gap'
            else:code='schedule_or_time'
            members.append(dict(participant=i,name=p['name'],start=p['start'],code=code,arrival=arrival))
        destinations.append(dict(destination=n['id'],participants=members))
    code='no_candidates' if not candidates else 'time_window' if any(all(m['arrival'] is not None for m in d['participants']) for d in destinations) else 'no_common_destination'
    messages={'no_candidates':'No meeting places selected. Select at least one possible destination.',
              'time_window':'A common place can be reached, but there is not enough shared time for the meeting.',
              'no_common_destination':'No selected place can be reached by everyone with these connections, modes and times.'}
    return dict(code=code,message=messages[code],destinations=destinations,window_end=latest)


def solve(network,request):
    people=request.get('participants');objective=request.get('objective','earliest')
    if not isinstance(people,list) or not 1<=len(people)<=8:raise ValueError('Choose 1–8 participants')
    if objective not in ('minimax','earliest'):raise ValueError('Unknown meeting objective')
    ids={n['id'] for n in network['nodes']};duration=request.get('duration',600);hours=request.get('horizon_hours',3)
    def finite(v):return type(v) in (int,float) and math.isfinite(v)
    if not finite(duration) or not 0<=duration<=14400:raise ValueError('Meeting duration must be 0–240 minutes')
    if not finite(hours) or not .5<=hours<=3:raise ValueError('Planning horizon must be 0.5–3 hours')
    allow=request.get('allow_unverified',True)
    if type(allow) is not bool:raise ValueError('Access assumptions flag must be true or false')
    node_by_id={n['id']:n for n in network['nodes']}
    for p in people:
        if not isinstance(p,dict) or p.get('start') not in ids:raise ValueError('Choose a known starting place')
        start=node_by_id[p['start']]
        if start.get('retired',False):raise ValueError('This saved location is retired; review and choose a current public starting place')
        if not isinstance(p.get('name'),str) or not 1<=len(p['name'].strip())<=80:raise ValueError('Enter a participant name (1–80 characters)')
        if any(not finite(p.get(k)) or not 0<=p[k]<=4102444800 for k in ('departure','until')) or p['until']<p['departure']:raise ValueError('Enter valid departure and availability times, in order')
        modes=p.get('modes')
        if not isinstance(modes,list) or 'walk' not in modes or not set(modes)<= {'walk','bus','train'}:raise ValueError('Walking is required for access; choose walking, bus and/or train')
    buffer=request.get('boarding',{'bus':60,'train':120})
    if not isinstance(buffer,dict) or any(not finite(buffer.get(k)) or not 0<=buffer[k]<=1800 for k in ('bus','train')):raise ValueError('Bus/train boarding allowances must be 0–1800 seconds')
    candidates=[n for n in network['nodes'] if n.get('meeting_allowed') and not n.get('retired',False)]
    chosen_ids=request.get('candidates')
    if chosen_ids is not None:
        if not isinstance(chosen_ids,list) or not set(chosen_ids)<= {n['id'] for n in candidates}:raise ValueError('Unknown or unsuitable meeting candidate')
        candidates=[n for n in candidates if n['id'] in chosen_ids]
    else:
        # Room selection is the caller's confirmation that the classroom is free.
        candidates=[n for n in candidates if n['id']!='room212']
    walk_edges,walk=walking_network(network,allow);routes=[];diagnostics=[];cache={}
    for p in people:
        end=min(p['until'],p['departure']+hours*3600);key=(p['start'],p['departure'],end,tuple(sorted(p['modes'])))
        if key not in cache:cache[key]=participant_routes(network,p,walk,walk_edges,end,buffer)
        r,d=cache[key];routes.append(r);diagnostics.append(d)
    options=[];comparison=[]
    for n in candidates:
        members=[dict(participant=i,time=r[n['id']]['time'] if n['id'] in r else None,arrival=r[n['id']]['arrival'] if n['id'] in r else None) for i,r in enumerate(routes)]
        item=dict(destination=n['id'],participants=members,feasible=False,max_time=None,window_start=None)
        comparison.append(item)
        if any(n['id'] not in r for r in routes):
            item['reason']='Not reachable by everyone within the selected conditions'
            continue
        earliest=max(r[n['id']]['arrival'] for r in routes);latest=min(p['until'] for p in people)
        worst=max(r[n['id']]['time'] for r in routes)
        item.update(max_time=worst,window_start=earliest)
        if earliest+duration>latest:
            item['reason']='Not enough shared time for the meeting'
            continue
        item.update(feasible=True,reason='Available')
        options.append(dict(destination=n['id'],max_time=worst,window_start=earliest,window_end=latest,latest_start=latest-duration,score=worst if objective=='minimax' else earliest))
    options.sort(key=lambda o:(o['score'],o['destination']))
    base=dict(feasible=bool(options),objective=objective,allow_unverified=allow,duration=duration,diagnostics=diagnostics,walking_passes=walk['passes'],walking_updates=walk['updates'],scope='finite supplied network and timetable; no live disruption feed',boarding=buffer,comparison=comparison)
    if not options:
        failure=explain_failure(network,people,candidates,routes,allow,duration)
        return {**base,'reason':failure['message'],'failure':failure}
    best=options[0];out=[]
    for i,(p,rs) in enumerate(zip(people,routes)):
        r=deepcopy(rs[best['destination']]);known=sum(s['metres'] for s in r['steps'] if s['metres'] is not None)
        out.append({**r,'participant':i,'name':p['name'].strip(),'start':p['start'],'departure':p['departure'],'until':p['until'],'modes':p['modes'],'known_distance':known,'unknown_distance_steps':sum(s['metres'] is None for s in r['steps']),'progress':{'started_at':None,'completed':0,'reported_at':None},'warnings':list(dict.fromkeys(s['evidence'] for s in r['steps'] if requires_access_estimates(s)))})
        out[-1]['journey_limit']=min(p['until'],p['departure']+hours*3600)
        out[-1]['departure_suggestion']=coordinated_departure(out[-1],best['window_start'],duration,network=network,boarding=buffer)
        out[-1]['transit_suggestion_checked']=any(s['mode'] in ('bus','train') for s in r['steps'])
    return {**base,**best,'ties':[o['destination'] for o in options if o['score']==best['score']],'options':options,'routes':out,'node_labels':{n['id']:n['label'] for n in network['nodes']},'node_snapshots':{n['id']:deepcopy(n) for n in network['nodes']},'inventory_revision':network.get('mobility_revision'),'inventory_signature':inventory_signature(network),'calculation_version':'cleanup-v1'}


def coordinated_departure(route,meeting,duration,limit=None,network=None,boarding=None):
    """Optional advice after selection; the existing walking shift is unchanged."""
    if network is not None and any(s['mode'] in ('bus','train') for s in route['steps']):
        return scheduled_departure(network,route,meeting,duration,boarding or {'bus':60,'train':120},limit)
    if not route['steps'] or any(s['mode']!='walk' for s in route['steps']):return None
    departure=meeting-route['time']
    cutoff=route.get('journey_limit',limit if limit is not None else route['until'])
    if departure<=route['departure'] or meeting>cutoff or meeting+duration>route['until']:return None
    return dict(departure=departure,arrival=meeting,delay=departure-route['departure'],basis='same stored walking duration; approximate, not a guaranteed arrival')


def scheduled_departure(network,route,meeting,duration,boarding,limit=None):
    """Latest departure on the fixed physical route, using dated services.

    A backwards timetable scan keeps one best suffix per vehicle event. For a
    fixed first event the latest departure is fixed; earliest final arrival
    breaks ties. No matrix, route search, objective or physical cost changes.
    """
    cutoff=min(meeting,route.get('journey_limit',limit if limit is not None else route['until']),route['until'])
    # A last arriver may still remove origin waiting before the same vehicle.
    if route['arrival']>meeting or meeting+duration>route['until']:return None
    walks=[[]];legs=[]
    for step in route['steps']:
        if step['mode']=='walk':walks[-1].append(step)
        elif step['mode'] in ('bus','train'):legs.append(step);walks.append([])
        elif step['mode']!='wait':return None
    if not legs:return None
    walking=[sum(s['seconds'] for s in section) for section in walks]
    margins=[boarding_after_walk(walks[i],boarding[leg['mode']]) for i,leg in enumerate(legs)]
    rides=instantiate(network,route['departure'],cutoff,route['modes'])
    # Same ordered boarding/alighting points, mode, line, source and recorded
    # geometry. A differently shaped known route is not silently substituted.
    def matches(t,leg):
        return all(t.get(k)==leg.get(k) for k in ('mode','line','origin','destination','source','geometry'))
    candidates=[[t for t in rides if matches(t,leg)] for leg in legs]
    suffix=[]
    for i in range(len(legs)-1,-1,-1):
        states=[]
        for t in candidates[i]:
            if i==len(legs)-1:
                arrival=t['arrival_epoch']+walking[-1]
                if arrival<=cutoff:states.append(dict(chain=[t],arrival=arrival))
            else:
                connections=[s for s in suffix if t['arrival_epoch']+walking[i+1]+margins[i+1]<=s['chain'][0]['departure_epoch']]
                if connections:
                    best=min(connections,key=lambda s:(s['arrival'],tuple(u['event_id'] for u in s['chain'])))
                    states.append(dict(chain=[t]+best['chain'],arrival=best['arrival']))
        suffix=states
    valid=[]
    for s in suffix:
        departure=s['chain'][0]['departure_epoch']-walking[0]-margins[0]
        if departure>route['departure']:valid.append({**s,'departure':departure})
    if not valid:return None
    best=min(valid,key=lambda s:(-s['departure'],s['arrival'],tuple(t['event_id'] for t in s['chain'])))
    steps=[];at=best['departure'];services=[]
    def append(step,seconds):
        nonlocal at
        steps.append({**deepcopy(step),'seconds':seconds,'planned_start':at,'planned_end':at+seconds,'step':len(steps)});at+=seconds
    for i,t in enumerate(best['chain']):
        for step in walks[i]:append(step,step['seconds'])
        if t['departure_epoch']>at:
            append(dict(id='wait',origin=t['origin'],destination=t['origin'],metres=0,mode='wait',description='Wait until the scheduled departure (includes remaining boarding margin).',geometry=None,quality='computed',source='schedule',boarding_seconds=margins[i]),t['departure_epoch']-at)
        append(dict(id=t['id'],origin=t['origin'],destination=t['destination'],metres=t['metres'],mode=t['mode'],line=t['line'],description=f"Take {t['mode']} {t['line']} towards {t.get('headsign') or t['destination']}; alight at {t['destination']}.",geometry=t['geometry'],quality=t['quality'],source=t['source'],service=t['service'],event_id=t['event_id']),t['arrival_epoch']-t['departure_epoch'])
        services.append({k:t[k] for k in ('id','event_id','service','mode','line','origin','destination','departure_epoch','arrival_epoch')})
    for step in walks[-1]:append(step,step['seconds'])
    distance=0
    for step in steps:distance=add_distance(distance,step['metres'])
    return dict(kind='transit',departure=best['departure'],arrival=best['arrival'],time=best['arrival']-best['departure'],delay=best['departure']-route['departure'],wait=meeting-best['arrival'],steps=steps,services=services,distance=distance,
                known_distance=sum(s['metres'] for s in steps if s['metres'] is not None),unknown_distance_steps=sum(s['metres'] is None for s in steps),
                basis='Same ordered walking edges and ride corridors/lines; published dated services and current planning allowances. Approximate access and real-world arrival are not guaranteed.')


def tracking_route(route):
    """Use an explicitly selected schedule snapshot, leaving the original intact."""
    chosen=route['progress'].get('tracking_journey')
    return {**route,**chosen} if chosen is not None else route


def progress(route,now,meeting,window_end,boarding=None):
    """Project from the last reported checkpoint, never from each refresh time.

    A five-minute stale threshold is presentation policy, not movement evidence.
    Overdue/unreported checkpoints make the current ETA unknown; the dated last
    projection stays available. Only a completed arrival is an actual arrival.
    """
    route=tracking_route(route)
    p=route['progress'];done=p['completed'];steps=route['steps'];started=p['started_at'] is not None
    arrived=started and done==len(steps)
    departure=p.get('tracking_departure',route['departure']);shift=departure-route['departure']
    expected_arrival=route['arrival']+shift
    asof=(p.get('reported_at') if p.get('reported_at') is not None else p['started_at']) if started else None
    current=asof if started else departure;due=None;reason=None
    margins=boarding or {'bus':0,'train':0}
    for index,s in enumerate(steps[done:],start=done):
        if s['mode']=='wait':
            if due is None:due=max(current,s['planned_end'])
            continue
        if s['mode'] in ('bus','train'):
            if p.get('boarded_step')==index:
                current=max(current,s['planned_end'])
            else:
                previous=steps[index-1] if index else {}
                shared=0
                for access in reversed(steps[:index]):
                    if access['mode']!='walk':break
                    if access.get('shared_access_allowance'):shared=60
                margin=previous.get('boarding_seconds',margins.get(s['mode'],0)) if previous.get('mode')=='wait' else max(0,margins.get(s['mode'],0)-shared)
                if current+margin>s['planned_start']:
                    reason='connection_uncertain';current=None;break
                if now>s['planned_start']:reason='boarding_unreported'
                current=s['planned_end']
        else:current+=s['seconds']
        if due is None:due=current
    age=None if asof is None else max(0,now-asof)
    stale=not arrived and age is not None and age>300
    if arrived:
        current=p['reported_at'];reason=None
    elif reason is None:
        if not started and now>departure:reason='start_unreported'
        elif stale:reason='stale_report'
        elif started and due is not None and now>due:reason='checkpoint_unreported'
    eta=current if reason is None else None
    checkpoint=departure if done==0 else steps[done-1]['planned_end']+shift
    if p.get('boarded_step')==done and done<len(steps):checkpoint=steps[done]['planned_start']
    next_step=steps[done] if done<len(steps) else None
    state='arrived' if arrived else 'not started' if not started else 'onboard' if p.get('boarded_step')==done else 'waiting' if next_step and next_step['mode']=='wait' else 'awaiting boarding' if next_step and next_step['mode'] in ('bus','train') else 'walking'
    return dict(state=state,forecast_arrival=eta,projected_arrival=current,estimate_as_of=asof,report_age=age,report_stale=stale,uncertainty_reason=reason,
                forecast_kind='actual' if arrived else 'reported_projection' if started else 'conditional_plan',
                tracking_basis='suggested' if 'tracking_departure' in p else 'original',tracking_departure=departure,tracking_arrival=expected_arrival,
                missed_service=reason in ('boarding_unreported','connection_uncertain'),
                arrival_delta=None if eta is None else eta-expected_arrival,meeting_delta=None if eta is None else eta-meeting,
                misses_window=eta is None or eta>window_end,checkpoint_delta=None if p.get('reported_at') is None else p['reported_at']-checkpoint)


def safe_json(value):
    if isinstance(value,float) and not math.isfinite(value):return None
    if isinstance(value,dict):return {k:safe_json(v) for k,v in value.items()}
    if isinstance(value,list):return [safe_json(v) for v in value]
    return value
