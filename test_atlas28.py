import json
import unittest
from pathlib import Path


class Atlas(unittest.TestCase):
    def test_snapshot(self):
        doc = json.loads((Path(__file__).parent/'website/atlas.json').read_text())
        self.assertEqual(doc['date'], '2026-12-29')
        rows = doc['rows']
        self.assertEqual(len(rows), 145)
        self.assertEqual({r['id'] for r in rows},set(range(1,146)))
        self.assertEqual([r['rank'] for r in rows],list(range(1,146)))
        caps = [r['usd'] for r in rows]
        self.assertEqual(caps,sorted(caps,reverse=True))
        self.assertEqual(round(100*sum(caps[:25])/sum(caps)),73)
        for row in rows:
            self.assertGreater(row['usd'],0)
            for field in ('category','name','work'):
                self.assertTrue(row[field])
                self.assertNotIn('<',row[field])
