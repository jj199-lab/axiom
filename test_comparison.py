import json
import unittest
import comparison as c
from fractions import Fraction as F
from mathcore import calculate

class Comparison(unittest.TestCase):
    def test_exact(self):
        fit=c.relative([('1','5'),('2','16'),('3','33')])
        self.assertEqual(calculate(fit,{'a':F(4)}),56)
        self.assertEqual(c.relative([('1','2')]*12),[])

    def test_reproduce(self):
        result=c.benchmark()
        self.assertEqual(result,json.loads((c.ROOT/'comparison.json').read_text()))
        self.assertEqual(len(result['rounds']),100)
        for row in result['rounds']:
            self.assertAlmostEqual(sum(item['share'] for item in row.values()),1)
