import unittest,asyncio,json
from unittest.mock import patch
from copy import deepcopy
from lab import generate,public,grade,run,services
from science import allocate
from wire import decode,request
from audit import audit
from miner import infer
from proof import Endpoint

class Protocol(unittest.TestCase):
    def test_anonymous_and_zero_demo_credit(self):
        for seed in range(30):
            tasks=generate(seed,100+seed,None,reveal=True)
            for t,p in zip(tasks,public(tasks)):
                self.assertEqual(set(p),{'dimensions','examples','tolerance'})
                self.assertEqual(list(p['examples'][0]['x']),list('abc'))
                if t['kind']=='demo':
                    self.assertEqual(grade(t,t['formula'])['credit'],0)
                if t['kind']=='noisy':
                    self.assertEqual(grade(t,infer(p,'constant'))['credit'],0)
    def test_clones(self):
        for n in (1,5,20):
            group=[dict(points=96,behavior='a') for _ in range(n)]
            other=dict(points=48,behavior='b')
            allocate(group+[other])
            self.assertAlmostEqual(sum(m['weight'] for m in group),.8)
            self.assertAlmostEqual(other['weight'],.2)
    def test_bounded_input(self):
        for data in [b'['*13+b']'*13,b'{"x":0,"x":1}',b' '*32769]:
            with self.assertRaises(ValueError):decode(data)
        async def slow(*args):await asyncio.sleep(5)
        with patch('wire.exchange',slow):
            self.assertIsNone(asyncio.run(request(1234,'identity',{},.01)))
    def test_peer_and_session(self):
        with services() as ports,services() as extra:
            ports['peer_4']=extra['search']
            r=run(ports,seed=12,nonce=9)
        audit(r)
        self.assertEqual(r['miners'][0]['group_size'],2)
        for field in ['salt','seal','signature']:
            copy=deepcopy(r)
            copy['miners'][3]['receipt'][field]=''
            with self.assertRaises(ValueError):audit(copy)

class SilentMiner(unittest.TestCase):
    def test_silent_peer_scores_zero(self):
        with services() as ports:
            ports['peer_4']=Endpoint(1,'ab'*32)
            r=json.loads(json.dumps(run(ports,seed=12,nonce=9)))
        audit(r)
        silent=r['miners'][3]
        self.assertEqual((silent['status'],silent['points'],silent['weight']),('unavailable',0,0))
        self.assertGreater(r['miners'][0]['weight'],0)
        for field,value in [('points',5),('weight',1),('status','online'),('key','cd'*32)]:
            bad=deepcopy(r)
            bad['miners'][3][field]=value
            with self.assertRaises(ValueError):audit(bad)
