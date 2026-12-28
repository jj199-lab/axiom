import unittest
import contextlib,io,tempfile
from pathlib import Path
from unittest.mock import patch
import contest, schedule760 as scheduler
from attribution24 import describe
from study23 import sample
import pressure

class Scheduler(unittest.TestCase):
    def setUp(self):
        self.g=dict(netuid=760,name='AXIOM',network_registered_at=8718812,block=8800000,
                    owner_hotkey='v',hotkeys=['v'],active=[True],validator_permit=[True],
                    tempo=360,activity_cutoff=5000,last_update=[8796500])
        self.s=dict(network='test',netuid=760,block=8800000,pending=[],rate_limit=100,commit_reveal=True)
    def test_due_and_cooldown(self):
        self.assertEqual(scheduler.decision(self.s,self.g),'due')
        self.assertEqual(scheduler.decision(self.s,self.g,8799999),'already previewed')
        self.assertEqual(scheduler.decision(self.s,self.g,8800010),'block regression')
        self.g['last_update'][0]+=1
        self.assertEqual(scheduler.decision(self.s,self.g),'waiting')
    def test_blocks(self):
        for d in [dict(pending=[1]),dict(rate_limit=4000),dict(commit_reveal=False)]:
            self.assertNotEqual(scheduler.decision(dict(self.s,**d),self.g),'due')
        with self.assertRaises(ValueError):scheduler.decision(dict(self.s,network='main'),self.g)
        self.g['validator_permit']=[False]
        self.assertEqual(scheduler.decision(self.s,self.g),'permit missing')
    def test_dry_run_only(self):
        import operator760
        with patch.object(operator760.subprocess,'run') as run:
            operator760.preview(dict(network='test',netuid=760,uids=[1],weights=[1.],version=0))
            self.assertIn('--dry-run',run.call_args.args[0])

    def test_restart(self):
        with tempfile.TemporaryDirectory() as d,patch.object(scheduler,'ROOT',Path(d)),patch.object(
            scheduler.monitor760,'observe',return_value=(self.s,self.g)),patch.object(
            scheduler.operator760,'cycle',return_value=dict(plan=dict(block=8800000),historical_check=True,
            submitted=False,preview=dict(argv=['--dry-run']))) as run,contextlib.redirect_stdout(io.StringIO()):
            for args in [['scheduler'],['scheduler','--preview'],['scheduler','--preview']]:
                with patch('sys.argv',args):scheduler.main()
            run.assert_called_once_with(Path(d)/'cycles',[],dry_run=True)

class Evidence(unittest.TestCase):
    def test_same_behavior(self):
        t,h,p=sample('audit24-',0)
        p={k:p[k] for k in ('search','relative')}
        p['copy']=dict(answers=[x+['1','*'] for x in p['search']['answers']])
        owners=dict(search=5,relative=7,copy=1)
        out=pressure.score(t,h,p,owners,families='round-v4')
        evidence=describe(out,owners)
        self.assertTrue(evidence['review'])
        group=next(x for x in evidence['groups'] if x['review'])
        self.assertEqual(group['members'],['copy','search'])
        self.assertFalse(describe(out,dict(owners,copy=5))['review'])
    def test_signed_trial(self):
        pin='a10751fd36e8c6d2b4522c859e17f83b0ea0316f70c2f4643649c3caa5fdc52e'
        r=contest.file_json(contest.ROOT/'evidence/independent'/(pin[:16]+'.report.json'))
        self.assertTrue(contest.verify(r,pin))
        self.assertFalse(describe(r['results'],contest.owners_for(r['manifest']))['review'])
        owners=contest.owners_for(r['manifest'])
        p=dict(r['receipts'])
        for i in range(8):
            p[str(i)]=p['search']
            owners[str(i)]=100+i
        t,h=pressure.generate(contest.training_seed(r['secret'],r['training_block_hash']),r['target_hash'])
        out=pressure.score(t,h,p,owners,families='round-v4')
        self.assertTrue(describe(out,owners)['review'])
        self.assertAlmostEqual(out['board']['peer_4']['share'],r['results']['board']['peer_4']['share'])
