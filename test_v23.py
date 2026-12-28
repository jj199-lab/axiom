import unittest
import contest, pressure
from contribution import representatives
from study23 import sample

class ContributionTests(unittest.TestCase):
    def setUp(self):
        self.t,self.h,self.p=sample('regression23-',0)

    def result(self,p,owners=None):
        return pressure.score(self.t,self.h,p,owners or {k:k for k in p},families='round-v4')

    def test_distinct_and_rounded(self):
        r=self.result(self.p)
        self.assertGreater(r['board']['relative']['share'],.48)
        self.assertAlmostEqual(1,sum(x['share'] for x in r['board'].values()))
        self.assertEqual(r,self.result(dict(reversed(list(self.p.items())))))

    def test_empty_and_invalid(self):
        r=self.result({'x':None,'y':{'answers':[['0','0','/']]*8}})
        self.assertEqual(r['unallocated'],1)

    def test_same_owner(self):
        r=self.result(self.p,{k:'A' if k!='relative' else 'B' for k in self.p})
        for c in r['cases']:
            self.assertEqual(1,sum(v['share']>0 for k,v in c['miners'].items() if k!='relative'))

    def test_exact_and_silent(self):
        p={k:v for k,v in self.p.items() if not k.isdigit()}
        initial=self.result(p)['board']['relative']['share']
        p.update({f'z{i}':p['search'] for i in range(8)})
        p['silent']=None
        self.assertAlmostEqual(initial,self.result(p)['board']['relative']['share'])

    def test_small_differences(self):
        replies={k:{'answers':[['a']]*8} for k in ('a','b','c')}
        cases=[dict(miners={k:dict(predictions=[v]*32) for k,v in zip(replies,[1,1.000015,1.000030])}) for _ in range(8)]
        roots=representatives(cases,replies)
        self.assertEqual(roots['a'],roots['b'])
        self.assertNotEqual(roots['a'],roots['c'])

    def test_v3_dispatch(self):
        m=dict(rules=contest.V3_OWNER_RULES,keys=self.p,network=dict(owners={contest.role(k):k for k in self.p}))
        r=contest.results(m,self.t,self.h,self.p)
        old=pressure.score(self.t,self.h,self.p,contest.owners_for(m),families=True)
        self.assertEqual(r['cases'],old['cases'])

    def test_preview_guard(self):
        import operator760
        from unittest.mock import patch
        p=dict(network='test',netuid=760,uids=[1,4],weights=[.5,.5],version=0)
        with patch.object(operator760.subprocess,'run') as call:
            for change in [dict(network='finney'),dict(netuid=1),dict(uids=[4,4]),
                           dict(weights=[.4,.5]),dict(weights=[float('nan'),.5])]:
                with self.assertRaises(ValueError):
                    operator760.preview(dict(p,**change))
            call.assert_not_called()

    def test_equivalent_roundings(self):
        for k,v in self.p.items():
            if k.isdigit():
                for answer in v['answers']:
                    answer.extend(['1','*'])
        self.assertGreater(self.result(self.p)['board']['relative']['share'],.48)

    def test_non_polynomial(self):
        from contribution import polynomial
        self.assertIsNone(polynomial(['1','a','/']))
        self.assertEqual(polynomial(['a','1','+','a','*']),[0,1,1])
