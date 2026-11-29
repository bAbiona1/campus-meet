"""Fixed-route scheduled advice; synthetic timetables, no working DB writes."""
import copy,itertools,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import test_project as f
from solver import solve,scheduled_departure,progress
from store import import_data,connect


def service(id,a,b,departure,arrival,line='T',mode='bus',calendar='s'):
    return {**f.ride(id,a,b,departure,arrival,mode),'line':line,'service':calendar}


def bus_fixture():
    n=f.network('ABCMZ',[f.edge('A','B',120),f.edge('C','M',60),f.edge('Z','M',2400)],
                [service('early','B','C','09:03:00','09:10:00'),service('later','B','C','09:23:00','09:32:00'),service('too-late','B','C','09:39:00','09:45:00')],copy.deepcopy(f.SERVICE))
    t=f.stamp();req=dict(participants=[f.person('Bus traveller','A',t,t+7200),f.person('Walker','Z',t,t+7200,['walk'])],candidates=['M'],duration=600,horizon_hours=1,boarding={'bus':60,'train':120})
    n.update(title='Synthetic transit advice regression',sources=[dict(id='test',title='Synthetic test timetable',supports='Test only',reviewed='2026-11-29')],missing=[],default_date='2026-10-26')
    for i,node in enumerate(n['nodes']):node.update(source='test',selectable=True,kind='place',floor=0,coord=[47.495+i*.0001,6.804],meeting_allowed=node['id']=='M')
    return n,req


def transfer_fixture():
    n,req=bus_fixture()
    n['nodes']=f.physical(*'ABCDE MZ'.replace(' ',''))
    n['edges']=[f.edge('A','B',120),f.edge('C','D',120),f.edge('E','M',60),f.edge('Z','M',2400)]
    n['trips']=[service('bus-early','B','C','09:03:00','09:10:00'),service('bus-later','B','C','09:18:00','09:25:00'),service('bus-disconnected','B','C','09:31:00','09:38:00'),
                service('train-early','D','E','09:14:00','09:20:00','R','train'),service('train-missed','D','E','09:27:00','09:33:00','R','train'),service('train-later','D','E','09:29:00','09:35:00','R','train')]
    return n,req


class TransitSuggestionTests(unittest.TestCase):
    def test_ronke_same_belfort_train_when_original_arrival_sets_gathering_time(self):
        # Existing inventory/calendar: no synthetic or newly researched service.
        n=json.loads((ROOT/'data/network.json').read_text(encoding='utf-8'))
        t=f.stamp(clock='10:30:00');meeting=f.stamp(clock='11:22:00')
        req=dict(participants=[f.person('Ronke','belfort_entrance',t,t+10800,['walk','train'])],candidates=['mont_station_access'],duration=600,horizon_hours=3,allow_unverified=True,boarding={'bus':60,'train':120})
        result=solve(n,req);route=result['routes'][0]
        self.assertEqual((result['destination'],result['window_start']),('mont_station_access',meeting))
        self.assertEqual((route['departure'],route['arrival'],route['time']),(t,meeting,3120))
        original_train=next(step for step in route['steps'] if step['mode']=='train')
        self.assertEqual((original_train['planned_start'],original_train['planned_end']),(f.stamp(clock='11:06:00'),f.stamp(clock='11:21:00')))
        suggestion=route['departure_suggestion'];self.assertIsNotNone(suggestion)
        self.assertEqual((suggestion['departure'],suggestion['arrival'],suggestion['wait']),(f.stamp(clock='11:04:00'),meeting,0))
        self.assertEqual([s['id'] for s in suggestion['services']],[original_train['id']])
        self.assertEqual(suggestion['services'][0]['departure_epoch'],f.stamp(clock='11:06:00'))
        prefix=suggestion['steps'][:next(i for i,s in enumerate(suggestion['steps']) if s['mode']=='train')]
        self.assertEqual(sum(s['seconds'] for s in prefix if s['mode']=='walk'),60)
        self.assertEqual(sum(s['boarding_seconds'] for s in prefix if s['mode']=='wait'),60)
        self.assertEqual(suggestion['time'],1080)
        self.assertEqual([(s['id'],s['seconds']) for s in route['steps'] if s['mode']=='walk'],[(s['id'],s['seconds']) for s in suggestion['steps'] if s['mode']=='walk'])
        tracked=copy.deepcopy(route)
        tracked['progress'].update(tracking_departure=suggestion['departure'],tracking_journey={k:copy.deepcopy(suggestion[k]) for k in ('departure','arrival','time','steps')},started_at=suggestion['departure'],reported_at=suggestion['departure'])
        status=progress(tracked,suggestion['departure'],meeting,result['window_end'],req['boarding'])
        self.assertEqual((status['tracking_arrival'],status['forecast_arrival']),(meeting,meeting))
        original=copy.deepcopy(result)
        self.assertEqual(scheduled_departure(n,route,meeting,600,req['boarding']),suggestion)
        self.assertEqual(result,original)

    def test_latest_later_service_with_separate_wait_and_original_unchanged(self):
        n,req=bus_fixture();r=solve(n,req);route=r['routes'][0];before=copy.deepcopy(route);s=route['departure_suggestion']
        self.assertEqual((r['destination'],r['window_start']),('M',f.stamp(clock='09:40:00')))
        self.assertEqual((s['departure'],s['arrival'],s['wait']),(f.stamp(clock='09:20:00'),f.stamp(clock='09:33:00'),420))
        self.assertEqual(s['services'][0]['id'],'later');self.assertEqual(s['services'][0]['service'],'s')
        self.assertEqual([x['id'] for x in route['steps'] if x['mode']=='walk'],[x['id'] for x in s['steps'] if x['mode']=='walk'])
        self.assertEqual(route['arrival'],f.stamp(clock='09:11:00'));self.assertEqual(s['time'],780)
        self.assertEqual(sum(x['seconds'] for x in s['steps']),s['time'])
        for a,b in zip(s['steps'],s['steps'][1:]):self.assertEqual(a['destination'],b['origin']);self.assertEqual(a['planned_end'],b['planned_start'])
        self.assertEqual(scheduled_departure(n,route,r['window_start'],600,req['boarding']),s);self.assertEqual(route,before)

    def test_no_suitable_later_service_retains_original(self):
        n,req=bus_fixture();n['trips']=[n['trips'][0],n['trips'][-1]]
        r=solve(n,req);self.assertIsNone(r['routes'][0]['departure_suggestion']);self.assertEqual(r['routes'][0]['arrival'],f.stamp(clock='09:11:00'))

    def test_same_original_vehicle_can_remove_idle_start_wait(self):
        n,req=bus_fixture();n['trips']=[n['trips'][0]];n['trips'][0]['departure']='09:05:00'
        r=solve(n,req);s=r['routes'][0]['departure_suggestion']
        self.assertEqual(s['departure'],f.stamp(clock='09:02:00'));self.assertEqual(s['services'][0]['id'],'early')

    def test_arrival_at_gathering_without_idle_time_has_no_departure_improvement(self):
        n,req=bus_fixture();n['edges'][-1]['seconds']=660
        result=solve(n,req)
        self.assertEqual(result['routes'][0]['arrival'],result['window_start'])
        self.assertIsNone(result['routes'][0]['departure_suggestion'])

    def test_transfer_connection_and_boarding_boundary(self):
        n,req=transfer_fixture();r=solve(n,req);s=r['routes'][0]['departure_suggestion']
        self.assertEqual([t['id'] for t in s['services']],['bus-later','train-later'])
        self.assertEqual(s['departure'],f.stamp(clock='09:15:00'));self.assertEqual(s['arrival'],f.stamp(clock='09:36:00'))
        self.assertEqual(s['wait'],240)
        req['boarding']['train']=121
        self.assertIsNone(solve(n,req)['routes'][0]['departure_suggestion'])

    def test_calendar_removed_service_is_not_invented(self):
        n,req=transfer_fixture();n['services']['closed']={'calendar':None,'exceptions':{'20261026':0}}
        next(t for t in n['trips'] if t['id']=='train-later')['service']='closed'
        self.assertIsNone(solve(n,req)['routes'][0]['departure_suggestion'])

    def test_shared_allowance_counts_toward_larger_boarding_margin(self):
        n,req=bus_fixture();n['nodes'].append(dict(id='X',label='X',meeting_allowed=False))
        n['edges']=[e for e in n['edges'] if e['id']!='A-B']+[{**f.edge('A','X',60,None),'quality':'unverified','shared_access_allowance':True},f.edge('X','B',120)]
        n['trips'][0]['departure']='09:04:00'
        for amount,departure,remaining in [(60,'09:20:00',0),(120,'09:19:00',60)]:
            req['boarding']['bus']=amount;r=solve(n,req);s=r['routes'][0]['departure_suggestion']
            self.assertEqual(s['departure'],f.stamp(clock=departure));self.assertEqual(sum(t['seconds'] for t in s['steps'] if t.get('shared_access_allowance')),60)
            waits=[t for t in s['steps'] if t['mode']=='wait'];self.assertEqual(sum(t['boarding_seconds'] for t in waits),remaining)

    def test_original_horizon_and_inclusive_meeting_boundary(self):
        n,req=bus_fixture();n['edges'][-1]['seconds']=1800;req['participants'][1]['departure']+=600;req['horizon_hours']=.5
        r=solve(n,req);self.assertTrue(r['feasible']);self.assertEqual(r['window_start'],f.stamp(clock='09:40:00'));self.assertIsNone(r['routes'][0]['departure_suggestion'])
        n,req=bus_fixture();n['trips'][1].update(departure='09:30:00',arrival='09:39:00')
        r=solve(n,req);s=r['routes'][0]['departure_suggestion'];self.assertEqual(s['arrival'],r['window_start']);self.assertEqual(s['wait'],0)
        self.assertGreaterEqual(s['departure'],req['participants'][0]['departure'])

    def test_other_line_direction_and_geometry_are_not_substituted(self):
        n,req=bus_fixture();n['trips']=[n['trips'][0],service('wrong-line','B','C','09:35:00','09:38:00','OTHER'),service('wrong-direction','C','B','09:35:00','09:38:00')]
        shaped=service('different-route','B','C','09:35:00','09:38:00');shaped['geometry']=[[0,0],[1,1]];n['trips'].append(shaped)
        self.assertIsNone(solve(n,req)['routes'][0]['departure_suggestion'])

    def test_original_calculation_retains_independently_worked_schedule(self):
        n,req=transfer_fixture();result=solve(n,req);route=result['routes'][0]
        self.assertEqual((result['destination'],result['window_start'],result['max_time']),('M',f.stamp(clock='09:40:00'),2400))
        self.assertEqual(route['departure'],f.stamp());self.assertEqual(route['arrival'],f.stamp(clock='09:21:00'));self.assertEqual(route['time'],1260)
        self.assertEqual([s['id'] for s in route['steps']],['A-B','wait','bus-early','C-D','wait','train-early','E-M'])
        self.assertEqual([s['seconds'] for s in route['steps']],[120,60,420,120,120,360,60])
        self.assertEqual([s['planned_end']-f.stamp() for s in route['steps']],[120,180,600,720,840,1200,1260])
        self.assertEqual(route['progress'],dict(started_at=None,completed=0,reported_at=None))

    def test_overtaking_events_match_independent_chain_enumeration(self):
        n,req=transfer_fixture();n['trips'].append(service('bus-fast','B','C','09:20:00','09:24:00'))
        r=solve(n,req);s=r['routes'][0]['departure_suggestion']
        possible=[]
        buses=[t for t in n['trips'] if t['mode']=='bus'];trains=[t for t in n['trips'] if t['mode']=='train']
        for b,t in itertools.product(buses,trains):
            arrival=f.stamp(clock=t['arrival'])+60;departure=f.stamp(clock=b['departure'])-180
            if f.stamp(clock=b['arrival'])+240<=f.stamp(clock=t['departure']) and arrival<=r['window_start'] and departure>=req['participants'][0]['departure']:possible.append((departure,arrival))
        expected=min(possible,key=lambda v:(-v[0],v[1]));self.assertEqual((s['departure'],s['arrival']),expected);self.assertEqual(s['services'][0]['id'],'bus-fast')


class TransitTrackingApiTests(unittest.TestCase):
    setUp=f.DatabaseHttpTests.setUp
    tearDown=f.DatabaseHttpTests.tearDown
    cleanup_tmp=f.DatabaseHttpTests.cleanup_tmp
    call=f.DatabaseHttpTests.call

    def test_older_transit_snapshot_is_not_recomputed_on_resume(self):
        n,req=bus_fixture();import_data(self.path,n);old=solve(n,req)
        for route in old['routes']:
            route['departure_suggestion']=None;route.pop('transit_suggestion_checked',None)
        with connect(self.path) as db:db.execute('INSERT INTO sessions(id,request_json,result_json,owner_guest_id) VALUES (?,?,?,?)',('bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',json.dumps(req),json.dumps(old),self.guest['id']))
        restored=self.call('/api/sessions/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb');self.assertIsNone(restored['routes'][0]['departure_suggestion'])
        for a,b in zip(restored['routes'],old['routes']):
            for key in ('steps','arrival','departure','time','progress'):self.assertEqual(a[key],b[key])
        with connect(self.path) as db:self.assertEqual(db.execute('SELECT result_json FROM sessions WHERE id=?',('bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',)).fetchone()[0],json.dumps(old))

    def test_fewer_wait_steps_use_selected_checkpoint_count_and_boarding(self):
        n,req=bus_fixture();n['nodes'].append(dict(id='X',label='X',meeting_allowed=False,source='test'))
        n['edges']=[e for e in n['edges'] if e['id']!='A-B']+[{**f.edge('A','X',60,None),'quality':'unverified','shared_access_allowance':True},f.edge('X','B',120)]
        n['trips'][0]['departure']='09:04:00';import_data(self.path,n)
        s=self.call('/api/meetings',req);url='/api/sessions/'+s['id']+'/progress'
        self.assertEqual(len(s['routes'][0]['steps']),5);self.assertEqual(len(s['routes'][0]['departure_suggestion']['steps']),4)
        with patch('server.time.time',return_value=f.stamp(clock='09:20:00')):
            self.call(url,dict(participant=0,action='timing',basis='suggested'));self.call(url,dict(participant=0,action='start'))
        for clock in ('09:21:00','09:23:00'):
            with patch('server.time.time',return_value=f.stamp(clock=clock)):self.call(url,dict(participant=0,action='advance'))
        with patch('server.time.time',return_value=f.stamp(clock='09:23:00')):
            boarded=self.call(url,dict(participant=0,action='board'));self.assertEqual(boarded['routes'][0]['progress']['boarded_step'],2)
        for clock in ('09:32:00','09:33:00'):
            with patch('server.time.time',return_value=f.stamp(clock=clock)):arrived=self.call(url,dict(participant=0,action='advance'))
        self.assertEqual(arrived['routes'][0]['status']['state'],'arrived');self.assertEqual(arrived['routes'][0]['progress']['completed'],4)
        self.assertEqual(len(arrived['routes'][0]['steps']),5)

    def test_selected_schedule_persists_reports_use_its_checkpoints_and_original_is_immutable(self):
        n,req=bus_fixture();import_data(self.path,n);s=self.call('/api/meetings',req);original=copy.deepcopy(s['routes'][0]);url='/api/sessions/'+s['id']+'/progress'
        with connect(self.path) as db:stored=tuple(db.execute('SELECT request_json,result_json FROM sessions WHERE id=?',(s['id'],)).fetchone())
        self.call('/api/sessions/'+s['id'])
        with connect(self.path) as db:self.assertEqual(tuple(db.execute('SELECT request_json,result_json FROM sessions WHERE id=?',(s['id'],)).fetchone()),stored)
        with patch('server.time.time',return_value=f.stamp(clock='09:20:00')):
            chosen=self.call(url,dict(participant=0,action='timing',basis='suggested'))
            self.assertEqual(chosen['routes'][0]['status']['tracking_arrival'],f.stamp(clock='09:33:00'))
            self.assertNotEqual(chosen['routes'][0]['status']['tracking_arrival'],original['arrival']+chosen['routes'][0]['departure_suggestion']['delay'])
            self.call(url,dict(participant=0,action='timing',basis='original'))
            chosen=self.call(url,dict(participant=0,action='timing',basis='suggested'))
            self.assertEqual(self.call('/api/sessions/'+s['id'])['routes'][0]['progress']['tracking_journey'],chosen['routes'][0]['progress']['tracking_journey'])
            started=self.call(url,dict(participant=0,action='start'));self.assertEqual(started['routes'][0]['status']['forecast_arrival'],f.stamp(clock='09:33:00'))
            with self.assertRaises(f.HTTPError):self.call(url,dict(participant=0,action='timing',basis='original'))
        with patch('server.time.time',return_value=f.stamp(clock='09:22:00')):self.call(url,dict(participant=0,action='advance'))
        with patch('server.time.time',return_value=f.stamp(clock='09:23:00')):
            boarded=self.call(url,dict(participant=0,action='advance'));route=boarded['routes'][0]
            self.assertEqual(route['progress']['tracking_journey']['steps'][route['progress']['boarded_step']]['id'],'later')
        with patch('server.time.time',return_value=f.stamp(clock='09:32:00')):self.call(url,dict(participant=0,action='advance'))
        with patch('server.time.time',return_value=f.stamp(clock='09:33:00')):arrived=self.call(url,dict(participant=0,action='advance'))
        restored=self.call('/api/sessions/'+s['id']);self.assertEqual(restored['routes'][0]['status']['forecast_arrival'],f.stamp(clock='09:33:00'))
        self.assertEqual(restored['routes'][0]['status']['state'],'arrived')
        for key in ('steps','departure','arrival','time','distance'):self.assertEqual(restored['routes'][0][key],original[key])
        self.assertEqual((restored['destination'],restored['window_start']),(s['destination'],s['window_start']))


if __name__=='__main__':unittest.main()
