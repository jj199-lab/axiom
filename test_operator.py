import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch,Mock
import operator760 as op
import monitor760 as watch
from contest import ROOT,file_json

REPORT=ROOT/'evidence/registered/pressure-1ecb631f04eb7c4b.report.json'

class OperatorTests(unittest.TestCase):
    def setUp(self):
        self.r=file_json(REPORT)
        n=self.r['manifest']['network']
        hot=[n['addresses'][k] for k in ['validator','formula','basic','constant']]
        self.g=dict(netuid=760,name='AXIOM',block=n['target']+4,network_registered_at=8718812,
                    owner_hotkey=hot[0],hotkeys=hot,active=[True]*4,coldkeys=['same']*4,
                    owner_coldkey='same',validator_permit=[True,False,False,False],tempo=360,
                    min_allowed_weights=1,max_weights_limit=65535,weights_version=0,axons=[{}]*4,
                    weights_rate_limit=100,last_update=[8710000]*4,commit_reveal_weights_enabled=True)
        self.state=watch.describe(self.g,'test',{},{})

    def test_three_stages(self):
        self.assertEqual(op.bundle(REPORT)['commit'],self.r['commit'])
        with self.assertRaises(ValueError):op.bundle(REPORT,'incorrect')
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'x.report.json'
            op.store(path,self.r)
            for stage,data in op.stages(self.r).items():
                if stage=='sealed':data['seals']['search']=None
                op.store(Path(tmp)/f'x.{stage}.json',data)
            with self.assertRaises(ValueError):op.bundle(path)
    def test_preview_only(self):
        p=op.plan(self.r,self.state,self.g)
        self.assertEqual((p['uids'],p['weights']),([1],[1.0]))
        with patch.object(op.subprocess,'run',return_value=Mock(stdout='OK')) as run:
            op.preview(p)
            cmd=run.call_args.args[0]
            self.assertIn('--dry-run',cmd)
            self.assertEqual(cmd[cmd.index('--network')+1],'test')
            self.assertEqual(cmd[cmd.index('--netuid')+1],'760')
    def test_duplicate_hold(self):
        self.r['results']['attribution']={'review':True}
        with patch.object(op.contest,'verify',return_value=True):
            with self.assertRaisesRegex(ValueError,'Shared predictions'):
                op.plan(self.r,self.state,self.g)

    def test_blocks(self):
        for changes in [dict(pending=[1]),dict(rate_limit=999999),dict(commit_reveal=False)]:
            with self.assertRaises(ValueError):op.plan(self.r,dict(self.state,**changes),self.g)
        for changes in [dict(tempo=1),dict(min_allowed_weights=2),dict(max_weights_limit=30000),dict(active=[True]*5)]:
            with self.assertRaises(ValueError):op.plan(self.r,self.state,dict(self.g,**changes))
        self.r['results']['board']['basic']['share']=.1
        with self.assertRaises(ValueError):op.plan(self.r,self.state,self.g)
    def test_public_readback(self):
        with tempfile.TemporaryDirectory() as d,patch.object(op,'urlopen') as get:
            root=Path(d)
            data=op.stages(self.r)['manifest']
            response=get.return_value.__enter__.return_value
            response.geturl.return_value='https://example.org/file'
            response.read.side_effect=lambda n:next(root.glob('*.json')).read_bytes()
            self.assertTrue(op.publish(root,'https://example.org','manifest',data)['readback'])
            with self.assertRaises(FileExistsError):op.publish(root,'https://example.org','manifest',data)
            with self.assertRaises(ValueError):op.publish(root,'https://example.org','report',self.r)
            response.read.side_effect=lambda n:b'changed'
            with self.assertRaises(ValueError):op.publish(root,'https://example.org','sealed',op.stages(self.r)['sealed'])
    def test_event_required(self):
        tx=dict(address='validator',extrinsic_hash='test',call=dict(call_module='SubtensorModule',call_function='commit_timelocked_weights',call_args=[dict(name='netuid',value=760),dict(name='reveal_round',value=10)]))
        info=Mock(extrinsics=[tx],hash='block')
        events=[dict(extrinsic_idx=0,event=dict(module_id='System',event_id='ExtrinsicSuccess'))]
        self.assertTrue(watch.inclusion(info,events,0,'validator')['success'])
        with self.assertRaises(ValueError):watch.inclusion(info,[],0,'validator')
        with self.assertRaises(ValueError):watch.inclusion(info,events,0,'wrong')
