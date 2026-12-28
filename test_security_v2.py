"""Offline policy, protocol and dashboard regressions. No real wallets."""
import asyncio
import http.client
import threading
import unittest
from unittest.mock import patch
import contest
import pressure
import subnet760
from demo import Handler, HTTPServer
from lab import services
from wire import request

class Security(unittest.TestCase):
    def test_one_budget_across_groups(self):
        for count in (1,2,4,8):
            rows={'independent':dict(credit=1.,predictions=[1.])}
            owners={'independent':1}
            for i in range(count):
                name=f'entry{i}'
                rows[name]=dict(credit=.99-i*.001,predictions=[1.02+i*.01])
                owners[name]=2
            pressure.allocate(rows,owners)
            shares=[v['share'] for k,v in rows.items() if owners[k]==2]
            self.assertAlmostEqual(sum(shares),.99**2/(1+.99**2))
            self.assertEqual(sum(v>0 for v in shares),1)

    def test_no_qualifiers(self):
        tasks,truth=pressure.generate('a','b')
        result=pressure.score(tasks,truth,{'silent':None},{'silent':1})
        self.assertEqual(result['unallocated'],1)
        self.assertEqual(result['board']['silent']['share'],0)

    def test_legacy_missing_rule_stays_replayable(self):
        tasks,truth=pressure.generate('a','b')
        receipts={'silent':None,'search':{'answers':[pressure.solve(t,'search') for t in tasks]}}
        self.assertEqual(pressure.score(tasks,truth,receipts,per_case=False)['unallocated'],1)
        self.assertGreater(pressure.score(tasks,truth,receipts)['board']['search']['share'],0)

    def test_missing_opening_keeps_seal(self):
        with services() as ports:
            async def partial(port,path,data):
                if port==ports['basic'] and path=='reveal':return None
                return await request(port,path,data)
            with patch('lab.request',partial):
                r=contest.run(ports)
        self.assertTrue(contest.verify(r))
        self.assertTrue(r['seals']['basic'])
        self.assertIsNone(r['receipts']['basic'])
        self.assertEqual(r['results']['missing_replies'],['basic'])
        self.assertGreater(r['results']['board']['search']['share'],0)

    def test_binding_changes_with_nonce_and_deadline(self):
        n=dict(block=11,target=21,nonce='a'*64,addresses={'validator':'v'})
        bound=subnet760.binding('pub',n)
        for changes in (dict(nonce='b'*64),dict(target=22),dict(block=12)):
            self.assertNotEqual(bound,subnet760.binding('pub',dict(n,**changes)))

    def test_training_uses_both_inputs(self):
        seed=contest.training_seed('a','b')
        for pair in [('a','c'),('c','b')]:
            self.assertNotEqual(seed,contest.training_seed(*pair))

    def test_dashboard_host(self):
        self.assertEqual(Handler.timeout,5)
        with HTTPServer(('127.0.0.1',0),Handler) as server:
            t=threading.Thread(target=server.serve_forever,daemon=True)
            t.start()
            try:
                for host,want in [('localhost:8772',200),('127.0.0.1:8772',200),('other.invalid',400)]:
                    client=http.client.HTTPConnection(*server.server_address,timeout=3)
                    client.request('GET','/',headers={'Host':host})
                    with client.getresponse() as reply:self.assertEqual(reply.status,want)
                    client.close()
            finally:
                server.shutdown()
                t.join()

class RequestAuthentication(unittest.TestCase):
    def setUp(self):
        from bittensor.wallet import Keypair
        from proof import Endpoint
        self.key=Keypair.create_from_uri('//Alice//security-fixture')
        self.guard=subnet760.request_guard(self.key.ss58_address)
        self.endpoint=Endpoint(1234,'ab'*32)
        subnet760.authenticated(self.endpoint,self.key)

    def test_signed_requests_are_single_use(self):
        for path in ('commit','reveal','bind'):
            body=self.endpoint.envelope(path,{'round':1})
            self.assertEqual(self.guard(self.endpoint.key,path,body),{'round':1})
            with self.assertRaises(ValueError):self.guard(self.endpoint.key,path,body)

    def test_expired_and_wrong_context_rejected(self):
        with patch('time.time',return_value=200):
            body=self.endpoint.envelope('commit',{})
            with self.assertRaises(ValueError):self.guard(self.endpoint.key,'reveal',body)
            with self.assertRaises(ValueError):self.guard('other','commit',body)
        with patch('time.time',return_value=231):
            with self.assertRaises(ValueError):self.guard(self.endpoint.key,'commit',body)

    def test_three_second_clock_offset(self):
        with patch('time.time',return_value=200):
            body=self.endpoint.envelope('bind',{'round':1})
        with patch('time.time',return_value=197):
            self.assertEqual(self.guard(self.endpoint.key,'bind',body),{'round':1})

    def test_unsigned_or_changed_body_rejected(self):
        with self.assertRaises(KeyError):self.guard(self.endpoint.key,'commit',{})
        body=self.endpoint.envelope('commit',{'round':1})
        body['request']['data']['round']=2
        with self.assertRaises(ValueError):self.guard(self.endpoint.key,'commit',body)
