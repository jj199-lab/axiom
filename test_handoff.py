"""Offline rehearsal. All hotkeys are temporary development fixtures."""
import asyncio
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from bittensor.wallet import Keypair, Wallet
import contest
import peer760
import operator760 as op
from trial_receipt import receipt
import subnet760 as s

class Handoff(unittest.TestCase):
    def test_fourth_process(self):
        self.rehearse('search')

    def test_relative_guest(self):
        self.rehearse('relative')

    def rehearse(self,policy):
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
            path=str(Path(home)/'.bittensor/wallets')
            names=s.ROLES+['guest']
            hot=[]
            for name in names:
                key=Keypair.create_from_uri('//Alice//rehearsal//'+name)
                hot.append(key.ss58_address)
                w=Wallet(name='trial' if name=='guest' else 'axiom',hotkey=name,path=path)
                w.hotkey_file.set_keypair(key,encrypt=False)
            g=dict(network_registered_at=8718812,netuid=760,name='AXIOM',block=8723760,
                   owner_hotkey=hot[0],hotkeys=hot,owner_coldkey='owner',coldkeys=['owner']*4+['other'],
                   active=[False]*5,validator_permit=[True]+[False]*4)
            with subprocess.Popen([sys.executable,str(contest.ROOT/'subnet760.py'),'--serve-role','formula',
                                   '--wallet','trial','--hotkey','guest','--port','0','--validator-address',hot[0],'--pressure-policy',policy],
                                  stdout=subprocess.PIPE,text=True) as child:
                try:
                    port=int(child.stdout.readline().split()[0])
                    info=asyncio.run(s.request(port,'identity',{}))
                    self.assertEqual(peer760.inspect_peer(info,g)['uid'],4)
                    stages=[]
                    with patch.object(s,'Wallet',side_effect=lambda **kw: Wallet(path=path,**kw)), \
                         patch.object(s,'graph',return_value=g), \
                         patch.object(s,'snapshot',return_value=(g,'0x'+'a'*64)), \
                         patch.object(s,'target_hash',side_effect=lambda block,*a:'0x'+format(block,'064x')):
                        r=contest.registered([port],lambda stage,data:stages.append(stage),1)
                        self.assertEqual(contest.verify_chain(r,1),1)
                        self.assertEqual(r["manifest"]["rules"],contest.OWNER_RULES)
                        self.assertEqual(r["manifest"]["network"]["owners"]["peer_4"],4)
                        n=r['manifest']['network']
                        self.assertEqual(r['training_block_hash'],'0x'+format(n['block']+5,'064x'))
                        self.assertEqual(r['target_hash'],'0x'+format(n['block']+10,'064x'))
                        with patch.object(s,'target_hash',return_value=r['target_hash']):
                            with self.assertRaisesRegex(ValueError,'Training block mismatch'):
                                contest.verify_chain(r)
                        self.assertEqual(stages,['manifest','sealed'])
                        self.assertTrue(contest.verify(r))
                        import pressure
                        seed=contest.training_seed(r['secret'],r['training_block_hash'])
                        tasks,_=pressure.generate(seed)
                        self.assertEqual(r['receipts']['peer_4']['answers'],[pressure.solve(t,policy) for t in tasks])
                        self.assertEqual(r['results']['attribution']['review'],policy=='search')
                        board=r['results']['board']
                        if policy=='search':
                            self.assertEqual(board['search']['share'],board['peer_4']['share'])
                        else:
                            self.assertGreater(board['peer_4']['share'],0)
                        report=Path(home)/'guest.report.json'
                        op.store(report,r)
                        for stage,data in op.stages(r).items():
                            op.store(Path(home)/f'guest.{stage}.json',data)
                        result=receipt(report,r['commit'],4)
                        self.assertEqual(result['guest_hotkey'],hot[4])
                        self.assertNotIn('secret',result)
                        with self.assertRaises(ValueError):receipt(report,r['commit'],1)
                        with self.assertRaises(ValueError):receipt(report,'0'*64,4)
                        g['coldkeys'][-1]='owner'
                        with self.assertRaises(ValueError):contest.verify_chain(r,1)
                finally:
                    child.terminate()
                    child.wait(timeout=5)
