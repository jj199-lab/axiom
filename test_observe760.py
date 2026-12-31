import unittest
from observe760 import OWNER, describe


class Observation(unittest.TestCase):
    g = dict(netuid=760, network_registered_at=8718812, owner_hotkey=OWNER,
             block=8800000, hotkeys=["other", OWNER], active=[False, True],
             validator_permit=[False, True], last_update=[0, 8799900], activity_cutoff=5000)

    def test_owner_only(self):
        d = describe(self.g, {"1": [{"hotkey": OWNER}, {"hotkey": "other"}]}, 8800000)
        self.assertEqual((d["pending"], d["remaining"], d["validator_uid"]), (1, 4900, 1))

    def test_inactive(self):
        d = describe(dict(self.g, active=[False, False], activity_cutoff=80), {}, 8800000)
        self.assertFalse(d["active"])
        self.assertEqual(d["remaining"], 0)

    def test_reject(self):
        for change in [dict(block=1), dict(owner_hotkey="other"), dict(active=[True, "false"]),
                       dict(last_update=[0, 8800001]), dict(network_registered_at=1)]:
            with self.assertRaises(ValueError):
                describe(dict(self.g, **change), {}, 8800000)
