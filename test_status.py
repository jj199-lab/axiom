from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock
from status import snapshot
class Status(IsolatedAsyncioTestCase):
    async def test_reset(self):
        c=AsyncMock()
        c.finalized_block.return_value=8718208
        c.query.return_value=720
        c.query_map.return_value=[(758,8717348),(759,8718071)]
        self.assertEqual((await snapshot(c))['remaining'],584)
        c.finalized_block.return_value=8718792
        self.assertEqual((await snapshot(c))['remaining'],0)
    async def test_missing(self):
        c=AsyncMock()
        c.query_map.return_value=[]
        with self.assertRaises(ValueError): await snapshot(c)
