from unittest import TestCase
from lab import services,run
from proof import verify

class TestProof(TestCase):
    def test_identity_and_replay(self):
        with services() as ports:
            r=run(ports,42,nonce=17)
            from lab import public; tasks=public(r['tasks'])
            proofs=[m['receipt'] for m in r['miners']]
            self.assertEqual(len(set(p['key'] for p in proofs)),3)
            for p in proofs:
                verify(p['key'],p['challenge'],tasks,p['answers'],p['signature'])
                for patch in [dict(challenge='other'),dict(answers=[]),dict(tasks=[])]:
                    with self.assertRaises(ValueError):
                        verify(**({'tasks':tasks,**{k:p[k] for k in ('key','challenge','answers','signature')}}|patch))
