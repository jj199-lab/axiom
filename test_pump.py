import json
from pathlib import Path
import unittest
from verify_pump import verify


class PumpReview(unittest.TestCase):
    def setUp(self):
        self.report=json.loads(Path(__file__).with_name('pump-example.json').read_text())

    def test_public(self):
        self.assertEqual(verify(self.report),'Advance to review')

    def test_wrong_digest(self):
        with self.assertRaises(ValueError):
            verify(self.report,'0'*64)

    def test_measurement(self):
        self.report['test'][0][1]+=1
        with self.assertRaises(ValueError):
            verify(self.report)

    def test_metric(self):
        self.report['stats'][0]['mean']=0
        with self.assertRaises(ValueError):
            verify(self.report)

    def test_decision(self):
        self.report['verdict']='Keep the baseline'
        with self.assertRaises(ValueError):
            verify(self.report)
