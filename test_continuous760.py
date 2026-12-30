import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import continuous760 as c


class Continuous(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.s=dict(network='test',netuid=760,block=9000000,last_update=8998200,
                    pending=[],rate_limit=100,commit_reveal=True,validator_uid=0)
        self.g=dict(netuid=760,name='AXIOM',network_registered_at=8718812,
                    owner_hotkey=c.OWNER,hotkeys=[c.OWNER,'miner'],validator_permit=[True],
                    block=9000000,last_update=[8998200],activity_cutoff=5000,active=[True])
        self.p=dict(network='test',netuid=760,commit='abc',version=0,uids=[1],weights=[1.0])
        cmd='btcli tx set-weights --network test --netuid 760 -w axiom -H validator --uids 1 --weights 1.0 --version-key 0 --dry-run'
        self.log=dict(utc='folder',report='report',board={'search':{'qualified':8}},
                      status='complete',historical_check=True,missing_replies=[],submitted=False,
                      commit='abc',attribution={'review':False},external_coldkeys=0,
                      preview=dict(argv=cmd.split(),output=c.OWNER+' est. fee  τ0.000000000\n timelocked commit'))
        self.op=Mock()
        self.op.cycle.return_value=self.log
        self.op.plan.return_value=self.p
        self.op.bundle.return_value=dict(commit='abc',
            manifest={'network':{'uids':{'formula':1}}},
            results={'unallocated':0,'board':{'search':{'qualified':8,'share':1.0}}})
        self.monitor=Mock()
        contexts=[patch.dict(sys.modules,{'operator760':self.op,'monitor760':self.monitor}),
                  patch.object(c.subprocess,'run'),patch.object(c.time,'time',return_value=200000)]
        for ctx in contexts:
            ctx.start()
            self.addCleanup(ctx.stop)
        self.run_cli=c.subprocess.run
        self.run_cli.return_value.stderr=""

    def snap(self,block,last,**more):
        return dict(self.s,block=block,last_update=last,**more),dict(self.g,block=block,last_update=[last])

    def test_two_cycles(self):
        for i in range(2):
            b=9000000+i*1820
            tx=str(b+20)+'-0006'
            t=dict(id=tx,signer=c.OWNER,success=True,still_pending=True)
            self.run_cli.return_value.stdout='extrinsic  '+tx+'\n'
            self.monitor.observe.side_effect=[
                self.snap(b,b-1800),self.snap(b+12,b-1800),
                self.snap(b+22,b+20,transaction=t,pending=[{}]),
                self.snap(b+50,b+20,transaction=dict(t,still_pending=False),weights={'1':65535}),
                self.snap(b+60,b+20)]
            self.assertEqual(c.tick(self.root,True)['phase'],'submitted')
            self.assertEqual(c.tick(self.root,True)['phase'],'awaiting reveal')
            self.assertEqual(c.tick(self.root,True)['verified_tx'],tx)
            self.assertEqual(c.tick(self.root,True)['phase'],'waiting')
        self.assertEqual(self.run_cli.call_count,2)
        self.assertEqual(self.run_cli.call_args.args[0][-1],'--yes')

    def test_wrong_recipient_or_share(self):
        self.op.bundle.return_value['results']['board']['search']['share']=0.5
        self.monitor.observe.side_effect=[self.snap(9000000,8998200),self.snap(9000012,8998200)]
        with self.assertRaisesRegex(ValueError,'Allocation mismatch'):
            c.tick(self.root,True)
        self.run_cli.assert_not_called()
        self.assertFalse((self.root/'pending.json').exists())

    def test_changed_roster(self):
        fresh=self.snap(9000012,8998200)
        fresh[1]['hotkeys']=[c.OWNER,'replacement']
        self.monitor.observe.side_effect=[self.snap(9000000,8998200),fresh]
        with self.assertRaisesRegex(ValueError,'Roster'):
            c.tick(self.root,True)
        self.run_cli.assert_not_called()

    def test_expired_round(self):
        self.monitor.observe.side_effect=[self.snap(9000000,8998200),self.snap(9000012,8998200)]
        with patch.object(c.time,'time',side_effect=[200000,200599,200600]):
            with self.assertRaisesRegex(ValueError,'freshness'):
                c.tick(self.root,True)
        self.run_cli.assert_not_called()

    def test_preview(self):
        self.monitor.observe.side_effect=[self.snap(9000000,8998200),self.snap(9000012,8998200)]
        self.assertEqual(c.tick(self.root)['phase'],'preview complete')
        self.run_cli.assert_not_called()

    def test_ambiguous(self):
        self.run_cli.return_value.stdout='unknown'
        with self.assertRaises(ValueError):
            c.submit(self.root,['mock'],self.p)
        with self.assertRaisesRegex(ValueError,'Uncertain'):
            c.tick(self.root,True)
        self.assertEqual(self.run_cli.call_count,1)

    def test_guards(self):
        for k,v in [('netuid',1),('network','finney'),('commit_reveal',False)]:
            with self.assertRaises(ValueError):
                c.check(dict(self.s,**{k:v}),self.g)
        for k,v in [('owner_hotkey','other'),('validator_permit',[False])]:
            with self.assertRaises(ValueError):
                c.check(self.s,dict(self.g,**{k:v}))

    def test_fee_and_safety(self):
        for k,v in [('missing_replies',['search']),('attribution',{'review':True}),
                    ('historical_check',False),('submitted',True)]:
            with self.assertRaises(ValueError):
                c.command(dict(self.log,**{k:v}),self.p)
        with self.assertRaises(ValueError):
            c.command(self.log,dict(self.p,uids=[2]))
        self.log['preview']['output']=c.OWNER+' est. fee τ0.1000 timelocked commit'
        with self.assertRaises(ValueError):
            c.command(self.log,self.p)

    def test_schedule(self):
        self.assertTrue(c.due(self.s,self.g,0))
        for s in (dict(self.s,pending=[{}]),dict(self.s,last_update=8999990)):
            self.assertFalse(c.due(s,self.g,99999,1))

    def test_wrong_reveal(self):
        t=dict(id='9000000-0006',signer=c.OWNER,success=True,still_pending=False)
        with self.assertRaises(ValueError):
            c.verify(dict(self.s,transaction=t,last_update=9000000,weights={2:1}),dict(self.p,tx=t['id']))

    def test_first_rpc_failure_retries(self):
        with patch.object(c,'HOME',self.root), patch.object(sys,'argv',['worker','--watch']), patch.object(c,'tick',side_effect=TimeoutError), patch.object(c.time,'sleep',side_effect=KeyboardInterrupt) as sleep, patch.object(c.os,'umask'), patch('builtins.print'):
            with self.assertRaises(KeyboardInterrupt):
                c.main()
            sleep.assert_called_once_with(120)

    def test_feed(self):
        import statusfeed760
        s=dict(self.s,checked=999,advanced=999,remaining=3200,active=True,permit=True,
               registered=5,mode='preview',phase='waiting',next_block_estimate=9000000,
               qualified={'peer_4':8},private='secret',pending=0)
        data=statusfeed760.summary(s,[],1000)
        self.assertNotIn('private',data)
        self.assertEqual(data['qualified'],[8])
        with self.assertRaises(ValueError):
            statusfeed760.summary(s,[],1600)
