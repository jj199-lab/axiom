import unittest
from io import StringIO
from unittest.mock import patch
import contest, experiment, pilot, witness

class PublicTests(unittest.TestCase):
    def test_pinned_round(self):
        r=witness.bundle(witness.ROOT/(witness.PREFIX+'report.json'),witness.DIGEST)
        self.assertIsNone(r['manifest']['network'])
        self.assertEqual(r['results']['board']['search']['qualified'],8)

    def test_unrelated_history(self):
        with patch.object(witness,'git',return_value=b'wrong'):
            with self.assertRaises(ValueError):
                witness.history()

    def test_owner_diversity(self):
        g=dict(coldkeys=['owner','other','other','owner'],owner_coldkey='owner')
        ids={'validator':0,'peer_1':1,'peer_2':2,'peer_3':3}
        self.assertEqual(contest.external_owners(g,ids,1),1)
        with self.assertRaises(ValueError):
            contest.external_owners(g,ids,2)
        with self.assertRaises(ValueError):
            contest.external_owners(g,{'peer_3':3},1)

    def test_public_agreement(self):
        result=pilot.evaluate(experiment.measurements())
        for name,m in experiment.report()['models'].items():
            self.assertAlmostEqual(result['mape'][name],m['mape'])

    def test_group_split(self):
        rows=experiment.measurements()
        a=pilot.evaluate(rows)
        b=pilot.evaluate(rows+[dict(rows[-2],K=1)])
        self.assertEqual((b['train'],b['held_out']),(4,3))
        self.assertEqual(a['tokens'],b['tokens'])
        self.assertFalse(b['qualified'])

    def test_bad_csv(self):
        for s in ('1,NaN','1,','-1,1','2,1,3'):
            with self.assertRaises(ValueError):
                pilot.read(StringIO('Re,K\n'+s))
