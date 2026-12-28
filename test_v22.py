import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import pressure, publish760, contest

class Families(unittest.TestCase):
    def split(self,n,delta=0,enabled=True):
        rows={'search':dict(credit=1.,predictions=[1.]),
              'relative':dict(credit=1.,predictions=[1.001])}
        rows.update({f'z{i}':dict(credit=1.,predictions=[1.+delta]) for i in range(n)})
        pressure.allocate(rows,{k:k for k in rows},families=enabled)
        self.assertAlmostEqual(sum(v['share'] for v in rows.values()),1)
        return rows['relative']['share']

    def test_exact(self):
        for n in (1,3,8):
            self.assertAlmostEqual(self.split(n),.5)
            self.assertAlmostEqual(self.split(n,enabled=False),1/(n+2))

    def test_boundary(self):
        self.assertAlmostEqual(self.split(8,.9e-6),.5)
        self.assertAlmostEqual(self.split(8,1.1e-6),1/3)

    def test_versions(self):
        self.assertNotEqual(contest.OWNER_RULES,contest.V2_OWNER_RULES)
        for r in (contest.OWNER_RULES,contest.V2_OWNER_RULES):
            self.assertTrue(contest.current({'rules':r}))

    def test_rate_limit(self):
        with patch.object(publish760,'urlopen',side_effect=HTTPError('url',403,'limit',{},None)), patch.object(publish760.subprocess,'run') as call:
            call.return_value.stdout=b'{"private":true,"full_name":"a/b"}'
            with self.assertRaises(ValueError):publish760.repository('a/b')
            call.return_value.stdout=b'{"private":false,"full_name":"a/b"}'
            publish760.repository('a/b')
