"""Requested additions: actual retained sources, temporary DBs only."""
import copy,json,math,os,sys,unittest,xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import test_project as f
from tools.expand_locations import expand_inventory,BATCH,B_OUT,G_OUT,PUBLIC
from tools.correct_mobility import correct_inventory
from tools.build_data import length
from solver import solve,walking_network
from store import import_data,validate,connect


def expanded():
    p=ROOT/'output/review/expanded-network.json'
    return json.loads(p.read_text(encoding='utf-8'))


class LocationExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.n=expanded();cls.ns={n['id']:n for n in cls.n['nodes']};cls.edges,cls.walk=walking_network(cls.n,True);cls.ix={id:i for i,id in enumerate(cls.walk['ids'])}
    def cell(self,a,b):return self.walk['completed'][self.ix[a]][self.ix[b]]

    def test_official_identities_and_distinct_physical_outside_points(self):
        self.assertEqual(self.ns[B_OUT]['venue_ref'],'way/32428348');self.assertEqual(self.ns[B_OUT]['university_plan_number'],15)
        self.assertEqual(self.ns[G_OUT]['venue_ref'],'way/155113726');self.assertEqual(self.ns[G_OUT]['university_plan_number'],13)
        self.assertEqual(self.ns[G_OUT]['source_ref'],'node/12856253198')
        self.assertEqual(len({tuple(self.ns[id]['coord']) for id in (B_OUT,G_OUT,'c_path','memo_path')}),4)
        self.assertTrue(all('Amphi C' not in n['label'] for n in self.n['nodes']));self.assertIn('François Vion-Delphin',self.ns[G_OUT]['label'])

    def test_exact_complete_outbound_estimates_without_invented_reverse_or_indoor_geometry(self):
        for id,outside,seconds in [('amphi_b_inside',B_OUT,60),('grand_amphi_upper',G_OUT,60),('grand_amphi_ground',G_OUT,30)]:
            es=[e for e in self.edges if e['origin']==id];self.assertEqual(len(es),1)
            e=es[0];self.assertEqual((e['destination'],e['seconds'],e['quality'],e['source']),(outside,seconds,'user_estimate','user'))
            self.assertIsNone(e['geometry']);self.assertIsNone(e['metres']);self.assertTrue(e['requires_estimates']);self.assertIsNone(self.ns[id]['coord'])
            self.assertFalse(self.ns[id]['meeting_allowed']);self.assertFalse(any(e['destination']==id for e in self.edges))
            self.assertEqual(self.cell(id,outside)['time'],seconds);self.assertTrue(math.isinf(self.cell(outside,id)['time']))
        self.assertEqual(self.cell('room212','c_path')['time'],90);self.assertEqual(self.cell('c_path','room212')['time'],90)

    def test_precise_public_landmarks_and_pedestrian_entrances(self):
        expected={'place_saint_martin':'node/7065835450','pres_la_rose':'node/7190403983','place_corbis':'node/10704734655','place_armes':'node/2896016573'}
        for id,ref in expected.items():self.assertEqual(self.ns[id]['source_ref'],ref);self.assertTrue(self.ns[id]['meeting_allowed']);self.assertTrue(self.ns[id]['selectable'])
        self.assertIn('Georges Cuvier',self.ns['place_saint_martin']['label']);self.assertIn('Fontaine de Galilée',self.ns['pres_la_rose']['label'])
        self.assertFalse(self.ns['saint_martin_access']['selectable']);self.assertFalse(self.ns['saint_martin_access']['meeting_allowed'])
        for file,node,ways in [('expansion-belfort-centre.osm','10704734655',['286349169','1150750157']),('expansion-belfort-centre.osm','2896016573',['35209923','267418248']),('expansion-mont-rose.osm','7190403983',['128223824','770271439'])]:
            x=ET.parse(ROOT/'output/review/sources'/file).getroot()
            for way in ways:self.assertIn(node,[r.get('ref') for r in x.find("way[@id='"+way+"']").findall('nd')])

    def test_new_outdoor_geometry_totals_direction_and_source_ranges(self):
        rows={r['source_file']:r for r in self.n['location_expansion']['route_records']}
        for e in self.edges:
            if e.get('batch')!=BATCH or e['quality']!='derived':continue
            self.assertEqual(e['geometry'][0],self.ns[e['origin']]['coord']);self.assertEqual(e['geometry'][-1],self.ns[e['destination']]['coord'])
            self.assertAlmostEqual(e['metres'],length(e['geometry']),delta=.00051);self.assertAlmostEqual(e['seconds'],length(e['geometry'])/1.3,delta=.00051)
            self.assertTrue(e['description']);self.assertGreater(e['seconds'],0)
            if e['source']=='walking-service':
                row=rows[e['source_file']];lo,hi=e['shape_range'];self.assertEqual(e['geometry'][1:-1],row['geometry'][lo+1:hi])
                self.assertEqual(row['profile']['costing'],'pedestrian')
        self.assertNotEqual(self.cell('place_corbis','belfort_entrance')['time'],self.cell('belfort_entrance','place_corbis')['time'])

    def test_only_minor_statue_gap_uses_new_shared_access_and_belfort_reuses_old_chain(self):
        minor=[e for e in self.edges if e.get('batch')==BATCH and e['quality']=='unverified'];self.assertEqual(len(minor),2)
        self.assertTrue(all(e['shared_access_allowance'] and e['seconds']==60 and e['geometry'] is None and e['metres'] is None for e in minor))
        self.assertLess(length([self.ns['place_saint_martin']['coord'],self.ns['saint_martin_access']['coord']]),5)
        self.assertAlmostEqual(self.cell('place_saint_martin','bus:ACR3')['time'],430.29,places=3)
        belfort=[e for e in self.edges if e.get('batch')==BATCH and ('place_corbis' in (e['origin'],e['destination']) or 'place_armes' in (e['origin'],e['destination']))]
        self.assertTrue(all('belfort_entrance' not in (e['origin'],e['destination']) for e in belfort))
        self.assertTrue(any('belfort_departure_street' in (e['origin'],e['destination']) for e in belfort))
        self.assertAlmostEqual(self.cell('place_corbis','place_armes')['time'],355.485,places=3)

    def test_public_connections_both_directions_and_direct_nearby_options(self):
        for a,b in [(B_OUT,G_OUT),(G_OUT,'memo_path'),('place_saint_martin','pres_la_rose'),('place_corbis','place_armes'),('pres_la_rose','mont_station_access'),('place_corbis','belfort_entrance')]:
            for start,end in [(a,b),(b,a)]:self.assertTrue(math.isfinite(self.cell(start,end)['time']),(start,end))
        for a,b in [('place_saint_martin','pres_la_rose'),('place_corbis','place_armes'),(G_OUT,'memo_path')]:
            p=self.cell(a,b);byid={e['id']:e for e in self.edges}
            self.assertFalse(any('station' in byid[e]['origin'] or 'station' in byid[e]['destination'] for e in p['edges']))

    def test_campus_park_walk_does_not_require_a_station_or_timetable(self):
        n=copy.deepcopy(self.n);n['trips']=[];t=f.stamp()
        req=dict(participants=[f.person('Outdoor walker',G_OUT,t,t+3600,['walk'])],candidates=['pres_la_rose'],horizon_hours=.5,duration=600,allow_unverified=False)
        result=solve(n,req);self.assertTrue(result['feasible'])
        route=result['routes'][0];self.assertTrue(all(s['mode']=='walk' and s['quality']=='derived' for s in route['steps']))
        self.assertGreater(route['distance'],1700);self.assertLess(route['time'],1800)
        self.assertFalse(any('station' in s['origin'] or 'station' in s['destination'] for s in route['steps']))

    def test_normal_comparison_both_objectives_and_unequal_departures(self):
        t=f.stamp();req=dict(participants=[f.person('Upper', 'grand_amphi_upper',t,t+7200,['walk']),f.person('Amphi B','amphi_b_inside',t+120,t+7200,['walk'])],candidates=[B_OUT,G_OUT],duration=600,horizon_hours=1)
        earliest=solve(self.n,req);minimax=solve(self.n,{**req,'objective':'minimax'})
        self.assertEqual(earliest['destination'],B_OUT);self.assertEqual(minimax['destination'],G_OUT)
        self.assertAlmostEqual(earliest['window_start']-t,192.141,places=3);self.assertAlmostEqual(minimax['window_start']-t,312.141,places=3)
        self.assertEqual({c['destination'] for c in earliest['comparison']},{B_OUT,G_OUT})

    def test_walking_suggestion_and_honest_source_only_inbound_and_time_refusals(self):
        t=f.stamp();req=dict(participants=[f.person('Upper','grand_amphi_upper',t,t+3600,['walk']),f.person('B','amphi_b_inside',t,t+3600,['walk'])],candidates=[G_OUT],duration=600,horizon_hours=1)
        r=solve(self.n,req);self.assertEqual(r['routes'][0]['departure_suggestion']['arrival'],r['window_start'])
        self.assertFalse(solve(self.n,{**req,'allow_unverified':False})['feasible'])
        short=copy.deepcopy(req)
        for p in short['participants']:p['until']=t+120
        self.assertFalse(solve(self.n,short)['feasible'])
        with self.assertRaisesRegex(ValueError,'candidate'):solve(self.n,{**req,'candidates':['grand_amphi_upper']})

    def test_expand_is_reproducible_and_existing_costs_schedules_preserved(self):
        self.assertEqual(expand_inventory(self.n,ROOT/'output/review/sources'),self.n)
        corrected=correct_inventory(self.n,ROOT/'output/review/sources');expected=copy.deepcopy(self.n)
        for node in expected['nodes']:
            if node['id'] in ('place_corbis','place_armes'):
                node.update(retired=True,selectable=False,meeting_allowed=False)
        self.assertEqual(corrected,expected)
        before=json.loads((ROOT/'output/review/network-before-location-expansion.json' if (ROOT/'output/review/network-before-location-expansion.json').exists() else ROOT/'data/network.json').read_text(encoding='utf-8'))
        byid={e['id']:e for e in self.edges}
        for e in before['edges']:self.assertEqual(byid[e['id']],e)
        self.assertEqual(self.n['trips'],before['trips']);self.assertEqual(self.n['services'],before['services'])


class LocationExpansionApiTests(unittest.TestCase):
    setUp=f.DatabaseHttpTests.setUp
    tearDown=f.DatabaseHttpTests.tearDown
    cleanup_tmp=f.DatabaseHttpTests.cleanup_tmp
    call=f.DatabaseHttpTests.call
    def test_saved_amphi_b_name_uses_its_public_snapshot_label(self):
        n=expanded();import_data(self.path,n);t=f.stamp()
        request=dict(participants=[f.person('Amphi B walker','amphi_b_inside',t,t+3600,['walk'])],candidates=[B_OUT],duration=600)
        saved=self.call('/api/meetings',request);listing=self.call('/api/sessions')
        self.assertEqual(listing['meetings'][0]['label'],PUBLIC[B_OUT]);self.assertNotIn('Mapped campus',listing['meetings'][0]['label']);self.assertNotIn('1409',listing['meetings'][0]['label'])
        self.assertEqual(self.call('/api/sessions/'+saved['id'])['routes'][0]['steps'],saved['routes'][0]['steps'])

    def test_scheduled_suggestion_and_tracking_for_new_origin_and_city_destination(self):
        n=expanded();import_data(self.path,n);t=f.stamp()
        req=dict(participants=[f.person('Grand amphitheatre','grand_amphi_upper',t,t+10800),f.person('Statue','place_saint_martin',t+3000,t+10800,['walk'])],candidates=['place_saint_martin'],allow_unverified=True,duration=600,horizon_hours=3)
        original=self.call('/api/meetings',req);self.assertTrue(original['feasible']);self.assertEqual(original['destination'],'place_saint_martin');self.assertEqual(original['window_start'],t+3000)
        r=original['routes'][0];s=r['departure_suggestion'];self.assertEqual(s['kind'],'transit');self.assertTrue(s['services']);self.assertLessEqual(s['arrival'],original['window_start'])
        url='/api/sessions/'+original['id']+'/progress'
        with patch('server.time.time',return_value=s['departure']):
            self.call(url,dict(participant=0,action='timing',basis='suggested'));started=self.call(url,dict(participant=0,action='start'))
        self.assertEqual(started['routes'][0]['status']['tracking_arrival'],s['arrival']);self.assertEqual(started['routes'][0]['steps'],r['steps'])
        self.assertEqual(started['window_start'],original['window_start'])
        resumed=self.call('/api/sessions/'+original['id']);self.assertEqual(resumed['routes'][0]['progress']['tracking_journey']['services'],s['services'])


if __name__=='__main__':unittest.main()
