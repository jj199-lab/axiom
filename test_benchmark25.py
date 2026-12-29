import tempfile
import unittest
from pathlib import Path
import benchmark25 as bench


class Experimental(unittest.TestCase):
    def test_ranges(self):
        report = bench.report()
        self.assertEqual(len(report), 17)
        self.assertEqual(sum(len(r['held']) for r in report), 58)
        for r in report:
            rows = sorted(bench.load()[r['series']])
            self.assertLess(rows[r['training']-1][0], r['held'][0][0])
            self.assertFalse(r['qualified'])
            self.assertEqual(r['credit'], 0)

    def test_training_only(self):
        for name, pairs in bench.load().items():
            rows = sorted(pairs)
            before = bench.evaluate(name, rows)
            rows[-1] = (rows[-1][0], rows[-1][1]*0.8)
            after = bench.evaluate(name, rows)
            for k, m in before['models'].items():
                self.assertEqual(m['fit'], after['models'][k]['fit'])
                self.assertEqual(m['predictions'], after['models'][k]['predictions'])

    def test_checksum(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'changed.csv'
            path.write_bytes(bench.DATA.read_bytes()+b' ')
            with self.assertRaises(ValueError):
                bench.load(path)
