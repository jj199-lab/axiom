import json, unittest, tempfile, shutil
from pathlib import Path
from unittest.mock import patch,Mock
import archive760 as a, publish760 as pub, peer760, operator760 as op

class Release(unittest.TestCase):
    def setUp(self):
        self.r=json.loads(next(a.ROOT.glob('*.report.json')).read_text())
        self.stages=op.stages(self.r)
    def test_archive(self):
        self.assertEqual(a.audit()['board']['search']['qualified'],8)
    def test_changed_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'copy'
            shutil.copytree(a.ROOT,folder)
            p=folder/'snapshot.json'
            obj=json.loads(p.read_text())
            obj['peers'][1]['owner_controlled']=False
            p.write_text(json.dumps(obj))
            with self.assertRaises(ValueError): a.audit(folder)
    def test_external(self):
        m=self.r['manifest']
        info=dict(key=m['keys']['search'],att=m['network']['sessions']['formula'])
        g=dict(netuid=760,name='AXIOM',network_registered_at=8718812,hotkeys=[info['att']['ss58']],
               owner_coldkey='owner',coldkeys=['other'],active=[True],block=1)
        self.assertEqual(peer760.inspect_peer(info,g)['uid'],0)
        with self.assertRaises(ValueError):peer760.inspect_peer(info,dict(g,coldkeys=['owner']))
        with self.assertRaises(ValueError):peer760.inspect_peer(dict(info,key='0'*64),g)
    def test_reject_report(self):
        with self.assertRaises(ValueError):pub.send('org/test','report',self.r)
        with self.assertRaises(ValueError):pub.send('org/test','manifest',self.r)
    @patch('publish760.subprocess.run')
    @patch('publish760.public')
    def test_publish(self,get,run):
        repo=dict(private=False,full_name='org/test')
        run.return_value=Mock(stdout=json.dumps(dict(commit=dict(sha='a'*40))))
        for stage,data in self.stages.items():
            def read(path):
                if path=='org/test':return repo
                self.assertTrue(path.endswith('?ref='+'a'*40))
                return dict(encoding='base64',content=json.loads(run.call_args.kwargs['input'])['content'])
            get.side_effect=read
            self.assertTrue(pub.send('org/test',stage,data)['readback'])
        get.side_effect=[repo,dict(encoding='base64',content='YQ==')]
        with self.assertRaises(ValueError):pub.send('org/test','manifest',self.stages['manifest'])
    @patch('publish760.subprocess.run')
    @patch('publish760.public',return_value=dict(private=True))
    def test_private(self,get,run):
        with self.assertRaises(ValueError):pub.send('org/test','manifest',self.stages['manifest'])
        run.assert_not_called()
