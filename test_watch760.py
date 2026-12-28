import unittest
from watch760 import Monitor

class Alerts(unittest.TestCase):
    def setUp(self):
        self.m=Monitor()

    def tick(self,b,t):
        return self.m.poll(lambda:dict(block=b,level='ok'),lambda:t)[0]

    def test_stale(self):
        self.assertFalse(self.tick(10,0)['stale'])
        self.assertFalse(self.tick(10,179)['stale'])
        self.assertTrue(self.tick(10,180)['stale'])
        self.assertFalse(self.tick(11,181)['stale'])

    def test_regression(self):
        self.tick(100,0)
        self.assertEqual(self.tick(99,60)['level'],'unknown')
        self.assertTrue(self.tick(100,190)['stale'])

    def test_recovery(self):
        def offline():
            raise TimeoutError('sensitive detail')
        for wait in [5,10,20,40,60,60]:
            state,delay=self.m.poll(offline)
            self.assertNotIn('sensitive',str(state))
            self.assertEqual(delay,wait)
        self.assertEqual(self.tick(9,100)['recovered_after_errors'],6)
        self.assertEqual(self.m.poll(offline)[1],5)
