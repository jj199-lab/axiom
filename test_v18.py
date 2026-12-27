import json
from pathlib import Path
import unittest
import contest, pressure, policy_replay, watch760

class Policy(unittest.TestCase):
    def test_archives(self):
        actual=policy_replay.compare()
        recorded=json.loads(Path(__file__).with_name('policy-results.json').read_text())
        for scenario in recorded['scenarios'].values():
            for data in scenario.values():data.pop('adapter')
        self.assertEqual(actual,recorded)
        self.assertEqual(actual['cases'],16)
        for key,expected in [('one_guest',.5),('three_one_coldkey',.5),('three_distinct',.75)]:
            self.assertAlmostEqual(actual['scenarios'][key]['v18']['mean_guest_share'],expected)

    def test_unequal(self):
        rows={k:dict(credit=c,predictions=[p]) for k,c,p in
              [('a',1,1),('b',.8,1.001),('c',.7,1),('d',1,2)]}
        pressure.allocate(rows,dict(a=0,b=1,c=1,d=0),per_case=False)
        self.assertAlmostEqual(rows['d']['share'],.5)
        self.assertAlmostEqual(rows['a']['share'],.5/1.64)
        self.assertAlmostEqual(sum(r['share'] for r in rows.values()),1)

    def test_changed_owner(self):
        g=dict(coldkeys=['a','a','b'])
        n=dict(uids=dict(validator=0,formula=1,peer_2=2),owners=dict(formula=1,peer_2=2))
        contest.check_owners(n,g)
        g['coldkeys'][2]='a'
        with self.assertRaises(ValueError):contest.check_owners(n,g)

    def test_warning(self):
        g=dict(netuid=760,name='AXIOM',network_registered_at=8718812,block=8751237,
               owner_hotkey='v',hotkeys=['v'],last_update=[8750951],activity_cutoff=5000,
               tempo=360,active=[True],validator_permit=[True])
        self.assertEqual(watch760.health(g)['remaining_blocks'],4714)
        for age,expected in [(3999,'ok'),(4000,'warning'),(5000,'warning'),(5001,'cutoff exceeded')]:
            g['block']=8750951+age
            self.assertEqual(watch760.health(g)['level'],expected)
        self.assertEqual(watch760.health(dict(g,active=[False]))['level'],'inactive')
        self.assertEqual(watch760.health(dict(g,validator_permit=[False]))['level'],'permit missing')

class Guest(unittest.TestCase):
    def test_guest_preflight(self):
        from unittest.mock import patch,Mock
        import join760
        g=dict(netuid=760,name='AXIOM',network_registered_at=8718812,block=8751237,
               owner_hotkey='v',hotkeys=['v','guest'],last_update=[8750951,0],activity_cutoff=5000,
               tempo=360,active=[True,False],validator_permit=[True,False],
               owner_coldkey='owner',coldkeys=['owner','outside'])
        wallet=Mock()
        wallet.hotkey.ss58_address='guest'
        with patch('sys.argv',['join760.py','--wallet','trial','--hotkey','guest']), \
             patch.object(join760.s,'snapshot',return_value=(g,'hash')), \
             patch.object(join760.s,'Wallet',return_value=wallet), \
             patch.object(join760.s,'trial_worker') as worker:
            join760.main()
            worker.assert_called_once_with('formula','trial','guest',8872,'v','search')
            g['coldkeys'][1]='owner'
            with self.assertRaises(ValueError):join760.main()
            self.assertEqual(worker.call_count,1)
