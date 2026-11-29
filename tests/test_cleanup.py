"""Cleanup contracts, with small independent route/allowance oracles."""
import copy,itertools,json,math,os,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import test_project as f
from solver import solve,walking_network,progress


def access(a,b):
    return {**f.edge(a,b,60,None),'quality':'unverified','shared_access_allowance':True}


class CleanupTests(unittest.TestCase):
    def test_complete_transfer_charges_once_and_preserves_atomic_order(self):
        n=f.network('ABCD',[access('A','B'),f.edge('B','C',80,104),access('C','D')])
        r=solve(n,dict(participants=[f.person('Same name','A',modes=['walk'])],candidates=['D']))
        route=r['routes'][0]
        self.assertEqual(route['time'],140);self.assertIsNone(route['distance'])
        self.assertEqual([s['id'] for s in route['steps']],['A-B','B-C','C-D'])
        self.assertEqual([s['seconds'] for s in route['steps']],[60,80,0])
        self.assertTrue(route['steps'][-1]['allowance_already_counted'])
        self.assertEqual(sum(s['seconds'] for s in route['steps']),route['time'])
        for a,b in zip(route['steps'],route['steps'][1:]):
            self.assertEqual(a['destination'],b['origin']);self.assertEqual(a['planned_end'],b['planned_start'])

    def test_mapped_walk_has_no_added_allowance(self):
        n=f.network('ABC',[f.edge('A','B',20),f.edge('B','C',30)])
        r=solve(n,dict(participants=[f.person('Walker','A')],candidates=['C']))
        self.assertEqual(r['routes'][0]['time'],50)

    def test_weighted_matrix_matches_simple_path_enumeration(self):
        # Compare against all simple physical paths, independently charging a
        # single 60 s if any access interface is present.
        es=[access('A','B'),f.edge('B','C',7),access('C','D'),f.edge('A','D',90),f.edge('A','C',65),f.edge('D','A',13)]
        n=f.network('ABCD',es);_,c=walking_network(n,True)
        for a,b in itertools.product('ABCD',repeat=2):
            def paths(at,seen,cost,uncertain):
                if at==b:yield cost+60*uncertain;return
                for e in es:
                    if e['origin']==at and e['destination'] not in seen:
                        yield from paths(e['destination'],seen|{e['destination']},cost+(0 if e.get('shared_access_allowance') else e['seconds']),uncertain or e.get('shared_access_allowance',False))
            expected=min(paths(a,{a},0,False),default=math.inf)
            self.assertEqual(c['completed'][c['ids'].index(a)][c['ids'].index(b)]['time'],expected)

    def transit(self,margin=120,clock='09:03:00'):
        # 90 s fully mapped vs 40 s walking + 60 s shared preparation.
        # The latter catches the vehicle with a 120 s preparation margin,
        # although the former is the shorter pure walking-matrix result.
        n=f.network('ABCD',[f.edge('A','C',90),access('A','B'),f.edge('B','C',40)],
                    [f.ride('rail','C','D',clock,'09:10:00','train')],f.SERVICE)
        req=dict(participants=[f.person('Traveller','A',f.stamp(),f.stamp()+3600)],candidates=['D'],boarding={'bus':60,'train':margin})
        return solve(n,req)

    def test_boarding_replaces_shared_preparation_and_keeps_weighted_alternative(self):
        r=self.transit();self.assertTrue(r['feasible']);steps=r['routes'][0]['steps']
        self.assertEqual([s['id'] for s in steps[:2]],['A-B','B-C'])
        wait=next(s for s in steps if s['mode']=='wait')
        self.assertEqual(wait['boarding_seconds'],60);self.assertEqual(wait['seconds'],80)
        self.assertEqual(sum(s['seconds'] for s in steps),600)
        state=progress(r['routes'][0],f.stamp(),r['window_start'],r['window_end'],r['boarding'])
        self.assertEqual(state['forecast_arrival'],f.stamp()+600)

    def test_larger_explicit_boarding_margin_can_genuinely_miss_connection(self):
        self.assertFalse(self.transit(180)['feasible'])
        self.assertTrue(self.transit(120)['feasible'])

    def test_allowance_is_in_horizon_inclusive_boundary_and_source_only_gate(self):
        n=f.network('ABC',[access('A','B'),f.edge('B','C',1740)])
        req=dict(participants=[f.person('Walker','A',1000,5000,['walk'])],candidates=['C'],horizon_hours=.5,duration=0)
        self.assertEqual(solve(n,req)['routes'][0]['arrival'],2800)
        n['edges'][-1]['seconds']=1741
        self.assertFalse(solve(n,req)['feasible']);self.assertTrue(solve(n,{**req,'horizon_hours':1})['feasible'])
        self.assertFalse(solve(n,{**req,'horizon_hours':1,'allow_unverified':False})['feasible'])

    def test_duplicate_names_are_valid_but_blank_names_are_not(self):
        n=f.network('AB',[f.edge('A','B',20)])
        req=dict(participants=[f.person('Alex','A'),f.person('Alex','B')],candidates=['B'])
        r=solve(n,req);self.assertEqual([p['participant'] for p in r['routes']],[0,1]);self.assertEqual([p['name'] for p in r['routes']],['Alex','Alex'])
        req['participants'][0]['name']='  '
        with self.assertRaisesRegex(ValueError,'name'):solve(n,req)

    def test_public_choices_are_physical_access_points_and_internal_nodes_stay_internal(self):
        d=json.loads(Path(os.environ.get('CAMPUS_MEET_DATA',ROOT/'data/network.json')).read_text(encoding='utf-8'))
        expected={'belfort_entrance','mont_station_access','bus:ACR3','bus:ACR6','bus:CAMS','bus:CAMS2','c_path','room212','library_path','memo_path','parking_path','restaurant_path','osm_12195451409','grand_amphi_outside','amphi_b_inside','grand_amphi_upper','grand_amphi_ground','place_saint_martin','pres_la_rose'}
        self.assertEqual({n['id'] for n in d['nodes'] if n.get('selectable')},expected)
        ns={n['id']:n for n in d['nodes']}
        self.assertEqual(ns['belfort_entrance']['source_ref'],'node/6150526009')
        self.assertEqual(ns['mont_station_access']['source_ref'],'node/10785351948')
        for id in ('place_corbis','place_armes'):
            self.assertTrue(ns[id]['retired']);self.assertFalse(ns[id]['selectable']);self.assertFalse(ns[id]['meeting_allowed'])
        self.assertTrue(any(t['origin']=='bus:GDBE' or t['destination']=='bus:GDBE:arrival' for t in d['trips']))
        self.assertTrue(ns['belfort_entrance']['selectable']);self.assertTrue(ns['belfort_entrance']['meeting_allowed'])
        for id in ('train:StopPoint:OCETrain TER-87184002','train:StopPoint:OCETrain TER-87184523'):
            self.assertFalse(ns[id]['selectable']);self.assertFalse(ns[id]['meeting_allowed'])
        self.assertTrue(ns['mont_station_access']['meeting_allowed'])


if __name__=='__main__':unittest.main()
