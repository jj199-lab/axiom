import unittest, json, tempfile
from pathlib import Path
from unittest.mock import patch
import experiment as e

class Pipeline(unittest.TestCase):
    def test_data_and_split(self):
        rows=e.measurements()
        self.assertEqual([r['row'] for r in rows],[1,2,3,4,5,6])
        self.assertLess(max(r['Re'] for r in rows[:4]),min(r['Re'] for r in rows[4:]))
        self.assertAlmostEqual(rows[0]['Re'],52645.23013,4)
        self.assertEqual(rows[-1]['raw']['Hin_m'],'9.8962')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'invalid.csv'
            path.write_bytes(e.DATA.read_bytes()[:-4])
            with self.assertRaises(ValueError):e.measurements(path)
    def test_holdout_cannot_change_fits(self):
        before=e.report()['models']
        rows=e.measurements()
        rows[-1]['K']*=2
        with patch.object(e,'measurements',return_value=rows):
            after=e.report()['models']
        for name in before:
            self.assertEqual(before[name]['predictions'],after[name]['predictions'])
        self.assertFalse(after['Candidate']['qualified'])
    def test_baselines(self):
        m=e.report()['models']
        self.assertAlmostEqual(m['Linear']['mape'],.02253209,7)
        self.assertAlmostEqual(m['Power law']['mape'],.00746146,7)
        self.assertAlmostEqual(m['Candidate']['mape'],.00111714,7)
    def test_gate(self):
        for errors,baselines in [([.01,.01],[.01,.02]),([.02,.02],[.03,.01]),([0,.051],[.1,.2])]:
            self.assertEqual(e.score(errors,baselines,5)['credit'],0)
        self.assertLess(e.score([.01,.02],[.02,.03],11)['credit'],e.score([.01,.02],[.02,.03],10)['credit'])
    def test_invalid(self):
        for tokens in [[],['0'],['Re','0','/'],['Q'],['Re']*26,['1','2','-'],['NaN']]:
            self.assertEqual(e.report(tokens)['models']['Candidate']['credit'],0)
    def test_report(self):
        for tokens in [None,['42']]:
            report=json.loads(json.dumps(e.report(tokens)))
            e.verify(report)
            report['models']['Candidate']['credit']+=1
            with self.assertRaises(ValueError):e.verify(report)
