import unittest
import experiment, pilot, labpilot

class PilotCheck(unittest.TestCase):
    def setUp(self):
        rows=[dict(Re=r['Re'],K=r['K']) for r in experiment.measurements()]
        self.train,self.test=rows[:4],rows[4:]
        self.pin=labpilot.freeze(self.train)

    def test_public_equivalence(self):
        r=labpilot.review(self.train,self.test,self.pin)
        self.assertTrue(r['qualified'])
        self.assertEqual(r['mean_absolute_percent_error']['Candidate'],
                         100*pilot.evaluate(self.train+self.test)['mape']['Candidate'])

    def test_changed_training(self):
        self.train[0]['K']+=.01
        with self.assertRaises(ValueError):labpilot.review(self.train,self.test,self.pin)

    def test_split(self):
        for bad in ([],self.test[:1],self.train[-1:]+self.test):
            with self.assertRaises(ValueError):labpilot.review(self.train,bad,self.pin)

    def test_repeat(self):
        self.assertEqual(labpilot.review(self.train,self.test*2,self.pin)['test_count'],4)

    def test_holdout_can_fail(self):
        self.test[0]['K']*=2
        self.assertFalse(labpilot.review(self.train,self.test,self.pin)['qualified'])
