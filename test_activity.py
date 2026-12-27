import unittest
from unittest.mock import patch
import test_operator
import ready760, operator760, peer760, contest

class Activity(unittest.TestCase):
    def setUp(self):
        fixture=test_operator.OperatorTests()
        fixture.setUp()
        self.r,self.g,self.state=fixture.r,fixture.g,fixture.state
        self.g['active']=[False]*4
        for peer in self.state['peers']:
            peer['active']=False

    def test_stale_permitted(self):
        s=ready760.roster(self.g)
        self.assertFalse(s['validator_active'])
        self.assertTrue(s['validator_permit'])
        self.assertEqual(s['registered_uids'],[0,1,2,3])
        self.assertEqual(operator760.plan(self.r,self.state,self.g)['uids'],[1])

    def test_no_permit(self):
        self.g['validator_permit'][0]=False
        with self.assertRaises(ValueError):ready760.roster(self.g)
        with self.assertRaises(ValueError):operator760.plan(self.r,self.state,self.g)

    def test_missing_inactive(self):
        for field,value in [('active',False),('hotkeys','guest'),('coldkeys','other'),('validator_permit',False)]:
            self.g[field].append(value)
        self.assertEqual(ready760.roster(self.g)['registered_external_uids'],[4])
        with self.assertRaises(ValueError):contest.complete_roster(self.g,self.r['manifest']['network']['addresses'])
