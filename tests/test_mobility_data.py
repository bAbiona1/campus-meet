"""Source correction regressions. No network requests or working DB writes."""
import gc,json,math,os,shutil,sqlite3,sys,unittest,uuid
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.walking_graph import weighted_scope,osm_lines
from tools.correct_mobility import correct_inventory,apply_inventory
from tools.build_data import length
from store import initialize,load
from solver import closure,walking_network,solve


def arc(id,a,b,t):
    return dict(id=id,origin=a,destination=b,seconds=t,metres=t*1.3,description=id,geometry=[[0,0],[0,0]],node_ids=[a,b],way_ids=[id])


class ReductionTests(unittest.TestCase):
    def test_more_hops_faster_and_parallel_corridors_survive(self):
        # A breadth-first tree would take A-B-Z (200 s) over A-C-D-Z (9 s).
        arcs=[arc('slow1','A','B',100),arc('slow2','B','Z',100),arc('fast1','A','C',3),arc('fast2','C','D',3),arc('fast3','D','Z',3),arc('return','Z','A',17)]
        reduced=weighted_scope(arcs,{'A','Z'})
        self.assertEqual(sorted(e['seconds'] for e in reduced if e['origin']=='A' and e['destination']=='Z'),[9,200])
        c=closure([dict(id=i) for i in ['A','Z']],reduced)
        self.assertEqual(c['completed'][0][1]['time'],9)
        self.assertEqual(c['completed'][1][0]['time'],17)
        self.assertEqual(c['completed'][0][1]['description'],'fast1\nfast2\nfast3')
        self.assertEqual(len({e['id'] for e in reduced}),len(reduced))

    def test_parallel_raw_segments_do_not_overwrite(self):
        es=weighted_scope([arc('expensive','A','Z',30),arc('cheap','A','Z',5)],{'A','Z'})
        self.assertEqual(sorted(e['seconds'] for e in es),[5,30])
        self.assertEqual({e['way_ids'][0] for e in es},{'expensive','cheap'})

    def test_geometry_and_instruction_order_in_each_direction(self):
        es=[]
        for i,(a,b) in enumerate([('A','B'),('B','C')]):
            f=arc('forward'+str(i),a,b,2);f['geometry']=[[0,i],[0,i+1]]
            r=arc('reverse'+str(i),b,a,4);r['geometry']=list(reversed(f['geometry']));es.extend([f,r])
        reduced=weighted_scope(es,{'A','C'});forward=next(e for e in reduced if e['origin']=='A');reverse=next(e for e in reduced if e['origin']=='C')
        self.assertEqual(forward['geometry'],[[0,0],[0,1],[0,2]])
        self.assertEqual(reverse['geometry'],[[0,2],[0,1],[0,0]])
        self.assertEqual(reverse['description'],'reverse1\nreverse0')

    def test_access_and_pedestrian_direction_not_motor_oneway(self):
        xml=ET.fromstring('''<osm><node id="A" lat="47.49" lon="6.80"/><node id="B" lat="47.4901" lon="6.80"/>
        <way id="1"><nd ref="A"/><nd ref="B"/><tag k="highway" v="service"/><tag k="access" v="no"/><tag k="foot" v="yes"/><tag k="oneway" v="yes"/></way></osm>''')
        _,arcs=osm_lines(xml,length);self.assertEqual({(e['origin'],e['destination']) for e in arcs},{('A','B'),('B','A')})
        ET.SubElement(xml.find('way'),'tag',k='oneway:foot',v='yes');_,arcs=osm_lines(xml,length);self.assertEqual([(e['origin'],e['destination']) for e in arcs],[('A','B')])
        xml.find('way/tag[@k="foot"]').set('v','no');self.assertEqual(osm_lines(xml,length)[1],[])

    def test_buildings_and_pedestrian_area_boundaries_not_line_connections(self):
        xml=ET.fromstring('''<osm><node id="A" lat="47.49" lon="6.80"/><node id="B" lat="47.4901" lon="6.80"/>
        <way id="1"><nd ref="A"/><nd ref="B"/><tag k="building" v="yes"/></way>
        <way id="2"><nd ref="A"/><nd ref="B"/><tag k="highway" v="pedestrian"/><tag k="area" v="yes"/></way></osm>''')
        self.assertEqual(osm_lines(xml,length)[1],[])


class CorrectedInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path(os.environ.get('CAMPUS_MEET_DATA',ROOT/'data/network.json')).read_text(encoding='utf-8'))
        cls.ns={n['id']:n for n in cls.data['nodes']}
        cls.edges,cls.walk=walking_network(cls.data,True);cls.ix={id:i for i,id in enumerate(cls.walk['ids'])}

    def test_restaurant_venue_courtyard_and_road_are_distinct(self):
        venue,court,road=[self.ns[i] for i in ['restaurant_path','restaurant_courtyard','campus_road']]
        self.assertEqual(venue['source_ref'],'way/155028296');self.assertEqual(court['source_ref'],'node/12269241178');self.assertEqual(road['source_ref'],'node/8744120719')
        self.assertEqual(len({tuple(n['coord']) for n in [venue,court,road]}),3)
        self.assertFalse(road['meeting_allowed']);self.assertFalse(road['selectable']);self.assertFalse(court['meeting_allowed'])
        self.assertEqual(venue['access_status'],'estimated');self.assertTrue(venue['meeting_allowed'])
        venue_edges=[e for e in self.edges if 'restaurant_path' in (e['origin'],e['destination'])]
        self.assertEqual(len(venue_edges),2);self.assertTrue(all(e['quality']=='unverified' and e['geometry'] is None and e['metres'] is None for e in venue_edges))
        p=self.walk['completed'][self.ix['library_path']][self.ix['restaurant_courtyard']];self.assertTrue(math.isfinite(p['time']))

    def test_all_derived_geometry_endpoints_distance_time_and_source(self):
        for e in self.edges:
            if e['quality']!='derived':continue
            with self.subTest(edge=e['id']):
                self.assertEqual(e['geometry'][0],self.ns[e['origin']]['coord']);self.assertEqual(e['geometry'][-1],self.ns[e['destination']]['coord'])
                self.assertAlmostEqual(length(e['geometry']),e['metres'],delta=.00051)
                self.assertAlmostEqual(length(e['geometry'])/1.3,e['seconds'],delta=.00051)
                if e['source']=='osm':self.assertTrue(e['way_ids'])
                else:self.assertIn('source_file',self.data['access_model']['comparisons'][0]);self.assertIn('FOSSGIS Valhalla',e['evidence'])
                self.assertTrue(e['description']);self.assertIn('not measured',e['evidence'])

    def test_residual_estimates_replace_blankets_and_strict_retains_outdoor(self):
        es,strict=walking_network(self.data,False)
        self.assertFalse(any(e['quality']=='unverified' or e.get('requires_estimates') is True for e in es))
        self.assertTrue(math.isinf(strict['completed'][self.ix['room212']][self.ix['bus:CAMS']]['time']))
        self.assertFalse(any(e['id'].startswith('campus_road__bus:') or (e['seconds']==300 and (e['origin'].startswith('bus:ACR') or e['destination'].startswith('bus:ACR'))) for e in self.edges))
        residual=[e for e in self.edges if e.get('cost_component')=='residual_access']
        self.assertEqual(len(residual),22);self.assertTrue(all(e['quality']=='unverified' and e['metres'] is None and e['geometry'] is None and e['allowance_basis']['policy']=='shared-transfer-v2' for e in residual))
        self.assertAlmostEqual(strict['completed'][self.ix['acr3_walk_access']][self.ix['mont_station_access']]['time'],182.118,places=3)
        belf=next(n['id'] for n in self.data['nodes'] if n['label']=='Belfort-Ville station')
        self.assertAlmostEqual(self.walk['completed'][self.ix['bus:GDBE:arrival']][self.ix[belf]]['time'],87.67,places=3)
        self.assertTrue(math.isinf(strict['completed'][self.ix['bus:GDBE:arrival']][self.ix[belf]]['time']))

    def test_service_snap_gaps_and_zero_transfer_are_explicit(self):
        review=self.data['walking_review'];self.assertEqual(len(review['comparisons']),32)
        zero=next(x for x in review['comparisons'] if x['origin']=='bus:GDBE' and x['destination']=='belfort_entrance')
        self.assertEqual(zero['service_seconds'],0);self.assertGreater(min(zero['snap_gaps_metres']),19);self.assertIn('REJECTED',zero['assessment'])
        campus=next(x for x in review['comparisons'] if x['origin']=='library_path' and x['destination']=='bus:CAMS')
        self.assertGreater(campus['snap_gaps_metres'][1],2);self.assertIn('not a complete transfer',campus['assessment'])
        self.assertEqual(campus['profile'],'pedestrian; walking_speed=4.68 km/h');self.assertEqual(campus['collected'],'2026-11-28')
        self.assertNotEqual(campus['service_seconds'],campus['model_seconds'])

    def test_gtfs_coordinates_retained_and_platform_matching_is_explicit(self):
        for id,source in [('bus:CAMS','node/4876779236'),('bus:CAMS2','node/4876779235'),('bus:ACR3','node/8742718767'),('bus:ACR6','node/8742718748')]:
            n=self.ns[id];self.assertEqual(n['physical_source_ref'],source);self.assertNotEqual(n['coord'],n['gtfs_coord'])
        self.assertEqual(len(self.ns['bus:GDBE']['physical_platforms']),2)

    def test_known_campus_totals_and_indoor_estimate_not_added(self):
        for a,b,seconds in [('c_path','library_path',63.366),('parking_path','library_path',149.137),('c_path','parking_path',93.972),('room212','bus:CAMS',235.169),('library_path','bus:CAMS',115.589)]:
            self.assertAlmostEqual(self.walk['completed'][self.ix[a]][self.ix[b]]['time'],seconds,places=3)
        indoor=next(e for e in self.edges if e['origin']=='room212' and e['destination']=='c_path');self.assertEqual(indoor['seconds'],90);self.assertIsNone(indoor['metres']);self.assertEqual(indoor['quality'],'user_estimate')

    def test_reapplying_correction_is_identical(self):
        self.assertEqual(correct_inventory(self.data,ROOT/'output/review/sources'),self.data)

    def test_actual_station_transfer_walk_and_boarding_allowance(self):
        t=datetime(2026,10,26,9,tzinfo=ZoneInfo('Europe/Paris')).timestamp()
        belf=next(n['id'] for n in self.data['nodes'] if n['label']=='Belfort-Ville station')
        req=dict(participants=[dict(name='From C',start='room212',departure=t,until=t+10800,modes=['walk','bus','train'])],candidates=['belfort_entrance'],allow_unverified=True)
        result=solve(self.data,req);self.assertTrue(result['feasible'])
        steps=result['routes'][0]['steps'];self.assertIn('train',[s['mode'] for s in steps])
        # The added campus/park walk can reach the same train without a bus;
        # earliest-arrival ties retain the existing matrix path order.
        self.assertEqual(result['routes'][0]['arrival'],t+8760)
        train=next(s for s in steps if s['mode']=='train')
        self.assertEqual((train['planned_start'],train['planned_end']),(t+7860,t+8700))
        self.assertTrue(any(s.get('source_file')=='expansion-route-grand_amphi_outside--rose.json' for s in steps))
        self.assertTrue(any(s.get('cost_component')=='residual_access' for s in steps))
        self.assertTrue(any(s['source']=='walking-service' and s['quality']=='derived' for s in steps))
        ready=t;shared=0;boarding=None
        for step in steps:
            if step.get('shared_access_allowance'):shared=60
            if step['mode']=='wait':boarding=step['boarding_seconds'];continue
            if step['mode'] in ['bus','train']:
                self.assertLessEqual(ready+(boarding if boarding is not None else max(0,result['boarding'][step['mode']]-shared)),step['planned_start'])
                self.assertEqual(step['planned_end']-step['planned_start'],step['seconds']);shared=0;boarding=None
            ready=step['planned_end']
        self.assertFalse(solve(self.data,{**req,'allow_unverified':False})['feasible'])


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(os.environ.get('CAMPUS_MEET_TEST_TMP',ROOT/'tests/tmp')).resolve();self.root.mkdir(parents=True,exist_ok=True)
        self.tmp=self.root/('mobility-test-'+uuid.uuid4().hex);self.tmp.mkdir();self.addCleanup(self.cleanup)
    def cleanup(self):
        self.assertEqual(self.tmp.resolve().parent,self.root);gc.collect();shutil.rmtree(self.tmp)
    def test_backup_and_import_preserve_exact_saved_snapshots_and_progress(self):
        db=self.tmp/'test.sqlite';initialize(db);data=load(db)
        with sqlite3.connect(db) as c:
            c.execute('INSERT INTO sessions(id,request_json,result_json) VALUES (?,?,?)',('saved','{"objective":"minimax"}','{"destination":"restaurant_path","steps":["old-road-step"]}'))
            c.execute('INSERT INTO progress_events(session,participant,action,completed,reported_at) VALUES (?,?,?,?,?)',('saved',0,'advance',1,1234))
            before={t:c.execute('SELECT * FROM '+t+' ORDER BY id').fetchall() for t in ['sessions','progress_events']}
        data['title']='Corrected inventory test';backup,counts=apply_inventory(db,data,self.tmp/'backups')
        self.assertEqual(counts,{'sessions':1,'progress_events':1})
        for file in [db,backup]:
            with sqlite3.connect(file) as c:self.assertEqual({t:c.execute('SELECT * FROM '+t+' ORDER BY id').fetchall() for t in before},before)
        self.assertEqual(load(db)['title'],'Corrected inventory test');self.assertNotEqual(load(backup)['title'],data['title'])

    def test_builder_outputs_same_corrected_inventory_contract(self):
        import tools.build_data as builder
        for folder in ['data','static/assets']:(self.tmp/folder).mkdir(parents=True,exist_ok=True)
        def readzip(path):
            mode=str(path)
            stops=[dict(stop_id='CAMS',stop_name='CAMPUS',stop_lat='47.495767',stop_lon='6.803876'),dict(stop_id='ACR3',stop_name='ACROPOLE (Quai 3)',stop_lat='47.5094255421651',stop_lon='6.801937093254105'),dict(stop_id='GDBE',stop_name='GARE DE BELFORT',stop_lat='47.633481417480205',stop_lon='6.853972573165934'),dict(stop_id='ACR6',stop_name='ACROPOLE (Quai 6)',stop_lat='47.50959305384535',stop_lon='6.801805029430388'),dict(stop_id='CAMS2',stop_name='CAMPUS',stop_lat='47.49569',stop_lon='6.804118')] if mode=='bus' else [dict(stop_id='StopPoint:OCETrain TER-87184002',stop_name='Belfort-Ville',stop_lat='47.633278',stop_lon='6.854053'),dict(stop_id='StopPoint:OCETrain TER-87184523',stop_name='Montbéliard',stop_lat='47.51055',stop_lon='6.801336')]
            tables={'stops.txt':stops,'routes.txt':[dict(route_id='r',route_short_name='T1',route_type='3' if mode=='bus' else '2')],'trips.txt':[dict(trip_id='t',route_id='r',service_id='s')],'stop_times.txt':[dict(trip_id='t',stop_id=s['stop_id'],stop_sequence=str(i),departure_time='09:00:00' if i==0 else '09:20:00',arrival_time='09:00:00' if i==0 else '09:20:00') for i,s in enumerate(stops)]}
            tables['calendar_dates.txt']=[dict(service_id='s',date='20261026',exception_type='1')]
            return lambda name:tables.get(name,[])
        with patch.object(builder,'ROOT',self.tmp),patch.object(builder,'readzip',readzip):
            builder.build(ROOT/'output/review/sources/campus-20261128.osm','bus','rail',ROOT/'output/review/sources')
        data=json.loads((self.tmp/'data/network.json').read_text());ns={n['id']:n for n in data['nodes']}
        self.assertEqual(ns['restaurant_path']['source_ref'],'way/155028296');self.assertFalse(ns['campus_road']['meeting_allowed']);self.assertTrue(ns['room212']['meeting_allowed'])
        self.assertEqual(data,correct_inventory(data,ROOT/'output/review/sources'))


if __name__=='__main__':unittest.main()
