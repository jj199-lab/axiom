import unittest
from unittest.mock import patch,Mock
from pathlib import Path
import xml.etree.ElementTree as ET
import ready760

class Readiness(unittest.TestCase):
    def test_distinct_owners(self):
        g=dict(netuid=760,network_registered_at=8718812,name='AXIOM',block=8724104,
               owner_coldkey='owner',owner_hotkey='v',hotkeys=list('vabcd'),
               coldkeys=['owner','owner','x','x','y'],active=[True]*4+[False],validator_permit=[True]*5)
        state=ready760.roster(g)
        self.assertEqual(state['external_uids'],[2,3])
        self.assertEqual(state['external_coldkeys'],1)
        with self.assertRaises(ValueError):ready760.roster(dict(g,validator_permit=[False]*5))

    @patch('ready760.shutil.which',return_value='gh')
    @patch('ready760.repository')
    @patch('ready760.subprocess.run')
    def test_access(self,run,repo,which):
        run.return_value=Mock(returncode=0,stdout='false')
        with self.assertRaises(ValueError):ready760.access()
        run.return_value=Mock(returncode=0,stdout='true')
        ready760.access()
        self.assertNotIn('PUT',run.call_args.args[0])

    def test_assets(self):
        root=Path(__file__).resolve().parent
        for name in ('axiom.svg','favicon.svg'):
            self.assertIn('/assets/'+name,(root/'index.html').read_text())
            self.assertTrue(ET.parse(root/'assets'/name).getroot().tag.endswith('svg'))
