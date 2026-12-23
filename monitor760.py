"""Testnet-only public observations. No local wallet access."""
import argparse
import asyncio
import json
import re
from pathlib import Path
import bittensor as bt
from contest import require

def describe(g, block_hash, weights, pending):
    require(g['name']=='AXIOM' and g['netuid']==760 and g['network_registered_at']==8718812,'Unexpected subnet')
    owner=g['owner_hotkey']
    uid=g['hotkeys'].index(owner)
    peers=[]
    for i,hotkey in enumerate(g['hotkeys']):
        axon=g['axons'][i] or {}
        peers.append(dict(uid=i,hotkey=hotkey,active=g['active'][i],permit=g['validator_permit'][i],
                          owner_controlled=g['coldkeys'][i]==g['owner_coldkey'],
                          advertised=bool(axon.get('ip') and axon.get('port'))))
    commits=[{k:str(item[k]) for k in ('commit_block','reveal_round','reveals_at')}
             for group in pending.values() for item in group if item['hotkey']==owner]
    return dict(network='test',netuid=760,block=g['block'],block_hash=block_hash,
                validator_uid=uid,peers=peers,pending=commits,
                last_update=g['last_update'][uid],weights=weights.get(uid,{}),
                rate_limit=g['weights_rate_limit'],commit_reveal=g['commit_reveal_weights_enabled'])

def inclusion(info, events, index, owner):
    require(0<=index<len(info.extrinsics),'Missing extrinsic')
    tx=info.extrinsics[index]
    call=tx['call']
    args={a['name']:a['value'] for a in call['call_args']}
    require(tx['address']==owner and call['call_module']=='SubtensorModule' and
            call['call_function'] in ('commit_timelocked_mechanism_weights','commit_timelocked_weights') and
            args['netuid']==760 and args.get('mecid',0)==0,'Wrong signer or operation')
    matched=[e['event'] for e in events if e.get('extrinsic_idx')==index]
    require(any(e['module_id']=='System' and e['event_id']=='ExtrinsicSuccess' for e in matched),'Extrinsic did not succeed')
    fees=[e['attributes']['actual_fee'] for e in matched if e['module_id']=='TransactionPayment' and e['event_id']=='TransactionFeePaid']
    return dict(block_hash=info.hash,extrinsic_hash=tx['extrinsic_hash'],signer=owner,
                operation=call['call_function'],reveal_round=args['reveal_round'],
                success=True,actual_fee_rao=fees[0] if fees else None)

async def inspect(tx=None):
    async with bt.Client(network='test') as c:
        tip=await c.finalized_block()
        view=await c.at(tip)
        g=await view.read('metagraph',netuid=760)
        require(g['block']==tip,'Unpinned graph')
        state=describe(g,(await c.block_info(tip)).hash,
                       await view.read('weights',netuid=760),
                       await view.read('timelocked_weight_commits',netuid=760))
        if tx:
            require(re.fullmatch('[0-9]+-[0-9]+',tx),'Use BLOCK-INDEX')
            height,i=map(int,tx.split('-'))
            require(8718812<=height<=tip,'Unfinalized or pre-registration block')
            info=await c.block_info(height)
            events=await c.query(('System','Events'),block=height)
            result=inclusion(info,events,i,g['owner_hotkey'])
            result.update(id=tx,still_pending=any(int(e['commit_block'])==height and
                          int(e['reveal_round'])==result['reveal_round'] for e in state['pending']))
            state['transaction']=result
        return state,g

def observe(tx=None):
    return asyncio.run(asyncio.wait_for(inspect(tx),100))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--tx')
    cli.add_argument('--save',type=Path)
    args=cli.parse_args()
    state,_=observe(args.tx)
    raw=json.dumps(state,indent=2)
    print(raw)
    if args.save:
        with args.save.open('x') as f:f.write(raw+'\n')
