"""Optional, read-only testnet height for reproducible post-response sampling."""
import asyncio,json
import bittensor as bt
from lab import run,services
async def height():
    async with bt.Client(network="test") as client:
        return await client.finalized_block()
def seed():
    return asyncio.run(asyncio.wait_for(height(),timeout=45))
if __name__=="__main__":
    with services() as ports: result=run(ports,block=seed)
    result["block_source"]="Bittensor testnet finalized block height after miner responses"
    print(json.dumps(result,indent=2))
