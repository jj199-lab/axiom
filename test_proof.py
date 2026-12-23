from unittest import TestCase
from lab import services,run
from proof import verify

class TestProof(TestCase):
    def test_identity_and_replay(self):
        with services() as ports:
            r=run(ports,42,nonce=17)
            tasks=[{k:v for k,v in t.items() if k not in ('audit','formula')} for t in r['tasks']]
            proofs=[m['receipt'] for m in r['miners']]
            self.assertEqual(len(set(p['key'] for p in proofs)),3)
            for p in proofs:
                verify(tasks=tasks,**p)
                for patch in [dict(challenge='other'),dict(answers=[]),dict(tasks=[])]:
                    with self.assertRaises(ValueError):
                        verify(**({'tasks':tasks,**p}|patch))
