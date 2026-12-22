"""Read public data at one finalized testnet block."""
import asyncio,json
async def snapshot(client):
    block=await client.finalized_block()
    async def read(name,*keys):
        return await client.query(('SubtensorModule',name),list(keys),block=block)
    limit=await read('NetworkRateLimit')
    rows=await client.query_map(('SubtensorModule','NetworkRegisteredAt'),block=block)
    if limit is None or not rows:
        raise ValueError('Missing testnet data')
    uid,last=max(rows,key=lambda row:int(row[1]))
    target=int(last)+int(limit)+1
    return dict(finalized=block,latest_netuid=int(uid),registered=int(last),interval=int(limit),
                estimated_target=target,remaining=max(0,target-block))
async def live():
    import bittensor as bt
    async with bt.Client(network='test') as client:
        return await snapshot(client)
def fetch():
    return asyncio.run(asyncio.wait_for(live(),45))
if __name__=='__main__':
    print(json.dumps(fetch(),indent=2))
