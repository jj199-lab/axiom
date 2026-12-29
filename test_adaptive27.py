import unittest
import json
from pathlib import Path
import adaptive27 as a


class Adaptive(unittest.TestCase):
    def test_replay(self):
        data = json.loads((Path(__file__).parent/'website/adaptive27.json').read_text())
        self.assertEqual(data,json.loads(json.dumps(a.report())))
        self.assertEqual([r['series'] for r in data if r['qualified']],['friction-smooth','pump'])
        for r in data:
            ref = a.bench.evaluate(r['series'],a.bench.load()[r['series']])
            self.assertEqual(r['search'],ref['models']['Search']['mape'])
            self.assertEqual(r['held'],list(map(list,ref['held'])))
            if r['qualified']:
                self.assertLess(r['mape'],min(r['baselines']))
                self.assertLessEqual(r['worst'],.05)
            else:
                self.assertEqual(r['credit'],0)

    def test_blind_selection(self):
        for name, pairs in a.bench.load().items():
            rows = sorted(pairs)
            cut = len(rows)*2//3
            changed = rows[:cut]+[(x,y*.9) for x,y in rows[cut:]]
            before = a.evaluate(name,rows)
            after = a.evaluate(name,changed)
            self.assertEqual(before['choices'],after['choices'])
            self.assertEqual(before['predictions'],after['predictions'])

    def test_signed_slopes(self):
        for bias,slope in [(3,-1),(-1,2),(1,2)]:
            tokens=a.fit('a',[(x,bias+slope*x) for x in [1,2]])
            self.assertAlmostEqual(a.predict(tokens,1.5),bias+1.5*slope)

    def test_abstention(self):
        self.assertEqual(a.select([(1,4),(2,4),(3,4)],True),[])
        with self.assertRaises(ValueError):
            a.select([(1,1),(1,2),(2,3)],False)

    def test_domain(self):
        name='VLE-tridecane'
        row=a.evaluate(name,a.bench.load()[name])
        self.assertTrue(row['valid'])
        self.assertFalse(row['qualified'])
        self.assertIn('Invalid baseline',row['reason'])
