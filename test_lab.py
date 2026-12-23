import unittest
from legacy import services,run,grade,calculate,sample,answer,F
import random
class LabTests(unittest.TestCase):
    def test_cases(self):
        x=dict(a=600,b=10,c=50)
        self.assertEqual([answer(i,x) for i in range(6)],[120,F(120,13),F(250,3),300000,110,29500])
    def test_bad(self):
        for tokens in [None,[],['a','a'],['1','0','/'],['x'],['a']*26,[{}]]:
            self.assertEqual(grade(0,tokens,[dict(x=dict(a=5,b=1,c=5))],[dict(a=6,b=2,c=3)])['credit'],0)
    def test_gate(self):
        x=dict(a=100,b=10,c=20)
        g=grade(0,['50'],[dict(x=dict(a=200,b=10,c=20))],[x])
        self.assertEqual((g['hits'],g['credit']),(1,0))
    def test_boundary(self):
        for i in range(6):
            x=sample(i,random.Random(1),True)
            self.assertEqual(answer(i,x),x["c"] if i==4 else 0)
    def test_round(self):
        with services() as ports:
            self.assertEqual(len(set(ports.values())),3)
            a=run(ports,42,nonce=17)
            b=run(ports,42,nonce=17)
            self.assertEqual(a['tasks'],b['tasks'])
            self.assertEqual([m['points'] for m in a['miners']],[224,128,0])
            self.assertAlmostEqual(sum(m['weight'] for m in a['miners']),1)
            self.assertNotEqual(run(ports,42,block=lambda:12,nonce=17)['tasks'],a['tasks'])
    def test_down(self):
        with services() as ports:
            ports['search']=1
            a=run(ports,42,nonce=17)
            self.assertEqual(a['miners'][0]['status'],'unavailable')
            self.assertEqual(a['miners'][1]['weight'],1)
    def test_abstain(self):
        self.assertEqual(run({'none':1},42,nonce=17)['miners'][0]['weight'],0)
    def test_units(self):
        from dimensions import dimension,SPECS
        self.assertEqual(dimension(['a','b','+'],SPECS[0]),'Incompatible sum or difference')
        self.assertEqual(dimension(['a','b','*','c','/'],SPECS[0]),'Pass')
        self.assertEqual(dimension(['a','b','*','c','*'],SPECS[2]),'Pass')
        self.assertNotEqual(dimension(['a','c','/'],SPECS[3]),'Pass')
    def test_scale(self):
        from legacy import samples
        rng=random.Random(2)
        self.assertEqual(grade(2,['a','b','*','c','*'],samples(2,rng,4),[sample(2,rng)])['credit'],0)
    def test_history(self):
        with services() as p:
            past=[dict(scores={'search':0,'basic':1})]*12
            a=run(p,42,nonce=17,history=past)
            self.assertEqual(len(a['prior']),9)
            self.assertAlmostEqual(a['miners'][0]['consistency'],.0875)
    def test_rotation(self):
        with services() as p:
            ids={t['name'] for i in range(10) for t in run(p,i,nonce=1)['tasks']}
            self.assertEqual(len(ids),11)
