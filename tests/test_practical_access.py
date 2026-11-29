"""Practical access sections and explicit saved-plan API regression checks."""
import copy,json,math,os,sys,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import test_project as fixtures
from solver import walking_network,solve
from store import load,import_data,connect,validate
from tools.build_data import length


class PracticalAccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path(os.environ.get('CAMPUS_MEET_DATA',ROOT/'data/network.json')).read_text(encoding='utf-8'))
        cls.ns={n['id']:n for n in cls.data['nodes']};cls.es={e['id']:e for e in cls.data['edges']}
        _,cls.c=walking_network(cls.data,True);cls.ix={n:i for i,n in enumerate(cls.c['ids'])}

    def test_campus_sections_split_before_platform_and_preserve_unknown_distance(self):
        for platform,point,expected in [('bus:CAMS','campus_cams_access',115.589),('bus:CAMS2','campus_cams2_access',107.151)]:
            p=self.c['completed'][self.ix['library_path']][self.ix[platform]];es=[self.es[id] for id in p['edges']]
            self.assertAlmostEqual(p['time'],expected,places=3);self.assertIsNone(p['distance'])
            self.assertEqual(es[-1]['origin'],point);self.assertEqual(es[-1]['destination'],platform);self.assertEqual(es[-1]['cost_component'],'residual_access')
            self.assertTrue(all(e['quality']=='derived' for e in es[:-1]));self.assertIsNone(es[-1]['geometry'])
            self.assertEqual(self.ns[point]['reference_type'],'pedestrian_line_access');self.assertLessEqual(self.ns[point]['projection']['precision_gap'],.15)

    def test_station_routes_are_outdoor_plus_residual_not_old_blanket_plus_walk(self):
        mont=next(n['id'] for n in self.data['nodes'] if n['label']=='Montbéliard station')
        for start,outdoor_seconds,total in [('bus:ACR3',182.118,242.118),('bus:ACR6',142.59,202.59)]:
            p=self.c['completed'][self.ix[start]][self.ix[mont]];es=[self.es[id] for id in p['edges']]
            self.assertEqual([e['cost_component'] for e in es],['residual_access','outdoor_walk','outdoor_walk','residual_access'])
            self.assertAlmostEqual(es[1]['seconds']+es[2]['seconds'],outdoor_seconds,places=3);self.assertEqual([es[0]['seconds'],es[-1]['seconds']],[60,60])
            self.assertAlmostEqual(p['time'],total,places=3);self.assertNotIn(300,[e['seconds'] for e in es]);self.assertIsNone(p['distance'])
            self.assertEqual(es[-2]['geometry'][-1],self.ns['mont_station_access']['coord'])

    def test_each_new_access_allowance_has_explicit_independent_policy_basis(self):
        for e in self.es.values():
            if e.get('cost_component')!='residual_access':continue
            d=length([self.ns[e['origin']]['coord'],self.ns[e['destination']]['coord']])
            expected=60;self.assertTrue(e['shared_access_allowance']);self.assertEqual(e['allowance_basis']['policy'],'shared-transfer-v2')
            self.assertEqual(e['seconds'],expected);self.assertEqual(e['quality'],'unverified');self.assertIsNone(e['metres']);self.assertIsNone(e['geometry'])
            self.assertIn('not a measurement',e['evidence']);self.assertNotIn('boarding allowance',e['description'].lower())

    def test_belfort_arrival_departure_identity_and_positive_transfer(self):
        arrival=self.ns['bus:GDBE:arrival'];departure=self.ns['bus:GDBE']
        self.assertNotEqual(arrival['coord'],departure['coord']);self.assertEqual(arrival['source_ref'],'node/13830654547');self.assertEqual(departure['physical_source_ref'],'node/13830654548')
        arriving=[t for t in self.data['trips'] if t.get('gtfs_destination')=='bus:GDBE']
        self.assertTrue(arriving);self.assertTrue(all(t['destination']=='bus:GDBE:arrival' for t in arriving))
        self.assertTrue(any(t['origin']=='bus:GDBE' for t in self.data['trips']))
        p=self.c['completed'][self.ix['bus:GDBE:arrival']][self.ix['bus:GDBE']];self.assertAlmostEqual(p['time'],110.522,places=3);self.assertIsNone(p['distance'])

    def test_restaurant_estimate_starts_at_mapped_courtyard_not_bus_road(self):
        p=self.c['completed'][self.ix['restaurant_courtyard']][self.ix['restaurant_path']]
        self.assertEqual(p['time'],60);self.assertIsNone(p['distance']);self.assertEqual(len(p['edges']),1)
        e=self.es[p['edges'][0]];self.assertIn('actual entrance',e['description']);self.assertIsNone(e['geometry'])
        self.assertFalse(self.ns['campus_road']['meeting_allowed']);self.assertEqual(self.ns['restaurant_path']['reference_type'],'building_footprint')

    def test_supported_public_access_route_available_without_estimates(self):
        _,strict=walking_network(self.data,False)
        p=strict['completed'][self.ix['acr3_walk_access']][self.ix['mont_station_access']]
        self.assertAlmostEqual(p['time'],182.118,places=3);self.assertAlmostEqual(p['distance'],236.753,places=3)
        self.assertTrue(math.isinf(strict['completed'][self.ix['restaurant_courtyard']][self.ix['restaurant_path']]['time']))

    def test_shared_crossing_preserves_quay_transfer_without_station_detour(self):
        p=self.c['completed'][self.ix['bus:ACR3']][self.ix['bus:ACR6']]
        self.assertAlmostEqual(p['time'],148.544,places=3)
        es=[self.es[id] for id in p['edges']]
        self.assertFalse(any('mont_station_access' in (e['origin'],e['destination']) for e in es))
        self.assertEqual(es[1]['destination'],'acropole_crossing');self.assertEqual(es[2]['origin'],'acropole_crossing')
        self.assertIn('Continue onto',es[2]['description'])


class SavedPlannerApiTests(unittest.TestCase):
    setUp=fixtures.DatabaseHttpTests.setUp
    tearDown=fixtures.DatabaseHttpTests.tearDown
    cleanup_tmp=fixtures.DatabaseHttpTests.cleanup_tmp
    call=fixtures.DatabaseHttpTests.call

    def call_delete(self,url):
        with self.http.open(fixtures.Request(self.base+url,method='DELETE',headers={'Origin':self.base,'X-CSRF-Token':self.guest['csrf_token']})) as response:return json.load(response)

    def request(self):
        t=math.ceil(time.time()/60)*60+300
        return dict(participants=[fixtures.person('Current walk','c_path',t,t+3600,['walk'])],candidates=['library_path'],objective='minimax',horizon_hours=1,duration=600,allow_unverified=False)

    def test_empty_saved_list_and_explicit_resume_exposes_original_request(self):
        self.assertEqual(self.call('/api/sessions'),{'meetings':[]})
        req=self.request();saved=self.call('/api/meetings',req)
        with connect(self.path) as db:before=tuple(db.execute('SELECT request_json,result_json FROM sessions WHERE id=?',(saved['id'],)).fetchone())
        listing=self.call('/api/sessions');self.assertEqual(listing['meetings'][0]['id'],saved['id'])
        resumed=self.call('/api/sessions/'+saved['id']);self.assertFalse(resumed['earlier_data']);self.assertEqual(resumed['saved_request'],req);self.assertEqual(resumed['objective'],'minimax');self.assertEqual(resumed['routes'],saved['routes'])
        with connect(self.path) as db:self.assertEqual(tuple(db.execute('SELECT request_json,result_json FROM sessions WHERE id=?',(saved['id'],)).fetchone()),before)

    def test_retired_belfort_places_cannot_be_chosen_for_new_plans(self):
        network=load(self.path);request=self.request();result=solve(network,request)
        self.assertTrue(result['feasible'])
        self.assertNotIn('place_corbis',[item['destination'] for item in result['comparison']])
        self.assertNotIn('place_armes',[item['destination'] for item in result['comparison']])
        for id in ('place_corbis','place_armes'):
            with self.subTest(candidate=id),self.assertRaisesRegex(ValueError,'Unknown or unsuitable meeting candidate'):
                solve(network,{**request,'candidates':[id]})
            participants=[{**request['participants'][0],'start':id}]
            with self.subTest(start=id),self.assertRaisesRegex(ValueError,'retired'):
                solve(network,{**request,'participants':participants})
        self.assertTrue(any(t['origin']=='bus:GDBE' for t in network['trips']))
        self.assertTrue(network['nodes'] and next(n for n in network['nodes'] if n['id']=='belfort_entrance')['selectable'])

    def test_retiring_places_keeps_existing_saved_route_and_progress(self):
        network=load(self.path)
        for node in network['nodes']:
            if node['id'] in ('place_corbis','place_armes'):
                node.pop('retired',None);node['selectable']=True;node['meeting_allowed']=True
        import_data(self.path,network)
        t=math.ceil(time.time()/60)*60+300
        request=dict(participants=[fixtures.person('Historical Belfort','place_corbis',t,t+3600,['walk'])],candidates=['place_armes'],duration=0,horizon_hours=1,allow_unverified=False)
        original=self.call('/api/meetings',request);self.assertTrue(original['feasible']);self.assertEqual(original['destination'],'place_armes')
        self.call('/api/sessions/'+original['id']+'/progress',dict(participant=0,action='start'))
        updated=copy.deepcopy(network)
        for node in updated['nodes']:
            if node['id'] in ('place_corbis','place_armes'):
                node['retired']=True;node['selectable']=False;node['meeting_allowed']=False
        import_data(self.path,updated)
        resumed=self.call('/api/sessions/'+original['id'])
        self.assertTrue(resumed['earlier_data']);self.assertEqual(resumed['destination'],'place_armes')
        self.assertEqual(resumed['routes'][0]['steps'],original['routes'][0]['steps'])
        self.assertEqual(resumed['routes'][0]['time'],original['routes'][0]['time'])
        self.assertIsNotNone(resumed['routes'][0]['progress']['started_at'])

    def test_new_calculation_uses_current_inventory_and_keeps_old_snapshot(self):
        req=self.request();old=self.call('/api/meetings',req);network=load(self.path)
        for edge in network['edges']:
            if edge['origin']=='c_path':edge['seconds']+=300
        import_data(self.path,network)
        new=self.call('/api/meetings',req)
        self.assertNotEqual(new['id'],old['id']);self.assertAlmostEqual(new['routes'][0]['time'],old['routes'][0]['time']+300,places=3)
        restored=self.call('/api/sessions/'+old['id']);self.assertTrue(restored['earlier_data']);self.assertFalse(new['earlier_data']);self.assertEqual(restored['routes'][0]['steps'],old['routes'][0]['steps']);self.assertEqual(restored['routes'][0]['time'],old['routes'][0]['time'])

    def test_delete_requires_exact_meeting_and_removes_only_selected_saved_progress(self):
        first=self.call('/api/meetings',self.request());second=self.call('/api/meetings',self.request())
        self.assertEqual({m['id'] for m in self.call('/api/sessions')['meetings']},{first['id'],second['id']})
        self.call('/api/sessions/'+first['id']+'/progress',dict(participant=0,action='start'))
        with connect(self.path) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM progress_events WHERE session=?',(first['id'],)).fetchone()[0],1)
            before=tuple(db.execute('SELECT request_json,result_json FROM sessions WHERE id=?',(second['id'],)).fetchone())
        deleted=self.call_delete('/api/sessions/'+first['id'])
        self.assertEqual(deleted['id'],first['id']);self.assertTrue(deleted['deleted'])
        self.assertEqual([m['id'] for m in self.call('/api/sessions')['meetings']],[second['id']])
        self.assertEqual(self.call('/api/sessions/'+second['id'])['routes'],second['routes'])
        with connect(self.path) as db:
            self.assertIsNone(db.execute('SELECT 1 FROM sessions WHERE id=?',(first['id'],)).fetchone())
            self.assertEqual(db.execute('SELECT COUNT(*) FROM progress_events WHERE session=?',(first['id'],)).fetchone()[0],0)
            self.assertEqual(tuple(db.execute('SELECT request_json,result_json FROM sessions WHERE id=?',(second['id'],)).fetchone()),before)
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        with self.assertRaises(fixtures.HTTPError):self.call('/api/sessions/'+first['id'])
        with self.assertRaises(fixtures.HTTPError):self.call_delete('/api/sessions/'+first['id']+'/progress')


class RoomOutboundEstimateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path(os.environ.get('CAMPUS_MEET_DATA',ROOT/'data/network.json')).read_text(encoding='utf-8'))
        cls.edges,cls.walk=walking_network(cls.data,True);cls.ix={id:i for i,id in enumerate(cls.walk['ids'])}

    def test_one_complete_user_edge_replaces_both_old_outbound_legs(self):
        outgoing=[e for e in self.edges if e['origin']=='room212'];self.assertEqual(len(outgoing),1)
        e=outgoing[0];self.assertEqual((e['destination'],e['seconds'],e['source'],e['quality']),('c_path',90,'user','user_estimate'))
        self.assertTrue(e['requires_estimates']);self.assertIsNone(e['metres']);self.assertIsNone(e['geometry']);self.assertIn('COMPLETE outbound',e['evidence'])
        self.assertFalse(any((x['origin'],x['destination']) in [('room212','c_ground'),('c_ground','c_path')] for x in self.edges))
        p=self.walk['completed'][self.ix['room212']][self.ix['c_path']];self.assertEqual(p['time'],90);self.assertEqual(p['edges'],['room212__c_path']);self.assertIsNone(p['distance'])

    def test_user_estimate_remains_opt_in_in_routes_diagnostics_and_warnings(self):
        t=fixtures.stamp();req=dict(participants=[fixtures.person('Room','room212',t,t+3600,['walk'])],candidates=['c_path'],horizon_hours=1,duration=600)
        strict=solve(self.data,{**req,'allow_unverified':False});self.assertFalse(strict['feasible']);self.assertEqual(strict['failure']['destinations'][0]['participants'][0]['code'],'disabled_access')
        result=solve(self.data,{**req,'allow_unverified':True});self.assertTrue(result['feasible']);self.assertEqual(result['routes'][0]['time'],90)
        self.assertTrue(any('90 seconds' in text for text in result['routes'][0]['warnings']))
        bad=copy.deepcopy(self.data);next(e for e in bad['edges'] if e['id']=='room212__c_path')['requires_estimates']='false'
        with self.assertRaisesRegex(ValueError,'boolean'):validate(bad)

    def test_reverse_and_sourced_outdoor_continuation_remain_distinct(self):
        reverse=self.walk['completed'][self.ix['c_path']][self.ix['room212']]
        self.assertEqual(reverse['time'],90);self.assertEqual(reverse['edges'],['c_path__c_ground','ground_to_212'])
        self.assertFalse(any(e['origin']=='c_path' and e['destination']=='room212' and e['seconds']==120 for e in self.edges))
        outdoor=self.walk['completed'][self.ix['c_path']][self.ix['bus:CAMS']]
        total=self.walk['completed'][self.ix['room212']][self.ix['bus:CAMS']]
        self.assertAlmostEqual(total['time'],90+outdoor['time'],places=3);self.assertAlmostEqual(total['time'],235.169,places=3)
        self.assertEqual(total['edges'],['room212__c_path']+outdoor['edges'])


if __name__=='__main__':unittest.main()
