from unittest import TestCase
from copy import deepcopy
from lab import services,run,public,generate,calculate,F
from generator import fingerprint
from audit import audit
from dimensions import dimension
import json

class MixedRound(TestCase):
    @classmethod
    def setUpClass(cls):
        with services() as p:
            cls.r=json.loads(json.dumps(run(p,42,block=lambda:123,nonce=2**117+1)))
            cls.other=run(p,43,nonce=7)
    def test_rebuild(self):
        audit(self.r)
        audit(self.other)
        self.assertNotEqual(self.r['commit'],self.other['commit'])
    def test_no_leak(self):
        for t in public(self.r['tasks']):
            self.assertNotIn('formula',t)
            self.assertNotIn('audit',t)
    def test_cases(self):
        for seed in range(50):
            tasks=generate(seed,42,None,reveal=True)
            self.assertEqual(len(set(fingerprint(t['formula']) for t in tasks)),8)
            self.assertEqual(sum(t['kind']=='generated' for t in tasks),3)
            for t in tasks:
                self.assertEqual(dimension(t['formula'],t['dimensions']),'Pass')
                self.assertEqual(len(t['audit']),32)
                for e in t['examples']+t['audit'] if t['kind']!='noisy' else []:
                    self.assertEqual(calculate(t['formula'],e['x']),F(e['y']))
                if t['kind']!='demo':self.assertGreater(min(e['x']['a'] for e in t['audit'][24:]),max(e['x']['a'] for e in t['examples']))
    def test_mutations(self):
        for path,value in [
            (('nonce',),1),(('height',),124),(('commit',),'x'),(('seed',),3),
            (('tasks',0,'formula'),[]),(('tasks',0,'audit',0,'y'),'bad'),
            (('tasks',1,'examples',1,'y'),'bad'),(('miners',0,'points'),-1),
            (('miners',0,'score'),-1),(('miners',0,'weight'),7),
            (('miners',0,'checks',0,'wide'),-1),(('miners',1,'receipt','challenge'),'replay'),
            (('miners',0,'receipt'),self.other['miners'][0]['receipt']),
            (('miners',0,'receipt','answers',0),['1']), (('miners',0,'checks',0,'tokens'),[])]:
            with self.subTest(path=path):
                obj=deepcopy(self.r)
                ptr=obj
                for k in path[:-1]:ptr=ptr[k]
                ptr[path[-1]]=value
                with self.assertRaises(ValueError):audit(obj)
    def test_stale_round(self):
        from audit import tally
        total=sum(tally(t,c['tokens'])['credit'] for t,c in zip(self.other['tasks'],self.r['miners'][0]['checks']))
        self.assertLess(total,128)
