import copy,json,os,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from bittensor.wallet import Keypair,Wallet
import fieldlab as f
import subnet760 as s
from fieldreport import html

class Field(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with f.services() as ports:cls.r=json.loads(json.dumps(f.run(ports)))
    def test_split(self):
        self.assertEqual(len(f.datasets()),23)
        for t,d in zip(f.public()[1:],f.datasets()[1:]):
            self.assertEqual(len(t['samples']),10)
            self.assertEqual(len(d['rows']),14)
            self.assertEqual(t['samples'],d['rows'][:10])
            self.assertEqual(min(x for x,y in d['rows'][10:]),.375)
            self.assertEqual(max(x for x,y in t['samples']),.35)
    def test_checksum(self):
        with self.assertRaises(ValueError):f.datasets(Path(__file__))
    def test_competition(self):
        f.verify(self.r)
        self.assertEqual(sum(bool(p) for p in self.r['receipts'].values()),3)
        self.assertEqual(self.r['results']['cases'][0]['winners'],['search'])
        self.assertFalse(any(t['winners'] for t in self.r['results']['cases'][1:]))
        self.assertIn('No qualifying model',html(self.r))
        self.assertAlmostEqual(self.r['results']['yachts']['Power law']['mape'],.42600165)
    def test_tamper(self):
        for path in [('results','cases',0,'winners'),('receipts','basic','salt'),('nonce',),('keys','search')]:
            r=copy.deepcopy(self.r)
            v=r
            for k in path[:-1]:v=v[k]
            v[path[-1]]='bad'
            with self.assertRaises(ValueError):f.verify(r)
    def test_registered_mock(self):
        keys={k:Keypair.create_from_uri('//Alice//'+k) for k in s.ROLES}
        hot=[v.ss58_address for v in keys.values()]
        g=dict(network_registered_at=8718812,netuid=760,name='AXIOM',owner_hotkey=hot[0],hotkeys=hot,coldkeys=['a']*4,owner_coldkey='a',active=[True]*4,validator_permit=[True,False,False,False],block=8723760)
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,HOME=d),patch.object(s,'snapshot',return_value=(g,'0x'+'a'*64)):
            for k,v in keys.items():
                w=Wallet(name='axiom',hotkey=k,path=d+'/.bittensor/wallets')
                w.hotkey_file.set_keypair(v,encrypt=False)
            with patch.object(s,'Wallet',side_effect=lambda **kw: Wallet(path=d+'/.bittensor/wallets',**kw)):
                r=json.loads(json.dumps(f.registered([])))
            f.chain_check(r)
            self.assertTrue(all(r['receipts'].values()))
            g['validator_permit'][0]=False
            with self.assertRaises(ValueError):f.chain_check(r)
            r['network']['uids']['formula']=7
            with self.assertRaises(ValueError):f.verify(r)
