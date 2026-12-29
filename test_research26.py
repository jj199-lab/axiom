import json
from pathlib import Path
import unittest
import research26 as r


class Research(unittest.TestCase):
    def test_snapshot_and_parity(self):
        data = json.loads((Path(__file__).with_name('website') / 'research26.json').read_text())
        self.assertEqual(data['source_sha256'], r.b.SHA)
        self.assertEqual(len(data['runs']), 51)
        for i, old in enumerate(r.b.report()):
            stages = data['runs'][3*i:3*i+3]
            for stage, row in enumerate(stages):
                self.assertEqual(row['held'], old['held'])
                self.assertLess(row['train'][-1][0], row['held'][0][0])
                fresh = r.run(old['series'], r.b.load()[old['series']], stage, 1)
                for m in r.METHODS:
                    model = row['models'][m]
                    self.assertEqual(len(model['samples']), 9)
                    self.assertEqual(model['us'], r.statistics.median(model['samples']))
                    for record in (model, fresh['models'][m]):
                        del record['samples'], record['us']
                self.assertEqual(row, json.loads(json.dumps(fresh)))
            for m, ref in old['models'].items():
                self.assertEqual(stages[-1]['models'][m]['predicted'], ref['predictions'])
            self.assertEqual(stages[-1]['models']['Search']['credit'], old['credit'])

    def test_isolation(self):
        pairs = sorted(r.b.load()['pump'])
        before = r.run('pump', pairs, 0, 1)
        pairs[3:] = [(x, y*2) for x,y in pairs[3:]]
        after = r.run('pump', pairs, 0, 1)
        for m in r.METHODS:
            self.assertEqual(before['models'][m]['fit'], after['models'][m]['fit'])

    def test_invalid(self):
        row = r.run('VLE-dodecane', r.b.load()['VLE-dodecane'], 2, 1)
        self.assertEqual(row['leaders'], [])
        self.assertFalse(row['models']['Basic']['qualified'])
