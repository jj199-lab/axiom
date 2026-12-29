import tempfile
import unittest
from pathlib import Path
from operator760 import ARCHIVE, bundle


class Archive(unittest.TestCase):
    def test_builtin(self):
        r = bundle(ARCHIVE)
        self.assertEqual(r['results']['board']['peer_4']['qualified'], 8)

    def test_wrong_digest(self):
        with self.assertRaises(ValueError):
            bundle(ARCHIVE, '0'*64)

    def test_no_fallback_elsewhere(self):
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d)/ARCHIVE.name
            copy.write_bytes(ARCHIVE.read_bytes())
            with self.assertRaises(FileNotFoundError):
                bundle(copy)
