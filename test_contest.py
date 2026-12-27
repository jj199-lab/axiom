import json, copy, os, tempfile, unittest
from unittest.mock import patch
from bittensor.wallet import Keypair, Wallet
import contest as c
import pressure as p
import subnet760 as s
from proof import Endpoint

class PressureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with c.services() as ports:
            cls.r=json.loads(json.dumps(c.run(ports)))

    def test_fresh_and_reproducible(self):
        a,h=p.generate('a','first')
        b,g=p.generate('a','second')
        self.assertEqual(a,b)
        self.assertNotEqual(h,g)
        self.assertNotEqual(a,p.generate('b')[0])
        self.assertEqual((a,h),p.generate('a','first'))
        for train,hidden in zip(a,h):
            self.assertEqual(set(train),{'kind','samples'})
            self.assertEqual(len(train['samples']),12)
            self.assertEqual(len(hidden['samples']),32)
            self.assertLess(max(p.xy(train['samples'])[0]),min(p.xy(hidden['samples'])[0]))
            for x,y in train['samples']+hidden['samples']:
                x,y=p.F(x),p.F(y)
                ideal=x*(hidden['alpha_milli']+hidden['beta_milli']*x)/1000
                self.assertLessEqual(abs(y/ideal-1),p.F(1,200))

    def test_manifest_and_replay(self):
        self.assertTrue(c.verify(self.r,self.r['commit']))
        with self.assertRaises(ValueError):c.verify(self.r,'0'*64)
        for path in [('manifest','rules','cases'),('receipts','basic','salt'),('barrier',),
                     ('seals','constant'),('results','board','search','share'),('target_hash',),('secret',)]:
            r=copy.deepcopy(self.r)
            v=r
            for k in path[:-1]:v=v[k]
            v[path[-1]]=None
            with self.assertRaises((ValueError,TypeError)):c.verify(r)

    def test_resigned_changed_session(self):
        signer=c.Ed25519PrivateKey.generate()
        r=copy.deepcopy(self.r)
        r['manifest']['validator']=signer.public_key().public_bytes_raw().hex()
        r['commit']=c.digest(r['manifest'])
        r['precommit']=c.sign(signer,'precommit',r['commit'])
        r['barrier']=c.sign(signer,'sealed',[r['commit'],r['seals']])
        del r['signature']
        r['signature']=c.sign(signer,'report',c.digest(r))
        with self.assertRaises(ValueError):c.verify(r)

    def test_clone_budget(self):
        for n in (1,3,10):
            rows={str(i):dict(predictions=[1+i*.0004,2],credit=.9) for i in range(n)}
            rows['other']=dict(predictions=[1.03,2],credit=.8)
            self.assertEqual(p.allocate(rows),2)
            self.assertAlmostEqual(rows['other']['share'],.64/1.45)
            self.assertAlmostEqual(sum(m['share'] for m in rows.values()),1)

    def test_similarity_no_chaining(self):
        rows={str(i):dict(predictions=[v],credit=1) for i,v in enumerate([1,1.004,1.008])}
        self.assertEqual(p.allocate(rows),2)

    def test_stale_and_public_fit(self):
        a,_=p.generate('a')
        b,h=p.generate('b','first')
        bad=['100000','a','/','56395','10000','/','*','399112','10000','/','+']
        results=[p.evaluate(t,v,dict(old=p.solve(u,'search'), public=bad, new=p.solve(t,'search'))) for t,v,u in zip(b,h,a)]
        self.assertFalse(any(r['miners']['public']['credit'] for r in results))
        self.assertLess(sum(r['miners']['old']['credit'] for r in results),sum(r['miners']['new']['credit'] for r in results))

    def test_commit_order_missing_and_copies(self):
        stages=[]
        with c.services() as ports,c.services() as extra:
            ports['peer_5']=extra['search']
            r=c.run(ports,announce=lambda k,v:stages.append((k,v)))
            self.assertEqual([k for k,v in stages],['manifest','sealed'])
            self.assertNotIn('secret',stages[0][1])
            self.assertNotIn('receipts',stages[1][1])
            self.assertEqual(stages[1][1]['seals'],r['seals'])
            for case in r['results']['cases']:
                m=case['miners']
                self.assertEqual(m['search']['share'],m['peer_5']['share'])
                self.assertAlmostEqual(sum(v['share'] for v in m.values()),float(case['groups']>0))
            ports['peer_6']=Endpoint(1,'ab'*32)
            r=c.run(ports)
            self.assertTrue(c.verify(r))
            self.assertEqual(r['results']['missing_replies'],['peer_6'])
            self.assertEqual(r['results']['board']['peer_6']['share'],0)
            self.assertGreater(r['results']['board']['search']['share'],0)

    def test_registered_and_roster(self):
        keys={k:Keypair.create_from_uri('//Alice//'+k) for k in s.ROLES}
        hot=[v.ss58_address for v in keys.values()]
        g=dict(network_registered_at=8718812,netuid=760,name='AXIOM',owner_hotkey=hot[0],hotkeys=hot,coldkeys=['a']*4,owner_coldkey='a',active=[True]*4,validator_permit=[True,False,False,False],block=8723760)
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,HOME=d),patch.object(s,'snapshot',return_value=(g,'0x'+'a'*64)),patch.object(s,'target_hash',return_value='0x'+'b'*64):
            for k,v in keys.items():
                w=Wallet(name='axiom',hotkey=k,path=d+'/.bittensor/wallets')
                w.hotkey_file.set_keypair(v,encrypt=False)
            with patch.object(s,'Wallet',side_effect=lambda **kw: Wallet(path=d+'/.bittensor/wallets',**kw)):
                g['hotkeys'].append('offline')
                g['coldkeys'].append('other')
                g['active'].append(False)
                g['validator_permit'].append(False)
                async def disconnected(port,*args,**kwargs):
                    if port==1025:return None
                    return await original(port,*args,**kwargs)
                original=s.request
                with patch.object(s,'request',disconnected):
                    r=c.registered([1025],None)
                self.assertEqual(r['results']['absent_uids'],{'4':0.0})
                self.assertGreater(r['results']['board']['search']['share'],0)
            c.verify_chain(json.loads(json.dumps(r)))
            with patch.object(s,'target_hash',return_value='0x'+'c'*64):
                with self.assertRaises(ValueError):c.verify_chain(r)
            g['active'].append(True)
            with self.assertRaises(ValueError):c.verify_chain(r)
