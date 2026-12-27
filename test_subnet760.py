import tempfile,os,unittest,json
from unittest.mock import patch
import subnet760 as s
from bittensor.wallet import Keypair,Wallet
class Trial(unittest.TestCase):
    def setUp(self):
        self.keys={r:Keypair.create_from_uri('//Alice//'+r) for r in s.ROLES}
        self.addr={r:k.ss58_address for r,k in self.keys.items()}
        self.g=dict(network_registered_at=8718812,netuid=760,name='AXIOM',owner_hotkey=self.addr['validator'],hotkeys=list(self.addr.values()),coldkeys=['a']*4,owner_coldkey='a',active=[True]*4,validator_permit=[True,False,False,False],commit_reveal_weights_enabled=True,min_allowed_weights=1,weights_version=0)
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
            with patch.object(s,'Wallet',side_effect=lambda **kw: Wallet(path=d+'/.bittensor/wallets',**kw)), s.workers(self.addr) as (ports,proofs):
                a=dict(block=8719338,target=8719340,hash='0x'+'a'*64)
                secret='c'*64
                a['secret_hash']=s.hashlib.sha256(secret.encode()).hexdigest()
                seed,nonce=s.derive(a,secret)
                r=s.run(ports,trial=True,anchor=a,seed=seed,nonce=nonce,block=lambda:'0x'+'b'*64)
        r['network']=dict(secret=secret,netuid=760,anchor=a,block=a['block'],sessions=proofs,addresses=self.addr,uids=s.roster(self.g,self.addr))
        r['validator_signature']=s.sign_message_key(s.message('round',r),self.keys['validator'])
        r=json.loads(json.dumps(r))
        cmd=s.preview(r,self.g)
        from audit import audit
        with self.assertRaises(ValueError):audit({k:v for k,v in r.items() if k not in ("network","validator_signature")})
        self.assertIn('--dry-run',cmd)
        from bittensor.cli.tx import _coerce
        from bittensor.intents import SetWeights
        def parsed(field):
            return _coerce(SetWeights.__annotations__[field],cmd[cmd.index('--'+field)+1])
        self.assertEqual(list(zip(parsed('uids'),parsed('weights'),strict=True)),
                         [(i,m['weight']) for i,m in enumerate(r['miners'],1) if m['weight']>0])
        import asyncio,copy
        with patch.object(s,'snapshot',return_value=(self.g,a['hash'])),patch.object(s,'target_hash',return_value=r['height']):
            asyncio.run(s.verify_chain(r))
            altered=copy.deepcopy(self.g)
            altered['owner_hotkey']='wrong'
            with patch.object(s,'snapshot',return_value=(altered,a['hash'])):
                with self.assertRaises(ValueError):asyncio.run(s.verify_chain(r))
        wrong=copy.deepcopy(r)
        wrong['network']['uids']['formula']=-1
        del wrong['validator_signature']
        wrong['validator_signature']=s.sign_message_key(s.message('round',wrong),self.keys['validator'])
        with self.assertRaises(ValueError):s.validate(wrong)
        for bad in ('d'*64,''):
            forged=copy.deepcopy(r)
            forged['network']['secret']=bad
            del forged['validator_signature']
            forged['validator_signature']=s.sign_message_key(s.message('round',forged),self.keys['validator'])
            with self.assertRaises(ValueError):s.validate(forged)
        self.assertNotEqual(s.derive(a,secret),s.derive(a,'d'*64))
        self.g['commit_reveal_weights_enabled']=False
        with self.assertRaises(ValueError):s.preview(r,self.g)
        r['miners'][0]['weight']=0
        with self.assertRaises(ValueError):s.validate(r)
