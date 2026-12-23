import tempfile,os,unittest,json
from unittest.mock import patch
import subnet760 as s
from bittensor.wallet import Keypair,Wallet
class Trial(unittest.TestCase):
    def setUp(self):
        self.keys={r:Keypair.create_from_uri('//Alice//'+r) for r in s.ROLES}
        self.addr={r:k.ss58_address for r,k in self.keys.items()}
        self.g=dict(netuid=760,name='AXIOM',owner_hotkey=self.addr['validator'],hotkeys=list(self.addr.values()),coldkeys=['a']*4,owner_coldkey='a',active=[True]*4,validator_permit=[True,False,False,False],commit_reveal_weights_enabled=True,min_allowed_weights=1,weights_version=0)
    def test_permit(self):
        self.g['validator_permit'][0]=False
        with self.assertRaises(ValueError):s.roster(self.g,self.addr)
    def test_shift(self):
        self.g['hotkeys'].reverse()
        with self.assertRaises(ValueError):s.roster(self.g,self.addr)
    def test_wrong_owner(self):
        self.g['owner_hotkey']='other'
        with self.assertRaises(ValueError):s.roster(self.g,self.addr)
    def test_full(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,HOME=d):
            for role,key in self.keys.items():
                w=Wallet(name='axiom',hotkey=role,path=d+'/.bittensor/wallets')
                w.hotkey_file.set_keypair(key,encrypt=False)
            with s.workers('abc',self.addr) as (ports,proofs):
                r=s.run(ports,trial=True,seed=42,nonce=17,block=lambda:8719340)
        r['network']=dict(netuid=760,challenge='abc',sessions=proofs,addresses=self.addr,uids=s.roster(self.g,self.addr))
        r['validator_signature']=s.sign_message_key(s.message('round',r),self.keys['validator'])
        r=json.loads(json.dumps(r))
        cmd=s.preview(r,self.g)
        from audit import audit
        with self.assertRaises(ValueError):audit({k:v for k,v in r.items() if k not in ("network","validator_signature")})
        self.assertIn('--dry-run',cmd)
        self.assertEqual(set(json.loads(cmd[cmd.index('--weights')+1])),{'1','2'})
        self.g['commit_reveal_weights_enabled']=False
        with self.assertRaises(ValueError):s.preview(r,self.g)
        r['miners'][0]['weight']=0
        with self.assertRaises(ValueError):s.validate(r)
